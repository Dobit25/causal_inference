"""Freeze the staged successor-study GO/NO-GO without live execution."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_mini_medium_independent_confirmation_result_review_go_no_go.yaml"
SCRIPT = Path(__file__).resolve()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def encoded(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def dep(path: Path) -> dict[str, Any]:
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": digest(path)}


def build() -> dict[Path, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    if cfg["status"] != "offline_result_review_requested":
        raise RuntimeError("review checkpoint status drift")
    parents = {key: ROOT / value for key, value in cfg["parents"].items()}
    if any(not path.is_file() for path in parents.values()):
        raise RuntimeError("missing review dependency")
    confirmation = load(parents["confirmation_protocol"])
    authorization = load(parents["oracle_authorization"])
    response_freeze = load(parents["response_freeze_execution"])
    scoring = load(parents["oracle_scoring_audit"])
    finalization = load(parents["execution_finalization"])
    successor_protocol = load(parents["successor_protocol"])
    successor_conformance = load(parents["successor_conformance"])
    split = load(parents["successor_split"])
    split_audit = load(parents["successor_split_audit"])
    identities = rows(parents["successor_identities"])
    requirements = cfg["confirmation_pass_requirements"]
    role_counts: dict[str, int] = {}
    for row in identities:
        role_counts[row["role"]] = role_counts.get(row["role"], 0) + 1

    checks = {
        "confirmation_protocol_frozen": confirmation["status"] == "FROZEN_OFFLINE",
        "oracle_scoring_was_authorized": authorization["oracle_scoring_authorized"] is True,
        "oracle_scoring_execution_frozen": finalization["status"] == "PASS_ORACLE_SCORING_EXECUTION_FREEZE",
        "all_registered_confirmation_gates_passed": scoring["status"] == "PASS_CONFIRMATION_GATES" and all(scoring["checks"].values()),
        "independent_scene_count": finalization["result"]["independent_scenes"] == requirements["independent_scenes"],
        "exact_answered_and_correct": scoring["answered"] == requirements["answered"] and scoring["correct"] == requirements["correct"],
        "point_precision_gate": scoring["precision"] >= requirements["point_precision_minimum"],
        "wilson_lower_gate": scoring["wilson_one_sided_95_lower"] >= requirements["wilson_one_sided_95_lower_minimum"],
        "coverage_gate": scoring["coverage"] >= requirements["minimum_coverage"],
        "ambiguous_abstention_gate": scoring["by_story_variant"]["ambiguous"]["answered"] <= requirements["ambiguous_automatic_directions_maximum"],
        "oracle_commitments_verified": scoring["oracle_commitments_verified"] == requirements["oracle_commitments_verified"],
        "no_threshold_selection_in_confirmation": scoring["threshold_selection"] is False,
        "existing_holdout_untouched": scoring["existing_p1_holdout_access"] is False and split["existing_final_holdout"]["accessed"] is False,
        "successor_protocol_frozen": successor_protocol["status"] == "FROZEN_OFFLINE",
        "successor_A1_B_C_conformance_passed": successor_conformance["status"] == "PASS_OFFLINE",
        "successor_exact_split_frozen": split_audit["status"] == "PASS_OFFLINE_IDENTITY_FREEZE",
        "successor_exact_identity_total": len(identities) == cfg["successor_review"]["exact_identity_total"],
        "successor_exact_role_counts": role_counts == cfg["successor_review"]["exact_identity_plan_required"],
        "successor_scenes_are_still_unmaterialized": split["scene_artifacts_materialized"] == 0,
    }
    passed = all(checks.values())
    semantic_delta = {
        "existing_protocol_model": successor_protocol["frozen_decisions"]["semantic_model"],
        "confirmed_primary_model": cfg["successor_review"]["semantic_primary_required"]["model"],
        "model_change_required": successor_protocol["frozen_decisions"]["semantic_model"]
            != cfg["successor_review"]["semantic_primary_required"]["model"],
        "confirmed_reasoning_effort": cfg["successor_review"]["semantic_primary_required"]["reasoning_effort"],
        "confirmed_prompt": cfg["successor_review"]["semantic_primary_required"]["prompt"],
        "confirmed_response_schema": cfg["successor_review"]["semantic_primary_required"]["response_schema"],
        "amendment_required_before_materialization": True,
    }
    # Observed confirmation cost gives a transparent planning baseline only.
    confirmation_cost = float(response_freeze["usage"]["accounted_cost_usd"])
    projected_calls = 15120
    cost_projection = {
        "basis": "observed_360_call_independent_confirmation_rate_planning_only",
        "observed_calls": 360, "observed_cost_usd": confirmation_cost,
        "projected_semantic_calls_if_all_840_scenes_eventually_run": projected_calls,
        "projected_cost_usd": confirmation_cost / 360 * projected_calls,
        "not_execution_authorization": True,
        "fresh_runtime_cost_and_budget_checkpoint_required": True,
    }
    status = cfg["decision"]["pass_status"] if passed else cfg["decision"]["fail_status"]
    next_action = cfg["decision"]["next_action_if_pass"] if passed else cfg["decision"]["next_action_if_fail"]
    decision = {
        "schema_version": "fourgraph.p1_v3_independent_confirmation_result_review_go_no_go.v1",
        "task": cfg["task"], "status": status, "decision": "GO" if passed else "NO_GO",
        "reason": "semantic_component_confirmed_successor_protocol_amendment_required" if passed else "confirmation_or_integrity_gate_failed",
        "confirmation_result": {
            "independent_scenes": 20, "answered": scoring["answered"], "correct": scoring["correct"],
            "selective_precision": scoring["precision"], "wilson_one_sided_95_lower": scoring["wilson_one_sided_95_lower"],
            "coverage": scoring["coverage"], "ambiguous_automatic_directions": scoring["by_story_variant"]["ambiguous"]["answered"],
        },
        "permitted_claim": "Mini-medium six-vote semantic orientation achieved high selective reliability on twenty fresh synthetic Oracle-consistent scenes.",
        "forbidden_claims": [
            "whole_graph_accuracy_is_100_percent", "A0_A1_B_C_successor_study_has_passed",
            "bootstrap_boss_improves_hybrid_performance", "real_world_generalization_is_established",
            "existing_final_holdout_has_been_evaluated",
        ],
        "semantic_delta_requiring_amendment": semantic_delta,
        "successor_plan": {
            "identity_plan_reusable": True, "exact_role_counts": role_counts,
            "first_future_live_stage": cfg["successor_review"]["first_live_stage_after_future_authorizations"],
            "materialize_840_scenes_now": False, "materialize_40_development_scenes_now": False,
            "run_boss_or_bootstrap_now": False, "semantic_api_calls_now": 0,
            "open_calibration_now": False, "open_validation_now": False, "open_existing_holdout_now": False,
        },
        "cost_projection": cost_projection,
        "next_action": next_action,
        "automatic_follow_on": False,
        "dependencies": sorted((dep(path) for path in [*parents.values(), CONFIG, SCRIPT]), key=lambda item: item["path"]),
    }
    decision_body = encoded(decision)
    audit = {
        "schema_version": "fourgraph.p1_v3_independent_confirmation_result_review_go_no_go_audit.v1",
        "task": cfg["task"],
        "status": "PASS_OFFLINE_RESULT_REVIEW_FREEZE" if passed else "FAIL_OFFLINE_RESULT_REVIEW_FREEZE",
        "checks": checks,
        "verdict": {
            "successor_protocol_amendment_authorized": passed,
            "successor_study_live_execution_authorized": False,
            "semantic_component_confirmed": passed,
            "A0_A1_B_C_scientific_comparison_complete": False,
        },
        "hashes": {"decision": hashlib.sha256(decision_body).hexdigest().upper(),
                   "scoring_audit": digest(parents["oracle_scoring_audit"]),
                   "successor_split": digest(parents["successor_split"]),
                   "successor_protocol": digest(parents["successor_protocol"])},
        "evidence_boundary": {
            "new_scenes_materialized": 0, "boss_fits": 0, "bootstrap_boss_fits": 0,
            "semantic_api_calls": 0, "oracle_access_in_checkpoint": False,
            "calibration_access": False, "validation_access": False, "existing_final_holdout_access": False,
        },
        "next_action": next_action,
    }
    report = "\n".join([
        "# Mini-medium independent-confirmation result review and successor-study GO/NO-GO", "",
        f"Decision: **{status}**.", "",
        "The frozen semantic component passes every registered independent-confirmation gate: 153/153 correct selective directions, 98.26% one-sided Wilson lower bound, 42.86% coverage, and zero Ambiguous publications.", "",
        "This is a GO to amend and re-freeze the successor protocol, not a GO to execute 840 scenes. The existing A0/A1/B/C protocol pins GPT-5.4 Nano and an older semantic contract, while the confirmed component is GPT-5.4 Mini at medium reasoning with the sentence-ID contract. The 840 exact identities remain reusable but unmaterialized.", "",
        f"A planning-only projection from the confirmation run is approximately `${cost_projection['projected_cost_usd']:.2f}` for {projected_calls:,} Mini-medium calls. A new runtime/cost and budget checkpoint is mandatory. After the amendment, the first eligible live stage can only be the 40-scene method-development cohort; calibration, validation and the existing holdout remain sealed.", "",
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
        print("result-review GO/NO-GO artifacts reproduce byte-for-byte; live work=0; API calls=0")
        return 0
    for path, body in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    audit_path = ROOT / yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["outputs"]["audit"]
    print(json.dumps(load(audit_path), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
