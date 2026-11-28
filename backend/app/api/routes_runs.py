from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from typing import List, Any, Dict
from app.core.database import get_db
from app.models.models import PipelineRun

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
    
    runs = query.order_by(desc(PipelineRun.created_at)).limit(limit).all()
    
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
            "cpu_utilization_pct": r.cpu_utilization_pct,
            "energy_it_kwh": r.energy_it_kwh,
            "execution_region": r.execution_region,
            "carbon_consumed_gco2e": r.carbon_consumed_gco2e,
            "carbon_saved_gco2e": r.carbon_saved_gco2e,
            "carbon_savings_pct": r.carbon_savings_pct,
            "water_total_liters": r.water_total_liters,
            "water_saved_liters": r.water_saved_liters,
            "water_savings_pct": r.water_savings_pct,
            "created_at": r.created_at.isoformat() if r.created_at else None
        }
        for r in runs
    ]
