import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read_jsonl(relative: str):
    return [
        json.loads(line)
        for line in (ROOT / relative).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def test_successor_input_identity_is_exact_and_unique():
    rows = read_jsonl("data/manifests/p1_v3_cpdag_conditioned_v2_input_manifest.jsonl")
    assert len(rows) == 108
    assert len({row["call_id"] for row in rows}) == 108
    assert sum(row["pair_count"] for row in rows) == 558
    assert {row["story_variant"] for row in rows} == {"full", "partial", "ambiguous"}
    assert {row["prompt_variant"] for row in rows} == {"P1", "P2", "P3", "P4", "P5", "P6"}
    for row in rows:
        canonical_pairs = [(pair["node_a_id"], pair["node_b_id"]) for pair in row["pairs"]]
        assert canonical_pairs == sorted(canonical_pairs)


def test_successor_artifacts_cover_exact_paired_workload():
    pairs = read_jsonl("data/manifests/p1_v3_cpdag_conditioned_v2_pair_records.jsonl")
    groups = read_jsonl("data/manifests/p1_v3_cpdag_conditioned_v2_groups.jsonl")
    paired = read_jsonl("data/manifests/p1_v3_story_only_vs_cpdag_v2_paired_groups.jsonl")
    assert len(pairs) == 558
    assert len(groups) == 93
    assert len(paired) == 93
    assert all(row["production_reference_agree"] for row in pairs)
    assert all(row["production_reference_agree"] for row in groups)
    assert all(not row["automatically_published"] and not row["graph_applied"] for row in groups)


def test_successor_metrics_and_evidence_boundary_are_frozen():
    audit = json.loads(
        (ROOT / "data/manifests/p1_v3_story_only_vs_cpdag_v2_execution_audit.json").read_text(encoding="utf-8")
    )
    assert audit["status"] == "PASS_CONTROLLED_DIAGNOSTIC_COMPLETE"
    assert audit["S0"]["valid_pairs"] == 390
    assert audit["S1"]["valid_pairs"] == 367
    assert audit["S0"]["semantic_candidates"] == 11
    assert audit["S1"]["semantic_candidates"] == 7
    assert audit["usage"]["logical_calls"] == 108
    assert audit["usage"]["provider_attempts"] == 108
    assert audit["evidence_boundary"] == {
        "api_logical_calls": 108,
        "cohort_or_holdout_accessed": False,
        "new_boss_or_bootstrap_fits": 0,
        "oracle_records_read": 0,
    }
    assert audit["checks"]["Oracle_accuracy_computed"] is False
    assert audit["checks"]["directions_applied"] is False


def test_predecessor_execution_is_explicitly_invalidated():
    incident = json.loads(
        (ROOT / "data/manifests/p1_v3_cpdag_conditioned_v1_execution_incident.json").read_text(encoding="utf-8")
    )
    assert incident["status"] == "INVALID_EXECUTION_INPUT_IDENTITY_DRIFT"
    assert incident["scientific_interpretation_allowed"] is False
    assert incident["observed_drift"] == {
        "pair_mapping_rows": 90,
        "prompt_hash_rows": 108,
        "total_rows": 108,
    }
