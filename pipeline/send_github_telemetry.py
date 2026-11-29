#!/usr/bin/env python3
"""Send measured GitHub Actions workload telemetry to GreenPath."""

import json
import os
import sys
from datetime import datetime, timezone
from urllib.error import URLError
from urllib.request import Request, urlopen


def env_float(name):
    value = os.environ.get(name, "").strip()
    return float(value) if value else None


jobs = ("lint", "gate", "deploy")
measurements = []
for job in jobs:
    duration = env_float(f"{job.upper()}_DURATION_SECONDS")
    cpu = env_float(f"{job.upper()}_CPU_UTILIZATION_PCT")
    if duration and cpu is not None:
        measurements.append({
            "job": job,
            "duration": duration,
            "cpu": cpu,
            "runner_cpu_count": os.environ.get(f"{job.upper()}_RUNNER_CPU_COUNT", "unknown"),
        })

if not measurements:
    print("No GitHub runner measurements were produced; skipping telemetry.")
    sys.exit(0)

compute_seconds = sum(item["duration"] for item in measurements)
average_cpu_pct = sum(item["duration"] * item["cpu"] for item in measurements) / compute_seconds
cpu_count_measurements = [item for item in measurements if item["runner_cpu_count"].isdigit()]
cpu_count_seconds = sum(item["duration"] for item in cpu_count_measurements)
average_cpu_count = (
    round(sum(item["duration"] * int(item["runner_cpu_count"]) for item in cpu_count_measurements) / cpu_count_seconds)
    if cpu_count_seconds else None
)
started_at_value = os.environ.get("WORKFLOW_STARTED_AT", "").strip()
wall_seconds = None
if started_at_value:
    try:
        started_at = datetime.fromisoformat(started_at_value.replace("Z", "+00:00"))
        wall_seconds = max(0.0, (datetime.now(timezone.utc) - started_at).total_seconds())
    except ValueError:
        print("Workflow start time is invalid; pipeline wall duration will be unavailable.", file=sys.stderr)
statuses = {
    name: os.environ.get(f"{name.upper()}_STATUS", "skipped")
    for name in jobs
}
all_statuses = list(statuses.values())
deployment_completed = statuses["deploy"] == "success"
dispatched_deferral_id = os.environ.get("DISPATCHED_DEFERRAL_ID", "").strip()
gate_decision = os.environ.get("GATE_DECISION", "").strip().upper()
if gate_decision not in {"RUN_NOW", "DEFER", "DENY"}:
    gate_decision = "NOT_EVALUATED"
overall_status = "FAILED" if "failure" in all_statuses else "CANCELLED" if "cancelled" in all_statuses else "SUCCESS"
if overall_status == "SUCCESS" and not deployment_completed:
    if gate_decision == "DENY":
        overall_status = "DENIED"
    elif gate_decision == "DEFER":
        overall_status = "FAILED" if dispatched_deferral_id else "DEFERRED"
    elif gate_decision == "RUN_NOW":
        overall_status = "NOT_DEPLOYED"
host = os.environ["GREENPATH_HOST"].strip().removeprefix("https://").removeprefix("http://").rstrip("/")
ingest_token = os.environ.get("GREENPATH_TELEMETRY_TOKEN", "").strip()
if not ingest_token:
    print("GREENPATH_TELEMETRY_TOKEN is unavailable; skipping authenticated telemetry.", file=sys.stderr)
    sys.exit(0)
runner_region = os.environ.get("GITHUB_RUNNER_REGION", "").strip() or "unknown"
deployment_target_region = os.environ.get("GATE_REGION", "").strip() or "unknown"

payload = {
    "run_id": f"gha_{os.environ['GITHUB_RUN_ID']}_{os.environ.get('GITHUB_RUN_ATTEMPT', '1')}",
    "service_name": "github-actions-pipeline",
    "team_name": "platform-core",
    "branch": os.environ["GITHUB_REF_NAME"],
    "commit_sha": os.environ["GITHUB_SHA"],
    "status": overall_status,
    "decision": gate_decision,
    "duration_seconds": round(compute_seconds, 3),
    "cpu_utilization_pct": round(average_cpu_pct, 2),
    "cpu_count": average_cpu_count,
    "execution_region": runner_region,
    "baseline_region": runner_region,
    "instance_type": "github-hosted-ubuntu",
    "workload_type": "github_actions",
    "measurement_source": "linux_proc_stat;job_active_seconds_sum",
    "pipeline_wall_duration_seconds": round(wall_seconds, 3) if wall_seconds is not None else None,
    "deployment_completed": deployment_completed,
    "container_metrics": {
        "job_measurements": measurements,
        "job_statuses": statuses,
        "scheduler_decision": gate_decision,
        "deferral_id": dispatched_deferral_id or None,
        "deployment_target_region": deployment_target_region,
        "wall_duration_source": "first_job_runner_measurement_to_telemetry_time" if wall_seconds is not None else "unavailable",
    },
}

request_body = json.dumps(payload).encode("utf-8")
for port in ("", ":8000"):
    request = Request(
        f"http://{host}{port}/api/gate/telemetry",
        data=request_body,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {ingest_token}"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=12) as response:
            print(f"GitHub Actions telemetry submitted: HTTP {response.status}")
            break
    except (URLError, TimeoutError) as exc:
        if port:
            print(f"Telemetry submission failed: {exc}", file=sys.stderr)
            sys.exit(1)
