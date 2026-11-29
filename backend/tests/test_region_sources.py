import json
from pathlib import Path

import pytest

import app.services.electricity_maps as electricity_maps_module
from app.core.config import settings
from app.services.electricity_maps import ElectricityMapsService
from app.services.water_calculator import water_calculator


class FakeResponse:
    def __init__(self, status_code, payload):
        self.status_code = status_code
        self._payload = payload

    def json(self):
        return self._payload


class FakeAsyncClient:
    def __init__(self, responses, calls):
        self.responses = responses
        self.calls = calls

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_args):
        return None

    async def get(self, url, params, headers):
        self.calls.append((url, params, headers))
        return self.responses[url.rsplit("/", 1)[-1]]


@pytest.mark.asyncio
async def test_sydney_uses_live_carbon_and_labeled_water_fallback(monkeypatch):
    monkeypatch.setattr(settings, "APP_MODE", "LIVE")
    calls = []
    responses = {}
    # Distinguish the water endpoint, which shares the same final path segment.
    class SydneyClient(FakeAsyncClient):
        async def get(self, url, params, headers):
            self.calls.append((url, params, headers))
            if "/water-intensity/" in url:
                return FakeResponse(503, {})
            return FakeResponse(200, {"carbonIntensity": 123.4})

    monkeypatch.setattr(
        electricity_maps_module.httpx,
        "AsyncClient",
        lambda **_kwargs: SydneyClient(responses, calls),
    )
    service = ElectricityMapsService()
    service.api_key = "test-token"

    result = await service.get_live_intensity("ap-southeast-2")

    assert service.get_zone_for_region("ap-southeast-2") == "AU-NSW"
    assert result["carbon_intensity_gco2e_per_kwh"] == 123.4
    assert result["carbon_data_source"] == "electricity_maps_live"
    assert result["water_data_source"] == "static_fallback"
    assert result["ewif_l_per_kwh"] == 1.10
    assert result["wue_source_l_per_kwh"] == 1.765
    assert all(call[1] == {"zone": "AU-NSW"} for call in calls)

    calculated = water_calculator.calculate_water_footprint(
        energy_it_kwh=1.0,
        region="ap-southeast-2",
        live_ewif=result["ewif_l_per_kwh"],
        ewif_source=result["water_data_source"],
    )
    assert calculated.data_source == "static_fallback"
    assert calculated.pue == 1.15
    assert calculated.wue_site_l_per_kwh == 0.50


@pytest.mark.asyncio
async def test_electricity_maps_water_factor_is_selected_when_available(monkeypatch):
    monkeypatch.setattr(settings, "APP_MODE", "LIVE")

    class LiveWaterClient(FakeAsyncClient):
        async def get(self, url, params, headers):
            if "/water-intensity/" in url:
                return FakeResponse(200, {"waterIntensity": 0.42})
            return FakeResponse(200, {"carbonIntensity": 140.0})

    monkeypatch.setattr(
        electricity_maps_module.httpx,
        "AsyncClient",
        lambda **_kwargs: LiveWaterClient({}, []),
    )
    service = ElectricityMapsService()
    service.api_key = "test-token"

    result = await service.get_live_intensity("ap-southeast-2")
    calculated = water_calculator.calculate_water_footprint(
        energy_it_kwh=1.0,
        region="ap-southeast-2",
        live_ewif=result["ewif_l_per_kwh"],
        ewif_source=result["water_data_source"],
    )

    assert result["carbon_data_source"] == "electricity_maps_live"
    assert result["water_data_source"] == "electricity_maps_live"
    assert calculated.data_source == "electricity_maps_live"
    assert calculated.ewif_l_per_kwh == 0.42


def test_region_configuration_has_verified_sydney_zone_and_no_fake_water_coefficients():
    config_path = Path(__file__).resolve().parents[2] / "config" / "region_water_coefficients.json"
    config = json.loads(config_path.read_text(encoding="utf-8"))
    assert config["regions"]["ap-southeast-2"] == {"grid_zone": "AU-NSW"}
    result = water_calculator.calculate_water_footprint(
        energy_it_kwh=1.0,
        region="ap-southeast-2",
    )
    assert result.data_source == "static_fallback"
    assert result.pue == 1.15
    assert result.wue_site_l_per_kwh == 0.50
    assert result.ewif_l_per_kwh == 1.10
