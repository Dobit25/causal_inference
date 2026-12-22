import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def test_offline_contract_and_preflight_are_frozen():
    conformance = load("data/manifests/p1_v3_sentence_id_conformance_audit.json")
    preflight = load("data/manifests/p1_v3_sentence_id_union_preflight_audit.json")
    assert conformance["status"] == "PASS_OFFLINE"
    assert conformance["counts"] == {
        "aggregation_cases": 5,
        "cases": 65,
        "pair_validation_cases": 60,
        "production_reference_agreements": 65,
    }
    assert preflight["counts"]["logical_calls"] == 108
    assert preflight["counts"]["pair_votes"] == 702
    assert preflight["counts"]["six_vote_groups"] == 117
    assert preflight["checks"]["canonical_ids_absent_from_prompts"] is True


def test_live_scope_and_pair_validation_are_exact():
    audit = load("data/manifests/p1_v3_sentence_id_union_execution_audit.json")
    assert audit["status"] == "PASS_CONTROLLED_DIAGNOSTIC_COMPLETE"
    assert audit["counts"]["logical_calls"] == 108
    assert audit["counts"]["pair_records"] == 702
    assert audit["counts"]["production_reference_pair_agreements"] == 702
    assert audit["checks"]["no_new_boss_or_bootstrap_fits"] is True
    assert audit["checks"]["no_holdout_access"] is True
    assert audit["checks"]["max_three_evidence_ids_enforced"] is True


def test_balanced_result_and_story_strata_are_pinned():
    audit = load("data/manifests/p1_v3_sentence_id_union_execution_audit.json")
    result = audit["new_responses"]["balanced_new_rule"]
    assert result["automatic"]["answered"] == 23
    assert result["automatic"]["correct"] == 23
    assert result["auto_plus_review"]["answered"] == 25
    assert result["auto_plus_review"]["correct"] == 25
    strata = audit["new_responses"]["by_story_variant"]
    assert strata["full"]["balanced"]["automatic"]["answered"] == 14
    assert strata["partial"]["balanced"]["automatic"]["answered"] == 9
    assert strata["ambiguous"]["balanced"]["automatic"]["answered"] == 0


def test_controlled_decomposition_preserves_old_outputs():
    audit = load("data/manifests/p1_v3_sentence_id_union_execution_audit.json")
    old = audit["old_responses"]
    assert old["strict_old_rule"]["automatic"]["answered"] == 18
    assert old["balanced_new_rule"]["automatic"]["answered"] == 21
    assert audit["verdict"]["development_diagnostic_only"] is True
    assert audit["verdict"]["final_holdout_authorized"] is False
