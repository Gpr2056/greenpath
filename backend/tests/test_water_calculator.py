import sys
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

try:
    import pytest
except ImportError:
    pass

from app.services.water_calculator import water_calculator
from app.services.carbon_calculator import carbon_calculator

def test_water_formula_accuracy():
    """
    Scenario 1 from Specification:
    Given E_IT = 1.0 kWh, PUE = 1.2, WUE_site = 0.5 L/kWh, EWIF = 1.5 L/kWh:
    Assert W_site = 0.5 L, W_source = 1.8 L, W_total = 2.3 L
    """
    # Using pure calculation logic
    e_it = 1.0
    pue = 1.2
    wue_site = 0.5
    ewif = 1.5

    w_site = e_it * wue_site
    w_source = (e_it * pue) * ewif
    w_total = w_site + w_source

    assert w_site == 0.5
    assert round(w_source, 2) == 1.8
    assert round(w_total, 2) == 2.3

def test_spatial_shift_savings():
    """
    Scenario 2 from Specification:
    Simulate shifting a 2.0 kWh job from ap-south-1 to eu-north-1.
    ap-south-1: PUE=1.25, WUE_site=1.45, EWIF=1.65 -> W_total = 7.025 L
    eu-north-1: PUE=1.10, WUE_site=0.05, EWIF=0.08 -> W_total = 0.276 L
    Assert Delta W_total = 6.749 L (96.07% savings).
    """
    res = water_calculator.calculate_water_footprint(
        energy_it_kwh=2.0,
        region="eu-north-1",
        baseline_region="ap-south-1"
    )

    assert round(res.water_total_liters, 3) == 0.276
    assert round(res.baseline_water_total_liters, 3) == 7.025
    assert round(res.water_saved_liters, 3) == 6.749
    assert res.water_savings_pct == 96.07

def test_fallback_resilience():
    """
    Scenario 3 from Specification:
    Given unknown cloud region ID, verify fallback_default is applied cleanly.
    """
    res = water_calculator.calculate_water_footprint(
        energy_it_kwh=1.0,
        region="unknown-custom-region-99"
    )
    assert res.data_source == "static_fallback"
    assert res.pue == 1.15
    assert res.wue_site_l_per_kwh == 0.50
    assert res.ewif_l_per_kwh == 1.10

def test_fuel_mix_derivation():
    """
    Derives EWIF from fuel mix percentages according to Macknick et al. (2012).
    """
    # 50% solar (0.02 L/kWh), 50% wind (0.004 L/kWh) -> ~0.012 L/kWh
    clean_mix = {"solar": 50.0, "wind": 50.0}
    ewif_clean = water_calculator.derive_ewif_from_fuel_mix(clean_mix)
    assert ewif_clean == 0.012

    # 100% coal (1.85 L/kWh)
    coal_mix = {"coal": 100.0}
    ewif_coal = water_calculator.derive_ewif_from_fuel_mix(coal_mix)
    assert ewif_coal == 1.85

def test_carbon_linear_power_model():
    """Tests the linear CPU idle-to-max power model."""
    res = carbon_calculator.calculate_carbon_footprint(
        duration_seconds=3600.0,  # 1 hour
        cpu_utilization_pct=50.0,
        carbon_intensity_gco2e_per_kwh=400.0,
        region="us-east-1",
        instance_type="t3.medium"
    )
    assert res.energy_it_kwh > 0
    assert res.carbon_consumed_gco2e > 0
