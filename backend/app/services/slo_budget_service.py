"""
Team Carbon & Water Budget SLO Enforcement Service
Manages monthly budget allocation, consumption tracking, and burn-rate threshold alerts.
"""

from typing import Dict, Any, Optional
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.models.models import Team, CarbonBudget, WaterBudget

class SLOBudgetService:
    def get_or_create_budgets(self, db: Session, team_id: int) -> Dict[str, Any]:
        """Ensures the team has active carbon and water budget rows."""
        team = db.query(Team).filter(Team.id == team_id).first()
        if not team:
            raise ValueError(f"Team with ID {team_id} does not exist")

        carbon_b = db.query(CarbonBudget).filter(CarbonBudget.team_id == team_id).first()
        if not carbon_b:
            carbon_b = CarbonBudget(
                team_id=team_id,
                allocated_gco2e=50000.0,  # 50 kg CO2e monthly default
                consumed_gco2e=0.0,
                slo_burn_threshold=0.85,
                status="OK"
            )
            db.add(carbon_b)

        water_b = db.query(WaterBudget).filter(WaterBudget.team_id == team_id).first()
        if not water_b:
            water_b = WaterBudget(
                team_id=team_id,
                allocated_liters=1000.0,  # 1,000 Liters monthly default
                consumed_liters=0.0,
                slo_burn_threshold=0.85,
                status="OK"
            )
            db.add(water_b)

        db.commit()
        db.refresh(carbon_b)
        db.refresh(water_b)

        return {"carbon": carbon_b, "water": water_b}

    def record_consumption(
        self,
        db: Session,
        team_id: int,
        carbon_gco2e: float,
        water_liters: float
    ) -> Dict[str, Any]:
        """Deducts consumption from team budgets and updates SLO status."""
        budgets = self.get_or_create_budgets(db, team_id)
        cb: CarbonBudget = budgets["carbon"]
        wb: WaterBudget = budgets["water"]

        cb.consumed_gco2e += max(0.0, carbon_gco2e)
        wb.consumed_liters += max(0.0, water_liters)

        # Update Carbon SLO Status
        c_burn_ratio = cb.consumed_gco2e / max(1.0, cb.allocated_gco2e)
        if c_burn_ratio >= 1.0:
            cb.status = "BREACHED"
        elif c_burn_ratio >= cb.slo_burn_threshold:
            cb.status = "WARNING"
        else:
            cb.status = "OK"

        # Update Water SLO Status
        w_burn_ratio = wb.consumed_liters / max(1.0, wb.allocated_liters)
        if w_burn_ratio >= 1.0:
            wb.status = "BREACHED"
        elif w_burn_ratio >= wb.slo_burn_threshold:
            wb.status = "WARNING"
        else:
            wb.status = "OK"

        db.commit()

        return {
            "carbon_status": cb.status,
            "carbon_remaining_pct": round(max(0.0, (1.0 - c_burn_ratio) * 100.0), 2),
            "water_status": wb.status,
            "water_remaining_pct": round(max(0.0, (1.0 - w_burn_ratio) * 100.0), 2)
        }

slo_service = SLOBudgetService()
