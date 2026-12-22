"""Expiry-aware launcher for the frozen comparison runtime/cost pilot."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUTH = ROOT / "data/manifests/p1_v3_comparison_runtime_cost_pilot_live_authorization.json"
CONFIG = ROOT / "configs/p1_v3_comparison_runtime_cost_pilot_live_preflight.yaml"
RUNNER = ROOT / "scripts/run_p1_v3_comparison_runtime_cost_pilot.py"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def validate_authorization() -> dict:
    if not AUTH.is_file():
        raise RuntimeError("comparison pilot live authorization artifact is absent")
    record = json.loads(AUTH.read_text(encoding="utf-8"))
    required_true = ("pilot_scene_materialization", "single_boss_execution",
                     "bootstrap_boss_execution", "semantic_api_calls")
    required_false = ("materialize_840_successor_scenes", "access_existing_80_holdout",
                      "scientific_threshold_selection", "automatic_execution", "execution_started_at_freeze")
    if any(record.get(key) is not True for key in required_true):
        raise RuntimeError("pilot sub-scope authorization is incomplete")
    if any(record.get(key) is not False for key in required_false):
        raise RuntimeError("authorization expands scope or claims automatic execution")
    if record.get("config_sha256") != digest(CONFIG):
        raise RuntimeError("authorization/config hash drift")
    if record.get("runner_sha256") != digest(RUNNER):
        raise RuntimeError("authorization/runner hash drift")
    if record.get("executor_sha256") != digest(Path(__file__).resolve()):
        raise RuntimeError("authorization/executor hash drift")
    if record.get("semantic_logical_call_ceiling") != 180 or record.get("provider_attempt_ceiling") != 200:
        raise RuntimeError("authorization workload ceiling drift")
    expiry = datetime.fromisoformat(record["expires_at_utc"]).astimezone(timezone.utc)
    if datetime.now(timezone.utc) > expiry:
        raise RuntimeError("comparison pilot live authorization has expired")
    return record


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    record = validate_authorization()
    if not args.execute:
        print(json.dumps({
            "status": "AUTHORIZED_WAITING_FOR_SEPARATE_EXECUTION_ORDER",
            "expires_at_utc": record["expires_at_utc"],
            "pilot_scenes": 9,
            "single_boss_fits": 9,
            "bootstrap_boss_fits": 270,
            "semantic_logical_call_ceiling": 180,
            "provider_attempt_ceiling": 200,
            "execution_started": False,
        }, indent=2))
        return 0
    command = [sys.executable, str(RUNNER), "--config", str(CONFIG), "--execute"]
    return subprocess.run(command, cwd=ROOT, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
