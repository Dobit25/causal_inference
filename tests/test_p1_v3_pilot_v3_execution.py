import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load_json(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def load_jsonl(path: str):
    return [json.loads(line) for line in (ROOT / path).read_text(encoding="utf-8").splitlines()]


def test_successor_execution_observes_every_frozen_input_once():
    audit = load_json("data/manifests/p1_v3_pilot_v3_execution_audit.json")
    assert audit["status"] == "COMPLETE_MEASUREMENT_AVAILABLE"
    assert audit["counts"]["frozen_logical_inputs"] == 108
    assert audit["counts"]["parent_responses_reused"] == 20
    assert audit["counts"]["successor_responses_new"] == 88
    assert audit["counts"]["provider_attempts_total"] == 108
    assert audit["counts"]["transport_retries"] == 0
    assert all(audit["execution_checks"].values())


def test_invalid_responses_are_retained_but_directions_are_excluded():
    audit = load_json("data/manifests/p1_v3_pilot_v3_execution_audit.json")
    scores = load_jsonl("data/manifests/p1_v3_pilot_v3_execution_scores.jsonl")
    assert audit["counts"]["valid_responses"] == 98
    assert audit["counts"]["invalid_responses"] == 10
    assert audit["counts"]["self_contradictory_responses"] == 9
    assert len(scores) == 108
    assert sum(row["classification"] == "VALID" for row in scores) == 98
    assert sum(row["classification"] == "INVALID" for row in scores) == 10
    assert all(not row["directions_usable"] for row in scores if row["classification"] == "INVALID")


def test_registered_call_and_pair_coverage_are_exact():
    audit = load_json("data/manifests/p1_v3_pilot_v3_execution_audit.json")
    metrics = audit["registered_metrics"]
    assert metrics["valid_response_rate"] == 98 / 108
    assert metrics["self_contradiction_rate"] == 9 / 108
    assert metrics["invalid_response_rate"] == 10 / 108
    assert metrics["call_coverage"] == 98 / 108
    assert metrics["pair_coverage"] == 1488 / 1656
    assert audit["counts"]["pair_opportunities_lost"] == 168


def test_token_and_cost_accounting_include_parent_and_successor():
    audit = load_json("data/manifests/p1_v3_pilot_v3_execution_audit.json")
    assert audit["tokens"] == {
        "cached_input": 0,
        "input": 83418,
        "output_including_reasoning": 39255,
        "reasoning": 0,
    }
    assert abs(audit["cost"]["successor_incremental_usd"] - 0.0534963) < 1e-12
    assert abs(audit["cost"]["total_usd"] - 0.06575235) < 1e-12
    assert audit["cost"]["total_usd"] < audit["cost"]["shared_hard_cap_usd"]


def test_complete_pilot_does_not_automatically_authorize_scaleup():
    audit = load_json("data/manifests/p1_v3_pilot_v3_execution_audit.json")
    assert audit["verdict"]["runtime_cost_measurement_complete"] is True
    assert audit["verdict"]["semantic_reliability_measurement_complete"] is True
    assert audit["verdict"]["automatic_scaleup_authorized"] is False
    assert audit["evidence_boundary"]["boss_or_bootstrap_runs"] == 0
    assert audit["evidence_boundary"]["successor_scenes_generated"] == 0
    assert audit["evidence_boundary"]["final_holdout_accessed"] is False
