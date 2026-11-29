#!/usr/bin/env python3
"""
GreenPath Pipeline Gate CLI Utility
Invoked by CI/CD stages to query the GreenPath platform API.
"""

import sys
import os
import json
import argparse
import urllib.request
import urllib.error

def check_gate(api_url: str, payload: dict) -> dict:
    req = urllib.request.Request(
        f"{api_url}/api/gate/check",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as e:
        print(f"Error: Failed to reach GreenPath API ({e}); no gate decision was made.", file=sys.stderr)
        return {
            "decision": "NOT_EVALUATED",
            "reason": f"Fallback: {e}",
            "recommended_region": payload.get("preferred_region", "us-east-1"),
            "delay_hours": 0.0,
            "estimated_carbon_savings_pct": 0.0,
            "estimated_water_savings_pct": 0.0
        }

def send_telemetry(api_url: str, payload: dict) -> dict:
    req = urllib.request.Request(
        f"{api_url}/api/gate/telemetry",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception as e:
        print(f"Warning: Failed to send telemetry ({e})", file=sys.stderr)
        return {"status": "queued"}

def main():
    parser = argparse.ArgumentParser(description="GreenPath CI/CD Gate Client")
    parser.add_argument("--api-url", default=os.getenv("GREENPATH_API_URL", "http://localhost:8000"))
    parser.add_argument("--action", choices=["check", "telemetry"], required=True)
    parser.add_argument("--payload", required=True, help="JSON payload string")

    args = parser.parse_args()
    data = json.loads(args.payload)

    if args.action == "check":
        res = check_gate(args.api_url, data)
        print(json.dumps(res, indent=2))
        if res.get("decision") != "RUN_NOW":
            print(f"Gate decision is {res.get('decision')}; refusing immediate execution.", file=sys.stderr)
            sys.exit(1)
    elif args.action == "telemetry":
        res = send_telemetry(args.api_url, data)
        print(json.dumps(res, indent=2))

if __name__ == "__main__":
    main()
