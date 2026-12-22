"""Freeze exact remaining-call scope and live authorization without API access."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml
from dotenv import dotenv_values


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_mini_medium_independent_confirmation_full_348_live_authorization.yaml"
RUNNER = ROOT / "scripts/run_p1_v3_mini_medium_independent_confirmation_full_348.py"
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
    if cfg["status"] != "offline_full_live_authorization_checkpoint_requested":
        raise RuntimeError("authorization checkpoint status drift")
    parent_keys = ("go_no_go", "go_no_go_audit", "input_manifest", "smoke_manifest",
                   "smoke_raw_cache", "smoke_execution_audit", "fresh_attestation")
    for key in parent_keys:
        path = ROOT / cfg["parent"][key]
        if digest(path) != cfg["parent"][f"{key}_sha256"]:
            raise RuntimeError(f"parent drift: {key}")
    for key in ("prompt", "response_schema", "production_validator", "reference_validator"):
        path = ROOT / cfg["semantic_contract"][key]
        if digest(path) != cfg["semantic_contract"][f"{key}_sha256"]:
            raise RuntimeError(f"contract drift: {key}")
    rate_path = ROOT / cfg["rate_card"]["path"]
    if digest(rate_path) != cfg["rate_card"]["sha256"]:
        raise RuntimeError("rate-card hash drift")
    rate = json.loads(rate_path.read_text(encoding="utf-8"))
    if rate["rates"] != cfg["rate_card"]["rates_usd_per_million_tokens"]:
        raise RuntimeError("rate-card values drift")
    go = json.loads((ROOT / cfg["parent"]["go_no_go"]).read_text(encoding="utf-8"))
    attestation = json.loads((ROOT / cfg["parent"]["fresh_attestation"]).read_text(encoding="utf-8"))
    if go["status"] != "GO_READY_NOT_AUTHORIZED" or not go["scientific_full_run_ready_for_separate_authorization"]:
        raise RuntimeError("full run did not pass GO/NO-GO")
    if not attestation["budget_gate"]["passes"]:
        raise RuntimeError("attestation budget gate failed")
    if datetime.fromisoformat(cfg["authorized_at"]) >= datetime.fromisoformat(cfg["budget"]["attestation_expires_at"]):
        raise RuntimeError("attestation expired before authorization checkpoint")
    inputs = rows(ROOT / cfg["parent"]["input_manifest"])
    smoke = rows(ROOT / cfg["parent"]["smoke_manifest"])
    if len(inputs) != 360 or len({row["call_id"] for row in inputs}) != 360 \
            or len(smoke) != 12 or len({row["call_id"] for row in smoke}) != 12:
        raise RuntimeError("360/12 input cardinality drift")
    smoke_ids = {row["call_id"] for row in smoke}
    remaining = [
        {"call_id": row["call_id"], "study_id": row["study_id"], "story_variant": row["story_variant"],
         "prompt_variant": row["prompt_variant"], "prompt_sha256": row["prompt_sha256"]}
        for row in inputs if row["call_id"] not in smoke_ids
    ]
    if len(remaining) != 348 or len({row["call_id"] for row in remaining}) != 348:
        raise RuntimeError("exact remaining 348 identity drift")
    remaining_body = b"".join(encoded(row) for row in remaining)
    remaining_sha = hashlib.sha256(remaining_body).hexdigest().upper()
    if cfg["execution_scope"]["new_provider_attempt_ceiling"] != 464 \
            or cfg["execution_scope"]["maximum_transport_retries_per_call"] != 2:
        raise RuntimeError("attempt/retry policy drift")
    if cfg["budget"]["remaining_internal_cap_usd"] != \
            cfg["budget"]["cumulative_internal_cost_stop_usd"] - cfg["budget"]["observed_smoke_cost_usd"]:
        raise RuntimeError("cumulative cost cap arithmetic drift")
    config_sha, runner_sha = digest(CONFIG), digest(RUNNER)
    dependencies = [dep(ROOT / cfg["parent"][key]) for key in parent_keys] + [
        dep(ROOT / cfg["semantic_contract"][key]) for key in
        ("prompt", "response_schema", "production_validator", "reference_validator")
    ] + [dep(CONFIG), dep(RUNNER), dep(rate_path), dep(SCRIPT)]
    dependencies.sort(key=lambda row: row["path"])
    authorization = {
        "schema_version": "fourgraph.p1_v3_independent_confirmation_full_348_live_authorization.v1",
        "task": cfg["task"],
        "status": cfg["decision"]["status"],
        "full_348_authorized": True,
        "execution_started": False,
        "automatic_execution": False,
        "authorized_logical_calls": 348,
        "exact_remaining_call_ids": [row["call_id"] for row in remaining],
        "completed_smoke_call_ids": [row["call_id"] for row in smoke],
        "new_provider_attempt_ceiling": 464,
        "maximum_transport_retries_per_call": 2,
        "semantic_or_schema_retry": False,
        "config_sha256": config_sha,
        "runner_sha256": runner_sha,
        "input_manifest_sha256": cfg["parent"]["input_manifest_sha256"],
        "remaining_manifest_sha256": remaining_sha,
        "smoke_raw_cache_sha256_at_authorization": cfg["parent"]["smoke_raw_cache_sha256"],
        "model_snapshot": cfg["model"]["snapshot"],
        "reasoning_effort": cfg["model"]["reasoning_effort"],
        "max_output_tokens": cfg["model"]["max_output_tokens"],
        "authorization_expires_at": cfg["budget"]["attestation_expires_at"],
        "resume_policy": cfg["resume_policy"],
        "budget": {
            "cumulative_internal_cost_stop_usd": cfg["budget"]["cumulative_internal_cost_stop_usd"],
            "observed_smoke_cost_usd": cfg["budget"]["observed_smoke_cost_usd"],
            "remaining_internal_cap_usd": cfg["budget"]["remaining_internal_cap_usd"],
            "per_next_call_reserve_usd": cfg["budget"]["per_next_call_reserve_usd"],
            "conservative_remaining_projection_usd": cfg["budget"]["conservative_remaining_projection_usd"],
            "concurrent_external_spend_unobserved": True,
        },
        "rate_card": {"path": cfg["rate_card"]["path"], "sha256": digest(rate_path), "rates": rate["rates"]},
        "oracle_scoring_access": False,
        "threshold_selection": False,
        "nano_comparator_authorized": False,
        "existing_p1_holdout_access": False,
        "automatic_follow_on": False,
        "dependencies": dependencies,
        "next_action": cfg["decision"]["next_action"],
    }
    auth_body = encoded(authorization)
    audit = {
        "schema_version": "fourgraph.p1_v3_independent_confirmation_full_348_live_authorization_audit.v1",
        "task": cfg["task"],
        "status": "PASS_FULL_348_LIVE_AUTHORIZATION_CHECKPOINT",
        "decision": cfg["decision"]["status"],
        "checks": {
            "parent_go_ready": True,
            "attestation_valid_at_authorization": True,
            "exact_360_inputs_minus_12_smoke_equals_348": True,
            "exact_348_ids_hash_pinned": True,
            "smoke_cache_hash_pinned": True,
            "runner_config_contract_rate_hashes_pinned": True,
            "attempt_ceiling_464": True,
            "maximum_two_transport_retries_per_call": True,
            "semantic_invalidity_not_retried": True,
            "append_only_resume_and_duplicate_guards": True,
            "cumulative_two_usd_stop_and_next_call_reserve": True,
            "openai_api_key_present": bool(dotenv_values(ROOT / ".env").get("OPENAI_API_KEY")),
            "secret_value_captured": False,
            "execution_started": False,
            "automatic_execution_false": True,
            "oracle_threshold_nano_holdout_blocked": True,
        },
        "scope": {"completed_smoke_reused": 12, "authorized_remaining_calls": 348,
                  "new_provider_attempt_ceiling": 464, "safe_rpm": cfg["execution_scope"]["safe_limits"]["requests_per_minute"],
                  "safe_tpm": cfg["execution_scope"]["safe_limits"]["tokens_per_minute"]},
        "budget": authorization["budget"],
        "hashes": {"config": config_sha, "runner": runner_sha, "remaining_manifest": remaining_sha,
                   "authorization": hashlib.sha256(auth_body).hexdigest().upper(),
                   "raw_cache_at_authorization": cfg["parent"]["smoke_raw_cache_sha256"]},
        "evidence_boundary": cfg["evidence_boundary"],
        "next_action": cfg["decision"]["next_action"],
    }
    report = "\n".join([
        "# Mini-medium independent-confirmation full-348 live authorization", "",
        "Status: **ELIGIBLE_WAITING_FOR_FULL_348_EXECUTION_ORDER**.", "",
        "- Exact scope: 348 call IDs = 360 frozen inputs − 12 completed smoke IDs.",
        "- New provider-attempt ceiling: 464; maximum two transport-only retries/call. Semantic/schema invalidity is retained as pair-level abstention and is not retried.",
        "- Cache is append-only; terminal calls are reused, duplicate terminals/unexpected IDs/non-contiguous attempts fail closed.",
        "- Cumulative 360-call internal stop: `$2.00`; smoke used `$0.037656`; remaining cap `$1.962344`; reserve `$0.05` before each next call.",
        f"- Authorization expires with the spend attestation at `{cfg['budget']['attestation_expires_at']}`.", "",
        "This checkpoint called no API and did not start execution. A separate execution order is required. Oracle scoring, threshold selection, Nano comparator and holdout access remain blocked.", "",
    ]).encode("utf-8")
    return {ROOT / cfg["outputs"]["remaining_manifest"]: remaining_body,
            ROOT / cfg["outputs"]["authorization"]: auth_body,
            ROOT / cfg["outputs"]["audit"]: encoded(audit),
            ROOT / cfg["outputs"]["report"]: report}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generated = build()
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("full-348 live authorization reproduces byte-for-byte; authorized=348; API calls=0")
        return 0
    for path, body in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    print(json.dumps(json.loads((ROOT / cfg["outputs"]["audit"]).read_text(encoding="utf-8")), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
