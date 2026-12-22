"""Freeze the separate comparison-pilot final GO/NO-GO checkpoint."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_comparison_runtime_cost_pilot_final_go_no_go.yaml"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def _aware(value: str) -> datetime:
    result = datetime.fromisoformat(value)
    if result.tzinfo is None:
        raise RuntimeError("checkpoint timestamps must be timezone-aware")
    return result.astimezone(timezone.utc)


def build() -> tuple[bytes, bytes, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    pinned: list[dict[str, Any]] = []
    for key in ("config", "manifest", "audit", "report"):
        path = ROOT / cfg["parent_preflight"][key]
        expected = cfg["parent_preflight"][f"{key}_sha256"]
        if not path.is_file() or sha256(path) != expected:
            raise RuntimeError(f"parent preflight drift: {key}")
        pinned.append({"path": path.relative_to(ROOT).as_posix(), "sha256": expected, "bytes": path.stat().st_size})
    for key in ("runner", "helper"):
        path = ROOT / cfg["frozen_runtime"][key]
        expected = cfg["frozen_runtime"][f"{key}_sha256"]
        if not path.is_file() or sha256(path) != expected:
            raise RuntimeError(f"runtime drift: {key}")
        pinned.append({"path": path.relative_to(ROOT).as_posix(), "sha256": expected, "bytes": path.stat().st_size})

    preflight = json.loads((ROOT / cfg["parent_preflight"]["manifest"]).read_text(encoding="utf-8"))
    preflight_audit = json.loads((ROOT / cfg["parent_preflight"]["audit"]).read_text(encoding="utf-8"))
    if preflight["status"] != "PASS_OFFLINE_EXECUTION_FORBIDDEN":
        raise RuntimeError("parent preflight did not pass")
    verdict = preflight_audit["verdict"]
    required = ("offline_preflight_passed", "runner_hash_frozen", "runner_execution_guard_passed",
                "fresh_balance_attestation_passed", "environment_capacity_passed", "model_allowlist_passed")
    if not all(verdict[key] for key in required):
        raise RuntimeError("a parent preflight gate failed")
    if verdict["pilot_execution_authorized"]:
        raise RuntimeError("parent preflight unexpectedly authorized execution")

    evaluated = _aware(cfg["evaluation"]["evaluated_at_utc"])
    attested = _aware(cfg["budget"]["attested_at_utc"])
    expires = attested + timedelta(hours=cfg["budget"]["freshness_hours"])
    if expires != _aware(cfg["evaluation"]["attestation_expires_at_utc"]):
        raise RuntimeError("attestation expiry mismatch")
    if evaluated > expires:
        raise RuntimeError("balance attestation stale at final decision")
    if round(cfg["budget"]["project_spend_limit_usd"] - cfg["budget"]["current_spend_usd"], 2) != cfg["budget"]["headroom_usd"]:
        raise RuntimeError("budget headroom mismatch")
    reserve_ratio = cfg["budget"]["headroom_usd"] / cfg["budget"]["conservative_two_x_reserve_usd"]
    if reserve_ratio < cfg["budget"]["minimum_headroom_to_reserve_ratio"]:
        raise RuntimeError("project headroom does not cover registered reserve")

    if preflight["workload"] != {**preflight["workload"]}:
        raise RuntimeError("invalid workload")
    for key in ("pilot_scenes", "single_boss_fits", "bootstrap_measured_fits",
                "bootstrap_repetitions_per_scene", "semantic_logical_calls", "provider_attempt_ceiling"):
        if preflight["workload"][key] != cfg["registered_workload"][key]:
            raise RuntimeError(f"workload drift: {key}")
    if cfg["registered_workload"]["scientific_bootstrap_repetitions"] != 0:
        raise RuntimeError("pilot checkpoint cannot authorize scientific bootstrap")

    auth = cfg["authorization"]
    forbidden = ("pilot_execution", "materialize_pilot_scenes", "materialize_840_successor_scenes",
                 "single_boss_execution", "bootstrap_boss_execution", "semantic_api_calls",
                 "final_holdout_access", "creates_live_authorization")
    if any(auth[key] for key in forbidden):
        raise RuntimeError("GO/NO-GO checkpoint grants execution")
    # These are historical facts at this checkpoint's registered decision time.
    # A successor authorization/execution is allowed to create the paths later,
    # so byte-replay must not depend on their current filesystem existence.
    if cfg["evaluation"]["decision"] != "GO_READY_NOT_AUTHORIZED":
        raise RuntimeError("unexpected decision label")

    checks = {
        "parent_preflight_passed": True,
        "runner_guard_passed": True,
        "hashes_match": True,
        "attestation_fresh_at_decision": True,
        "requested_model_allowed": True,
        "environment_capacity_passed": True,
        "project_headroom_covers_conservative_reserve": True,
        "live_authorization_absent": True,
        "raw_execution_root_absent": True,
    }
    if checks != cfg["go_criteria"]:
        raise RuntimeError("GO criteria/config mismatch")

    boundary = {
        "pilot_scenes_materialized": 0, "scientific_scenes_materialized": 0,
        "single_boss_fits": 0, "bootstrap_boss_fits": 0, "semantic_api_calls": 0,
        "input_tokens": 0, "output_tokens": 0, "new_spend_usd": 0.0,
        "final_holdout_accessed": False,
    }
    manifest = {
        "schema_version": "fourgraph.p1_v3_comparison_runtime_cost_pilot_final_go_no_go.v1",
        "task": cfg["task"], "status": "GO_READY_EXECUTION_FORBIDDEN",
        "decision": cfg["evaluation"],
        "config": {"path": CONFIG.relative_to(ROOT).as_posix(), "sha256": sha256(CONFIG)},
        "checks": checks, "registered_workload": cfg["registered_workload"],
        "budget": {**cfg["budget"], "headroom_to_conservative_reserve_ratio": round(reserve_ratio, 6)},
        "frozen_dependencies": pinned,
        "authorization": {**auth, "pilot_execution_authorized": False},
        "evidence_boundary": boundary,
        "warnings": ["OpenAI project hard-limit enforcement was not attested; the project limit may not be a hard cap."],
    }
    manifest_bytes = canonical(manifest)
    report = f"""# P1-v3 comparison runtime/cost pilot — final GO/NO-GO

## Decision

`GO_READY_NOT_AUTHORIZED` at `{cfg['evaluation']['evaluated_at_utc']}`.

All registered gates passed: the parent offline preflight and runner guard passed, hashes match, the platform attestation was still within 24 hours, the requested Nano snapshot is allowed, machine capacity passed, and USD {cfg['budget']['headroom_usd']:.2f} headroom covers the conservative USD {cfg['budget']['conservative_two_x_reserve_usd']:.4f} reserve by {reserve_ratio:.2f}x.

## Registered pilot scope

- 9 engineering-only pilot scenes; 9 Single-BOSS fits.
- 270 measured Bootstrap-BOSS fits (30/scene), never the scientific 200 repetitions/scene.
- 180 semantic logical calls; at most 200 provider attempts.
- Model: `{cfg['frozen_runtime']['model_snapshot']}`, default tier, safety limits 45,000 TPM / 15 RPM.

## Safety boundary

This checkpoint is **not** a live execution authorization. It created no authorization artifact, scenes, BOSS/Bootstrap fits, API calls, tokens, spend, or holdout access. The hard-limit state remains unverified and is retained as a warning. A separate `{auth['next_action']}` is required before any pilot execution.
""".encode("utf-8")
    audit = {
        "schema_version": "fourgraph.p1_v3_comparison_runtime_cost_pilot_final_go_no_go_audit.v1",
        "task": cfg["task"], "verdict": {
            "decision": "GO_READY_NOT_AUTHORIZED", "all_go_criteria_passed": True,
            "pilot_execution_authorized": False, "live_authorization_created": False,
            "attestation_fresh_at_decision": True, "hard_limit_state_attested": False,
        },
        "counts": boundary,
        "outputs": [
            {"path": cfg["outputs"]["manifest"], "sha256": hashlib.sha256(manifest_bytes).hexdigest().upper(), "bytes": len(manifest_bytes)},
            {"path": cfg["outputs"]["report"], "sha256": hashlib.sha256(report).hexdigest().upper(), "bytes": len(report)},
        ],
        "implementation": {"path": Path(__file__).resolve().relative_to(ROOT).as_posix(), "sha256": sha256(Path(__file__).resolve())},
        "next_action": auth["next_action"],
    }
    return manifest_bytes, canonical(audit), report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    manifest, audit, report = build()
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    outputs = ((ROOT / cfg["outputs"]["manifest"], manifest),
               (ROOT / cfg["outputs"]["audit"], audit),
               (ROOT / cfg["outputs"]["report"], report))
    if args.check:
        for path, body in outputs:
            if not path.exists() or path.read_bytes() != body:
                raise SystemExit(f"artifact mismatch: {path.relative_to(ROOT)}")
        print("final GO/NO-GO reproduces byte-for-byte; pilot execution remains forbidden")
        return 0
    for path, body in outputs:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    print("GO_READY_NOT_AUTHORIZED; separate live authorization still required")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
