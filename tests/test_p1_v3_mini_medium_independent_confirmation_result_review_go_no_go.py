import hashlib
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DECISION = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_result_review_go_no_go.json"
AUDIT = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_result_review_go_no_go_audit.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_result_review_is_staged_go_not_live_execution():
    item = load(DECISION)
    assert item["decision"] == "GO"
    assert item["status"] == "GO_SUCCESSOR_PROTOCOL_AMENDMENT_ONLY_NOT_EXECUTION"
    assert item["reason"] == "semantic_component_confirmed_successor_protocol_amendment_required"
    assert item["automatic_follow_on"] is False
    plan = item["successor_plan"]
    assert plan["identity_plan_reusable"] is True
    assert plan["exact_role_counts"] == {
        "method_development": 40,
        "semantic_calibration": 400,
        "threshold_validation": 400,
    }
    assert plan["materialize_840_scenes_now"] is False
    assert plan["materialize_40_development_scenes_now"] is False
    assert plan["semantic_api_calls_now"] == 0
    assert plan["open_calibration_now"] is False
    assert plan["open_validation_now"] is False
    assert plan["open_existing_holdout_now"] is False


def test_confirmation_result_and_all_integrity_checks_pass():
    item = load(DECISION)
    assert item["confirmation_result"] == {
        "independent_scenes": 20,
        "answered": 153,
        "correct": 153,
        "selective_precision": 1.0,
        "wilson_one_sided_95_lower": 0.9826239747533906,
        "coverage": 153 / 357,
        "ambiguous_automatic_directions": 0,
    }
    audit = load(AUDIT)
    assert audit["status"] == "PASS_OFFLINE_RESULT_REVIEW_FREEZE"
    assert all(audit["checks"].values())
    assert audit["verdict"]["semantic_component_confirmed"] is True
    assert audit["verdict"]["A0_A1_B_C_scientific_comparison_complete"] is False


def test_successor_protocol_amendment_and_cost_reprojection_are_required():
    item = load(DECISION)
    delta = item["semantic_delta_requiring_amendment"]
    assert delta["existing_protocol_model"] == "gpt-5.4-nano-2026-03-17"
    assert delta["confirmed_primary_model"] == "gpt-5.4-mini-2026-03-17"
    assert delta["model_change_required"] is True
    assert delta["amendment_required_before_materialization"] is True
    projection = item["cost_projection"]
    assert projection["projected_semantic_calls_if_all_840_scenes_eventually_run"] == 15120
    assert projection["projected_cost_usd"] == 57.87236699999998
    assert projection["not_execution_authorization"] is True
    assert projection["fresh_runtime_cost_and_budget_checkpoint_required"] is True


def test_claim_boundaries_and_zero_side_effects_are_explicit():
    item = load(DECISION)
    assert "A0_A1_B_C_successor_study_has_passed" in item["forbidden_claims"]
    assert "real_world_generalization_is_established" in item["forbidden_claims"]
    boundary = load(AUDIT)["evidence_boundary"]
    assert boundary == {
        "new_scenes_materialized": 0,
        "boss_fits": 0,
        "bootstrap_boss_fits": 0,
        "semantic_api_calls": 0,
        "oracle_access_in_checkpoint": False,
        "calibration_access": False,
        "validation_access": False,
        "existing_final_holdout_access": False,
    }


def test_result_review_replays_byte_exact():
    completed = subprocess.run(
        [sys.executable, "scripts/freeze_p1_v3_mini_medium_independent_confirmation_result_review_go_no_go.py", "--check"],
        cwd=ROOT, text=True, capture_output=True, check=True,
    )
    assert "live work=0" in completed.stdout
    assert load(AUDIT)["hashes"]["decision"] == hashlib.sha256(DECISION.read_bytes()).hexdigest().upper()
