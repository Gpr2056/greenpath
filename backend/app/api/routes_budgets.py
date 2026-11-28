from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.models.models import Team, CarbonBudget, WaterBudget
from app.schemas.schemas import TeamBudgetOut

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
        c_rem = max(0.0, (1.0 - (c_cons / max(1.0, c_alloc))) * 100.0)

        w_alloc = wb.allocated_liters if wb else None
        w_cons = wb.consumed_liters if wb else None
        w_rem = max(0.0, (1.0 - (w_cons / max(1.0, w_alloc))) * 100.0) if (w_alloc and w_cons is not None) else None

        results.append(TeamBudgetOut(
            team_name=t.name,
            carbon_allocated_gco2e=round(c_alloc, 1),
            carbon_consumed_gco2e=round(c_cons, 2),
            carbon_remaining_pct=round(c_rem, 1),
            carbon_burn_rate_status=cb.status if cb else "OK",
            water_allocated_liters=round(w_alloc, 1) if w_alloc else None,
            water_consumed_liters=round(w_cons, 2) if w_cons is not None else None,
            water_remaining_pct=round(w_rem, 1) if w_rem is not None else None,
            water_burn_rate_status=wb.status if wb else "OK"
        ))

    return results
