"""
Carbon & Energy Calculator Module
Models workload power consumption using a linear CPU idle-to-max power model,
calculates total facility energy (via PUE), operational carbon emissions, and savings.
"""

from typing import Dict, Any, Optional
from dataclasses import dataclass
from app.core.config import get_region_coefficients

# Standard cloud instance TDP and power benchmarks (Watts)
# Based on SPECpower & AWS Cloud Carbon Footprint models
INSTANCE_POWER_PROFILES = {
    "t3.micro": {"idle_w": 2.5, "max_w": 10.0, "vcpus": 2, "arch": "x86_64"},
    "t3.medium": {"idle_w": 5.0, "max_w": 25.0, "vcpus": 2, "arch": "x86_64"},
    "t4g.micro": {"idle_w": 1.2, "max_w": 5.5, "vcpus": 2, "arch": "arm64"},   # Graviton 2
    "t4g.medium": {"idle_w": 2.4, "max_w": 13.0, "vcpus": 2, "arch": "arm64"},
    # Approximate runner profile. GitHub-hosted hardware can vary by image and time.
    "github-hosted-ubuntu": {"idle_w": 5.0, "max_w": 25.0, "vcpus": 2, "arch": "x86_64"},
    "default": {"idle_w": 5.0, "max_w": 25.0, "vcpus": 2, "arch": "x86_64"}
}

@dataclass
class CarbonCalculationResult:
    duration_seconds: float
    cpu_utilization_pct: float
    energy_it_kwh: float
    energy_total_kwh: float
    pue: float
    carbon_intensity_gco2e_per_kwh: float
    carbon_consumed_gco2e: float
    baseline_carbon_gco2e: float
    carbon_saved_gco2e: float
    carbon_savings_pct: float

class CarbonCalculator:
    def __init__(self):
        self.config = get_region_coefficients()

    def get_pue(self, region: str) -> float:
        regions = self.config.get("regions", {})
        if region in regions:
            return regions[region].get("pue", 1.15)
        return self.config.get("fallback_default", {}).get("pue", 1.15)

    def calculate_energy_kwh(
        self,
        duration_seconds: float,
        cpu_utilization_pct: float,
        instance_type: str = "t3.medium",
        cpu_count: Optional[int] = None
    ) -> float:
        """
        Linear power model:
        P(u) = P_idle + (P_max - P_idle) * (u / 100)
        Energy (kWh) = P(u) * (duration_seconds / 3600) / 1000
        """
        profile = INSTANCE_POWER_PROFILES.get(instance_type, INSTANCE_POWER_PROFILES["default"])
        power_scale = (cpu_count / profile["vcpus"]) if cpu_count and cpu_count > 0 else 1.0
        p_idle = profile["idle_w"] * power_scale
        p_max = profile["max_w"] * power_scale

        # Clamp CPU utilization to 0-100
        u = max(0.0, min(100.0, float(cpu_utilization_pct)))
        avg_power_watts = p_idle + (p_max - p_idle) * (u / 100.0)

        hours = max(0.0, float(duration_seconds)) / 3600.0
        energy_it_kwh = (avg_power_watts * hours) / 1000.0
        return energy_it_kwh

    def calculate_carbon_footprint(
        self,
        duration_seconds: float,
        cpu_utilization_pct: float,
        carbon_intensity_gco2e_per_kwh: float,
        region: str,
        instance_type: str = "t3.medium",
        cpu_count: Optional[int] = None,
        baseline_carbon_intensity: Optional[float] = None,
        baseline_region: Optional[str] = None
    ) -> CarbonCalculationResult:
        energy_it_kwh = self.calculate_energy_kwh(duration_seconds, cpu_utilization_pct, instance_type, cpu_count)
        pue = self.get_pue(region)
        energy_total_kwh = energy_it_kwh * pue

        # Carbon consumed = Energy_total (kWh) * Carbon_Intensity (gCO2eq/kWh)
        ci = max(0.0, float(carbon_intensity_gco2e_per_kwh))
        carbon_consumed = energy_total_kwh * ci

        # Baseline computation
        base_ci = baseline_carbon_intensity if baseline_carbon_intensity is not None else ci
        base_reg = baseline_region or region
        base_pue = self.get_pue(base_reg)
        base_total_kwh = energy_it_kwh * base_pue
        baseline_carbon = base_total_kwh * base_ci

        carbon_saved = baseline_carbon - carbon_consumed
        carbon_saved_pct = (carbon_saved / baseline_carbon * 100.0) if baseline_carbon > 0 else 0.0

        return CarbonCalculationResult(
            duration_seconds=round(duration_seconds, 2),
            cpu_utilization_pct=round(cpu_utilization_pct, 2),
            energy_it_kwh=round(energy_it_kwh, 6),
            energy_total_kwh=round(energy_total_kwh, 6),
            pue=round(pue, 3),
            carbon_intensity_gco2e_per_kwh=round(ci, 2),
            carbon_consumed_gco2e=round(carbon_consumed, 4),
            baseline_carbon_gco2e=round(baseline_carbon, 4),
            carbon_saved_gco2e=round(carbon_saved, 4),
            carbon_savings_pct=round(carbon_saved_pct, 2)
        )

carbon_calculator = CarbonCalculator()
