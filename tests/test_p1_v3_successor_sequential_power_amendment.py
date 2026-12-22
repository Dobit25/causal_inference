from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from fourgraph.sequential_evidence import (
    coverage_e_value,
    crosses,
    minimum_zero_error_scenes,
    risk_e_value,
)


ROOT = Path(__file__).resolve().parents[1]


def load(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def test_e_process_supports_risk_coverage_and_guardrail_targets() -> None:
    risk = risk_e_value(0, 120, 0.05, [0.005, 0.01, 0.02, 0.03, 0.04])
    bad_risk = risk_e_value(12, 120, 0.05, [0.005, 0.01, 0.02, 0.03, 0.04])
    coverage = coverage_e_value(70, 120, 0.20, [0.25, 0.30, 0.35, 0.43])
    assert bool(crosses(risk, 0.0125))
    assert not bool(crosses(bad_risk, 0.0125))
    assert bool(crosses(coverage, 0.0125))
    assert minimum_zero_error_scenes(0.10, 0.025, [0.005, 0.01, 0.02, 0.04, 0.06, 0.08]) == 46


def test_requested_compact_design_is_rejected_without_lowering_gates() -> None:
    power = load("data/manifests/p1_v3_successor_sequential_power_amendment.json")
    assert power["status"] == "PASS_WITH_REVISED_MAXIMA"
    assert power["verdict"]["requested_30_240_280_has_target_power"] is False
    assert power["calibration"]["requested_joint_power"] < 0.80
    assert power["validation"]["requested_power"] < 0.80
    assert power["confidence_sequence"]["risk_target"] == 0.05
    assert power["confidence_sequence"]["coverage_target"] == 0.20


def test_revised_maxima_and_sequential_savings_are_frozen() -> None:
    power = load("data/manifests/p1_v3_successor_sequential_power_amendment.json")
    assert power["verdict"]["revised_design_has_target_power"] is True
    assert power["verdict"]["recommended_calibration_maximum"] == 440
    assert power["verdict"]["recommended_validation_maximum"] == 480
    assert power["calibration"]["by_maximum"][-2]["joint_power"] >= 0.80
    assert power["validation"]["by_maximum"][-1]["good_candidate_power"] >= 0.80
    expected = power["resource_forecast"]["observed_like_expected"]
    worst = power["resource_forecast"]["recommended_worst_case"]
    assert expected["new_scene_envelope"] < worst["new_scene_envelope"]
    assert expected["semantic_calls"] < worst["semantic_calls"]


def test_familywise_and_diagnostic_guards_pass() -> None:
    power = load("data/manifests/p1_v3_successor_sequential_power_amendment.json")
    fwer = power["familywise_null_simulation"]
    assert fwer["calibration_any_false_certification_estimate"] <= 0.025
    assert fwer["validation_any_false_certification_estimate"] <= 0.025
    assert power["ambiguous_gate"]["scenes_per_phase"] == 120
    assert power["ambiguous_gate"]["minimum_zero_failure_scenes_from_e_process"] == 101
    assert power["ambiguous_gate"]["zero_failure_design_crosses_gate"] is True
    assert power["high_guardrail"]["minimum_contributing_scenes"] == 60


def test_checkpoint_is_offline_and_does_not_create_identity_plan() -> None:
    audit = load("data/manifests/p1_v3_successor_sequential_power_amendment_audit.json")
    assert all(audit["checks"].values())
    assert audit["verdict"]["new_identity_plan_created"] is False
    assert audit["verdict"]["live_execution_authorized"] is False
    assert set(audit["evidence_boundary"].values()) <= {0, False}
    cohort = load("data/manifests/p1_v3_successor_sequential_cohort_amendment.json")
    assert cohort["identity_plan_created"] is False
    assert cohort["scenes_materialized"] == 0
    assert cohort["existing_final_holdout"]["status"] == "sealed_unchanged"


def test_amendment_replays_byte_exactly() -> None:
    result = subprocess.run(
        [sys.executable, "scripts/design_p1_v3_successor_sequential_power_amendment.py", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr

