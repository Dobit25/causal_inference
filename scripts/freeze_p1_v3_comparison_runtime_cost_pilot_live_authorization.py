"""Freeze the comparison pilot live authorization without starting execution."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_comparison_runtime_cost_pilot_live_authorization.yaml"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def build() -> tuple[bytes, bytes, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    dependencies: list[dict[str, Any]] = []
    for section, pairs in (
        ("parent_final_go_no_go", (("config", "config_sha256"), ("manifest", "manifest_sha256"), ("audit", "audit_sha256"))),
        ("frozen_execution", (("preflight_config", "preflight_config_sha256"),
                              ("preflight_audit", "preflight_audit_sha256"),
                              ("runner", "runner_sha256"), ("executor", "executor_sha256"))),
    ):
        for path_key, hash_key in pairs:
            path = ROOT / cfg[section][path_key]
            expected = cfg[section][hash_key]
            if not path.is_file() or sha256(path) != expected:
                raise RuntimeError(f"authorization dependency drift: {path_key}")
            dependencies.append({"path": path.relative_to(ROOT).as_posix(), "sha256": expected, "bytes": path.stat().st_size})

    final_manifest = json.loads((ROOT / cfg["parent_final_go_no_go"]["manifest"]).read_text(encoding="utf-8"))
    final_audit = json.loads((ROOT / cfg["parent_final_go_no_go"]["audit"]).read_text(encoding="utf-8"))
    if final_manifest["decision"]["decision"] != "GO_READY_NOT_AUTHORIZED":
        raise RuntimeError("parent final GO/NO-GO is not ready")
    if not final_audit["verdict"]["all_go_criteria_passed"]:
        raise RuntimeError("parent final GO/NO-GO gates did not all pass")

    authorized = datetime.fromisoformat(cfg["user_authorization"]["authorized_at_utc"]).astimezone(timezone.utc)
    expires = datetime.fromisoformat(cfg["user_authorization"]["expires_at_utc"]).astimezone(timezone.utc)
    parent_expiry = datetime.fromisoformat(final_manifest["decision"]["attestation_expires_at_utc"]).astimezone(timezone.utc)
    if authorized > expires or expires > parent_expiry:
        raise RuntimeError("authorization lifetime exceeds balance attestation")

    scope = cfg["scope"]
    expected_scope = {
        "pilot_scenes": 9, "single_boss_fits": 9, "bootstrap_boss_fits": 270,
        "bootstrap_repetitions_per_scene": 30, "semantic_logical_call_ceiling": 180,
        "provider_attempt_ceiling": 200,
    }
    for key, value in expected_scope.items():
        if scope[key] != value:
            raise RuntimeError(f"authorization scope drift: {key}")
    for key in ("pilot_scene_materialization", "single_boss_execution", "bootstrap_boss_execution", "semantic_api_calls"):
        if scope[key] is not True:
            raise RuntimeError(f"required pilot sub-scope is not authorized: {key}")
    for key in ("materialize_840_successor_scenes", "access_existing_80_holdout", "scientific_threshold_selection"):
        if scope[key] is not False:
            raise RuntimeError(f"authorization expands beyond engineering pilot: {key}")
    if scope["scientific_bootstrap_repetitions"] != 0:
        raise RuntimeError("scientific Bootstrap cannot be authorized here")
    if cfg["user_authorization"]["automatic_execution"] or cfg["after_freeze"]["execution_started"]:
        raise RuntimeError("authorization checkpoint must not start execution")
    # raw-root absence is recorded as a historical fact at authorization time;
    # a later authorized execution may create it without breaking byte replay.

    budget = cfg["budget"]
    if round(budget["project_spend_limit_usd"] - budget["current_spend_usd_at_attestation"], 2) != budget["attested_headroom_usd"]:
        raise RuntimeError("budget arithmetic mismatch")
    if budget["attested_headroom_usd"] < budget["conservative_two_x_reserve_usd"]:
        raise RuntimeError("attested headroom is below conservative reserve")

    authorization = {
        "schema_version": "fourgraph.p1_v3_comparison_runtime_cost_pilot_live_authorization.v1",
        "authorization_status": "ELIGIBLE_WAITING_FOR_SEPARATE_EXECUTION_ORDER",
        "authorized_at_utc": cfg["user_authorization"]["authorized_at_utc"],
        "expires_at_utc": cfg["user_authorization"]["expires_at_utc"],
        "source": cfg["user_authorization"]["source"],
        "pilot_scene_materialization": True,
        "single_boss_execution": True,
        "bootstrap_boss_execution": True,
        "semantic_api_calls": True,
        "materialize_840_successor_scenes": False,
        "access_existing_80_holdout": False,
        "scientific_threshold_selection": False,
        "automatic_execution": False,
        "execution_started_at_freeze": False,
        "preflight_audit_sha256": cfg["frozen_execution"]["preflight_audit_sha256"],
        "final_go_no_go_audit_sha256": cfg["parent_final_go_no_go"]["audit_sha256"],
        "config_sha256": cfg["frozen_execution"]["preflight_config_sha256"],
        "runner_sha256": cfg["frozen_execution"]["runner_sha256"],
        "executor_sha256": cfg["frozen_execution"]["executor_sha256"],
        "pilot_scenes": 9, "single_boss_fit_ceiling": 9, "bootstrap_boss_fit_ceiling": 270,
        "semantic_logical_call_ceiling": 180, "provider_attempt_ceiling": 200,
        "separate_execution_order_required": True,
    }
    boundary = {
        "pilot_scenes_materialized": 0, "scientific_scenes_materialized": 0,
        "single_boss_fits": 0, "bootstrap_boss_fits": 0, "semantic_api_calls": 0,
        "input_tokens": 0, "output_tokens": 0, "new_spend_usd": 0.0,
        "final_holdout_accessed": False,
    }
    auth_bytes = canonical(authorization)
    report = f"""# P1-v3 comparison runtime/cost pilot — live authorization

## Status

`ELIGIBLE_WAITING_FOR_SEPARATE_EXECUTION_ORDER`.

The user explicitly authorized the checkpoint. The exact engineering scope is now eligible: 9 pilot scenes, 9 Single-BOSS fits, 270 measured pilot Bootstrap-BOSS fits, 180 semantic logical calls and at most 200 provider attempts. Authorization expires at `{cfg['user_authorization']['expires_at_utc']}` and the expiry-aware executor must be used.

## Budget and limitations

The attested project headroom is USD {budget['attested_headroom_usd']:.2f}; the conservative two-times reserve is USD {budget['conservative_two_x_reserve_usd']:.6f}. Hard-limit enforcement remains `not_attested`, so exact ceilings and a post-run Usage review are mandatory.

## Boundary

This checkpoint does not execute the pilot. It produced no scene, fit, API call, token, spend or holdout access. Materializing the 840 successor scenes, accessing the existing 80-scene holdout and scientific threshold selection remain forbidden. A separate `{cfg['after_freeze']['next_action']}` order is required.
""".encode("utf-8")
    audit = {
        "schema_version": "fourgraph.p1_v3_comparison_runtime_cost_pilot_live_authorization_audit.v1",
        "task": cfg["task"], "status": "ELIGIBLE_WAITING_FOR_SEPARATE_EXECUTION_ORDER",
        "authorization": {
            "exact_pilot_scope_authorized": True, "automatic_execution": False,
            "execution_started": False, "expiry_guard_required": True,
            "next_action": cfg["after_freeze"]["next_action"],
        },
        "scope": scope, "budget": budget, "dependencies": dependencies,
        "evidence_boundary": boundary,
        "outputs": [{"path": cfg["artifacts"]["authorization"],
                     "sha256": hashlib.sha256(auth_bytes).hexdigest().upper(), "bytes": len(auth_bytes)},
                    {"path": cfg["artifacts"]["report"],
                     "sha256": hashlib.sha256(report).hexdigest().upper(), "bytes": len(report)}],
        "implementation": {"path": Path(__file__).resolve().relative_to(ROOT).as_posix(),
                           "sha256": sha256(Path(__file__).resolve())},
    }
    return auth_bytes, canonical(audit), report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    auth, audit, report = build()
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    outputs = ((ROOT / cfg["artifacts"]["authorization"], auth),
               (ROOT / cfg["artifacts"]["audit"], audit),
               (ROOT / cfg["artifacts"]["report"], report))
    if args.check:
        for path, body in outputs:
            if not path.exists() or path.read_bytes() != body:
                raise SystemExit(f"artifact mismatch: {path.relative_to(ROOT)}")
        print("comparison live authorization reproduces byte-for-byte; execution not started")
        return 0
    for path, body in outputs:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    print("comparison pilot authorized; separate execution order still required")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
