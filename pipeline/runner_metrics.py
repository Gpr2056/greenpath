#!/usr/bin/env python3
"""Measure elapsed job time and whole-runner CPU using Linux /proc/stat."""

import argparse
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path


def cpu_counters():
    with open("/proc/stat", encoding="utf-8") as stat_file:
        fields = stat_file.readline().split()[1:]
    values = [int(value) for value in fields]
    idle = values[3] + (values[4] if len(values) > 4 else 0)
    return sum(values[:8]), idle


def start(path):
    total, idle = cpu_counters()
    started_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    Path(path).write_text(json.dumps({
        "monotonic": time.monotonic(),
        "total": total,
        "idle": idle,
        "started_at_utc": started_at,
    }))
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as output_file:
            output_file.write(f"started_at_utc={started_at}\n")


def finish(path):
    state = json.loads(Path(path).read_text(encoding="utf-8"))
    total, idle = cpu_counters()
    duration = max(0.001, time.monotonic() - state["monotonic"])
    total_delta = max(1, total - state["total"])
    idle_delta = max(0, idle - state["idle"])
    cpu_pct = max(0.0, min(100.0, (total_delta - idle_delta) * 100.0 / total_delta))
    values = {
        "duration_seconds": f"{duration:.3f}",
        "cpu_utilization_pct": f"{cpu_pct:.2f}",
        "measurement_source": "linux_proc_stat",
        "runner_cpu_count": str(os.cpu_count() or 1),
    }
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as output_file:
            for key, value in values.items():
                output_file.write(f"{key}={value}\n")
    else:
        print(json.dumps(values))


parser = argparse.ArgumentParser()
parser.add_argument("command", choices=("start", "finish"))
parser.add_argument("--state", required=True)
args = parser.parse_args()
start(args.state) if args.command == "start" else finish(args.state)
