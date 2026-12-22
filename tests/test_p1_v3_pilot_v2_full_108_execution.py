import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load_json(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def load_jsonl(path: str):
    return [json.loads(line) for line in (ROOT / path).read_text(encoding="utf-8").splitlines()]


def test_full_execution_stopped_on_registered_terminal_contract_failure():
    audit = load_json("data/manifests/p1_v3_pilot_v2_full_108_execution_audit.json")
    assert audit["status"] == "STOPPED_FAIL_CLOSED_REDESIGN_REQUIRED"
    assert audit["pilot_completed"] is False
    assert audit["all_full_gates_pass"] is False
    assert audit["terminal_failure"] == {
        "attempt": 0,
        "call_id": "SYNPILOT003:partial:P2:v2",
        "error_message": "direction conflicts with evidence_quote",
        "error_type": "StablePairContractError",
        "response_sha256": "DD32CBBAF2AD854B6EBCC3413A6C3F3D92ED51AC336ACDA7BB2D0351149B8050",
        "retryable": False,
    }


def test_full_execution_reused_smoke_and_did_not_continue_after_failure():
    audit = load_json("data/manifests/p1_v3_pilot_v2_full_108_execution_audit.json")
    counts = audit["counts"]
    assert counts["smoke_cache_reused"] == 12
    assert counts["new_provider_responses"] == 8
    assert counts["new_completed_logical_calls"] == 7
    assert counts["total_completed_logical_calls"] == 19
    assert counts["unstarted_logical_inputs"] == 88
    assert counts["incomplete_logical_inputs_total"] == 89
    assert counts["retries"] == 0


def test_full_execution_scores_separate_cache_from_new_responses():
    scores = load_jsonl("data/manifests/p1_v3_pilot_v2_full_108_execution_scores.jsonl")
    assert len(scores) == 20
    assert sum(row["cache_origin"] == "smoke" for row in scores) == 12
    assert sum(row["cache_origin"] == "full_new" for row in scores) == 8
    assert sum(row["strict_contract_valid"] for row in scores) == 19
    assert sum(row["status"] == "terminal_response_contract_error" for row in scores) == 1


def test_failed_full_execution_keeps_scientific_boundaries_closed():
    audit = load_json("data/manifests/p1_v3_pilot_v2_full_108_execution_audit.json")
    assert audit["verdict"]["continue_current_full_execution"] is False
    assert audit["verdict"]["automatic_retry_terminal_item"] is False
    assert audit["verdict"]["continue_to_successor_study"] is False
    assert audit["cost"]["full_108_projection_usd"] is None
    assert audit["evidence_boundary"] == {
        "boss_or_bootstrap_runs": 0,
        "final_holdout_accessed": False,
        "historical_cohorts_accessed": False,
        "prompt_model_or_validator_changed_during_run": False,
        "successor_scenes_generated": 0,
    }
