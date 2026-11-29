#!/usr/bin/env python3
"""Collect real EC2 host/container runtime metrics and submit sample estimates."""

import json
import os
import pathlib
import socket
import subprocess
import time
from datetime import datetime, timezone
from urllib.error import URLError
from urllib.request import Request, urlopen


SAMPLE_SECONDS = max(15, int(os.environ.get("GREENPATH_SAMPLE_SECONDS", "60")))
API_URL = "http://127.0.0.1:8000/api/gate/telemetry"
METADATA = "http://169.254.169.254/latest"


def load_ingest_token():
    env_path = pathlib.Path(__file__).resolve().parents[1] / ".env"
    for line in env_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("TELEMETRY_INGEST_TOKEN="):
            value = line.split("=", 1)[1]
            return json.loads(value) if value.startswith('"') else value
    raise RuntimeError("TELEMETRY_INGEST_TOKEN is missing from .env")


INGEST_TOKEN = load_ingest_token()


def imds(path, token):
    request = Request(f"{METADATA}/{path}", headers={"X-aws-ec2-metadata-token": token})
    with urlopen(request, timeout=2) as response:
        return response.read().decode("utf-8").strip()


def ec2_metadata():
    try:
        token_request = Request(
            f"{METADATA}/api/token",
            data=b"",
            headers={"X-aws-ec2-metadata-token-ttl-seconds": "60"},
            method="PUT",
        )
        with urlopen(token_request, timeout=2) as response:
            token = response.read().decode("utf-8")
        return {
            "instance_type": imds("meta-data/instance-type", token),
            "region": imds("meta-data/placement/region", token),
            "instance_id": imds("meta-data/instance-id", token),
            "source": "ec2_imdsv2",
        }
    except Exception:
        return {
            "instance_type": "unknown",
            "region": "unknown",
            "instance_id": socket.gethostname(),
            "source": "metadata_unavailable",
        }


def cpu_counters():
    with open("/proc/stat", encoding="utf-8") as stat_file:
        fields = stat_file.readline().split()[1:]
    values = [int(value) for value in fields]
    return sum(values[:8]), values[3] + (values[4] if len(values) > 4 else 0)


def container_stats():
    result = {}
    try:
        raw = subprocess.check_output(
            ["docker", "stats", "--no-stream", "--format", "{{.Name}}|{{.CPUPerc}}|{{.MemUsage}}"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=8,
        )
        container_ids = subprocess.check_output(["docker", "ps", "-q"], text=True).split()
        started = subprocess.check_output(
            ["docker", "inspect", "--format", "{{.Name}}|{{.State.StartedAt}}", *container_ids],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=8,
        ) if container_ids else ""
        start_times = {}
        for line in started.splitlines():
            name, stamp = line.split("|", 1)
            start_times[name.lstrip("/")] = stamp
        now = datetime.now(timezone.utc)
        for line in raw.splitlines():
            name, cpu, memory = line.split("|", 2)
            started_at = start_times.get(name)
            runtime = None
            if started_at and started_at != "0001-01-01T00:00:00Z":
                runtime = max(0.0, (now - datetime.fromisoformat(started_at.replace("Z", "+00:00"))).total_seconds())
            result[name] = {
                "cpu_percent_snapshot": float(cpu.strip().rstrip("%")),
                "memory_usage": memory.strip(),
                "runtime_seconds": round(runtime, 1) if runtime is not None else None,
            }
        return result, "docker_stats_and_inspect"
    except Exception:
        return result, "docker_metrics_unavailable"


def post_sample(metadata, started, initial_cpu):
    time.sleep(SAMPLE_SECONDS)
    elapsed = max(0.001, time.monotonic() - started)
    total, idle = cpu_counters()
    total_delta = max(1, total - initial_cpu[0])
    idle_delta = max(0, idle - initial_cpu[1])
    cpu_pct = max(0.0, min(100.0, (total_delta - idle_delta) * 100.0 / total_delta))
    containers, container_source = container_stats()
    end_time = datetime.now(timezone.utc)
    payload = {
        "run_id": f"ec2_{metadata['instance_id']}_{int(end_time.timestamp())}",
        "service_name": "greenpath-ec2-instance",
        "team_name": "platform-core",
        "branch": "main",
        "status": "SUCCESS",
        "decision": "NOT_APPLICABLE",
        "duration_seconds": round(elapsed, 3),
        "cpu_utilization_pct": round(cpu_pct, 2),
        "cpu_count": os.cpu_count(),
        "execution_region": metadata["region"],
        "baseline_region": metadata["region"],
        "instance_type": metadata["instance_type"],
        "workload_type": "aws_ec2",
        "measurement_source": "proc_stat;" + container_source,
        "container_metrics": {
            "host_cpu_percent_over_sample": round(cpu_pct, 2),
            "host_cpu_count": os.cpu_count(),
            "sample_interval_seconds": round(elapsed, 3),
            "instance_id": metadata["instance_id"],
            "instance_metadata_source": metadata["source"],
            "containers": containers,
        },
    }
    request = Request(
        API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {INGEST_TOKEN}"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=10) as response:
            print(f"EC2 telemetry sample submitted: HTTP {response.status}", flush=True)
    except (URLError, TimeoutError) as exc:
        print(f"EC2 telemetry submission failed: {exc}", flush=True)


metadata = ec2_metadata()
while True:
    initial = cpu_counters()
    start = time.monotonic()
    post_sample(metadata, start, initial)
