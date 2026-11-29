"""
Deterministic Water Calculator Module
Implements all calculations from the Feature Integration Specification:
Data Center Water Consumption & Savings Metrics.
Academic standards: The Green Grid WP #35, ISO/IEC 30134-9:2022, Macknick et al. (2012)
"""

from typing import Dict, Any, Optional
from dataclasses import dataclass
from app.core.config import get_region_coefficients, settings

@dataclass
class WaterCalculationResult:
    wue_site_l_per_kwh: float
    ewif_l_per_kwh: float
    pue: float
    wue_source_l_per_kwh: float
    water_site_liters: float
    water_source_liters: float
    water_total_liters: float
    water_scarcity_impact_liters: float
    baseline_water_total_liters: float
    water_saved_liters: float
    water_savings_pct: float
    data_source: str  # electricity_maps_live | fuel_mix_derived | static_fallback

class WaterCalculator:
    def __init__(self):
        self.config = get_region_coefficients()

    def get_region_params(self, region: str) -> Dict[str, Any]:
        """Resolves PUE, WUE_site, EWIF_default, WSF with deterministic fallbacks."""
        regions = self.config.get("regions", {})
        if region in regions:
            return regions[region]
        return self.config.get("fallback_default", {
            "pue": 1.15,
            "wue_site_l_per_kwh": 0.50,
            "ewif_default_l_per_kwh": 1.10,
            "wsf": 0.30,
            "cooling_type": "default_mixed"
        })

    def derive_ewif_from_fuel_mix(self, fuel_breakdown: Dict[str, float]) -> float:
        """
        Derives EWIF from electricity fuel mix percentages according to Macknick et al. (2012).
        fuel_breakdown: keys like 'coal', 'gas', 'solar', etc. with percentage (0-100) or share (0-1).
        """
        factors = self.config.get("fuel_mix_water_factors_l_per_kwh", {})
        exclude_hydro = settings.EXCLUDE_HYDRO_EVAPORATION

        # Normalize total sum if given in percentages (0-100) or MW
        total_val = sum(fuel_breakdown.values())
        if total_val <= 0:
            return 1.10  # fallback default

        total_ewif = 0.0
        for fuel, val in fuel_breakdown.items():
            fuel_norm = fuel.lower()
            share = val / total_val
            
            if fuel_norm == "hydro" and exclude_hydro:
                factor = factors.get("hydro_thermoelectric_parity", 0.0)
            else:
                factor = factors.get(fuel_norm, factors.get("unknown", 1.10))
            
            total_ewif += share * factor

        return round(total_ewif, 4)

    def calculate_water_footprint(
        self,
        energy_it_kwh: float,
        region: str,
        live_ewif: Optional[float] = None,
        ewif_source: Optional[str] = None,
        fuel_mix: Optional[Dict[str, float]] = None,
        baseline_region: Optional[str] = None,
        baseline_energy_it_kwh: Optional[float] = None
    ) -> WaterCalculationResult:
        """
        Calculates Scope 1, Scope 2, Total Water, and Savings vs Baseline.
        """
        # Ensure positive inputs
        e_it = max(0.0, float(energy_it_kwh))
        reg_params = self.get_region_params(region)

        pue = reg_params.get("pue", 1.15)
        wue_site = reg_params.get("wue_site_l_per_kwh", 0.50)
        wsf = reg_params.get("wsf", 0.30)

        # 3-Tier Resolution Strategy for EWIF
        data_source = "static_fallback"
        if live_ewif is not None and live_ewif >= 0:
            ewif = live_ewif
            data_source = ewif_source or "electricity_maps_live"
        elif fuel_mix:
            ewif = self.derive_ewif_from_fuel_mix(fuel_mix)
            data_source = "fuel_mix_derived"
        else:
            ewif = reg_params.get("ewif_default_l_per_kwh", 1.10)
            data_source = "static_fallback"

        # Scope 1 — Direct On-Site Cooling Water: W_site = E_IT * WUE_site
        w_site = e_it * wue_site

        # Scope 2 — Indirect Off-Site Power Water: W_source = (E_IT * PUE) * EWIF
        e_total = e_it * pue
        w_source = e_total * ewif

        # Total Operational Water: W_total = W_site + W_source
        w_total = w_site + w_source

        # Source-Inclusive WUE: WUE_source = WUE_site + (EWIF * PUE)
        wue_source = wue_site + (ewif * pue)

        # Scarcity-Weighted Impact: WUI = W_total * (WSF + 1)
        wui = w_total * (wsf + 1.0)

        # Baseline & Savings Computation
        base_reg = baseline_region or region
        base_e_it = baseline_energy_it_kwh if baseline_energy_it_kwh is not None else e_it
        base_params = self.get_region_params(base_reg)

        base_pue = base_params.get("pue", 1.15)
        base_wue_site = base_params.get("wue_site_l_per_kwh", 0.50)
        base_ewif = base_params.get("ewif_default_l_per_kwh", 1.10)

        base_w_site = base_e_it * base_wue_site
        base_w_source = (base_e_it * base_pue) * base_ewif
        base_w_total = base_w_site + base_w_source

        water_saved = base_w_total - w_total
        water_saved_pct = (water_saved / base_w_total * 100.0) if base_w_total > 0 else 0.0

        return WaterCalculationResult(
            wue_site_l_per_kwh=round(wue_site, 4),
            ewif_l_per_kwh=round(ewif, 4),
            pue=round(pue, 4),
            wue_source_l_per_kwh=round(wue_source, 4),
            water_site_liters=round(w_site, 4),
            water_source_liters=round(w_source, 4),
            water_total_liters=round(w_total, 4),
            water_scarcity_impact_liters=round(wui, 4),
            baseline_water_total_liters=round(base_w_total, 4),
            water_saved_liters=round(water_saved, 4),
            water_savings_pct=round(water_saved_pct, 2),
            data_source=data_source
        )

water_calculator = WaterCalculator()
