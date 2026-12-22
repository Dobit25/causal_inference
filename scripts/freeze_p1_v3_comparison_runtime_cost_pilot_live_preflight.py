"""Freeze the comparison-pilot live runner and preflight without execution."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml
from dotenv import dotenv_values


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_comparison_runtime_cost_pilot_live_preflight.yaml"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def validate(cfg: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    dependencies: list[dict[str, Any]] = []
    for path_key, hash_key in (("checkpoint_manifest", "checkpoint_manifest_sha256"),
                               ("checkpoint_audit", "checkpoint_audit_sha256")):
        path = ROOT / cfg["parent"][path_key]
        if sha256(path) != cfg["parent"][hash_key]:
            raise RuntimeError(f"parent drift: {path_key}")
        dependencies.append({"path": cfg["parent"][path_key], "sha256": sha256(path), "bytes": path.stat().st_size})
    for row in cfg["dependencies"]:
        path = ROOT / row["path"]
        if sha256(path) != row["sha256"]:
            raise RuntimeError(f"dependency drift: {row['path']}")
        dependencies.append({"path": row["path"], "sha256": row["sha256"], "bytes": path.stat().st_size})

    environment = json.loads((ROOT / cfg["environment"]["snapshot"]).read_text(encoding="utf-8"))
    if environment["machine"]["workspace_drive_free_bytes_at_capture"] < cfg["environment"]["minimum_free_disk_bytes"]:
        raise RuntimeError("free-disk preflight failed")
    if environment["machine"]["total_visible_memory_bytes"] < cfg["environment"]["minimum_memory_bytes"]:
        raise RuntimeError("memory preflight failed")
    if not Path(environment["java"]["jvm_path"]).is_file():
        raise RuntimeError("pinned JVM is missing")
    jar = ROOT / environment["tetrad"]["jar"]
    if not jar.is_file() or sha256(jar) != environment["tetrad"]["sha256"]:
        raise RuntimeError("Tetrad jar drift")
    env_values = dotenv_values(ROOT / ".env")
    if not bool(env_values.get("OPENAI_API_KEY")):
        raise RuntimeError("OPENAI_API_KEY presence check failed")

    attestation = cfg["fresh_user_attestation"]
    if round(float(attestation["project_spend_limit_usd"]) - float(attestation["current_project_spend_usd"]), 2) != float(attestation["calculated_headroom_usd"]):
        raise RuntimeError("spend headroom arithmetic mismatch")
    captured = datetime.fromisoformat(attestation["attested_at_utc"])
    if captured.tzinfo is None:
        raise RuntimeError("attestation timestamp must be timezone-aware")
    freeze_time = datetime.fromisoformat(environment["captured_at_utc"])
    age_hours = abs((freeze_time.astimezone(timezone.utc) - captured.astimezone(timezone.utc)).total_seconds()) / 3600
    if age_hours > attestation["freshness_hours"]:
        raise RuntimeError("balance attestation was not fresh at preflight freeze")
    if cfg["semantic"]["model_snapshot"] not in attestation["allowed_models"]:
        raise RuntimeError("requested model is not attested as allowed")
    if cfg["rate_limits"]["runner_safe_rpm"] >= cfg["rate_limits"]["attested_project_rpm"]:
        raise RuntimeError("runner RPM must preserve safety headroom")
    if cfg["rate_limits"]["runner_safe_tpm"] >= cfg["rate_limits"]["attested_project_tpm"]:
        raise RuntimeError("runner TPM must preserve safety headroom")

    if any(cfg["authorization"][key] for key in (
        "pilot_execution", "materialize_pilot_scenes", "materialize_840_successor_scenes",
        "single_boss_execution", "bootstrap_boss_execution", "semantic_api_calls", "final_holdout_access",
    )):
        raise RuntimeError("preflight config unexpectedly grants execution")
    # Authorization/raw-root absence is a historical fact at preflight time.
    # Successor lifecycle stages may create them, so replay cannot depend on
    # their current filesystem existence.

    command = [sys.executable, str(ROOT / "scripts/run_p1_v3_comparison_runtime_cost_pilot.py"),
               "--config", str(CONFIG)]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"runner offline preflight failed: {result.stderr}")
    runner_preflight = json.loads(result.stdout)
    expected = {"pilot_identity_plans": 9, "registered_single_boss_fits": 9,
                "registered_bootstrap_fits": 270, "registered_semantic_calls": 180,
                "api_calls": 0, "scenes_materialized": 0, "execution_authorized": False}
    for key, value in expected.items():
        if runner_preflight.get(key) != value:
            raise RuntimeError(f"runner preflight mismatch: {key}")

    # The fail-closed --execute probe was performed and recorded at freeze.
    # Never repeat it after a successor live authorization exists.
    return dependencies, runner_preflight


def build() -> tuple[bytes, bytes, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    dependencies, runner_preflight = validate(cfg)
    attestation = cfg["fresh_user_attestation"]
    projection = json.loads((ROOT / cfg["parent"]["checkpoint_manifest"]).read_text(encoding="utf-8"))["cost_projection"]
    manifest = {
        "schema_version": "fourgraph.p1_v3_comparison_runtime_cost_pilot_live_preflight.v1",
        "task": cfg["task"],
        "status": "PASS_OFFLINE_EXECUTION_FORBIDDEN",
        "config": {"path": CONFIG.relative_to(ROOT).as_posix(), "sha256": sha256(CONFIG)},
        "runner": {"path": "scripts/run_p1_v3_comparison_runtime_cost_pilot.py",
                   "sha256": sha256(ROOT / "scripts/run_p1_v3_comparison_runtime_cost_pilot.py"),
                   "offline_result": runner_preflight},
        "pilot": {"ids": [row["pilot_id"] for row in cfg["pilot"]["exact_plans"]],
                  "scene_ids": [row["scene_id"] for row in cfg["pilot"]["exact_plans"]],
                  "identity_plans": cfg["pilot"]["exact_plans"], "materialized": False},
        "workload": cfg["workload"],
        "rate_limits": cfg["rate_limits"],
        "rate_card": cfg["rate_card"],
        "cost_projection": projection,
        "balance_attestation": {
            **attestation,
            "fresh_at_freeze": True,
            "headroom_to_projected_200_attempt_cost_ratio": round(
                attestation["calculated_headroom_usd"] / projection["projected_200_attempt_ceiling_usd"], 6
            ),
            "hard_limit_unknown_warning": attestation["hard_limit_enforced"] == "not_attested",
        },
        "environment": {"path": cfg["environment"]["snapshot"], "sha256": cfg["environment"]["snapshot_sha256"],
                        "capacity_passed": True, "api_key_present": True, "secret_values_captured": False},
        "cache_retry_policy": cfg["cache_retry_policy"],
        "dependencies": dependencies,
        "authorization": {
            "preflight_passed": True,
            "pilot_execution_authorized": False,
            "live_authorization_artifact_exists": False,
            "decision": "READY_FOR_SEPARATE_FINAL_GO_NO_GO_NOT_AUTHORIZED",
            "next_action": cfg["authorization"]["next_action"],
        },
        "evidence_boundary": {
            "pilot_scenes_materialized": 0, "scientific_scenes_materialized": 0,
            "single_boss_fits": 0, "bootstrap_boss_fits": 0, "semantic_api_calls": 0,
            "input_tokens": 0, "output_tokens": 0, "final_holdout_accessed": False,
        },
    }
    manifest_bytes = canonical(manifest)
    report = f"""# P1-v3 comparison runtime/cost pilot live preflight

