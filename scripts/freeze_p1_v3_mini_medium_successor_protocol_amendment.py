"""Freeze the Mini-medium successor amendment without materializing a cohort."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_mini_medium_successor_amendment.yaml"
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
    if cfg["status"] != "offline_amendment_freeze_requested":
        raise RuntimeError("amendment status drift")
    parents = {key: ROOT / value for key, value in cfg["parents"].items()}
    contract_paths = {
        "confirmed_prompt": ROOT / cfg["confirmed_semantic_contract"]["prompt"],
        "confirmed_schema": ROOT / cfg["confirmed_semantic_contract"]["response_schema"],
        "production_validator": ROOT / cfg["confirmed_semantic_contract"]["production_validator"],
        "reference_validator": ROOT / cfg["confirmed_semantic_contract"]["reference_validator"],
        "A1_legacy_prompt": ROOT / cfg["branches"]["A1_legacy_contract_mini_medium"]["prompt"],
    }
    if any(not path.is_file() for path in [*parents.values(), *contract_paths.values()]):
        raise RuntimeError("missing amendment dependency")
    go = load(parents["go_no_go"])
    go_audit = load(parents["go_no_go_audit"])
    predecessor = load(parents["predecessor_freeze"])
    conformance = load(parents["predecessor_conformance"])
    split = load(parents["exact_split"])
    split_audit = load(parents["exact_split_audit"])
    confirmation = load(parents["confirmation_scoring"])
    identities = rows(parents["exact_identities"])
    role_counts = Counter(row["role"] for row in identities)
    expected_roles = {"method_development": 40, "semantic_calibration": 400, "threshold_validation": 400}
    old_model = predecessor["frozen_decisions"]["semantic_model"]
    new_model = cfg["confirmed_semantic_contract"]["model_snapshot"]
    checks = {
        "go_no_go_authorizes_amendment_only": go["status"] == "GO_SUCCESSOR_PROTOCOL_AMENDMENT_ONLY_NOT_EXECUTION"
            and go_audit["verdict"]["successor_protocol_amendment_authorized"] is True
            and go_audit["verdict"]["successor_study_live_execution_authorized"] is False,
        "confirmation_gates_passed": confirmation["status"] == "PASS_CONFIRMATION_GATES" and all(confirmation["checks"].values()),
        "predecessor_protocol_preserved": predecessor["status"] == "FROZEN_OFFLINE",
        "predecessor_conformance_preserved": conformance["status"] == "PASS_OFFLINE",
        "semantic_model_change_is_explicit": old_model == "gpt-5.4-nano-2026-03-17"
            and new_model == "gpt-5.4-mini-2026-03-17" and old_model != new_model,
        "confirmed_runtime_exact": cfg["confirmed_semantic_contract"]["reasoning_effort"] == "medium"
            and cfg["confirmed_semantic_contract"]["max_output_tokens"] == 8192
            and cfg["confirmed_semantic_contract"]["temperature_parameter"] == "omitted",
        "B_C_share_semantic_cache": cfg["comparison_isolation"]["B_vs_C"]["common_semantic_response_required"] is True,
        "B_C_only_statistical_parent_differs": cfg["comparison_isolation"]["B_vs_C"]["isolates"] == "statistical_parent_change",
        "A1_B_same_model_and_parent": cfg["comparison_isolation"]["A1_vs_B"]["same_model_and_reasoning"] is True
            and cfg["comparison_isolation"]["A1_vs_B"]["same_scene_and_single_boss_parent"] is True,
        "A0_is_immutable_descriptive": cfg["branches"]["A0_historical"]["immutable"] is True
            and cfg["branches"]["A0_historical"]["rerun"] is False,
        "exact_identity_split_reused": split_audit["status"] == "PASS_OFFLINE_IDENTITY_FREEZE"
            and len(identities) == 840 and dict(role_counts) == expected_roles,
        "successor_scenes_still_unmaterialized": split["scene_artifacts_materialized"] == 0,
        "risk_gate_not_silently_lowered": cfg["risk_control"]["successor_certified_auto"]["orientation_precision_lower_confidence_bound_minimum"] == 0.95,
        "stage_order_starts_offline_then_40_dev": cfg["stage_order"][0] == "mini_medium_A1_B_C_offline_conformance_amendment"
            and cfg["stage_order"][2] == "method_development_40_separate_authorization",
        "all_live_work_zero": all(value in (0, False) for value in cfg["execution_boundary"].values()),
    }
    passed = all(checks.values())
    amendment = {
        "schema_version": "fourgraph.p1_v3_mini_medium_successor_protocol_amendment.v1",
        "task": cfg["task"],
        "status": "FROZEN_OFFLINE_AMENDMENT" if passed else "FAILED_OFFLINE_AMENDMENT",
        "parent_protocol": {
            "path": cfg["parents"]["predecessor_protocol"],
            "sha256": digest(parents["predecessor_protocol"]),
            "freeze_sha256": digest(parents["predecessor_freeze"]),
            "superseded_for_future_live_work": passed,
            "historical_artifacts_unchanged": True,
        },
        "research_question": cfg["research_question"],
        "branches": cfg["branches"],
        "comparison_isolation": cfg["comparison_isolation"],
        "confirmed_semantic_contract": cfg["confirmed_semantic_contract"],
        "statistical_parents": cfg["statistical_parents"],
        "risk_control": cfg["risk_control"],
        "cohorts": cfg["cohorts"],
        "stage_order": cfg["stage_order"],
        "resource_plan": cfg["resource_plan"],
        "claim_boundary": cfg["claim_boundary"],
        "execution_boundary": cfg["execution_boundary"],
        "authorization_after_freeze": cfg["authorization_after_freeze"],
        "exact_identity_plan": {"total": len(identities), "roles": dict(sorted(role_counts.items())),
                                "split_sha256": digest(parents["exact_split"]),
                                "identities_sha256": digest(parents["exact_identities"])},
        "dependencies": sorted((dep(path) for path in [*parents.values(), *contract_paths.values(), CONFIG, SCRIPT]), key=lambda item: item["path"]),
    }
    amendment_body = encoded(amendment)
    audit = {
        "schema_version": "fourgraph.p1_v3_mini_medium_successor_protocol_amendment_audit.v1",
        "task": cfg["task"],
        "status": "PASS_OFFLINE_AMENDMENT_FREEZE" if passed else "FAIL_OFFLINE_AMENDMENT_FREEZE",
        "checks": checks,
        "semantic_change": {
            "from_model": old_model, "to_model": new_model,
            "to_reasoning_effort": cfg["confirmed_semantic_contract"]["reasoning_effort"],
            "to_prompt": cfg["confirmed_semantic_contract"]["prompt"],
            "to_schema": cfg["confirmed_semantic_contract"]["response_schema"],
        },
        "comparison_guards": {
            "A0_historical_only": True, "A1_B_isolates_contract": True,
            "B_C_isolates_statistical_parent": True, "B_C_shared_semantic_cache": True,
        },
        "counts": {
            "identity_plans_reused": len(identities), "scenes_materialized": 0,
            "boss_fits": 0, "bootstrap_boss_fits": 0, "semantic_api_calls": 0,
        },
        "verdict": {
            "amendment_frozen": passed, "offline_conformance_authorized": passed,
            "method_development_live_authorized": False, "calibration_authorized": False,
            "validation_authorized": False, "existing_final_holdout_authorized": False,
        },
        "hashes": {"amendment": hashlib.sha256(amendment_body).hexdigest().upper(),
                   "confirmation_scoring": digest(parents["confirmation_scoring"]),
                   "exact_identities": digest(parents["exact_identities"])},
        "next_action": cfg["authorization_after_freeze"]["next_action"] if passed else "AMENDMENT_REMEDIATION",
    }
    report = "\n".join([
        "# P1-v3 Mini-medium successor protocol amendment", "",
        f"Status: **{audit['status']}**.", "",
        "A0 remains an immutable historical baseline. A1 now uses the same Mini-medium runtime as B while retaining the legacy probability contract, so A1–B isolates the semantic-contract change. B and C use the independently confirmed sentence-ID six-vote pipeline and share one response cache; B–C therefore isolates Single-BOSS versus Bootstrap-BOSS.", "",
        "The exact 40/400/400 identity split is reused without materialization. The Hybrid certified-auto lower confidence bound remains 95%; the 90% confirmation gate was a qualification gate and does not silently lower successor risk control.", "",
        "Planning-only Mini-medium cost estimates are approximately `$57.87` for the 15,120 shared B/C calls and `$69.82` for the 18,240-call maximum. Fresh runtime/cost and budget controls are required later.", "",
        "This freeze authorizes only a new offline A1/B/C conformance checkpoint. It creates no scene, observation, statistical fit, API call or holdout access.", "",
    ]).encode("utf-8")
    return {ROOT / cfg["outputs"]["amendment"]: amendment_body,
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
        print("Mini-medium successor amendment reproduces byte-for-byte; scenes=0; fits=0; API calls=0")
        return 0
    for path, body in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    audit_path = ROOT / yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["outputs"]["audit"]
    print(json.dumps(load(audit_path), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
