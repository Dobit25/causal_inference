import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/manifests/p1_v3_mini_medium_successor_protocol_amendment.json"
AUDIT = ROOT / "data/manifests/p1_v3_mini_medium_successor_protocol_amendment_audit.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_amendment_is_frozen_and_offline_only() -> None:
    manifest = load(MANIFEST)
    audit = load(AUDIT)
    assert manifest["status"] == "FROZEN_OFFLINE_AMENDMENT"
    assert audit["status"] == "PASS_OFFLINE_AMENDMENT_FREEZE"
    assert all(audit["checks"].values())
    assert audit["counts"] == {
        "bootstrap_boss_fits": 0,
        "boss_fits": 0,
        "identity_plans_reused": 840,
        "scenes_materialized": 0,
        "semantic_api_calls": 0,
    }
    assert manifest["authorization_after_freeze"]["offline_conformance_authorized"] is True
    for key in (
        "bootstrap_execution_authorized",
        "boss_execution_authorized",
        "final_holdout_access_authorized",
        "scene_materialization_authorized",
        "semantic_api_calls_authorized",
    ):
        assert manifest["authorization_after_freeze"][key] is False


def test_branch_roles_preserve_clean_comparisons() -> None:
    manifest = load(MANIFEST)
    branches = manifest["branches"]
    assert branches["A0_historical"]["immutable"] is True
    assert branches["A0_historical"]["rerun"] is False
    assert branches["A1_legacy_contract_mini_medium"]["model"] == "gpt-5.4-mini-2026-03-17"
    assert branches["A1_legacy_contract_mini_medium"]["parent"] == "single_boss"
    assert branches["A1_legacy_contract_mini_medium"]["semantic_contract"] == "legacy_self_reported_probability"
    assert branches["B_single_boss_confirmed_semantic"]["parent"] == "single_boss"
    assert branches["C_bootstrap_boss_confirmed_semantic"]["parent"] == "bootstrap_boss_stability_filtered"
    guards = manifest["comparison_isolation"]
    assert guards["A1_vs_B"]["same_model_and_reasoning"] is True
    assert guards["B_vs_C"]["common_semantic_response_required"] is True
    assert guards["B_vs_C"]["isolates"] == "statistical_parent_change"


def test_confirmed_semantic_contract_is_exact() -> None:
    contract = load(MANIFEST)["confirmed_semantic_contract"]
    assert contract["model_snapshot"] == "gpt-5.4-mini-2026-03-17"
    assert contract["reasoning_effort"] == "medium"
    assert contract["max_output_tokens"] == 8192
    assert contract["temperature_parameter"] == "omitted"
    assert contract["calls_per_scene"] == 18
    assert contract["prompt"] == "prompts/p1_semantic_sentence_ids_v1.md"
    assert contract["response_schema"] == "schemas/semantic_sentence_id_response_v1.schema.json"
    assert contract["agreement"]["automatic_candidates"] == ["VERY_HIGH", "HIGH"]
    assert contract["confirmation_evidence"]["answered"] == 153
    assert contract["confirmation_evidence"]["correct"] == 153


def test_risk_gate_and_cohort_plan_are_not_weakened() -> None:
    manifest = load(MANIFEST)
    risk = manifest["risk_control"]
    assert risk["confirmation_qualification_gate"]["precision_lower_bound_minimum"] == 0.9
    assert risk["successor_certified_auto"]["orientation_precision_lower_confidence_bound_minimum"] == 0.95
    assert risk["successor_certified_auto"]["common_universe_coverage_lower_confidence_bound_minimum"] == 0.2
    assert manifest["exact_identity_plan"]["roles"] == {
        "method_development": 40,
        "semantic_calibration": 400,
        "threshold_validation": 400,
    }
    assert manifest["cohorts"]["existing_final_holdout"]["access_authorized"] is False


def test_artifacts_replay_byte_exactly() -> None:
    result = subprocess.run(
        [
            sys.executable,
            "scripts/freeze_p1_v3_mini_medium_successor_protocol_amendment.py",
            "--check",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr

