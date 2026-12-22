import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load_json(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def load_jsonl(path: str):
    return [json.loads(line) for line in (ROOT / path).read_text(encoding="utf-8").splitlines()]


def test_smoke_execution_passes_all_preregistered_gates():
    audit = load_json("data/manifests/p1_v3_pilot_v2_smoke_execution_audit.json")
    assert audit["status"] == "PASS"
    assert audit["all_smoke_gates_pass"] is True
    assert all(audit["gates"].values())
    assert audit["counts"] == {
        "logical_calls": 12,
        "pair_judgments": 186,
        "provider_attempts": 12,
        "retries": 0,
        "strict_contract_valid_calls": 12,
    }


def test_smoke_scores_are_exact_first_attempt_model_outputs():
    scores = load_jsonl("data/manifests/p1_v3_pilot_v2_smoke_scores.jsonl")
    smoke = load_jsonl("data/manifests/p1_v3_pilot_v2_smoke_manifest.jsonl")
    assert [row["call_id"] for row in scores] == [row["call_id"] for row in smoke]
    assert [row["smoke_order"] for row in scores] == list(range(1, 13))
    assert all(row["strict_contract_valid"] for row in scores)
    assert all(row["first_attempt_success"] for row in scores)
    assert {row["model_snapshot"] for row in scores} == {"gpt-5.4-nano-2026-03-17"}


def test_smoke_does_not_expand_authorized_scope():
    audit = load_json("data/manifests/p1_v3_pilot_v2_smoke_execution_audit.json")
    boundary = audit["evidence_boundary"]
    assert boundary["full_108_started"] is False
    assert boundary["boss_or_bootstrap_runs"] == 0
    assert boundary["successor_scenes_generated"] == 0
    assert boundary["historical_cohorts_accessed"] is False
    assert boundary["final_holdout_accessed"] is False
    assert audit["verdict"]["automatic_full_execution_authorized"] is False


def test_smoke_cost_and_token_telemetry_are_complete():
    audit = load_json("data/manifests/p1_v3_pilot_v2_smoke_execution_audit.json")
    assert audit["tokens"] == {
        "cached_input": 0,
        "input": 9212,
        "output_including_reasoning": 4520,
        "reasoning": 0,
    }
    assert 0 < audit["cost"]["accounted_usd"] < audit["cost"]["hard_cap_usd"]
