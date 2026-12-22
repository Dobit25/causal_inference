import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PREFIX = "p1_v3_mini_medium_independent_confirmation"


def rows(name: str):
    path = ROOT / "data" / "manifests" / name
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def test_statistical_workload_and_candidates_are_exact():
    audit = json.loads((ROOT / "data/manifests" / f"{PREFIX}_statistical_parent_preflight_audit.json").read_text(encoding="utf-8"))
    assert audit["status"] == "PASS_OFFLINE_PREFLIGHT_FREEZE"
    assert audit["counts"]["single_boss_fits"] == 20
    assert audit["counts"]["bootstrap_boss_fits"] == 4000
    assert audit["counts"]["candidate_parents"] == 300
    assert audit["counts"]["valid_candidate_parents"] + audit["counts"]["invalid_candidate_parents"] == 300
    candidates = rows(f"{PREFIX}_candidate_parents.jsonl")
    assert len(candidates) == 300
    assert len({(row["study_id"], row["candidate_id"]) for row in candidates}) == 300


def test_pair_pool_is_oracle_blind_and_inputs_are_exact():
    pools = rows(f"{PREFIX}_pair_pool.jsonl")
    inputs = rows(f"{PREFIX}_semantic_inputs.jsonl")
    assert len(pools) == 20
    assert all(row["oracle_used_for_selection"] is False for row in pools)
    assert sum(row["pair_count"] for row in pools) == 119
    assert len(inputs) == 360
    assert len({row["call_id"] for row in inputs}) == 360
    assert {row["story_variant"] for row in inputs} == {"full", "partial", "ambiguous"}
    assert {row["prompt_variant"] for row in inputs} == {"P1", "P2", "P3", "P4", "P5", "P6"}
    assert all(row["oracle_fields_present"] is False for row in inputs)
    assert not any("oracle" in row["prompt"].lower() for row in inputs)


def test_smoke_and_execution_boundary_are_frozen():
    smoke = rows(f"{PREFIX}_smoke_manifest.jsonl")
    freeze = json.loads((ROOT / "data/manifests" / f"{PREFIX}_statistical_parent_preflight_freeze.json").read_text(encoding="utf-8"))
    assert len(smoke) == 12
    assert len({row["call_id"] for row in smoke}) == 12
    assert freeze["semantic_plan"]["exact_inputs_per_model"] == 360
    assert freeze["semantic_plan"]["primary_model"] == "gpt-5.4-mini-2026-03-17"
    assert freeze["semantic_plan"]["comparator_enabled"] is False
    assert freeze["evidence_boundary"] == {
        "api_calls": 0,
        "existing_p1_holdout_access": False,
        "live_semantic_execution_authorized": False,
        "oracle_graph_scoring": False,
        "oracle_pair_selection": False,
        "semantic_responses": 0,
    }


def test_extreme_runtime_observation_is_not_hidden():
    audit = json.loads((ROOT / "data/manifests" / f"{PREFIX}_statistical_parent_preflight_audit.json").read_text(encoding="utf-8"))
    assert audit["fit_time_seconds"]["fits_over_60_seconds"] == len(audit["execution_incidents"])
    assert all(row["handling"] == "retained_as_observed_no_rerun_no_result_selection" for row in audit["execution_incidents"])
