from fastapi import APIRouter, Depends, HTTPException
from fastapi import Header
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone
import secrets
import re
import uuid

from app.core.database import get_db
from app.models.models import PipelineRun, Service, Team, DeferralRecord
from app.schemas.schemas import GateCheckRequest, GateCheckResponse, RunTelemetryRequest
from app.services.gate_service import gate_service
from app.services.carbon_calculator import carbon_calculator
from app.services.water_calculator import water_calculator
from app.services.electricity_maps import electricity_service
from app.services.slo_budget_service import slo_service
from app.core.config import settings

router = APIRouter(prefix="/gate", tags=["Carbon & Water Gate"])


def _require_telemetry_token(authorization: str):
    if settings.APP_MODE.upper() == "LIVE":
        expected = settings.TELEMETRY_INGEST_TOKEN
        supplied = authorization.removeprefix("Bearer ")
        if not expected or not secrets.compare_digest(supplied, expected):
            raise HTTPException(status_code=401, detail="Invalid telemetry ingest token")

@router.post("/check", response_model=GateCheckResponse)
async def check_gate(req: GateCheckRequest, db: Session = Depends(get_db)):
    """
    Evaluates whether a CI/CD job should RUN_NOW or DEFER based on grid carbon & water intensity.
    """
    result = await gate_service.evaluate_gate(
        db=db,
        service_name=req.service_name,
        team_name=req.team_name,
        tier=req.tier,
        preferred_region=req.preferred_region,
        deadline_hours=req.deadline_hours,
        flexibility_pct=req.flexibility_pct,
        estimated_duration_seconds=req.estimated_duration_seconds,
        deferrable=req.deferrable,
    )
    if result["decision"] == "DEFER" and req.branch == "main":
        if not req.commit_sha or not re.fullmatch(r"[0-9a-fA-F]{40,64}", req.commit_sha):
            raise HTTPException(status_code=422, detail="A valid commit SHA is required to schedule this deployment")
        scheduled_time = result.get("scheduled_time")
        if scheduled_time is None:
            raise HTTPException(status_code=503, detail="Deferred gate result has no scheduled execution time")
        service = db.query(Service).filter(Service.name == req.service_name).first()
        deadline_hours = service.deadline_hours if service else req.deadline_hours
        flexibility_pct = service.flexibility_pct if service else req.flexibility_pct
        expected_duration_seconds = service.expected_duration_seconds if service else req.estimated_duration_seconds
        if deadline_hours is None:
            deadline_hours = 4.0
        if flexibility_pct is None:
            flexibility_pct = 100.0
        if expected_duration_seconds is None:
            expected_duration_seconds = 300.0
        arrival = datetime.now(timezone.utc)
        completion_deadline = arrival + timedelta(hours=max(0.0, float(deadline_hours)))
        if scheduled_time + timedelta(seconds=float(expected_duration_seconds)) > completion_deadline:
            raise HTTPException(status_code=503, detail="Deferred execution would miss the workload completion deadline")
        deferral = None
        if req.run_id:
            deferral = db.query(DeferralRecord).filter(DeferralRecord.run_id == req.run_id).first()
        if deferral is None:
            deferral = DeferralRecord(
                run_id=req.run_id or f"def_{uuid.uuid4().hex}",
                service_name=req.service_name,
                defer_reason=result["reason"][:255],
                original_arrival_time=arrival,
                scheduled_execution_time=scheduled_time,
                deadline_at=completion_deadline,
                expected_duration_seconds=expected_duration_seconds,
                execution_region=result["recommended_region"],
                commit_sha=req.commit_sha,
                delay_hours=result["delay_hours"],
                predicted_carbon_saving_pct=result["estimated_carbon_savings_pct"],
                predicted_water_saving_pct=result["estimated_water_savings_pct"],
                status="SCHEDULED",
            )
            db.add(deferral)
            db.commit()
            db.refresh(deferral)
        result["deferral_id"] = deferral.id
    return GateCheckResponse(**result)


