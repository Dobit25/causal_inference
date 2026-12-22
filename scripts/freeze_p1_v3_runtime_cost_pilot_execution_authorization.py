from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_runtime_cost_pilot_execution.yaml"
OUTPUT = ROOT / "data/manifests/p1_v3_runtime_cost_pilot_live_authorization.json"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def payload() -> bytes:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    runtime = cfg["runtime"]
    checks = [
        (cfg["parent"]["preflight_audit"], cfg["parent"]["preflight_audit_sha256"]),
        (cfg["official_rate"]["record"], cfg["official_rate"]["record_sha256"]),
        (runtime["runner"], runtime["runner_sha256"]),
        (runtime["environment_snapshot"], runtime["environment_snapshot_sha256"]),
        (runtime["story_config"], runtime["story_config_sha256"]),
        (runtime["prompt"], runtime["prompt_sha256"]),
        (runtime["response_schema"], runtime["response_schema_sha256"]),
    ]
    for rel, expected in checks:
        if digest(ROOT / rel) != expected:
            raise RuntimeError(f"hash mismatch: {rel}")
    record = {
        "schema_version": "fourgraph.p1_v3_runtime_cost_pilot_execution_authorization.v1",
        "task": cfg["task"],
        "status": "authorized_not_yet_executed",
        "config": {"path": CONFIG.relative_to(ROOT).as_posix(), "sha256": digest(CONFIG)},
        "dependencies": [{"path": rel, "sha256": expected} for rel, expected in checks],
        "attestation": cfg["user_attestation"],
        "official_rate": cfg["official_rate"],
        "live_authorization": cfg["live_authorization"],
        "scope": cfg["scope"],
        "evidence_boundary": {"pilot_execution_started": False, "api_calls": 0,
                              "successor_scenes_generated": 0, "final_holdout_accessed": False},
    }
    return (json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--check", action="store_true"); args = parser.parse_args()
    body = payload()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_bytes() != body:
            raise SystemExit("live authorization artifact mismatch")
        print("P1-v3 pilot live authorization reproduces byte-for-byte")
        return 0
    OUTPUT.parent.mkdir(parents=True, exist_ok=True); OUTPUT.write_bytes(body)
    print("P1-v3 pilot live authorization frozen; execution scope is pilot-only")
    return 0


if __name__ == "__main__": raise SystemExit(main())
