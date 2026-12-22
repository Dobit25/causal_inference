import json
from pathlib import Path

from fourgraph.semantic_pair_contract_v2 import StablePair
from fourgraph.semantic_pair_contract_v4 import aggregate_six_votes, validate_pair_judgment

ROOT = Path(__file__).resolve().parents[1]


def test_validator_precedence_mapping_before_quote():
    pair = StablePair("p", "Amber", "Beryl", "X000", "X001")
    story = "Within this process, changes in Amber directly influence Beryl."
    row = {"pair_id": "p", "status": "DIRECTED", "cause": "Amber", "effect": "Cobalt",
           "evidence_quote": "not an exact quote"}
    assert validate_pair_judgment(row, pair, story)["validator_status"] == "INVALID_MAPPING"


def test_false_no_direct_evidence_is_explicit_status():
    pair = StablePair("p", "Amber", "Beryl", "X000", "X001")
    story = "Within this process, changes in Beryl directly influence Amber."
    row = {"pair_id": "p", "status": "NO_DIRECT_DIRECTION_EVIDENCE", "cause": None,
           "effect": None, "evidence_quote": None}
    result = validate_pair_judgment(row, pair, story)
    assert result["pair_valid"] is False
    assert result["validator_status"] == "INVALID_FALSE_NO_EVIDENCE"


def test_conflict_precedes_apparent_high_agreement():
    votes = []
    for i in range(6):
        votes.append({"prompt_id": f"P{i+1}", "pair_valid": True, "validator_status": "VALID",
                      "direction": "A_TO_B" if i < 5 else "B_TO_A"})
    result = aggregate_six_votes(votes)
    assert result["agreement"] == "CONFLICT"
    assert result["semantic_candidate"] is False


def test_near_complete_never_becomes_semantic_candidate():
    votes = [{"prompt_id": f"P{i+1}", "pair_valid": i < 5,
              "validator_status": "VALID" if i < 5 else "INVALID_QUOTE",
              "direction": "A_TO_B" if i < 5 else None} for i in range(6)]
    result = aggregate_six_votes(votes)
    assert result["completeness"] == "NEAR_COMPLETE"
    assert result["agreement"] == "NEAR_COMPLETE_DIAGNOSTIC_ONLY"
    assert result["semantic_candidate"] is False


def test_frozen_offline_audit_counts_and_boundary():
    audit = json.loads((ROOT / "data/manifests/p1_v3_pair_level_validator_v4_conformance_audit.json").read_text(encoding="utf-8"))
    assert audit["status"] == "PASS_OFFLINE_CONFORMANCE"
    assert audit["counts"]["production_reference_single_agreements"] == 210
    assert audit["counts"]["production_reference_vote_agreements"] == 105
    assert audit["counts"]["mixed_valid_pairs_preserved"] == 60
    assert audit["evidence_boundary"]["api_calls"] == 0
    assert audit["evidence_boundary"]["current_180_responses_read"] == 0
    assert audit["verdict"]["rescore_authorized"] is False


def test_mixed_cases_preserve_pair_locality():
    rows = [json.loads(line) for line in (ROOT / "data/manifests/p1_v3_pair_level_validator_v4_mixed_responses.jsonl").read_text(encoding="utf-8").splitlines()]
    assert len(rows) == 30
    assert all(row["expected_pair_statuses"][:2] == ["VALID", "VALID"] for row in rows)
    assert all(row["expected_pair_statuses"][2].startswith("INVALID_") for row in rows)
