import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GROUPS = ROOT / "data/manifests/p1_v3_six_vote_diagnostic_groups.jsonl"
AUDIT = ROOT / "data/manifests/p1_v3_six_vote_diagnostic_aggregation_audit.json"


def rows():
    return [json.loads(line) for line in GROUPS.read_text(encoding="utf-8").splitlines()]


def test_exact_group_inventory_and_independent_agreement():
    groups = rows()
    assert len(groups) == 144
    assert Counter(row["branch"] for row in groups) == {"BC": 117, "NONEDGE": 27}
    assert Counter(row["story_variant"] for row in groups) == {"full": 48, "partial": 48, "ambiguous": 48}
    assert all(row["production_reference_agree"] is True for row in groups)
    assert all(row["source_prompt_identities"] == ["P1", "P2", "P3", "P4", "P5", "P6"] for row in groups)
    assert all(len(row["source_record_ids"]) == 6 for row in groups)


def test_completeness_and_complete_only_agreement_are_frozen():
    groups = rows()
    assert Counter(row["completeness"] for row in groups) == {
        "COMPLETE": 93, "NEAR_COMPLETE": 11, "INCOMPLETE": 40,
    }
    complete = [row for row in groups if row["completeness"] == "COMPLETE"]
    assert Counter(row["agreement"] for row in complete) == {"UNCERTAIN": 73, "VERY_HIGH": 20}
    assert all(row["agreement"] == "NEAR_COMPLETE_DIAGNOSTIC_ONLY"
               for row in groups if row["completeness"] == "NEAR_COMPLETE")
    assert all(row["agreement"] == "INCOMPLETE_ABSTAIN"
               for row in groups if row["completeness"] == "INCOMPLETE")


def test_candidate_rates_keep_BC_and_nonedge_separate():
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert audit["by_branch"]["BC"]["semantic_candidates"] == 18
    assert audit["by_branch"]["BC"]["groups"] == 117
    assert audit["by_branch"]["NONEDGE"]["semantic_candidates"] == 2
    assert audit["by_branch"]["NONEDGE"]["groups"] == 27
    assert audit["by_branch_story"]["BC:full"]["semantic_candidates"] == 12
    assert audit["by_branch_story"]["BC:partial"]["semantic_candidates"] == 6
    assert audit["by_branch_story"]["BC:ambiguous"]["semantic_candidates"] == 0


def test_candidates_are_not_published_or_applied():
    groups = rows()
    assert sum(row["semantic_candidate"] for row in groups) == 20
    assert all(row["automatically_published"] is False and row["graph_applied"] is False for row in groups)
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert audit["checks"]["candidate_directions_published_or_applied"] is False
    assert audit["checks"]["oracle_accuracy_computed"] is False
    assert audit["checks"]["threshold_selected"] is False
    assert audit["evidence_boundary"]["oracle_records_read"] == 0
    assert audit["evidence_boundary"]["api_calls"] == 0


def test_no_oracle_or_gold_fields_enter_group_artifact():
    forbidden = {"oracle_dag", "oracle_cpdag", "oracle_direction", "gold_answer", "direction_correct"}
    assert all(not (forbidden & set(row)) for row in rows())
