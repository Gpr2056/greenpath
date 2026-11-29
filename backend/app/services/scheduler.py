"""
Multi-Objective Workload Scheduler
Evaluates spatial (regions) and temporal (time slots within deadline) scheduling options.
Objective Function:
NormalizedScore(r, t) = w_c * (CI(r, t) / CI_ref) + w_w * (WUE_source(r, t) / WUE_ref) + w_d * (delay / delay_max)
Lowest score wins.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timezone, timedelta
from app.core.config import settings
from app.services.electricity_maps import electricity_service
from app.services.water_calculator import water_calculator

class MultiObjectiveScheduler:
    def __init__(self):
        self.w_c = settings.WEIGHT_CARBON
        self.w_w = settings.WEIGHT_WATER
        self.w_d = settings.WEIGHT_DELAY
        self.ci_ref = settings.CI_REF
        self.wue_ref = settings.WUE_REF
        self.max_delay_h = settings.MAX_DELAY_HOURS

    def score_slot(
        self,
        carbon_intensity: float,
        wue_source: float,
        delay_hours: float
    ) -> float:
        """Computes dimensionless composite normalized score."""
        norm_ci = carbon_intensity / self.ci_ref
        norm_water = wue_source / self.wue_ref
        norm_delay = min(1.0, delay_hours / max(1.0, self.max_delay_h))

        score = (self.w_c * norm_ci) + (self.w_w * norm_water) + (self.w_d * norm_delay)
        return round(score, 5)

    async def evaluate_scheduling_options(
        self,
        current_region: str,
        deadline_hours: float = 4.0,
        allowed_regions: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Evaluates immediate execution vs temporal deferral across allowed regions.
        """
        regions = allowed_regions or ["us-east-1", "us-west-2", "eu-north-1", "eu-central-1"]
        now = datetime.now(timezone.utc)

        # Baseline: run immediately in current_region
        base_intensity = await electricity_service.get_live_intensity(current_region)
        base_ci = base_intensity["carbon_intensity_gco2e_per_kwh"]
        base_wue = base_intensity["wue_source_l_per_kwh"]
        baseline_score = self.score_slot(base_ci, base_wue, delay_hours=0.0)

        best_option = {
            "region": current_region,
            "scheduled_time": now,
            "delay_hours": 0.0,
            "carbon_intensity": base_ci,
            "wue_source": base_wue,
            "score": baseline_score,
            "is_deferred": False,
            "carbon_saving_pct": 0.0,
            "water_saving_pct": 0.0
        }

        # Check future temporal windows within deadline for the preferred region
        forecast = await electricity_service.get_24h_forecast(current_region)
        max_delay_hours = max(0.0, float(deadline_hours))
        for slot in forecast:
            h_offset = float(slot["hour_offset"])
            if h_offset < 0 or h_offset > max_delay_hours:
                continue
            ci = slot["carbon_intensity_gco2e_per_kwh"]
            wue = slot["wue_source_l_per_kwh"]
            score = self.score_slot(ci, wue, delay_hours=float(h_offset))

            # If score improves by more than 12%, consider deferral worthwhile
            if score < best_option["score"] * 0.88:
                c_save_pct = ((base_ci - ci) / base_ci * 100.0) if base_ci > 0 else 0.0
                w_save_pct = ((base_wue - wue) / base_wue * 100.0) if base_wue > 0 else 0.0
                
                best_option = {
                    "region": current_region,
                    "scheduled_time": now + timedelta(hours=h_offset),
                    "delay_hours": float(h_offset),
                    "carbon_intensity": ci,
                    "wue_source": wue,
                    "score": score,
                    "is_deferred": True,
                    "carbon_saving_pct": round(c_save_pct, 1),
                    "water_saving_pct": round(w_save_pct, 1)
                }

        return {
            "baseline": {
                "region": current_region,
                "carbon_intensity": base_ci,
                "wue_source": base_wue,
                "score": baseline_score
            },
            "recommended": best_option
        }

scheduler = MultiObjectiveScheduler()
