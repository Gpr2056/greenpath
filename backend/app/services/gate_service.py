"""
Carbon & Water Gate Service (Decision Engine)
Evaluates whether a CI/CD pipeline stage should:
- RUN_NOW: immediate execution permitted
- DEFER: defer execution until target low-carbon/water window opens
- DENY: team SLO budget completely exhausted and policy is strict
"""

from typing import Dict, Any, Optional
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
        tier: Optional[str] = None,
        preferred_region: Optional[str] = None,
        deadline_hours: Optional[float] = None,
        flexibility_pct: Optional[float] = None
    ) -> Dict[str, Any]:
        service = db.query(Service).filter(Service.name == service_name).first()
        effective_tier = (tier if tier is not None else (service.tier if service else None)) or "standard"
        effective_region = preferred_region or (service.preferred_region if service else None) or "us-east-1"
        configured_deadline = deadline_hours if deadline_hours is not None else (service.deadline_hours if service else 4.0)
        configured_flexibility = flexibility_pct if flexibility_pct is not None else (service.flexibility_pct if service else 100.0)
        if configured_deadline is None:
            configured_deadline = 4.0
        if configured_flexibility is None:
            configured_flexibility = 100.0
        effective_deadline = max(0.0, float(configured_deadline)) * min(100.0, max(0.0, float(configured_flexibility))) / 100.0

        # 1. Tier Rules: Critical services NEVER defer (zero tolerance for production block)
        if effective_tier.lower() == "critical":
            live_curr = await electricity_service.get_live_intensity(effective_region)
            return {
                "decision": "RUN_NOW",
                "reason": "Critical tier workload bypasses green scheduling guardrails.",
                "recommended_region": effective_region,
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
            if cb and cb.status == "BREACHED" and effective_tier.lower() == "batch":
                return {
                    "decision": "DENY",
                    "reason": f"Team '{team_name}' carbon budget is breached. Batch workloads are paused.",
                    "recommended_region": effective_region,
                    "current_carbon_intensity": 0.0,
                    "current_water_intensity": 0.0,
                    "scheduled_time": None,
                    "delay_hours": 0.0,
                    "estimated_carbon_savings_pct": 0.0,
                    "estimated_water_savings_pct": 0.0
                }

        # 3. Multi-objective scheduler evaluation (Carbon + Water + Delay)
        eval_result = await scheduler.evaluate_scheduling_options(
            current_region=effective_region,
            deadline_hours=effective_deadline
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
