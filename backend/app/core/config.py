import os
import json
from typing import Dict, Any
try:
    from pydantic_settings import BaseSettings
except ImportError:
    try:
        from pydantic import BaseModel as BaseSettings
    except ImportError:
        class BaseSettings:
            def __init__(self, **kwargs):
                for k, v in kwargs.items():
                    setattr(self, k, v)


class Settings(BaseSettings):
    APP_NAME: str = "GreenPath IDP"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    APP_MODE: str = "DEMO"  # DEMO or LIVE

    HOST: str = "0.0.0.0"
    PORT: int = 8000
    SECRET_KEY: str = ""
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    DATABASE_URL: str = "sqlite:///./greenpath.db"

    # Electricity Maps API
    ELECTRICITY_MAPS_API_KEY: str = ""
    ELECTRICITY_MAPS_API_URL: str = "https://api.electricitymap.org/v3"
    TELEMETRY_INGEST_TOKEN: str = ""
    EXCLUDE_HYDRO_EVAPORATION: bool = True

    # Multi-Objective Scheduling Weights
    WEIGHT_CARBON: float = 0.5
    WEIGHT_WATER: float = 0.3
    WEIGHT_DELAY: float = 0.2

    # Normalization references
    CI_REF: float = 400.0       # gCO2eq/kWh
    WUE_REF: float = 2.0        # L/kWh
    MAX_DELAY_HOURS: float = 24.0

    DEFAULT_AWS_REGION: str = "us-east-1"

    # Configuration Path for region water coefficients
    CONFIG_PATH: str = os.getenv("CONFIG_PATH", "../config/region_water_coefficients.json")

    class Config:
        env_file = ".env"
        extra = "allow"

settings = Settings()

def get_region_coefficients() -> Dict[str, Any]:
    """Loads region water and energy parameters from config file."""
    search_paths = [
        settings.CONFIG_PATH,
        os.path.join(os.path.dirname(__file__), "../../../config/region_water_coefficients.json"),
        os.path.join(os.getcwd(), "config/region_water_coefficients.json"),
        "/app/config/region_water_coefficients.json"
    ]
    for path in search_paths:
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
    
    # Fallback in-memory defaults if file not mounted
    return {
        "regions": {
            "us-east-1": {"grid_zone": "US-MIDA-PJM", "pue": 1.135, "wue_site_l_per_kwh": 0.55, "ewif_default_l_per_kwh": 1.18, "wsf": 0.25},
            "us-west-2": {"grid_zone": "US-NW-PACW", "pue": 1.135, "wue_site_l_per_kwh": 0.30, "ewif_default_l_per_kwh": 0.42, "wsf": 0.35},
            "eu-north-1": {"grid_zone": "SE-SE3", "pue": 1.10, "wue_site_l_per_kwh": 0.05, "ewif_default_l_per_kwh": 0.08, "wsf": 0.05},
            "ap-south-1": {"grid_zone": "IN-WE", "pue": 1.25, "wue_site_l_per_kwh": 1.45, "ewif_default_l_per_kwh": 1.65, "wsf": 0.90},
            "ap-southeast-2": {"grid_zone": "AU-NSW"}
        },
        "fuel_mix_water_factors_l_per_kwh": {
            "coal": 1.85, "gas": 0.78, "nuclear": 2.30, "biomass": 2.10,
            "hydro": 4.50, "hydro_thermoelectric_parity": 0.00, "geothermal": 1.40,
            "solar": 0.02, "wind": 0.004, "unknown": 1.10
        },
        "fallback_default": {
            "pue": 1.15, "wue_site_l_per_kwh": 0.50, "ewif_default_l_per_kwh": 1.10, "wsf": 0.30
        }
    }
