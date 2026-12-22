"""Freeze the Mini-medium successor sequential protocol without live work."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_mini_medium_successor_sequential_protocol.yaml"
SCRIPT = Path(__file__).resolve()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def encoded(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def dependency(path: Path) -> dict[str, Any]:
    return {
        "path": path.relative_to(ROOT).as_posix(),
        "bytes": path.stat().st_size,
        "sha256": digest(path),
    }


def build() -> dict[Path, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    if cfg["status"] != "offline_refreeze_requested":
        raise RuntimeError("protocol refreeze status drift")
    parent_paths = {name: ROOT / row["path"] for name, row in cfg["parents"].items()}
    for name, row in cfg["parents"].items():
        if digest(parent_paths[name]) != row["sha256"]:
            raise RuntimeError(f"parent hash mismatch: {name}")
    contract_paths = {
        "prompt": ROOT / cfg["semantic_contract"]["prompt"],
        "schema": ROOT / cfg["semantic_contract"]["response_schema"],
        "production_validator": ROOT / cfg["semantic_contract"]["production_validator"],
        "reference_validator": ROOT / cfg["semantic_contract"]["reference_validator"],
    }
    if any(not path.is_file() for path in contract_paths.values()):
        raise RuntimeError("missing semantic-contract dependency")

    predecessor = load(parent_paths["predecessor_protocol"])
    power = load(parent_paths["power"])
    cohort = load(parent_paths["cohort_design"])
    power_audit = load(parent_paths["power_audit"])
    expected_adjacency = [0.60, 0.80, 0.95]
    expected_direction = [0.80, 0.90]
    execution = cfg["execution_boundary"]
    checks = {
        "predecessor_is_frozen": predecessor["status"] == "FROZEN_OFFLINE_AMENDMENT",
        "power_amendment_passes_with_revised_maxima": power["status"] == "PASS_WITH_REVISED_MAXIMA"
        and power_audit["status"] == "PASS_WITH_REVISED_MAXIMA"
        and all(power_audit["checks"].values()),
        "power_authorizes_refreeze_not_execution": power["verdict"]["protocol_refreeze_allowed"] is True
        and power["verdict"]["live_execution_authorized"] is False,
        "development_maximum_exact": cfg["cohorts"]["method_development"]["maximum"] == 30
        and cohort["method_development"]["scenes"] == 30,
        "calibration_looks_and_maximum_exact": cfg["cohorts"]["semantic_calibration"]["looks"]
        == cohort["semantic_calibration"]["looks"]
        and cfg["cohorts"]["semantic_calibration"]["maximum"] == power["verdict"]["recommended_calibration_maximum"] == 440,
        "validation_looks_and_maximum_exact": cfg["cohorts"]["threshold_validation"]["looks"]
        == cohort["threshold_validation"]["looks"]
        and cfg["cohorts"]["threshold_validation"]["maximum"] == power["verdict"]["recommended_validation_maximum"] == 480,
        "six_candidate_grid_exact": cfg["statistical_parents"]["bootstrap_boss"]["threshold_grid"]["adjacency_stability"] == expected_adjacency
        and cfg["statistical_parents"]["bootstrap_boss"]["threshold_grid"]["direction_stability"] == expected_direction
        and cfg["statistical_parents"]["bootstrap_boss"]["threshold_grid"]["candidates"] == 6,
        "two_primary_policies_exact": list(cfg["semantic_certification"]["primary_policies"]) == ["full_automatic", "partial_automatic"]
        and cfg["semantic_certification"]["family_size"] == 2,
        "precision_and_coverage_gates_unchanged": cfg["inference"]["precision"]["equivalent_precision_floor"] == 0.95
        and cfg["inference"]["coverage"]["common_universe_scene_mean_floor"] == 0.20,
        "familywise_budget_exact": cfg["inference"]["total_familywise_failure_probability"] == 0.05
        and sum(cfg["inference"]["allocation"].values()) == 0.05,
        "high_guardrail_exact": cfg["semantic_certification"]["high_guardrail"]["precision_floor"] == 0.90
        and cfg["semantic_certification"]["high_guardrail"]["minimum_contributing_scenes"] == 60
        and cfg["semantic_certification"]["high_guardrail"]["insufficient_evidence_action"] == "HIGH_review_only_and_stop_before_validation_for_amendment",
        "diagnostic_subsets_exact": cfg["diagnostics"]["ambiguous"]["calibration_subset"] == 120
        and cfg["diagnostics"]["ambiguous"]["validation_subset"] == 120
        and cfg["diagnostics"]["nonedge"]["calibration_subset"] == 80
        and cfg["diagnostics"]["nonedge"]["validation_subset"] == 80
        and cfg["branches"]["A1_legacy_contract_mini_medium"]["validation_subset_scenes"] == 120,
        "sequential_success_and_futility_locked": cfg["sequential_rules"]["inspect_only_at_registered_looks"] is True
        and cfg["sequential_rules"]["futility"]["method"] == "deterministic_best_case_remaining_scenes"
        and cfg["sequential_rules"]["no_unregistered_interim_looks"] is True,
        "final_holdout_remains_sealed": cfg["cohorts"]["existing_final_holdout"]["status"] == "sealed_unchanged"
        and cfg["cohorts"]["existing_final_holdout"]["access_authorized"] is False,
        "replacement_identity_plan_not_created": execution["replacement_identity_plan_created"] is False,
        "all_live_work_zero": all(value in (0, False) for value in execution.values()),
    }
    passed = all(checks.values())
    protocol = {
        "schema_version": "fourgraph.p1_v3_mini_medium_successor_sequential_protocol.v1",
        "task": cfg["task"],
        "status": "FROZEN_OFFLINE_SEQUENTIAL_PROTOCOL" if passed else "FAILED_OFFLINE_REFREEZE",
        "supersedes_for_future_work": cfg["parents"]["predecessor_protocol"]["path"],
        "historical_artifacts_unchanged": True,
        "research_question": cfg["research_question"],
        "branches": cfg["branches"],
        "comparison_isolation": cfg["comparison_isolation"],
        "semantic_contract": cfg["semantic_contract"],
        "statistical_parents": cfg["statistical_parents"],
        "inference": cfg["inference"],
        "semantic_certification": cfg["semantic_certification"],
        "diagnostics": cfg["diagnostics"],
        "cohorts": cfg["cohorts"],
        "sequential_rules": cfg["sequential_rules"],
        "candidate_selection": cfg["candidate_selection"],
        "stage_order": cfg["stage_order"],
        "resource_envelope": cfg["resource_envelope"],
        "claim_boundary": cfg["claim_boundary"],
        "execution_boundary": execution,
        "authorization_after_freeze": cfg["authorization_after_freeze"],
        "power_evidence": {
            "calibration_joint_power_at_440": next(row["joint_power"] for row in power["calibration"]["by_maximum"] if row["scenes"] == 440),
            "validation_good_candidate_power_at_480": next(row["good_candidate_power"] for row in power["validation"]["by_maximum"] if row["scenes"] == 480),
            "familywise_null_estimates": power["familywise_null_simulation"],
            "observed_like_expected_stopping": power["observed_like_expected_stopping"],
        },
        "dependencies": sorted(
            [dependency(CONFIG), dependency(SCRIPT), *[dependency(path) for path in parent_paths.values()], *[dependency(path) for path in contract_paths.values()]],
            key=lambda row: row["path"],
        ),
    }
    protocol_body = encoded(protocol)
    audit = {
        "schema_version": "fourgraph.p1_v3_mini_medium_successor_sequential_protocol_audit.v1",
        "task": cfg["task"],
        "status": "PASS_OFFLINE_PROTOCOL_REFREEZE" if passed else "FAIL_OFFLINE_PROTOCOL_REFREEZE",
        "checks": checks,
        "frozen_design": {
            "development_maximum": 30,
            "calibration_maximum": 440,
            "validation_maximum": 480,
            "threshold_candidates": 6,
            "semantic_policies": 2,
            "ambiguous_per_phase": 120,
            "nonedge_per_phase": 80,
            "A1_validation_subset": 120,
        },
        "counts": {
            "replacement_identity_records": 0,
            "scenes_materialized": 0,
            "observations_materialized": 0,
            "single_boss_fits": 0,
            "bootstrap_boss_fits": 0,
            "semantic_api_calls": 0,
            "oracle_accesses": 0,
            "final_holdout_accesses": 0,
        },
        "hashes": {
            "protocol": sha256_bytes(protocol_body),
            "power": digest(parent_paths["power"]),
            "power_audit": digest(parent_paths["power_audit"]),
        },
        "verdict": {
            "protocol_refrozen": passed,
            "exact_identity_plan_offline_authorized": passed,
            "identity_plan_created": False,
            "scene_generation_authorized": False,
            "statistical_execution_authorized": False,
            "semantic_api_calls_authorized": False,
            "oracle_access_authorized": False,
            "final_holdout_access_authorized": False,
            "next_action": cfg["authorization_after_freeze"]["next_action"] if passed else "PROTOCOL_REFREEZE_REMEDIATION",
        },
    }
    audit_body = encoded(audit)
    report = f"""# P1-v3 Mini-medium successor sequential protocol

