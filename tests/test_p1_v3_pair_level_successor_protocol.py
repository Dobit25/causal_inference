from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/manifests/p1_v3_pair_level_successor_protocol_freeze.json"
AUDIT = ROOT / "data/manifests/p1_v3_pair_level_successor_protocol_audit.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_protocol_replays_byte_exact_without_execution() -> None:
    result = subprocess.run(
        [sys.executable, "scripts/freeze_p1_v3_pair_level_successor_protocol.py", "--check"],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "execution remains forbidden" in result.stdout


def test_model_and_validator_statuses_are_exact() -> None:
    manifest = load(MANIFEST)
    assert set(manifest["model_statuses"]) == {
        "DIRECTED", "NO_DIRECT_DIRECTION_EVIDENCE", "PROCESSING_UNCERTAIN", "exhaustive"
    }
    assert manifest["model_statuses"]["exhaustive"] is True
    assert manifest["validator_statuses"]["precedence"] == [
        "INVALID_SCHEMA", "INVALID_MAPPING", "INVALID_QUOTE", "INVALID_FALSE_NO_EVIDENCE", "VALID"
    ]
    assert manifest["validator_statuses"]["invalid_action"] == "pair_level_abstain_without_retry_repair_or_direction_use"


def test_six_vote_completeness_and_agreement_are_frozen() -> None:
    manifest = load(MANIFEST)
    completeness = manifest["six_vote_completeness"]
    assert completeness["COMPLETE"] == "exactly_6_valid_pair_judgments"
    assert completeness["NEAR_COMPLETE"] == "exactly_5_valid_pair_judgments"
    assert completeness["INCOMPLETE"] == "at_most_4_valid_pair_judgments"
    assert completeness["invalid_vote_is_valid_abstention"] is False
    agreement = manifest["complete_only_agreement"]
    assert agreement["scope"] == "COMPLETE_only"
    assert agreement["VERY_HIGH"] == "6_same_direction_0_opposite_0_valid_abstention"
    assert agreement["HIGH"] == "5_same_direction_0_opposite_1_valid_abstention"
    assert agreement["MEDIUM"] == "4_same_direction_0_opposite_2_valid_abstentions"
    assert agreement["conflict_precedence"] is True


def test_hybrid_abstention_provenance_and_denominators_are_frozen() -> None:
    manifest = load(MANIFEST)
    hybrid = manifest["hybrid_policy"]
    assert hybrid["candidate_is_automatically_published"] is False
    assert hybrid["independent_calibration_and_statistical_veto_required"] is True
    assert hybrid["invalid_pair_action"] == "keep_undirected"
    assert hybrid["NEAR_COMPLETE_action"] == "keep_undirected"
    assert hybrid["INCOMPLETE_action"] == "keep_undirected"
    assert hybrid["closure_on_abstained_edge_provenance"] == "closure_propagated_not_semantic_selected"
    assert set(hybrid["direction_sources"]) == {"compelled", "semantic_selected", "closure_propagated", "unresolved"}
    metrics = manifest["denominators_and_metrics"]
    assert metrics["pair_validity"]["denominator"] == "all_pair_prompt_opportunities_including_invalid"
    assert metrics["end_to_end_coverage"]["denominator"] == "all_unresolved_parent_edge_opportunities_including_invalid_and_incomplete"
    assert metrics["invalid_records_excluded_from_denominators"] is False


def test_current_pilot_is_diagnostic_and_all_execution_is_forbidden() -> None:
    manifest, audit = load(MANIFEST), load(AUDIT)
    boundary = manifest["current_180_boundary"]
    assert boundary["responses"] == 180
    assert boundary["pair_records_expected_on_rescore"] == 957
    assert boundary["scientific_claim_use"] == "forbidden"
    assert boundary["threshold_or_gate_selection_use"] == "forbidden"
    assert boundary["overwrite_existing_artifacts"] == "forbidden"
    assert all(value is False for key, value in manifest["authorization"].items() if key != "next_action")
    assert audit["counts"] == {
        "api_calls": 0,
        "boss_or_bootstrap_fits": 0,
        "new_scenes_materialized": 0,
        "current_responses_rescored": 0,
        "synthetic_cases_generated": 0,
        "development_scenes_opened": 0,
        "calibration_scenes_opened": 0,
        "validation_scenes_opened": 0,
        "final_holdout_accessed": False,
    }

