"""
Carbon & Water Gate Service (Decision Engine)
Evaluates whether a CI/CD pipeline stage should:
- RUN_NOW: immediate execution permitted
- DEFER: defer execution until target low-carbon/water window opens
- DENY: team SLO budget completely exhausted and policy is strict
"""

from typing import Dict, Any
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from app.models.models import Service, Team, CarbonBudget, WaterBudget, DeferralRecord
from app.services.scheduler import scheduler
from app.services.electricity_maps import electricity_service

class GateService:
    async def evaluate_gate(
        self,
        db: Session,
        service_name: str,
        team_name: str,
        tier: str = "standard",
        preferred_region: str = "us-east-1",
        deadline_hours: float = 4.0
    ) -> Dict[str, Any]:
        # 1. Tier Rules: Critical services NEVER defer (zero tolerance for production block)
        if tier.lower() == "critical":
            live_curr = await electricity_service.get_live_intensity(preferred_region)
            return {
                "decision": "RUN_NOW",
                "reason": "Critical tier workload bypasses green scheduling guardrails.",
                "recommended_region": preferred_region,
                "current_carbon_intensity": live_curr["carbon_intensity_gco2e_per_kwh"],
                "current_water_intensity": live_curr["wue_source_l_per_kwh"],
                "scheduled_time": datetime.now(timezone.utc),
                "delay_hours": 0.0,
                "estimated_carbon_savings_pct": 0.0,
                "estimated_water_savings_pct": 0.0
            }

        # 2. Check Team SLO Budgets
        team = db.query(Team).filter(Team.name == team_name).first()
        if team:
            cb = db.query(CarbonBudget).filter(CarbonBudget.team_id == team.id).first()
            if cb and cb.status == "BREACHED" and tier.lower() == "batch":
                return {
                    "decision": "DENY",
                    "reason": f"Team '{team_name}' carbon budget is breached. Batch workloads are paused.",
                    "recommended_region": preferred_region,
                    "current_carbon_intensity": 0.0,
                    "current_water_intensity": 0.0,
                    "scheduled_time": None,
                    "delay_hours": 0.0,
                    "estimated_carbon_savings_pct": 0.0,
                    "estimated_water_savings_pct": 0.0
                }

        # 3. Multi-objective scheduler evaluation (Carbon + Water + Delay)
        eval_result = await scheduler.evaluate_scheduling_options(
            current_region=preferred_region,
            deadline_hours=deadline_hours
        )

        rec = eval_result["recommended"]
        base = eval_result["baseline"]

        if rec["is_deferred"] and rec["delay_hours"] > 0:
            decision = "DEFER"
            reason = (
                f"High carbon/water grid intensity currently ({base['carbon_intensity']} gCO2e/kWh, "
                f"{base['wue_source']} L/kWh). Deferred to optimal window at +{rec['delay_hours']}h "
                f"saving ~{rec['carbon_saving_pct']}% CO2e and ~{rec['water_saving_pct']}% water."
            )
        else:
            decision = "RUN_NOW"
            reason = "Grid conditions are optimal or within allowable flexibility window. Proceeding immediately."

        return {
            "decision": decision,
            "reason": reason,
            "recommended_region": rec["region"],
            "current_carbon_intensity": base["carbon_intensity"],
            "current_water_intensity": base["wue_source"],
            "scheduled_time": rec["scheduled_time"],
            "delay_hours": rec["delay_hours"],
            "estimated_carbon_savings_pct": rec["carbon_saving_pct"],
            "estimated_water_savings_pct": rec["water_saving_pct"]
        }

gate_service = GateService()
