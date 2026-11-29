import json
import os
import runpy
from pathlib import Path
from urllib.request import Request

import pytest


class FakeResponse:
    status = 201

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None


@pytest.mark.parametrize(
    "decision,deployment_status,deferral_id,expected_status",
    [
        ("DENY", "skipped", "", "DENIED"),
        ("DEFER", "skipped", "", "DEFERRED"),
        ("DEFER", "skipped", "17", "FAILED"),
        ("DEFER", "success", "17", "SUCCESS"),
    ],
)
def test_telemetry_status_reflects_gate_and_actual_deployment(
    monkeypatch, decision, deployment_status, deferral_id, expected_status
):
    captured = []

    def fake_urlopen(request, timeout):
        assert isinstance(request, Request)
        captured.append(json.loads(request.data.decode("utf-8")))
        return FakeResponse()

    import urllib.request

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    environment = {
        "GITHUB_RUN_ID": "12345",
        "GITHUB_RUN_ATTEMPT": "1",
        "GITHUB_REF_NAME": "main",
        "GITHUB_SHA": "a" * 40,
        "GREENPATH_HOST": "greenpath.example",
        "GREENPATH_TELEMETRY_TOKEN": "test-token",
        "LINT_DURATION_SECONDS": "10",
        "LINT_CPU_UTILIZATION_PCT": "20",
        "LINT_RUNNER_CPU_COUNT": "2",
        "LINT_STATUS": "success",
        "GATE_STATUS": "success",
        "DEPLOY_STATUS": deployment_status,
        "GATE_DECISION": decision,
        "GATE_REGION": "eu-north-1",
        "DISPATCHED_DEFERRAL_ID": deferral_id,
    }
    for key, value in environment.items():
        monkeypatch.setenv(key, value)

    sender = Path(__file__).resolve().parents[2] / "pipeline" / "send_github_telemetry.py"
    runpy.run_path(str(sender), run_name="__main__")

    assert len(captured) == 1
    assert captured[0]["decision"] == decision
    assert captured[0]["status"] == expected_status
    assert captured[0]["deployment_completed"] is (deployment_status == "success")
