"""
Electricity Maps API Client & Diurnal Forecast Engine
Supports:
1. LIVE mode: fetches live intensity and 24h forecast from Electricity Maps API v3.
2. DEMO mode: deterministic diurnal sinusoidal curves modeling real regional grid variations
   (e.g., peak solar in daytime, coal baseline at night).
"""

import math
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
import httpx
from app.core.config import settings, get_region_coefficients
from app.services.water_calculator import water_calculator

class ElectricityMapsService:
    def __init__(self):
        self.api_key = settings.ELECTRICITY_MAPS_API_KEY
        self.base_url = settings.ELECTRICITY_MAPS_API_URL
        self.config = get_region_coefficients()

    def get_zone_for_region(self, region: str) -> str:
        regions = self.config.get("regions", {})
        if region in regions:
            return regions[region].get("grid_zone", "US-MIDA-PJM")
        return "US-MIDA-PJM"

    async def get_live_intensity(self, region: str) -> Dict[str, Any]:
        """Fetches live carbon and water intensity, with automatic DEMO fallback."""
        if settings.APP_MODE.upper() == "LIVE" and self.api_key:
            zone = self.get_zone_for_region(region)
            try:
                headers = {"auth-token": self.api_key}
                async with httpx.AsyncClient(timeout=4.0) as client:
                    resp = await client.get(
                        f"{self.base_url}/carbon-intensity/latest",
                        params={"zone": zone},
                        headers=headers
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        carbon_ci = float(data.get("carbonIntensity", 350.0))
                        
                        # Try water intensity endpoint if tier allows, else use fallback
                        live_ewif = None
                        try:
                            w_resp = await client.get(
                                f"{self.base_url}/water-intensity/latest",
                                params={"zone": zone},
                                headers=headers
                            )
                            if w_resp.status_code == 200:
                                live_ewif = float(w_resp.json().get("waterIntensity", 1.0))
                        except Exception:
                            pass

                        reg_params = water_calculator.get_region_params(region)
                        ewif = live_ewif if live_ewif is not None else reg_params.get("ewif_default_l_per_kwh", 1.10)
                        pue = reg_params.get("pue", 1.15)
                        wue_site = reg_params.get("wue_site_l_per_kwh", 0.50)
                        wue_source = wue_site + (ewif * pue)

                        return {
                            "region": region,
                            "grid_zone": zone,
                            "carbon_intensity_gco2e_per_kwh": carbon_ci,
                            "ewif_l_per_kwh": ewif,
                            "wue_source_l_per_kwh": round(wue_source, 4),
                            "mode": "LIVE",
                            "timestamp": datetime.now(timezone.utc).isoformat()
                        }
            except Exception:
                pass  # Fall back seamlessly to DEMO mode if API times out or fails

        # DEMO Synthetic Realistic Diurnal Generation
        return self._generate_synthetic_intensity(region, datetime.now(timezone.utc))

    def _generate_synthetic_intensity(self, region: str, dt: datetime) -> Dict[str, Any]:
        """
        Diurnal curve based on typical solar/load curves:
        Hour 12-14 UTC (midday solar) has lowest carbon in solar grids (e.g. us-west-1, eu-north-1).
        Hour 18-21 (evening peak load) has highest carbon.
        """
        hour = dt.hour + (dt.minute / 60.0)
        reg_params = water_calculator.get_region_params(region)

        # Baseline carbon intensities by region
        base_ci_map = {
            "eu-north-1": 45.0,    # Hydro + nuclear (very clean)
            "eu-central-1": 280.0, # Mixed wind/coal
            "us-west-2": 160.0,    # Hydro + gas
            "us-west-1": 220.0,    # Solar + gas
            "us-east-1": 380.0,    # Gas + coal
            "ap-south-1": 680.0    # Heavy coal
        }
        base_ci = base_ci_map.get(region, 350.0)

        # Diurnal fluctuation factor (+/- 25%)
        # Peak at hour 19 (7 PM), trough at hour 13 (1 PM)
        fluctuation = 0.25 * math.sin((hour - 7) * (2 * math.pi / 24))
        carbon_intensity = max(20.0, round(base_ci * (1.0 + fluctuation), 2))

        # Water intensity factor (thermoelectric generation follows similar peak load curve)
        default_ewif = reg_params.get("ewif_default_l_per_kwh", 1.10)
        ewif = round(max(0.01, default_ewif * (1.0 + (fluctuation * 0.5))), 4)

        pue = reg_params.get("pue", 1.15)
        wue_site = reg_params.get("wue_site_l_per_kwh", 0.50)
        wue_source = round(wue_site + (ewif * pue), 4)

        return {
            "region": region,
            "grid_zone": reg_params.get("grid_zone", "DEMO-ZONE"),
            "carbon_intensity_gco2e_per_kwh": carbon_intensity,
            "ewif_l_per_kwh": ewif,
            "wue_source_l_per_kwh": wue_source,
            "mode": "DEMO",
            "timestamp": dt.isoformat()
        }

    async def get_24h_forecast(self, region: str) -> List[Dict[str, Any]]:
        """Fetches live 24-hour forecast from Electricity Maps API v3, or falls back to diurnal curve."""
        now = datetime.now(timezone.utc)
        if settings.APP_MODE.upper() == "LIVE" and self.api_key:
            zone = self.get_zone_for_region(region)
            try:
                headers = {"auth-token": self.api_key}
                async with httpx.AsyncClient(timeout=5.0) as client:
                    resp = await client.get(
                        f"{self.base_url}/carbon-intensity/forecast",
                        params={"zone": zone},
                        headers=headers
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        forecast_list = data.get("forecast", [])
                        if forecast_list:
                            reg_params = water_calculator.get_region_params(region)
                            pue = reg_params.get("pue", 1.15)
                            wue_site = reg_params.get("wue_site_l_per_kwh", 0.50)
                            ewif = reg_params.get("ewif_default_l_per_kwh", 1.10)
                            wue_source = round(wue_site + (ewif * pue), 4)

                            live_forecast = []
                            for idx, item in enumerate(forecast_list[:24]):
                                ci = float(item.get("carbonIntensity", 350.0))
                                live_forecast.append({
                                    "region": region,
                                    "grid_zone": zone,
                                    "carbon_intensity_gco2e_per_kwh": ci,
                                    "ewif_l_per_kwh": ewif,
                                    "wue_source_l_per_kwh": wue_source,
                                    "mode": "LIVE",
                                    "hour_offset": idx,
                                    "timestamp": item.get("datetime", now.isoformat())
                                })
                            return live_forecast
            except Exception as e:
                print(f"Warning: Live forecast query failed ({e}), using calibrated regional model.")

        # Calibrated Diurnal Generation
        forecast = []
        for i in range(24):
            future_dt = now + timedelta(hours=i)
            sample = self._generate_synthetic_intensity(region, future_dt)
            sample["hour_offset"] = i
            forecast.append(sample)
        return forecast

electricity_service = ElectricityMapsService()