Status: **{audit['status']}**.

This checkpoint freezes the successor rules after prospective power analysis. The maximum envelope is 30 method-development, 440 semantic-calibration and 480 threshold-validation scenes. Calibration and validation may stop only at the registered looks, either after all relevant gates pass or when deterministic best-case futility proves that the maximum cannot succeed.

The primary comparison remains B versus C with a shared Mini-medium sentence-ID semantic cache. Bootstrap-BOSS now has six candidates: adjacency stability 0.60/0.80/0.95 crossed with direction stability 0.80/0.90. Full and Partial automatic policies are the two certification families. High requires at least 60 contributing scenes and a 90% precision guardrail; insufficient evidence makes High review-only and stops before validation for a new amendment.

Ambiguous is an abstention diagnostic on 120 scenes per phase, non-edge is a diagnostic on 80 scenes per phase, and A1 is a secondary ablation on 30 development plus 120 validation-subset scenes. The precision floor remains 95%, coverage floor 20%, total familywise failure probability 5%, and graph validity 100%.

Worst-case planning is 950 scenes, 190,000 Bootstrap-BOSS fits and 14,430 semantic calls. Observed-like expected stopping is approximately 411 scenes, 82,200 fits and 7,969 calls. These are planning envelopes, not execution authorization.

No replacement identity plan, scene, observation, statistical fit, semantic request, Oracle access or holdout result was created. The only authorized next action is an offline exact sequential identity-plan freeze.
""".encode("utf-8")
    return {
        ROOT / cfg["outputs"]["protocol"]: protocol_body,
        ROOT / cfg["outputs"]["audit"]: audit_body,
        ROOT / cfg["outputs"]["report"]: report,
    }


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest().upper()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generated = build()
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("Mini-medium successor sequential protocol reproduces byte-for-byte; live counts=0")
        return 0
    for path, body in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    audit_path = ROOT / yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["outputs"]["audit"]
    print(json.dumps(load(audit_path), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
