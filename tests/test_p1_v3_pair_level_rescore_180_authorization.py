import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(name: str):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def test_authorization_inventory_is_exact_and_branch_aware():
    auth = load("data/manifests/p1_v3_pair_level_rescore_180_authorization.json")
    assert auth["status"] == "AUTHORIZED_WAITING_FOR_SEPARATE_OFFLINE_EXECUTION"
    assert auth["scope"]["responses_in_inventory"] == 180
    assert auth["scope"]["pair_records_to_emit_in_future_execution"] == 957
    assert auth["scope"]["v4_applicable"]["responses"] == 162
    assert auth["scope"]["v4_applicable"]["pairs"] == 864
    assert auth["scope"]["legacy_not_v4_applicable"]["responses"] == 18
    assert auth["scope"]["legacy_not_v4_applicable"]["pairs"] == 93
    assert 864 + 93 == 957


def test_checkpoint_did_not_execute_or_expand_scope():
    auth = load("data/manifests/p1_v3_pair_level_rescore_180_authorization.json")
    boundary = auth["evidence_boundary"]
    assert boundary["responses_validated"] == 0
    assert boundary["pair_records_scored"] == 0
    assert boundary["api_calls"] == 0
    assert boundary["boss_or_bootstrap_fits"] == 0
    assert boundary["cohort_scenes_materialized"] == 0
    assert boundary["holdout_accessed"] is False
    assert auth["authorization"]["aggregate_six_votes"] is False
    assert auth["authorization"]["calculate_oracle_direction_accuracy"] is False
    assert auth["authorization"]["select_threshold_or_gate"] is False
    assert auth["authorization"]["automatic_execution"] is False


def test_legacy_A1_cannot_be_reported_as_v4():
    auth = load("data/manifests/p1_v3_pair_level_rescore_180_authorization.json")
    assert auth["scope"]["A1_excluded_from_v4_validity_denominator"] is True
    assert auth["verdict"]["all_957_pairs_claimed_as_v4"] is False
    assert "cannot_be_coerced" in auth["verdict"]["reason"]


def test_audit_records_schema_inventory_and_separate_next_action():
    audit = load("data/manifests/p1_v3_pair_level_rescore_180_authorization_audit.json")
    assert audit["inventory"]["schema_response_counts"] == {
        "fourgraph.p1_semantic_preferences_response.v1": 18,
        "fourgraph.semantic_whole_graph_response.v3": 162,
    }
    assert audit["inventory"]["schema_pair_counts"] == {
        "fourgraph.p1_semantic_preferences_response.v1": 93,
        "fourgraph.semantic_whole_graph_response.v3": 864,
    }
    assert audit["authorization"]["execution_started"] is False
    assert audit["authorization"]["next_action"] == "P1_V3_PAIR_LEVEL_RESCORE_180_OFFLINE_EXECUTION"
