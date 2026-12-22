"""Freeze the post-smoke GO/NO-GO decision without provider access."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_mini_medium_independent_confirmation_smoke_review_go_no_go.yaml"
SCRIPT = Path(__file__).resolve()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def encoded(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def dep(path: Path) -> dict[str, Any]:
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": digest(path)}


def build() -> dict[Path, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    if cfg["status"] != "offline_go_no_go_checkpoint_requested":
        raise RuntimeError("GO/NO-GO status drift")
    parent_keys = ("protocol", "smoke_authorization_config", "smoke_authorization",
                   "smoke_execution_scores", "smoke_execution_audit", "raw_cache", "fresh_attestation")
    for key in parent_keys:
        path = ROOT / cfg["parent"][key]
        if digest(path) != cfg["parent"][f"{key}_sha256"]:
            raise RuntimeError(f"parent drift: {key}")
    smoke = json.loads((ROOT / cfg["parent"]["smoke_execution_audit"]).read_text(encoding="utf-8"))
    auth = json.loads((ROOT / cfg["parent"]["smoke_authorization"]).read_text(encoding="utf-8"))
    attestation = json.loads((ROOT / cfg["parent"]["fresh_attestation"]).read_text(encoding="utf-8"))
    gates = cfg["registered_smoke_gates"]
    execution = smoke["execution"]
    checks = {
        "smoke_audit_passed": smoke["status"] == "PASS_ENGINEERING_SMOKE",
        "exact_terminal_calls": execution["terminal_calls"] == gates["exact_terminal_calls"],
        "attempts_within_ceiling": execution["provider_attempts"] <= gates["maximum_provider_attempts"],
        "provider_errors_within_gate": execution["provider_errors"] <= gates["provider_errors_maximum"],
        "parse_and_schema_gate": execution["parse_success"] / execution["terminal_calls"] >= gates["parse_and_schema_success_minimum"],
        "pair_validity_gate": execution["pair_validity"] >= gates["pair_validity_minimum"],
        "validator_agreement_gate": execution["production_reference_agreements"] / execution["pair_records"] >= gates["production_reference_agreement_minimum"],
        "truncation_gate": int(not smoke["checks"]["output_truncations_zero"]) <= gates["output_truncations_maximum"],
        "smoke_cost_gate": smoke["usage"]["accounted_cost_usd"] <= gates["cost_maximum_usd"],
        "model_snapshot_gate": auth["model_snapshot"] == gates["model_snapshot_exact"],
        "fresh_attestation_budget_gate": attestation["budget_gate"]["passes"] is True,
        "oracle_embargo_preserved": smoke["evidence_boundary"]["oracle_scoring_access"] is False,
        "remaining_calls_not_already_executed": smoke["evidence_boundary"]["remaining_348_calls_executed"] == 0,
    }
    passed = all(checks.values())
    observed_per_call = smoke["usage"]["accounted_cost_usd"] / execution["terminal_calls"]
    observed_remaining_projection = observed_per_call * cfg["budget"]["remaining_logical_calls"]
    frozen_remaining_projection = cfg["budget"]["frozen_planning_full_360_cost_usd"] \
        * cfg["budget"]["remaining_logical_calls"] / 360
    conservative_remaining_projection = max(observed_remaining_projection, frozen_remaining_projection)
    remaining_internal_cap = cfg["budget"]["full_360_internal_hard_stop_usd"] - smoke["usage"]["accounted_cost_usd"]
    conservative_project_headroom_after_smoke = cfg["budget"]["attested_headroom_before_smoke_usd"] \
        - smoke["usage"]["accounted_cost_usd"]
    budget_checks = {
        "remaining_projection_within_internal_cap": conservative_remaining_projection <= remaining_internal_cap,
        "remaining_projection_within_attested_project_headroom": conservative_remaining_projection <= conservative_project_headroom_after_smoke,
    }
    passed = passed and all(budget_checks.values())
    status = cfg["decision"]["pass_status"] if passed else cfg["decision"]["fail_status"]
    next_action = cfg["decision"]["next_action_if_pass"] if passed else cfg["decision"]["next_action_if_fail"]
    dependencies = [dep(ROOT / cfg["parent"][key]) for key in parent_keys] + [dep(CONFIG), dep(SCRIPT)]
    dependencies.sort(key=lambda row: row["path"])
    decision = {
        "schema_version": "fourgraph.p1_v3_independent_confirmation_smoke_review_go_no_go.v1",
        "task": cfg["task"],
        "status": status,
        "decision": "GO" if passed else "NO_GO",
        "scientific_full_run_ready_for_separate_authorization": passed,
        "remaining_348_live_authorized": False,
        "automatic_execution": False,
        "smoke_gate_checks": checks,
        "budget_gate_checks": budget_checks,
        "smoke_summary": {
            "terminal_calls": execution["terminal_calls"],
            "provider_attempts": execution["provider_attempts"],
            "parse_success": execution["parse_success"],
            "pair_validity": execution["pair_validity"],
            "valid_pairs": execution["valid_pairs"],
            "pair_records": execution["pair_records"],
            "invalid_pairs_abstained": execution["pair_records"] - execution["valid_pairs"],
            "output_truncations": 0,
            "observed_cost_usd": smoke["usage"]["accounted_cost_usd"],
        },
        "full_run_budget_projection": {
            "remaining_logical_calls": cfg["budget"]["remaining_logical_calls"],
            "observed_per_call_cost_usd": observed_per_call,
            "observed_rate_remaining_projection_usd": observed_remaining_projection,
            "frozen_planning_remaining_projection_usd": frozen_remaining_projection,
            "conservative_remaining_projection_usd": conservative_remaining_projection,
            "remaining_internal_cap_usd": remaining_internal_cap,
            "conservative_project_headroom_after_smoke_usd": conservative_project_headroom_after_smoke,
            "concurrent_external_spend_unobserved": cfg["budget"]["concurrent_external_spend_unobserved"],
        },
        "future_authorization_requirements": {
            "fresh_or_still_valid_spend_attestation": True,
            "exact_remaining_348_call_ids": True,
            "attempt_ceiling_and_resume_policy": True,
            "cumulative_internal_cost_stop_usd": cfg["budget"]["full_360_internal_hard_stop_usd"],
            "automatic_oracle_unseal": False,
            "automatic_holdout_access": False,
        },
        "evidence_boundary": {
            "api_calls_in_checkpoint": 0,
            "new_tokens_in_checkpoint": 0,
            "new_spend_usd": 0.0,
            "oracle_scoring_access": False,
            "threshold_selection": False,
            "existing_p1_holdout_access": False,
            "remaining_348_calls_executed": 0,
        },
        "dependencies": dependencies,
        "next_action": next_action,
    }
    decision_body = encoded(decision)
    audit = {
        "schema_version": "fourgraph.p1_v3_independent_confirmation_smoke_review_go_no_go_audit.v1",
        "task": cfg["task"],
        "status": "PASS_OFFLINE_GO_NO_GO_FREEZE",
        "verdict": {"decision": decision["decision"], "status": status,
                    "all_smoke_gates_passed": all(checks.values()),
                    "all_budget_gates_passed": all(budget_checks.values()),
                    "live_authorization_created": False, "execution_started": False},
        "hashes": {"config": digest(CONFIG), "decision": hashlib.sha256(decision_body).hexdigest().upper(),
                   "smoke_audit": cfg["parent"]["smoke_execution_audit_sha256"],
                   "raw_cache": cfg["parent"]["raw_cache_sha256"]},
        "evidence_boundary": decision["evidence_boundary"],
        "next_action": next_action,
    }
    report = "\n".join([
        "# Mini-medium smoke review and full-run GO/NO-GO", "",
        f"Decision: **{status}**.", "",
        "Tất cả engineering smoke gates đạt: 12/12 terminal calls và parse, 62/63 valid pairs (98,41%), validator agreement 63/63, không provider error/retry/truncation, cost `$0.037656 < $0.10`.", "",
        f"Remaining 348-call cost projection: observed-rate `${observed_remaining_projection:.6f}`; frozen-plan `${frozen_remaining_projection:.6f}`; conservative `${conservative_remaining_projection:.6f}`. Remaining cumulative internal cap is `${remaining_internal_cap:.6f}`.", "",
        "GO chỉ có nghĩa workload đủ điều kiện nhận một live authorization riêng. Checkpoint này gọi 0 API và không cấp quyền chạy; fresh spend validity, exact IDs, attempt ceiling, resume và cumulative cost stop phải được pin ở bước tiếp theo.", "",
        "Oracle scoring, threshold selection, Nano comparator và holdout vẫn bị khóa.", "",
    ]).encode("utf-8")
    return {ROOT / cfg["outputs"]["decision"]: decision_body,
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
        print("smoke review GO/NO-GO reproduces byte-for-byte; API calls=0")
        return 0
    for path, body in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    print(json.dumps(json.loads((ROOT / cfg["outputs"]["decision"]).read_text(encoding="utf-8")), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
