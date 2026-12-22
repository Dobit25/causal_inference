import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECORDS = ROOT / "data/manifests/p1_v3_pair_level_v4_rescore_957.jsonl"
AUDIT = ROOT / "data/manifests/p1_v3_pair_level_v4_rescore_957_audit.json"


def rows():
    return [json.loads(line) for line in RECORDS.read_text(encoding="utf-8").splitlines()]


def test_exact_branch_aware_record_counts():
    records = rows()
    assert len(records) == 957
    assert sum(record["v4_applicable"] for record in records) == 864
    assert sum(not record["v4_applicable"] for record in records) == 93
    assert Counter(record["branch"] for record in records) == {"BC": 702, "NONEDGE": 162, "A1": 93}


def test_every_v4_record_has_independent_agreement_and_required_identity():
    records = rows()
    required = {"model_status", "validator_status", "direction", "evidence_quote", "pair_valid",
                "invalid_reason", "branch", "pilot_id", "scene_id", "story_variant", "prompt_identity"}
    v4 = [record for record in records if record["v4_applicable"]]
    assert len(v4) == 864
    assert all(required <= set(record) for record in v4)
    assert all(record["production_reference_agree"] is True for record in v4)
    assert all(record["prompt_identity"] in {f"P{i}" for i in range(1, 7)} for record in v4)


def test_legacy_A1_is_preserved_but_not_claimed_as_v4_validity():
    legacy = [record for record in rows() if not record["v4_applicable"]]
    assert len(legacy) == 93
    assert all(record["validator_status"] == "LEGACY_A1_NOT_V4_APPLICABLE" for record in legacy)
    assert all(record["pair_valid"] is None and record["direction"] is None for record in legacy)
    assert all(record["legacy_probability_left_causes_right"] is not None for record in legacy)


def test_audit_matches_frozen_execution_scope():
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert audit["status"] == "PASS_OFFLINE_RESCORE_DEVELOPMENT_DIAGNOSTIC"
    assert audit["counts"] == {
        "fully_valid_v4_responses": 67,
        "legacy_A1_pairs": 93,
        "output_pair_records": 957,
        "production_reference_agreements": 864,
        "source_responses": 180,
        "v4_applicable_pairs": 864,
        "v4_invalid": 212,
        "v4_valid": 652,
    }
    assert audit["v4_validator_statuses"] == {
        "INVALID_FALSE_NO_EVIDENCE": 138,
        "INVALID_MAPPING": 9,
        "INVALID_QUOTE": 65,
        "VALID": 652,
    }


def test_execution_did_not_aggregate_or_use_oracle_or_live_services():
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert audit["checks"]["six_vote_aggregation_performed"] is False
    assert audit["checks"]["oracle_access_or_accuracy"] is False
    assert audit["checks"]["threshold_or_gate_selected"] is False
    assert audit["evidence_boundary"] == {
        "api_calls": 0,
        "boss_or_bootstrap_fits": 0,
        "cohort_materialization": 0,
        "holdout_access": False,
    }
    forbidden = {"oracle_dag", "oracle_cpdag", "gold_answer", "oracle_direction"}
    assert all(not (forbidden & set(record)) for record in rows())
