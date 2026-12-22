import json
from pathlib import Path

from fourgraph.semantic_pair_compact import load_template, render_compact_prompt
from fourgraph.semantic_pair_contract_v2 import StablePair


ROOT = Path(__file__).resolve().parents[1]


def read_jsonl(relative):
    return [json.loads(line) for line in (ROOT / relative).read_text(encoding="utf-8").splitlines() if line.strip()]


def test_compact_prompt_is_pair_specific_and_excludes_full_cpdag():
    prompt = render_compact_prompt(
        prompt_id="P1",
        story="Amber index directly influences Beryl index.",
        pairs=(StablePair("pair_001", "Amber index", "Beryl index", "X000", "X001"),),
        template=load_template(ROOT / "prompts/p1_semantic_pair_context_compact_v1.md"),
    )
    assert "unresolved observational adjacencies from BOSS" in prompt
    assert "Amber index" in prompt and "Beryl index" in prompt
    assert "DIRECTED EDGES" not in prompt
    assert "UNDIRECTED EDGES" not in prompt
    assert "X000" not in prompt and "X001" not in prompt


def test_s2a_exact_workload_and_deterministic_pair_order():
    rows = read_jsonl("data/manifests/p1_v3_compact_pair_context_input_manifest.jsonl")
    assert len(rows) == 108
    assert len({row["call_id"] for row in rows}) == 108
    assert sum(row["pair_count"] for row in rows) == 558
    for row in rows:
        pairs = [(pair["node_a_id"], pair["node_b_id"]) for pair in row["pairs"]]
        assert pairs == sorted(pairs)
        assert row["pair_specific_statistical_context"]["kind"] == "unresolved_BOSS_adjacencies_no_direction_evidence"


def test_s2a_outputs_and_metrics_are_frozen():
    pairs = read_jsonl("data/manifests/p1_v3_compact_pair_context_pair_records.jsonl")
    groups = read_jsonl("data/manifests/p1_v3_compact_pair_context_groups.jsonl")
    paired = read_jsonl("data/manifests/p1_v3_story_only_vs_compact_pair_context_paired_groups.jsonl")
    audit = json.loads((ROOT / "data/manifests/p1_v3_story_only_vs_compact_pair_context_execution_audit.json").read_text(encoding="utf-8"))
    assert (len(pairs), len(groups), len(paired)) == (558, 93, 93)
    assert all(row["production_reference_agree"] for row in pairs)
    assert all(row["production_reference_agree"] for row in groups)
    assert audit["S2A"]["valid_pairs"] == 375
    assert audit["S2A"]["semantic_candidates"] == 7
    assert audit["usage"]["logical_calls"] == audit["usage"]["provider_attempts"] == 108
    assert audit["evidence_boundary"]["oracle_records_read"] == 0


def test_comparability_caveat_prevents_overclaiming():
    addendum = json.loads((ROOT / "data/manifests/p1_v3_compact_pair_context_comparability_addendum.json").read_text(encoding="utf-8"))
    assert addendum["status"] == "PASS_WITH_BASELINE_COMPARABILITY_CAVEAT"
    assert addendum["comparisons"]["S1_vs_S2A"]["same_requested_pairs"] is True
    assert addendum["comparisons"]["S0_vs_S2A"]["interpretation"] == "descriptive_reference_only"
    assert addendum["scientific_claim_allowed"] is False
