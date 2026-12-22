import json
import subprocess
import sys
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_single_vs_bootstrap_comparison.yaml"
FREEZE = ROOT / "data/manifests/p1_v3_single_vs_bootstrap_protocol_freeze.json"
AUDIT = ROOT / "data/manifests/p1_v3_single_vs_bootstrap_protocol_audit.json"


def load_yaml(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_protocol_is_offline_and_holdout_sealed():
    protocol = load_yaml(CONFIG)
    assert protocol["evidence_boundary"] == {
        "bootstrap_boss_executions": 0,
        "single_boss_executions": 0,
        "cohorts_generated": 0,
        "semantic_api_calls": 0,
        "observations_loaded": False,
        "historical_results_modified": False,
        "existing_final_holdout_accessed": False,
    }
    assert protocol["cohorts"]["existing_final_holdout"] == {
        "scenes": 80,
        "status": "sealed",
        "access_authorized": False,
    }
    auth = protocol["authorization_after_freeze"]
    assert auth["offline_implementation_authorized"] is True
    assert not any(
        auth[key]
        for key in (
            "cohort_generation_authorized",
            "boss_execution_authorized",
            "bootstrap_execution_authorized",
            "semantic_api_calls_authorized",
            "final_holdout_access_authorized",
        )
    )


def test_protocol_isolates_the_two_scientific_comparisons():
    protocol = load_yaml(CONFIG)
    comparisons = protocol["comparisons"]
    assert comparisons["A0_to_successors"]["role"] == "descriptive_only"
    assert comparisons["A0_to_successors"]["causal_attribution"] == "forbidden"
    assert comparisons["A1_vs_B"]["isolates"] == "semantic_pipeline_change"
    assert comparisons["A1_vs_B"]["same_single_boss_parent_required"] is True
    assert comparisons["B_vs_C"]["isolates"] == "statistical_parent_change"
    assert comparisons["B_vs_C"]["common_semantic_response_required"] is True
    assert protocol["common_semantic_cache"]["independent_B_C_provider_calls"] == "forbidden"


def test_thresholds_resource_counts_and_risk_tiers_are_consistent():
    protocol = load_yaml(CONFIG)
    grid = protocol["bootstrap_boss"]["threshold_grid"]
    assert len(grid["adjacency_stability"]) * len(grid["direction_stability"]) == 15
    assert protocol["bootstrap_boss"]["repetitions"] == 200
    resources = protocol["resource_plan"]
    assert resources["bootstrap_boss_fits"]["single_boss_shared_A1_B"] == 840
    assert resources["bootstrap_boss_fits"]["bootstrap_boss_C"] == 168_000
    calls = resources["semantic_logical_calls"]
    assert calls["B_C_shared"] == 15_120
    assert calls["A1_development_and_validation"] == 1_320
    assert calls["nonedge_diagnostic"] == 1_800
    assert calls["maximum_total"] == 18_240
    risk = protocol["risk_control"]
    assert risk["certified_auto"]["orientation_precision_lower_confidence_bound_minimum"] == 0.95
    assert risk["certified_auto"]["common_universe_coverage_lower_confidence_bound_minimum"] == 0.20
    assert risk["review_required"]["point_orientation_precision_minimum"] == 0.90
    assert risk["sensitivity_only"]["point_orientation_precision_minimum"] == 0.85


def test_frozen_outputs_record_a_pass_without_execution():
    freeze = load_json(FREEZE)
    audit = load_json(AUDIT)
    assert freeze["status"] == "FROZEN_OFFLINE"
    assert freeze["verdict"]["protocol_frozen"] is True
    assert freeze["verdict"]["semantic_api_calls_authorized"] is False
    assert audit["status"] == "PASS_OFFLINE"
    assert audit["checks"]["historical_values_verified"] is True
    assert audit["checks"]["bootstrap_threshold_candidates"] == 15
    assert audit["evidence_boundary"]["semantic_api_calls"] == 0


def test_freeze_replays_byte_for_byte():
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts/freeze_p1_v3_single_vs_bootstrap_protocol.py"),
            "--check",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
