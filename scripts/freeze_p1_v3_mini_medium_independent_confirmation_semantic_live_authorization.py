"""Freeze the fail-closed semantic live-authorization checkpoint offline."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml
from dotenv import dotenv_values


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_mini_medium_independent_confirmation_semantic_live_authorization.yaml"
RUNNER = ROOT / "scripts/run_p1_v3_mini_medium_independent_confirmation_semantic.py"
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
    if cfg["status"] != "offline_authorization_checkpoint_requested":
        raise RuntimeError("authorization checkpoint status drift")
    for key in ("preflight_freeze", "preflight_audit", "input_manifest", "smoke_manifest"):
        path = ROOT / cfg["parent"][key]
        if digest(path) != cfg["parent"][f"{key}_sha256"]:
            raise RuntimeError(f"parent drift: {key}")
    for key in ("prompt", "response_schema", "production_validator", "reference_validator"):
        path = ROOT / cfg["semantic_contract"][key]
        if digest(path) != cfg["semantic_contract"][f"{key}_sha256"]:
            raise RuntimeError(f"contract drift: {key}")
    rate_path = ROOT / cfg["rate_card"]["path"]
    rate = json.loads(rate_path.read_text(encoding="utf-8"))
    if rate["rates"] != cfg["rate_card"]["rates_usd_per_million_tokens"]:
        raise RuntimeError("rate-card drift")
    inputs = rows(ROOT / cfg["parent"]["input_manifest"])
    smoke = rows(ROOT / cfg["parent"]["smoke_manifest"])
    if len(inputs) != 360 or len(smoke) != 12:
        raise RuntimeError("input/smoke cardinality drift")
    input_ids = {row["call_id"] for row in inputs}
    smoke_ids = [row["call_id"] for row in smoke]
    if len(set(smoke_ids)) != 12 or not set(smoke_ids).issubset(input_ids):
        raise RuntimeError("smoke identity drift")
    if cfg["model"]["snapshot"] != "gpt-5.4-mini-2026-03-17" or cfg["model"]["reasoning_effort"] != "medium":
        raise RuntimeError("primary model drift")
    if cfg["smoke_scope"]["exact_logical_calls"] != 12 or cfg["smoke_scope"]["provider_attempt_ceiling"] != 16:
        raise RuntimeError("smoke ceiling drift")
    if cfg["budget"]["attestation_fresh_at_checkpoint"] is not False:
        raise RuntimeError("stale attestation must fail closed")
    key_present = bool(dotenv_values(ROOT / ".env").get("OPENAI_API_KEY"))
    config_sha, runner_sha = digest(CONFIG), digest(RUNNER)
    dependencies = [
        dep(path) for path in (
            CONFIG, RUNNER, rate_path,
            ROOT / cfg["parent"]["preflight_freeze"], ROOT / cfg["parent"]["preflight_audit"],
            ROOT / cfg["parent"]["input_manifest"], ROOT / cfg["parent"]["smoke_manifest"],
            ROOT / cfg["semantic_contract"]["prompt"], ROOT / cfg["semantic_contract"]["response_schema"],
            ROOT / cfg["semantic_contract"]["production_validator"],
            ROOT / cfg["semantic_contract"]["reference_validator"], SCRIPT,
        )
    ]
    dependencies.sort(key=lambda row: row["path"])
    authorization = {
        "schema_version": "fourgraph.p1_v3_independent_confirmation_semantic_live_authorization.v1",
        "task": cfg["task"],
        "status": "DENY_PENDING_FRESH_SPEND_AND_LIMIT_ATTESTATION",
        "semantic_smoke_authorized": False,
        "explicit_user_checkpoint_order_recorded": True,
        "execution_started": False,
        "automatic_execution": False,
        "authorized_logical_calls": 0,
        "registered_future_smoke_logical_calls": 12,
        "provider_attempt_ceiling": 0,
        "registered_future_provider_attempt_ceiling": 16,
        "model_snapshot": cfg["model"]["snapshot"],
        "reasoning_effort": cfg["model"]["reasoning_effort"],
        "max_output_tokens": cfg["model"]["max_output_tokens"],
        "smoke_call_ids": smoke_ids,
        "config_sha256": config_sha,
        "runner_sha256": runner_sha,
        "input_manifest_sha256": cfg["parent"]["input_manifest_sha256"],
        "smoke_manifest_sha256": cfg["parent"]["smoke_manifest_sha256"],
        "response_schema_sha256": cfg["semantic_contract"]["response_schema_sha256"],
        "rate_card": {"path": cfg["rate_card"]["path"], "sha256": digest(rate_path),
                      "source": cfg["rate_card"]["source_url"], "rates": rate["rates"]},
        "budget": {"projected_smoke_cost_usd": cfg["budget"]["projected_12_smoke_cost_usd"],
                   "internal_smoke_hard_stop_usd": cfg["budget"]["smoke_internal_hard_stop_usd"],
                   "latest_known_spend_usd": cfg["budget"]["latest_known_project_spend_usd"],
                   "latest_known_limit_usd": cfg["budget"]["latest_known_project_limit_usd"],
                   "latest_known_attested_at_utc": cfg["budget"]["latest_known_attested_at_utc"],
                   "attestation_fresh": False,
                   "fresh_attestation_required": True},
        "oracle_scoring_access": False,
        "threshold_selection": False,
        "existing_p1_holdout_access": False,
        "nano_comparator_authorized": False,
        "automatic_full_run_authorized": False,
        "dependencies": dependencies,
        "next_action": cfg["decision"]["next_action_if_stale"],
    }
    auth_body = encoded(authorization)
    audit = {
        "schema_version": "fourgraph.p1_v3_independent_confirmation_semantic_live_authorization_audit.v1",
        "task": cfg["task"],
        "status": "PASS_CHECKPOINT_FAIL_CLOSED",
        "decision": "DENY_PENDING_FRESH_SPEND_AND_LIMIT_ATTESTATION",
        "checks": {"exact_360_inputs_pinned": True, "exact_12_smoke_ids_pinned": True,
                   "mini_medium_snapshot_and_parameters_pinned": True,
                   "prompt_schema_validators_pinned": True, "runner_and_cache_policy_pinned": True,
                   "official_standard_rate_card_pinned": True, "openai_api_key_present": key_present,
                   "secret_value_captured": False, "budget_attestation_fresh": False,
                   "live_execution_remains_blocked": True, "oracle_embargo_preserved": True,
                   "full_360_run_not_authorized": True, "nano_comparator_not_authorized": True},
        "registered_scope": {"future_smoke_calls": 12, "future_attempt_ceiling": 16,
                             "safe_rpm": cfg["smoke_scope"]["safe_limits"]["requests_per_minute"],
                             "safe_tpm": cfg["smoke_scope"]["safe_limits"]["tokens_per_minute"],
                             "projected_smoke_cost_usd": cfg["budget"]["projected_12_smoke_cost_usd"],
                             "smoke_internal_hard_stop_usd": cfg["budget"]["smoke_internal_hard_stop_usd"]},
        "evidence_boundary": cfg["evidence_boundary"],
        "hashes": {"config": config_sha, "runner": runner_sha, "authorization": hashlib.sha256(auth_body).hexdigest().upper(),
                   "rate_card": digest(rate_path), "inputs": cfg["parent"]["input_manifest_sha256"],
                   "smoke": cfg["parent"]["smoke_manifest_sha256"]},
        "next_action": cfg["decision"]["next_action_if_stale"],
    }
    audit_body = encoded(audit)
    report = "\n".join([
        "# P1-v3 — Mini-medium independent-confirmation semantic live authorization", "",
        "Checkpoint đã pin runner, exact 360 inputs, 12 smoke IDs, Mini-medium/medium, prompt/schema/validators, cache/retry/rate-limit và official Standard rate card.", "",
        "## Quyết định", "",
        "`DENY_PENDING_FRESH_SPEND_AND_LIMIT_ATTESTATION`", "",
        "API key tồn tại nhưng giá trị không được ghi hoặc hiển thị. Attestation gần nhất `$5.68 / $15.00` đã quá 24 giờ, vì vậy checkpoint không cấp live permission.", "",
        f"- Registered smoke: 12 calls, tối đa 16 attempts.",
        f"- Projected smoke cost: ${cfg['budget']['projected_12_smoke_cost_usd']:.6f}; internal stop: ${cfg['budget']['smoke_internal_hard_stop_usd']:.2f}.",
        "- Full 360 calls, Nano comparator, Oracle scoring, threshold selection và holdout access đều chưa được phép.", "",
        "Bước kế tiếp là cung cấp current project spend và spend limit mới từ Platform; không gửi API key.", "",
    ]).encode("utf-8")
    return {
        ROOT / cfg["outputs"]["authorization"]: auth_body,
        ROOT / cfg["outputs"]["audit"]: audit_body,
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
        print("semantic live-authorization checkpoint reproduces byte-for-byte; API calls=0; authorization=DENY")
        return 0
    for path, body in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    print(json.dumps(json.loads((ROOT / yaml.safe_load(CONFIG.read_text(encoding='utf-8'))["outputs"]["audit"]).read_text(encoding="utf-8")), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
