from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List, Any, Dict
from app.core.database import get_db
from app.models.models import PipelineRun
from app.core.config import settings

router = APIRouter(prefix="/runs", tags=["Pipeline Runs"])

@router.get("")
def list_runs(
    limit: int = Query(50, ge=1, le=200),
    team: str = None,
    db: Session = Depends(get_db)
) -> List[Dict[str, Any]]:
    query = db.query(PipelineRun)
    if team:
        query = query.filter(PipelineRun.team_name == team)
    
    runs = query.order_by(desc(PipelineRun.created_at)).all()
    if settings.APP_MODE.upper() == "LIVE":
        runs = [r for r in runs if not r.run_id.startswith("run_hist_")]
    runs = runs[:limit]
    
    return [
        {
            "id": r.id,
            "run_id": r.run_id,
            "service_id": r.service_id,
            "team_name": r.team_name,
            "branch": r.branch,
            "commit_sha": r.commit_sha[:7] if r.commit_sha else "local",
            "status": r.status,
            "decision": r.decision,
            "duration_seconds": r.duration_seconds,
            "pipeline_wall_duration_seconds": (r.carbon_metrics or {}).get("pipeline_wall_duration_seconds"),
            "cpu_utilization_pct": r.cpu_utilization_pct,
            "cpu_count": (r.carbon_metrics or {}).get("cpu_count"),
            "energy_it_kwh": r.energy_it_kwh,
            "execution_region": r.execution_region,
            "deployment_target_region": (r.carbon_metrics or {}).get("deployment_target_region", "unknown"),
            "carbon_consumed_gco2e": r.carbon_consumed_gco2e,
            "carbon_saved_gco2e": r.carbon_saved_gco2e,
            "carbon_savings_pct": r.carbon_savings_pct,
            "water_total_liters": r.water_total_liters,
            "water_site_liters": r.water_site_liters,
            "water_source_liters": r.water_source_liters,
            "water_saved_liters": r.water_saved_liters,
            "water_savings_pct": r.water_savings_pct,
            "workload_type": "demo_seed" if r.run_id.startswith("run_hist_") else (r.carbon_metrics or {}).get("workload_type", "legacy_pipeline"),
            "measurement_source": "random_demo_seed" if r.run_id.startswith("run_hist_") else (r.carbon_metrics or {}).get("measurement_source", "legacy_or_seeded"),
            "measurement_status": "DEMO" if r.run_id.startswith("run_hist_") else (r.carbon_metrics or {}).get("measurement_status", "UNKNOWN"),
            "carbon_status": "DEMO_ESTIMATE" if r.run_id.startswith("run_hist_") else (r.carbon_metrics or {}).get("carbon_status", "ESTIMATED"),
            "carbon_intensity_source": "demo_seed" if r.run_id.startswith("run_hist_") else (r.carbon_metrics or {}).get("carbon_intensity_source", "unknown"),
            "water_status": "DEMO_ESTIMATE" if r.run_id.startswith("run_hist_") else (r.water_metrics or {}).get("status", "ESTIMATED"),
            "water_data_source": "demo_seed" if r.run_id.startswith("run_hist_") else (r.water_metrics or {}).get("data_source", "unknown"),
            "container_metrics": (r.carbon_metrics or {}).get("container_metrics", {}),
            "created_at": r.created_at.isoformat() if r.created_at else None
        }
        for r in runs
    ]
