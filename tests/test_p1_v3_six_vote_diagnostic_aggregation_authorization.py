import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def test_exact_six_vote_inventory_is_authorized():
    auth = load("data/manifests/p1_v3_six_vote_diagnostic_aggregation_authorization.json")
    inventory = auth["inventory"]
    assert inventory["source_pair_records"] == 957
    assert inventory["v4_pair_records"] == 864
    assert inventory["legacy_A1_records_excluded"] == 93
    assert inventory["six_vote_groups"] == 144
    assert inventory["records_per_group"] == 6
    assert inventory["branch_groups"] == {"BC": 117, "NONEDGE": 27}
    assert inventory["story_groups"] == {"ambiguous": 48, "full": 48, "partial": 48}
    assert inventory["exact_prompt_set"] == ["P1", "P2", "P3", "P4", "P5", "P6"]


def test_frozen_rules_keep_invalid_distinct_from_abstention():
    auth = load("data/manifests/p1_v3_six_vote_diagnostic_aggregation_authorization.json")
    assert auth["rules"]["COMPLETE"] == "exactly_6_VALID_votes"
    assert auth["rules"]["agreement_scope"] == "COMPLETE_only"
    assert auth["rules"]["semantic_candidate_classes"] == ["VERY_HIGH", "HIGH"]
    assert auth["rules"]["semantic_candidate_is_published_direction"] is False


def test_diagnostic_denominators_are_not_mixed():
    auth = load("data/manifests/p1_v3_six_vote_diagnostic_aggregation_authorization.json")
    denominators = auth["denominators"]
    assert denominators["BC_semantic_candidate_coverage"] == "all_117_BC_groups"
    assert denominators["NONEDGE_candidate_rate"] == "all_27_NONEDGE_groups"
    assert denominators["invalid_votes"] == "retained_in_intended_six_vote_denominator"
    assert denominators["A1"] == "excluded_not_v4_applicable"


def test_checkpoint_does_not_aggregate_publish_or_use_oracle():
    auth = load("data/manifests/p1_v3_six_vote_diagnostic_aggregation_authorization.json")
    assert auth["evidence_boundary"] == {
        "groups_aggregated": 0,
        "directions_published": 0,
        "oracle_records_read": 0,
        "api_calls": 0,
        "boss_or_bootstrap_fits": 0,
        "cohort_scenes_materialized": 0,
        "holdout_accessed": False,
    }
    policy = auth["authorization"]
    assert policy["automatic_execution"] is False
    assert policy["aggregation_started"] is False
    assert policy["use_oracle_or_score_direction_accuracy"] is False
    assert policy["publish_or_apply_directions_to_graph"] is False
    assert policy["run_closure_or_hybrid"] is False
    assert policy["select_threshold_or_gate"] is False
    assert policy["next_action"] == "P1_V3_SIX_VOTE_DIAGNOSTIC_AGGREGATION_OFFLINE_EXECUTION"