## Verdict

`PASS_OFFLINE_EXECUTION_FORBIDDEN`. Runner và dependencies đã được hash-freeze; runner preflight trả đúng 9 pilot plans, 9 Single-BOSS fits, 270 pilot Bootstrap fits và 180 semantic calls. Thử `--execute` bị chặn trước khi tạo raw directory vì chưa có authorization artifact.

## Fresh platform attestation

- Project: `{attestation['project_name']}`
- Current spend: USD {attestation['current_project_spend_usd']:.2f}
- Project limit: USD {attestation['project_spend_limit_usd']:.2f}
- Headroom: USD {attestation['calculated_headroom_usd']:.2f}
- Reset dự kiến: {attestation['derived_reset_date']}
- Allowed model cần dùng: `{cfg['semantic']['model_snapshot']}` — có trong allowlist.
- Hard-limit/prepaid state: `not_attested`; được giữ thành warning, không tự suy đoán.

Project rate limits được pin ở 50,000 TPM và 20 RPM; runner dùng safety limits 45,000 TPM và 15 RPM. B/C dùng chung provider response; semantic-contract errors và invalid pairs không được retry.

## Cost planning

Observed-usage projection vẫn là USD {projection['projected_180_logical_calls_usd']:.6f} cho 180 calls và USD {projection['projected_200_attempt_ceiling_usd']:.6f} nếu dùng đủ 200 attempts. Headroom hiện tại lớn hơn projected attempt cost khoảng {manifest['balance_attestation']['headroom_to_projected_200_attempt_cost_ratio']:.2f} lần. Đây là planning estimate, không phải hard cap hoặc authorization.

## Boundary

Không có pilot/scientific scene nào được materialize; không BOSS/Bootstrap fit, không API call, không token/cost mới và không final-holdout access. Bước tiếp theo phải là một final GO/NO-GO và live authorization riêng.
""".encode("utf-8")
    audit = {
        "schema_version": "fourgraph.p1_v3_comparison_runtime_cost_pilot_live_preflight_audit.v1",
        "task": cfg["task"],
        "verdict": {
            "offline_preflight_passed": True,
            "runner_hash_frozen": True,
            "runner_execution_guard_passed": True,
            "fresh_balance_attestation_passed": True,
            "environment_capacity_passed": True,
            "model_allowlist_passed": True,
            "hard_limit_state_attested": False,
            "pilot_execution_authorized": False,
            "decision": "READY_FOR_SEPARATE_FINAL_GO_NO_GO_NOT_AUTHORIZED",
        },
        "counts": manifest["evidence_boundary"],
        "outputs": [
            {"path": cfg["outputs"]["preflight_manifest"], "sha256": hashlib.sha256(manifest_bytes).hexdigest().upper(), "bytes": len(manifest_bytes)},
            {"path": cfg["outputs"]["preflight_report"], "sha256": hashlib.sha256(report).hexdigest().upper(), "bytes": len(report)},
        ],
        "implementation": {"path": Path(__file__).resolve().relative_to(ROOT).as_posix(),
                           "sha256": sha256(Path(__file__).resolve())},
        "next_action": cfg["authorization"]["next_action"],
    }
    return manifest_bytes, canonical(audit), report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    manifest, audit, report = build()
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    outputs = ((ROOT / cfg["outputs"]["preflight_manifest"], manifest),
               (ROOT / cfg["outputs"]["preflight_audit"], audit),
               (ROOT / cfg["outputs"]["preflight_report"], report))
    if args.check:
        for path, body in outputs:
            if not path.exists() or path.read_bytes() != body:
                raise SystemExit(f"artifact mismatch: {path.relative_to(ROOT)}")
        print("comparison live runner/preflight reproduces byte-for-byte; execution remains forbidden")
        return 0
    for path, body in outputs:
        path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(body)
    print("comparison live runner and preflight frozen; no execution authorized")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
