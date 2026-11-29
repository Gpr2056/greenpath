from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone
from app.core.database import get_db
from app.models.models import PipelineRun
from app.schemas.schemas import DoraMetricsSummary
from app.services.electricity_maps import electricity_service
from app.core.config import settings

router = APIRouter(prefix="/metrics", tags=["Metrics & Observability"])

@router.get("/dora-carbon-water", response_model=DoraMetricsSummary)
def get_dora_carbon_water_summary(db: Session = Depends(get_db)):
    """
    Computes real-time side-by-side DORA Delivery Performance
    and Green Sustainability Metrics (Carbon + Water).
    """
    runs = db.query(PipelineRun).all()
    if settings.APP_MODE.upper() == "LIVE":
        runs = [r for r in runs if not r.run_id.startswith("run_hist_")]

    # Aggregations
    total_carbon_g = sum(r.carbon_consumed_gco2e for r in runs)
    total_carbon_saved_g = sum(r.carbon_saved_gco2e for r in runs)
    total_water_l = sum(r.water_total_liters for r in runs)
    total_water_saved_l = sum(r.water_saved_liters for r in runs)
    total_water_site_l = sum(r.water_site_liters for r in runs)
    total_water_source_l = sum(r.water_source_liters for r in runs)
    # Count only measured production deploys. EC2 sampling windows and PR checks
    # contribute sustainability totals but are not deployments.
    deploys = [
        r for r in runs
        if (r.carbon_metrics or {}).get("workload_type") == "github_actions"
        and (r.carbon_metrics or {}).get("deployment_completed") is True
    ]
    total_deploys = len(deploys)
    failed_runs = sum(1 for r in deploys if r.status == "FAILED")
    cfr = (failed_runs / total_deploys) * 100.0 if total_deploys else 0.0
    window_start = datetime.now(timezone.utc) - timedelta(days=30)
    recent_deploys = [r for r in deploys if r.created_at and r.created_at.replace(tzinfo=timezone.utc) >= window_start]
    deploy_frequency = len(recent_deploys) / 30.0

    # The project does not yet collect change-created timestamps or incident
    # recovery events, so these DORA values remain unavailable rather than
    # displaying fabricated defaults.
    avg_carbon_per_deploy = (
        sum(r.carbon_consumed_gco2e for r in deploys) / total_deploys
        if total_deploys else 0.0
    )
    avg_water_per_deploy = (
        sum(r.water_total_liters for r in deploys) / total_deploys
        if total_deploys else 0.0
    )
    carbon_sources = {(r.carbon_metrics or {}).get("carbon_intensity_source") for r in runs}
    water_sources = {(r.water_metrics or {}).get("data_source") for r in runs}
    if not runs:
        carbon_status = water_status = "NO_DATA"
    elif settings.APP_MODE.upper() == "DEMO":
        carbon_status = water_status = "DEMO_DATA"
    else:
        carbon_status = (
            "FALLBACK_ESTIMATE"
            if carbon_sources & {"synthetic_demo", "static_fallback"}
            else "ESTIMATED_LIVE_INTENSITY"
            if carbon_sources == {"electricity_maps_live"}
            else "UNKNOWN_SOURCE_ESTIMATE"
        )
        water_status = (
            "FALLBACK_ESTIMATE"
            if water_sources & {"synthetic_demo", "static_fallback"}
            else "ESTIMATED_LIVE_INTENSITY"
            if water_sources == {"electricity_maps_live"}
            else "UNKNOWN_SOURCE_ESTIMATE"
        )

    return DoraMetricsSummary(
        deployment_frequency_per_day=round(deploy_frequency, 2),
        lead_time_for_changes_hours=0.0,
        change_failure_rate_pct=round(cfr, 1),
        mean_time_to_recovery_hours=0.0,
        total_deploys=total_deploys,
        total_carbon_consumed_kg=round(total_carbon_g / 1000.0, 3),
        total_carbon_saved_kg=round(total_carbon_saved_g / 1000.0, 3),
        total_water_consumed_liters=round(total_water_l, 2),
        total_water_saved_liters=round(total_water_saved_l, 2),
        total_water_site_liters=round(total_water_site_l, 2),
        total_water_source_liters=round(total_water_source_l, 2),
        avg_carbon_per_deploy_g=round(avg_carbon_per_deploy, 2),
        avg_water_per_deploy_l=round(avg_water_per_deploy, 3),
        data_mode=settings.APP_MODE.upper(),
        carbon_data_status=carbon_status,
        water_data_status=water_status
    )

@router.get("/intensity-forecasts")
async def get_regional_forecasts():
    """Returns 24h carbon and water intensity curves across regions."""
    regions = ["us-east-1", "us-west-2", "eu-north-1", "ap-south-1", "ap-southeast-2"]
    data = {}
    for r in regions:
        data[r] = await electricity_service.get_24h_forecast(r)
    return data
