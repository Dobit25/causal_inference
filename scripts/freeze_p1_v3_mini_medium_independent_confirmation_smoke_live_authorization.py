"""Freeze successor authorization for exactly twelve Mini-medium smoke calls."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import yaml
from dotenv import dotenv_values


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_mini_medium_independent_confirmation_smoke_live_authorization.yaml"
RUNNER = ROOT / "scripts/run_p1_v3_mini_medium_independent_confirmation_smoke.py"
BASE_RUNNER = ROOT / "scripts/run_p1_v3_mini_medium_independent_confirmation_semantic.py"
SCRIPT = Path(__file__).resolve()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def encoded(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def dep(path: Path) -> dict[str, Any]:
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": digest(path)}


def build() -> dict[Path, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    if cfg["status"] != "successor_live_authorization_checkpoint_requested":
        raise RuntimeError("successor authorization status drift")
    for key in ("preflight_freeze", "preflight_audit", "input_manifest", "smoke_manifest",
                "prior_denial", "fresh_attestation", "fresh_attestation_audit"):
        path = ROOT / cfg["parent"][key]
        if digest(path) != cfg["parent"][f"{key}_sha256"]:
            raise RuntimeError(f"parent drift: {key}")
    for key in ("prompt", "response_schema", "production_validator", "reference_validator"):
        path = ROOT / cfg["semantic_contract"][key]
        if digest(path) != cfg["semantic_contract"][f"{key}_sha256"]:
            raise RuntimeError(f"contract drift: {key}")
    prior = json.loads((ROOT / cfg["parent"]["prior_denial"]).read_text(encoding="utf-8"))
    attestation = json.loads((ROOT / cfg["parent"]["fresh_attestation"]).read_text(encoding="utf-8"))
    if prior["status"] != "DENY_PENDING_FRESH_SPEND_AND_LIMIT_ATTESTATION":
        raise RuntimeError("prior denial not preserved")
    if attestation["status"] != "FRESH_ATTESTATION_FROZEN" or not attestation["budget_gate"]["passes"]:
        raise RuntimeError("fresh attestation budget gate failed")
    inputs = rows(ROOT / cfg["parent"]["input_manifest"])
    smoke = rows(ROOT / cfg["parent"]["smoke_manifest"])
    if len(inputs) != 360 or len(smoke) != 12 or len({row["call_id"] for row in smoke}) != 12:
        raise RuntimeError("exact input/smoke cardinality drift")
    input_ids = {row["call_id"] for row in inputs}
    smoke_ids = [row["call_id"] for row in smoke]
    if not set(smoke_ids).issubset(input_ids):
        raise RuntimeError("smoke scope outside frozen inputs")
    if cfg["smoke_scope"]["exact_logical_calls"] != 12 or cfg["smoke_scope"]["provider_attempt_ceiling"] != 16:
        raise RuntimeError("smoke ceiling drift")
    if cfg["smoke_scope"]["remaining_348_calls_authorized"] is not False:
        raise RuntimeError("authorization exceeds smoke scope")
    if float(cfg["budget"]["attested_headroom_usd"]) < float(cfg["budget"]["smoke_internal_hard_stop_usd"]):
        raise RuntimeError("insufficient headroom")
    rate_path = ROOT / cfg["rate_card"]["path"]
    rate = json.loads(rate_path.read_text(encoding="utf-8"))
    if rate["rates"] != cfg["rate_card"]["rates_usd_per_million_tokens"]:
        raise RuntimeError("rate-card drift")
    config_sha, runner_sha = digest(CONFIG), digest(RUNNER)
    dependencies = [dep(path) for path in (
        CONFIG, RUNNER, BASE_RUNNER, rate_path, SCRIPT,
        *(ROOT / cfg["parent"][key] for key in ("preflight_freeze", "preflight_audit", "input_manifest",
          "smoke_manifest", "prior_denial", "fresh_attestation", "fresh_attestation_audit")),
        *(ROOT / cfg["semantic_contract"][key] for key in ("prompt", "response_schema", "production_validator",
          "reference_validator")),
    )]
    dependencies.sort(key=lambda row: row["path"])
    authorization = {
        "schema_version": "fourgraph.p1_v3_independent_confirmation_smoke_live_authorization.v1",
        "task": cfg["task"],
        "status": cfg["decision"]["status"],
        "semantic_smoke_authorized": True,
        "explicit_user_checkpoint_order_recorded": True,
        "execution_started": False,
        "automatic_execution": False,
        "authorized_logical_calls": 12,
        "provider_attempt_ceiling": 16,
        "model_snapshot": cfg["model"]["snapshot"],
        "reasoning_effort": cfg["model"]["reasoning_effort"],
        "max_output_tokens": cfg["model"]["max_output_tokens"],
        "smoke_call_ids": smoke_ids,
        "config_sha256": config_sha,
        "runner_sha256": runner_sha,
        "base_runner_sha256": digest(BASE_RUNNER),
        "input_manifest_sha256": cfg["parent"]["input_manifest_sha256"],
        "smoke_manifest_sha256": cfg["parent"]["smoke_manifest_sha256"],
        "response_schema_sha256": cfg["semantic_contract"]["response_schema_sha256"],
        "fresh_attestation_sha256": cfg["parent"]["fresh_attestation_sha256"],
        "budget": {
            "project_name": cfg["budget"]["attestation_project"],
            "attested_spend_usd": cfg["budget"]["current_project_spend_usd"],
            "hard_limit_usd": cfg["budget"]["hard_project_limit_usd"],
            "attested_headroom_usd": cfg["budget"]["attested_headroom_usd"],
            "projected_smoke_cost_usd": cfg["budget"]["projected_12_smoke_cost_usd"],
            "internal_smoke_hard_stop_usd": cfg["budget"]["smoke_internal_hard_stop_usd"],
            "attestation_expires_at": cfg["budget"]["attestation_expires_at"],
        },
        "rate_card": {"path": cfg["rate_card"]["path"], "sha256": digest(rate_path), "rates": rate["rates"]},
        "oracle_scoring_access": False,
        "threshold_selection": False,
        "existing_p1_holdout_access": False,
        "nano_comparator_authorized": False,
        "remaining_348_calls_authorized": False,
        "automatic_full_run_authorized": False,
        "dependencies": dependencies,
        "next_action": cfg["decision"]["next_action"],
    }
    auth_body = encoded(authorization)
    audit = {
        "schema_version": "fourgraph.p1_v3_independent_confirmation_smoke_live_authorization_audit.v1",
        "task": cfg["task"],
        "status": "PASS_LIVE_AUTHORIZATION_CHECKPOINT",
        "decision": cfg["decision"]["status"],
        "checks": {
            "prior_denial_preserved": True,
            "fresh_attestation_hash_pinned": True,
            "hard_limit_and_headroom_gate_passed": True,
            "exact_12_smoke_ids_authorized": True,
            "provider_attempt_ceiling_16": True,
            "runner_config_contract_hashes_pinned": True,
            "openai_api_key_present": bool(dotenv_values(ROOT / ".env").get("OPENAI_API_KEY")),
            "secret_value_captured": False,
            "execution_started": False,
            "automatic_execution_false": True,
            "remaining_348_calls_blocked": True,
            "nano_comparator_blocked": True,
            "oracle_and_holdout_embargo_preserved": True,
        },
        "scope": {"logical_calls": 12, "provider_attempt_ceiling": 16,
                  "safe_rpm": cfg["smoke_scope"]["safe_limits"]["requests_per_minute"],
                  "safe_tpm": cfg["smoke_scope"]["safe_limits"]["tokens_per_minute"]},
        "budget": authorization["budget"],
        "hashes": {"config": config_sha, "runner": runner_sha,
                   "authorization": hashlib.sha256(auth_body).hexdigest().upper(),
                   "attestation": cfg["parent"]["fresh_attestation_sha256"],
                   "inputs": cfg["parent"]["input_manifest_sha256"],
                   "smoke": cfg["parent"]["smoke_manifest_sha256"]},
        "evidence_boundary": cfg["evidence_boundary"],
        "next_action": cfg["decision"]["next_action"],
    }
    report = "\n".join([
        "# Mini-medium independent-confirmation smoke authorization", "",
        "Fresh attestation `$5.87 / $18.00` (hard limit; headroom `$12.13`) đã qua budget gate.", "",
        "## Phạm vi được cấp quyền", "",
        "- Đúng 12 frozen smoke call IDs; tối đa 16 provider attempts.",
        "- GPT-5.4 Mini snapshot, reasoning medium, output cap 8.192; 4 RPM / 45k TPM.",
        "- Projected cost `$0.047274`; internal smoke stop `$0.10`.", "",
        "Checkpoint chỉ cấp quyền; chưa gọi API. Full 348 calls còn lại, Nano comparator, Oracle scoring, threshold selection và holdout access vẫn bị khóa.", "",
        "Bước kế tiếp cần một execution order riêng: `P1_V3_MINI_MEDIUM_INDEPENDENT_CONFIRMATION_SMOKE_EXECUTION`.", "",
    ]).encode("utf-8")
    return {
        ROOT / cfg["outputs"]["authorization"]: auth_body,
        ROOT / cfg["outputs"]["audit"]: encoded(audit),
        ROOT / cfg["outputs"]["report"]: report,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generated = build()
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("successor smoke authorization reproduces byte-for-byte; authorized calls=12; API calls=0")
        return 0
    for path, body in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    print(json.dumps(json.loads((ROOT / yaml.safe_load(CONFIG.read_text(encoding='utf-8'))["outputs"]["audit"]).read_text(encoding="utf-8")), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
