import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def read_jsonl(relative):
    return [json.loads(line) for line in (ROOT / relative).read_text(encoding="utf-8").splitlines() if line.strip()]


def test_batch3_input_allocation_is_exact_and_nonduplicated():
    rows = read_jsonl("data/manifests/p1_v3_story_only_batch3_input_manifest.jsonl")
    assert len(rows) == len({row["call_id"] for row in rows}) == 216
    assert sum(row["pair_count"] for row in rows) == 558
    assert Counter(row["pair_count"] for row in rows) == {2: 90, 3: 126}
    assert max(row["pair_count"] for row in rows) == 3
    identities = [
        (row["pilot_id"], row["story_variant"], row["prompt_variant"], pair["node_a_id"], pair["node_b_id"])
        for row in rows for pair in row["pairs"]
    ]
    assert len(identities) == len(set(identities)) == 558
    assert all(row["batch_context"]["kind"] == "none_story_only" for row in rows)


def test_batch3_outputs_preserve_six_vote_group_universe():
    pairs = read_jsonl("data/manifests/p1_v3_story_only_batch3_pair_records.jsonl")
    groups = read_jsonl("data/manifests/p1_v3_story_only_batch3_groups.jsonl")
    paired = read_jsonl("data/manifests/p1_v3_story_only_exact_vs_batch3_paired_groups.jsonl")
    assert (len(pairs), len(groups), len(paired)) == (558, 93, 93)
    assert all(row["production_reference_agree"] for row in pairs)
    assert all(row["production_reference_agree"] for row in groups)
    assert all(len(row["source_record_ids"]) == 6 for row in groups)


def test_batch3_metrics_and_evidence_boundary_are_frozen():
    audit = json.loads((ROOT / "data/manifests/p1_v3_story_only_batch3_execution_audit.json").read_text(encoding="utf-8"))
    assert audit["status"] == "PASS_CONTROLLED_DIAGNOSTIC_COMPLETE"
    assert audit["S0_EXACT"]["valid_pairs"] == 396
    assert audit["S2B_BATCH3"]["valid_pairs"] == 412
    assert audit["S0_EXACT"]["semantic_candidates"] == 10
    assert audit["S2B_BATCH3"]["semantic_candidates"] == 13
    assert audit["usage"]["logical_calls"] == audit["usage"]["provider_attempts"] == 216
    assert audit["counts"]["production_reference_pair_agreements"] == 558
    assert audit["checks"]["maximum_pairs_per_call"] == 3
    assert audit["evidence_boundary"]["oracle_records_read"] == 0


def test_retained_candidate_directions_are_stable():
    paired = read_jsonl("data/manifests/p1_v3_story_only_exact_vs_batch3_paired_groups.jsonl")
    retained = [row for row in paired if row["S0_EXACT"]["semantic_candidate"] and row["S2B_BATCH3"]["semantic_candidate"]]
    assert len(retained) == 9
    assert all(row["S0_EXACT"]["candidate_direction"] == row["S2B_BATCH3"]["candidate_direction"] for row in retained)
