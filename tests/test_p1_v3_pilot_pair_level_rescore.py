import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load_json(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def load_jsonl(path: str):
    return [json.loads(line) for line in (ROOT / path).read_text(encoding="utf-8").splitlines()]


def test_response_and_pair_validity_are_reported_separately():
    audit = load_json("data/manifests/p1_v3_pilot_pair_level_rescore_audit.json")
    assert audit["response_level"] == {
        "fully_clean_responses": 98,
        "invalid_responses": 10,
        "total_responses": 108,
        "validity_rate": 98 / 108,
    }
    assert audit["pair_level"]["total_judgments"] == 1656
    assert audit["pair_level"]["valid_judgments"] == 1645
    assert audit["pair_level"]["invalid_judgments"] == 11
    assert audit["pair_level"]["validity_coverage"] == 1645 / 1656


def test_only_invalid_pair_votes_are_discarded():
    rows = load_jsonl("data/manifests/p1_v3_pilot_pair_level_judgments.jsonl")
    assert len(rows) == 1656
    assert sum(row["pair_valid"] for row in rows) == 1645
    assert sum(not row["pair_valid"] for row in rows) == 11
    assert all(row["direction"] is None for row in rows if not row["pair_valid"])
    assert all(row["invalid_reason"] is None for row in rows if row["pair_valid"])


def test_six_vote_groups_keep_invalid_distinct_from_undetermined():
    audit = load_json("data/manifests/p1_v3_pilot_pair_level_rescore_audit.json")
    agreement = audit["agreement_level"]
    assert agreement["scene_story_pair_groups"] == 276
    assert agreement["complete_six_vote_groups"] == 269
    assert agreement["incomplete_invalid_groups"] == 7
    assert agreement["agreement_class_counts"] == {
        "incomplete_invalid": 7,
        "medium": 4,
        "uncertain": 258,
        "very_high": 7,
    }
    assert audit["interpretation_boundary"]["invalid_pair_vote_is_not_converted_to_UNDETERMINED"] is True


def test_published_pair_directions_are_scored_against_reconstructed_oracle():
    audit = load_json("data/manifests/p1_v3_pilot_pair_level_rescore_audit.json")
    agreement = audit["agreement_level"]
    assert agreement["published_directions"] == 7
    assert agreement["correct_published_directions"] == 7
    assert agreement["published_direction_accuracy"] == 1.0
    assert agreement["published_direction_coverage_over_all_pairs"] == 7 / 276
    scores = load_jsonl("data/manifests/p1_v3_pilot_pair_agreement_oracle_scores.jsonl")
    published = [row for row in scores if row["published_direction"] is not None]
    assert len(published) == 7
    assert all(row["published_direction_correct"] is True for row in published)


def test_rescore_is_offline_pilot_grading_not_scaleup_authorization():
    audit = load_json("data/manifests/p1_v3_pilot_pair_level_rescore_audit.json")
    assert audit["status"] == "COMPLETE_OFFLINE"
    assert audit["evidence_boundary"]["api_or_model_calls"] == 0
    assert audit["evidence_boundary"]["raw_responses_modified"] is False
    assert audit["evidence_boundary"]["boss_or_bootstrap_runs"] == 0
    assert audit["evidence_boundary"]["final_holdout_accessed"] is False
    assert audit["verdict"]["automatic_scaleup_authorized"] is False
