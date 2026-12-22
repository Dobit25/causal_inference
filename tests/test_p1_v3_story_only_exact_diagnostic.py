import json
from pathlib import Path

from fourgraph.semantic_pair_contract_v2 import StablePair
from fourgraph.semantic_pair_contract_v3 import render_cause_effect_prompt


ROOT = Path(__file__).resolve().parents[1]


def read_jsonl(relative):
    return [json.loads(line) for line in (ROOT / relative).read_text(encoding="utf-8").splitlines() if line.strip()]


def test_story_only_prompt_contains_no_graph_context():
    prompt = render_cause_effect_prompt(
        prompt_id="P1",
        story="Amber index directly influences Beryl index.",
        pairs=(StablePair("pair_001", "Amber index", "Beryl index", "X000", "X001"),),
    )
    assert "PUBLIC STORY" in prompt and "STABLE REQUESTED PAIRS" in prompt
    assert "BOSS" not in prompt and "CPDAG" not in prompt
    assert "X000" not in prompt and "X001" not in prompt


def test_story_only_exact_input_identity_and_workload():
    rows = read_jsonl("data/manifests/p1_v3_story_only_exact_input_manifest.jsonl")
    assert len(rows) == len({row["call_id"] for row in rows}) == 108
    assert sum(row["pair_count"] for row in rows) == 558
    assert all(row["model_visible_graph_context"]["kind"] == "none_story_only" for row in rows)
    for row in rows:
        pairs = [(pair["node_a_id"], pair["node_b_id"]) for pair in row["pairs"]]
        assert pairs == sorted(pairs)


def test_story_only_exact_outputs_and_metrics_are_frozen():
    pairs = read_jsonl("data/manifests/p1_v3_story_only_exact_pair_records.jsonl")
    groups = read_jsonl("data/manifests/p1_v3_story_only_exact_groups.jsonl")
    paired = read_jsonl("data/manifests/p1_v3_cached_subset_vs_story_only_exact_paired_groups.jsonl")
    audit = json.loads((ROOT / "data/manifests/p1_v3_story_only_exact_execution_audit.json").read_text(encoding="utf-8"))
    assert (len(pairs), len(groups), len(paired)) == (558, 93, 93)
    assert all(row["production_reference_agree"] for row in pairs)
    assert all(row["production_reference_agree"] for row in groups)
    assert audit["S0_EXACT"]["valid_pairs"] == 396
    assert audit["S0_EXACT"]["semantic_candidates"] == 10
    assert audit["usage"]["logical_calls"] == audit["usage"]["provider_attempts"] == 108
    assert audit["counts"]["production_reference_pair_agreements"] == 558
    assert audit["evidence_boundary"]["oracle_records_read"] == 0


def test_three_way_comparison_uses_exact_same_scored_denominator():
    audit = json.loads((ROOT / "data/manifests/p1_v3_story_only_exact_execution_audit.json").read_text(encoding="utf-8"))
    assert audit["S0_EXACT"]["pair_records"] == 558
    assert audit["comparison_context"]["S1_full_CPDAG"]["pair_records"] == 558
    assert audit["comparison_context"]["S2A_compact_pair_context"]["pair_records"] == 558
    assert audit["verdict"]["direction_accuracy_or_scientific_superiority_established"] is False