@router.post("/deferrals/claim")
def claim_due_deferral(
    db: Session = Depends(get_db),
    authorization: str = Header(default=""),
):
    """Atomically claims one due deferral so only one scheduled workflow deploys it."""
    _require_telemetry_token(authorization)
    now = datetime.now(timezone.utc)
    now_db = now.replace(tzinfo=None)
    candidates = (
        db.query(DeferralRecord)
        .filter(DeferralRecord.status == "SCHEDULED", DeferralRecord.scheduled_execution_time <= now_db)
        .order_by(DeferralRecord.scheduled_execution_time, DeferralRecord.id)
        .limit(100)
        .all()
    )
    for candidate in candidates:
        deadline = candidate.deadline_at
        expected_duration = max(0.0, float(candidate.expected_duration_seconds or 300.0))
        if (
            deadline is None
            or deadline.replace(tzinfo=timezone.utc) < now + timedelta(seconds=expected_duration)
            or not candidate.commit_sha
        ):
            candidate.status = "EXPIRED"
            db.commit()
            continue

        update_result = (
            db.query(DeferralRecord)
            .filter(
                DeferralRecord.id == candidate.id,
                DeferralRecord.status == "SCHEDULED",
                DeferralRecord.scheduled_execution_time <= now_db,
            )
            .update({DeferralRecord.status: "DISPATCHED"}, synchronize_session=False)
        )
        if update_result != 1:
            db.rollback()
            continue
        payload = {
            "dispatch_due": True,
            "decision": "DEFER",
            "deferral_id": candidate.id,
            "run_id": candidate.run_id,
            "service_name": candidate.service_name,
            "recommended_region": candidate.execution_region or "unknown",
            "commit_sha": candidate.commit_sha,
            "scheduled_time": candidate.scheduled_execution_time.isoformat(),
            "delay_hours": candidate.delay_hours or 0.0,
        }
        db.commit()
        return payload
    return {"dispatch_due": False}

