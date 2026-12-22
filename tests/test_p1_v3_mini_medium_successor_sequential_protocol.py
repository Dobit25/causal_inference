from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / "data/manifests/p1_v3_mini_medium_successor_sequential_protocol.json"
AUDIT = ROOT / "data/manifests/p1_v3_mini_medium_successor_sequential_protocol_audit.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_protocol_refreeze_passes_and_is_offline() -> None:
    protocol = load(PROTOCOL)
    audit = load(AUDIT)
    assert protocol["status"] == "FROZEN_OFFLINE_SEQUENTIAL_PROTOCOL"
    assert audit["status"] == "PASS_OFFLINE_PROTOCOL_REFREEZE"
    assert all(audit["checks"].values())
    assert set(audit["counts"].values()) == {0}
    verdict = audit["verdict"]
    assert verdict["exact_identity_plan_offline_authorized"] is True
    assert verdict["identity_plan_created"] is False
    for key in (
        "scene_generation_authorized",
        "statistical_execution_authorized",
        "semantic_api_calls_authorized",
        "oracle_access_authorized",
        "final_holdout_access_authorized",
    ):
        assert verdict[key] is False


def test_sequential_maxima_and_looks_are_exact() -> None:
    protocol = load(PROTOCOL)
    cohorts = protocol["cohorts"]
    assert cohorts["method_development"]["maximum"] == 30
    assert cohorts["semantic_calibration"]["looks"] == [120, 160, 200, 240, 280, 320, 360, 400, 440]
    assert cohorts["semantic_calibration"]["maximum"] == 440
    assert cohorts["threshold_validation"]["looks"] == [160, 200, 240, 280, 320, 360, 400, 440, 480]
    assert cohorts["threshold_validation"]["maximum"] == 480
    assert cohorts["worst_case_new_scene_envelope"] == 950


def test_threshold_family_and_primary_policies_are_frozen() -> None:
    protocol = load(PROTOCOL)
    grid = protocol["statistical_parents"]["bootstrap_boss"]["threshold_grid"]
    assert grid == {
        "adjacency_stability": [0.6, 0.8, 0.95],
        "candidates": 6,
        "direction_stability": [0.8, 0.9],
    }
    certification = protocol["semantic_certification"]
    assert certification["primary_policies"] == {
        "full_automatic": ["VERY_HIGH", "HIGH"],
        "partial_automatic": ["VERY_HIGH", "HIGH"],
    }
    assert certification["high_guardrail"]["precision_floor"] == 0.90
    assert certification["high_guardrail"]["minimum_contributing_scenes"] == 60


def test_risk_diagnostics_and_fail_closed_rules_are_exact() -> None:
    protocol = load(PROTOCOL)
    inference = protocol["inference"]
    assert inference["precision"]["equivalent_precision_floor"] == 0.95
    assert inference["coverage"]["common_universe_scene_mean_floor"] == 0.20
    assert inference["total_familywise_failure_probability"] == 0.05
    assert protocol["diagnostics"]["ambiguous"]["calibration_subset"] == 120
    assert protocol["diagnostics"]["ambiguous"]["validation_subset"] == 120
    assert protocol["diagnostics"]["nonedge"]["calibration_subset"] == 80
    assert protocol["sequential_rules"]["futility"]["method"] == "deterministic_best_case_remaining_scenes"
    assert protocol["candidate_selection"]["no_safe_candidate"] == "stop_before_existing_final_holdout"


def test_protocol_replays_byte_exactly() -> None:
    result = subprocess.run(
        [sys.executable, "scripts/freeze_p1_v3_mini_medium_successor_sequential_protocol.py", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr

