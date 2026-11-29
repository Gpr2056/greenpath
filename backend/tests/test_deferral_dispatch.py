from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.core.config import settings
from app.models.models import DeferralRecord, Service, Team
from app.schemas.schemas import GateCheckRequest, RunTelemetryRequest
from app.api import routes_gate


@pytest.mark.asyncio
async def test_defer_is_persisted_claimed_once_and_expires_at_deadline(monkeypatch):
    monkeypatch.setattr(settings, "APP_MODE", "DEMO")
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    db = sessionmaker(bind=engine)()
    team = Team(name="dispatch-test")
    db.add(team)
    db.commit()
    service = Service(
        name="dispatch-workload",
        team_id=team.id,
        tier="batch",
        deadline_hours=4.0,
        flexibility_pct=50.0,
        expected_duration_seconds=1800.0,
        preferred_region="eu-north-1",
    )
    db.add(service)
    db.commit()

    async def deferred_result(**_kwargs):
        arrival = datetime.now(timezone.utc)
        return {
            "decision": "DEFER",
            "reason": "Cleaner window is available.",
            "recommended_region": "eu-north-1",
            "current_carbon_intensity": 400.0,
            "current_water_intensity": 1.0,
            "scheduled_time": arrival + timedelta(minutes=10),
            "delay_hours": 1.0 / 6.0,
            "estimated_carbon_savings_pct": 20.0,
            "estimated_water_savings_pct": 10.0,
        }

    monkeypatch.setattr(routes_gate.gate_service, "evaluate_gate", deferred_result)
    response = await routes_gate.check_gate(
        GateCheckRequest(service_name=service.name, team_name=team.name, run_id="gha-123", commit_sha="a" * 40),
        db,
    )

    record = db.query(DeferralRecord).filter_by(run_id="gha-123").one()
    assert response.decision == "DEFER"
    assert response.deferral_id == record.id
    assert record.status == "SCHEDULED"
    assert record.execution_region == "eu-north-1"
    assert record.commit_sha == "a" * 40
    assert record.deadline_at - record.original_arrival_time == timedelta(hours=4)
    assert record.expected_duration_seconds == 1800.0

    record.scheduled_execution_time = datetime.now(timezone.utc) - timedelta(minutes=1)
    db.commit()
    claim = routes_gate.claim_due_deferral(db=db, authorization="")
    assert claim["dispatch_due"] is True
    assert claim["deferral_id"] == record.id
    assert claim["commit_sha"] == "a" * 40
    assert record.status == "DISPATCHED"
    assert routes_gate.claim_due_deferral(db=db, authorization="")["dispatch_due"] is False

    expired = DeferralRecord(
        run_id="gha-expired",
        service_name=service.name,
        defer_reason="Past deadline",
        original_arrival_time=datetime.now(timezone.utc) - timedelta(hours=3),
        scheduled_execution_time=datetime.now(timezone.utc) - timedelta(hours=1),
        deadline_at=datetime.now(timezone.utc) - timedelta(minutes=1),
        execution_region="eu-north-1",
        status="SCHEDULED",
    )
    db.add(expired)
    db.commit()
    assert routes_gate.claim_due_deferral(db=db, authorization="")["dispatch_due"] is False
    assert expired.status == "EXPIRED"

    runtime_misses_deadline = DeferralRecord(
        run_id="gha-runtime-deadline",
        service_name=service.name,
        defer_reason="Not enough time for expected runtime",
        original_arrival_time=datetime.now(timezone.utc) - timedelta(hours=1),
        scheduled_execution_time=datetime.now(timezone.utc) - timedelta(minutes=1),
        deadline_at=datetime.now(timezone.utc) + timedelta(minutes=2),
        expected_duration_seconds=180.0,
        execution_region="eu-north-1",
        commit_sha="b" * 40,
        status="SCHEDULED",
    )
    db.add(runtime_misses_deadline)
    db.commit()
    assert routes_gate.claim_due_deferral(db=db, authorization="")["dispatch_due"] is False
    assert runtime_misses_deadline.status == "EXPIRED"

    db.close()
    engine.dispose()


@pytest.mark.asyncio
async def test_defer_telemetry_cannot_be_recorded_as_success_before_deployment(monkeypatch):
    monkeypatch.setattr(settings, "APP_MODE", "DEMO")
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    db = sessionmaker(bind=engine)()
    team = Team(name="telemetry-test")
    db.add(team)
    db.commit()
    service = Service(name="telemetry-workload", team_id=team.id)
    db.add(service)
    db.commit()

    async def live_intensity(_region):
        return {
            "carbon_intensity_gco2e_per_kwh": 100.0,
            "ewif_l_per_kwh": 1.0,
            "water_data_source": "static_fallback",
        }

    carbon = SimpleNamespace(
        energy_it_kwh=0.01,
        energy_total_kwh=0.011,
        carbon_consumed_gco2e=1.1,
        baseline_carbon_gco2e=1.1,
        carbon_saved_gco2e=0.0,
        carbon_savings_pct=0.0,
        duration_seconds=10.0,
    )
    water = SimpleNamespace(
        wue_site_l_per_kwh=0.5,
        ewif_l_per_kwh=1.0,
        wue_source_l_per_kwh=1.65,
        water_site_liters=0.005,
        water_source_liters=0.0115,
        water_total_liters=0.0165,
        baseline_water_total_liters=0.0165,
        water_saved_liters=0.0,
        water_savings_pct=0.0,
        water_scarcity_impact_liters=0.0215,
        pue=1.15,
        data_source="static_fallback",
    )
    monkeypatch.setattr(routes_gate.electricity_service, "get_live_intensity", live_intensity)
    monkeypatch.setattr(routes_gate.carbon_calculator, "calculate_carbon_footprint", lambda **_kwargs: carbon)
    monkeypatch.setattr(routes_gate.water_calculator, "calculate_water_footprint", lambda **_kwargs: water)
    monkeypatch.setattr(routes_gate.slo_service, "record_consumption", lambda **_kwargs: None)

    await routes_gate.ingest_telemetry(
        RunTelemetryRequest(
            run_id="defer-telemetry-1",
            service_name=service.name,
            team_name=team.name,
            decision="DEFER",
            status="SUCCESS",
            duration_seconds=10.0,
            cpu_utilization_pct=50.0,
            execution_region="us-east-1",
            baseline_region="us-east-1",
            deployment_completed=False,
        ),
        db,
        authorization="",
    )

    record = db.query(routes_gate.PipelineRun).filter_by(run_id="defer-telemetry-1").one()
    assert record.status == "DEFERRED"
    assert record.completed_at is None
    db.close()
    engine.dispose()
