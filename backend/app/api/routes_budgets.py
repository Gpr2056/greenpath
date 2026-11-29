from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.models.models import Team, CarbonBudget, WaterBudget
from app.schemas.schemas import TeamBudgetOut
from app.core.config import settings
from app.models.models import PipelineRun

router = APIRouter(prefix="/budgets", tags=["Budgets & SLOs"])

@router.get("", response_model=List[TeamBudgetOut])
def get_all_budgets(db: Session = Depends(get_db)):
    teams = db.query(Team).all()
    results = []

    for t in teams:
        cb = db.query(CarbonBudget).filter(CarbonBudget.team_id == t.id).first()
        wb = db.query(WaterBudget).filter(WaterBudget.team_id == t.id).first()

        c_alloc = cb.allocated_gco2e if cb else 50000.0
        c_cons = cb.consumed_gco2e if cb else 0.0

        w_alloc = wb.allocated_liters if wb else None
        w_cons = wb.consumed_liters if wb else None
        if settings.APP_MODE.upper() == "LIVE":
            team_runs = db.query(PipelineRun).filter(PipelineRun.team_name == t.name).all()
            team_runs = [r for r in team_runs if not r.run_id.startswith("run_hist_")]
            c_cons = sum(r.carbon_consumed_gco2e for r in team_runs)
            w_cons = sum(r.water_total_liters for r in team_runs)
        c_rem = max(0.0, (1.0 - (c_cons / max(1.0, c_alloc))) * 100.0)
        w_rem = max(0.0, (1.0 - (w_cons / max(1.0, w_alloc))) * 100.0) if (w_alloc and w_cons is not None) else None

        c_status = cb.status if cb else "OK"
        w_status = wb.status if wb else "OK"
        if settings.APP_MODE.upper() == "LIVE":
            c_ratio = c_cons / max(1.0, c_alloc)
            w_ratio = w_cons / max(1.0, w_alloc or 1.0)
            c_status = "BREACHED" if c_ratio >= 1 else "WARNING" if c_ratio >= (cb.slo_burn_threshold if cb else 0.85) else "OK"
            w_status = "BREACHED" if w_ratio >= 1 else "WARNING" if w_ratio >= (wb.slo_burn_threshold if wb else 0.85) else "OK"

        results.append(TeamBudgetOut(
            team_name=t.name,
            carbon_allocated_gco2e=round(c_alloc, 1),
            carbon_consumed_gco2e=round(c_cons, 2),
            carbon_remaining_pct=round(c_rem, 1),
            carbon_burn_rate_status=c_status,
            water_allocated_liters=round(w_alloc, 1) if w_alloc else None,
            water_consumed_liters=round(w_cons, 2) if w_cons is not None else None,
            water_remaining_pct=round(w_rem, 1) if w_rem is not None else None,
            water_burn_rate_status=w_status
        ))

    return results
