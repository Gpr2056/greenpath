from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from app.models.models import Service
from app.services.gate_service import GateService
import app.services.scheduler as scheduler_module

scheduler = scheduler_module.scheduler


class FakeQuery:
    def __init__(self, value):
        self.value = value

    def filter(self, *_args):
        return self

    def first(self):
        return self.value


class FakeDatabase:
    def __init__(self, service):
        self.service = service

    def query(self, model):
        return FakeQuery(self.service if model is Service else None)


@pytest.mark.asyncio
async def test_gate_uses_service_tier_region_deadline_and_flexibility(monkeypatch):
    service = SimpleNamespace(
        tier="batch",
        preferred_region="eu-north-1",
        deadline_hours=12.0,
        flexibility_pct=80.0,
        expected_duration_seconds=3600.0,
        deferrable=True,
        team=None,
    )
    captured = {}

    async def evaluate_scheduling_options(**kwargs):
        captured.update(kwargs)
        return {
            "baseline": {"carbon_intensity": 100.0, "wue_source": 1.0},
            "recommended": {
                "region": kwargs["current_region"],
                "scheduled_time": datetime.now(timezone.utc),
                "delay_hours": 0.0,
                "is_deferred": False,
                "carbon_saving_pct": 0.0,
                "water_saving_pct": 0.0,
            },
        }

    monkeypatch.setattr(scheduler, "evaluate_scheduling_options", evaluate_scheduling_options)
    response = await GateService().evaluate_gate(
        db=FakeDatabase(service),
        service_name="report-generator",
        team_name="analytics-ml",
        tier="critical",
        preferred_region="us-west-2",
        deadline_hours=0.1,
        flexibility_pct=0.0,
        estimated_duration_seconds=7200.0,
        deferrable=False,
    )

    assert captured == {"current_region": "eu-north-1", "deadline_hours": 8.8}
    assert response["recommended_region"] == "eu-north-1"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "tier,deferrable,deadline_hours,expected_duration_seconds",
    [
        ("critical", True, 4.0, 300.0),
        ("standard", False, 4.0, 300.0),
        ("standard", True, 0.1, 600.0),
    ],
)
async def test_critical_nondeferrable_or_no_runtime_window_runs_now(
    monkeypatch, tier, deferrable, deadline_hours, expected_duration_seconds
):
    service = SimpleNamespace(
        tier=tier,
        preferred_region="ap-southeast-2",
        deadline_hours=deadline_hours,
        flexibility_pct=100.0,
        expected_duration_seconds=expected_duration_seconds,
        deferrable=deferrable,
        team=None,
    )

    async def live_intensity(region):
        assert region == "ap-southeast-2"
        return {"carbon_intensity_gco2e_per_kwh": 100.0, "wue_source_l_per_kwh": 0.5}

    async def should_not_schedule(**_kwargs):
        raise AssertionError("Immediate workloads must bypass deferral scheduling")

    monkeypatch.setattr(scheduler_module.electricity_service, "get_live_intensity", live_intensity)
    monkeypatch.setattr(scheduler, "evaluate_scheduling_options", should_not_schedule)
    response = await GateService().evaluate_gate(
        db=FakeDatabase(service), service_name="workload", team_name=None
    )
    assert response["decision"] == "RUN_NOW"
    assert response["recommended_region"] == "ap-southeast-2"


@pytest.mark.asyncio
async def test_scheduler_can_select_forecast_slot_at_flexibility_deadline(monkeypatch):
    async def get_live_intensity(_region):
        return {"carbon_intensity_gco2e_per_kwh": 400.0, "wue_source_l_per_kwh": 2.0}

    async def get_24h_forecast(_region):
        return [
            {"hour_offset": 0, "carbon_intensity_gco2e_per_kwh": 400.0, "wue_source_l_per_kwh": 2.0},
            {"hour_offset": 1, "carbon_intensity_gco2e_per_kwh": 400.0, "wue_source_l_per_kwh": 2.0},
            {"hour_offset": 2, "carbon_intensity_gco2e_per_kwh": 100.0, "wue_source_l_per_kwh": 1.0},
            {"hour_offset": 3, "carbon_intensity_gco2e_per_kwh": 100.0, "wue_source_l_per_kwh": 1.0},
        ]

    monkeypatch.setattr(scheduler_module.electricity_service, "get_live_intensity", get_live_intensity)
    monkeypatch.setattr(scheduler_module.electricity_service, "get_24h_forecast", get_24h_forecast)

    result = await scheduler.evaluate_scheduling_options(
        current_region="eu-north-1",
        deadline_hours=2.0,
    )

    assert result["recommended"]["is_deferred"] is True
    assert result["recommended"]["delay_hours"] == 2.0