@router.post("/telemetry")
async def ingest_telemetry(
    req: RunTelemetryRequest,
    db: Session = Depends(get_db),
    authorization: str = Header(default=""),
):
    """
    Ingests workload measurements, estimates Carbon and Water footprints,
    and updates team budgets.
    """
    _require_telemetry_token(authorization)

    # Find or auto-register service and team
    team = db.query(Team).filter(Team.name == req.team_name).first()
    if not team:
        team = Team(name=req.team_name, description=f"Auto-created team for {req.team_name}")
        db.add(team)
        db.commit()
        db.refresh(team)

    service = db.query(Service).filter(Service.name == req.service_name).first()
    if not service:
        service = Service(
            name=req.service_name,
            team_id=team.id,
            tier="standard",
            preferred_region=req.execution_region
        )
        db.add(service)
        db.commit()
        db.refresh(service)

    # Fetch intensity for the execution region
    intensity = await electricity_service.get_live_intensity(req.execution_region)
    ci = intensity["carbon_intensity_gco2e_per_kwh"]
    ewif = intensity["ewif_l_per_kwh"]

    # Calculate Carbon Footprint
    carbon_res = carbon_calculator.calculate_carbon_footprint(
        duration_seconds=req.duration_seconds,
        cpu_utilization_pct=req.cpu_utilization_pct,
        carbon_intensity_gco2e_per_kwh=ci,
        region=req.execution_region,
        instance_type=req.instance_type,
        cpu_count=req.cpu_count,
        baseline_region=req.baseline_region
    )

    # Calculate Water Footprint
    water_res = water_calculator.calculate_water_footprint(
        energy_it_kwh=carbon_res.energy_it_kwh,
        region=req.execution_region,
        live_ewif=ewif,
        ewif_source=intensity.get("water_data_source", "static_fallback"),
        baseline_region=req.baseline_region
    )

    run_status = "DEFERRED" if req.decision == "DEFER" and not req.deployment_completed else req.status

    # Update Team SLO Budgets
    slo_service.record_consumption(
        db=db,
        team_id=team.id,
        carbon_gco2e=carbon_res.carbon_consumed_gco2e,
        water_liters=water_res.water_total_liters
    )

    # Store PipelineRun record
    run_record = PipelineRun(
        run_id=req.run_id or f"run_{uuid.uuid4().hex[:10]}",
        service_id=service.id,
        team_name=req.team_name,
        branch=req.branch,
        commit_sha=req.commit_sha,
        status=run_status,
        decision=req.decision,
        duration_seconds=req.duration_seconds,
        cpu_utilization_pct=req.cpu_utilization_pct,
        energy_it_kwh=carbon_res.energy_it_kwh,
        energy_total_kwh=carbon_res.energy_total_kwh,
        baseline_region=req.baseline_region,
        execution_region=req.execution_region,
        instance_type=req.instance_type,
        carbon_intensity_gco2e_per_kwh=ci,
        carbon_consumed_gco2e=carbon_res.carbon_consumed_gco2e,
        baseline_carbon_gco2e=carbon_res.baseline_carbon_gco2e,
        carbon_saved_gco2e=carbon_res.carbon_saved_gco2e,
        carbon_savings_pct=carbon_res.carbon_savings_pct,
        water_site_liters=water_res.water_site_liters,
        water_source_liters=water_res.water_source_liters,
        water_total_liters=water_res.water_total_liters,
        baseline_water_liters=water_res.baseline_water_total_liters,
        water_saved_liters=water_res.water_saved_liters,
        water_savings_pct=water_res.water_savings_pct,
        water_scarcity_impact_liters=water_res.water_scarcity_impact_liters,
        wue_source_l_per_kwh=water_res.wue_source_l_per_kwh,
        carbon_metrics={
            "workload_type": req.workload_type,
            "measurement_source": req.measurement_source,
            "cpu_count": req.cpu_count,
            "measurement_status": "MEASURED_INPUTS" if req.measurement_source != "unspecified" else "FALLBACK_INPUTS",
            "pipeline_wall_duration_seconds": req.pipeline_wall_duration_seconds,
            "deployment_completed": req.deployment_completed,
            "container_metrics": req.container_metrics or {},
            "deployment_target_region": (req.container_metrics or {}).get("deployment_target_region", "unknown"),
            "duration_s": carbon_res.duration_seconds,
            "energy_it_kwh": carbon_res.energy_it_kwh,
            "energy_total_kwh": carbon_res.energy_total_kwh,
            "carbon_consumed_gco2e": carbon_res.carbon_consumed_gco2e,
            "carbon_saved_gco2e": carbon_res.carbon_saved_gco2e,
            "carbon_status": "ESTIMATED",
            "estimation_method": "linear_instance_power_profile",
            "carbon_intensity_source": intensity.get("carbon_data_source", "unknown"),
            "intensity_data_status": intensity.get("data_status", "UNKNOWN")
        },
        water_metrics={
            "wue_site_l_per_kwh": water_res.wue_site_l_per_kwh,
            "ewif_l_per_kwh": water_res.ewif_l_per_kwh,
            "wue_source_l_per_kwh": water_res.wue_source_l_per_kwh,
            "water_site_liters": water_res.water_site_liters,
            "water_source_liters": water_res.water_source_liters,
            "water_total_liters": water_res.water_total_liters,
            "baseline_water_total_liters": water_res.baseline_water_total_liters,
            "water_saved_liters": water_res.water_saved_liters,
            "water_savings_pct": water_res.water_savings_pct,
            "data_source": water_res.data_source,
            "status": "ESTIMATED",
            "site_wue_source": "regional_coefficient"
        },
        completed_at=None if run_status == "DEFERRED" else datetime.now(timezone.utc)
    )

    db.add(run_record)
    deferred_id = (req.container_metrics or {}).get("deferral_id")
    if deferred_id is not None:
        deferred = db.query(DeferralRecord).filter(
            DeferralRecord.id == deferred_id,
            DeferralRecord.status == "DISPATCHED",
        ).first()
        if deferred:
            deferred.status = "COMPLETED" if run_status == "SUCCESS" and req.deployment_completed else "FAILED"
    db.commit()
    db.refresh(run_record)

    return {
        "status": "success",
        "run_id": run_record.run_id,
        "carbon_consumed_gco2e": carbon_res.carbon_consumed_gco2e,
        "carbon_saved_gco2e": carbon_res.carbon_saved_gco2e,
        "water_total_liters": water_res.water_total_liters,
        "water_saved_liters": water_res.water_saved_liters
    }
