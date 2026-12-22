import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def test_workload_scenarios_match_registered_design():
    preflight = load("data/manifests/p1_v3_successor_runtime_cost_budget_preflight.json")
    dev = preflight["scenarios"]["method_development_only"]
    expected = preflight["scenarios"]["expected_sequential"]
    worst = preflight["scenarios"]["worst_case_registered_maxima"]
    assert dev["scenes"]["total"] == 30
    assert dev["semantic_calls"]["total"] == 630
    assert dev["statistical_workload"]["bootstrap_boss_fits"] == 6000
    assert expected["scenes"]["total"] == 411
    assert expected["semantic_calls"]["total"] == 7969
    assert expected["statistical_workload"]["bootstrap_boss_fits"] == 82200
    assert worst["scenes"]["total"] == 950
    assert worst["semantic_calls"]["total"] == 14430
    assert worst["statistical_workload"]["bootstrap_boss_fits"] == 190000


def test_costs_derive_from_observed_mini_medium_usage():
    preflight = load("data/manifests/p1_v3_successor_runtime_cost_budget_preflight.json")
    baseline = preflight["measurement_basis"]["semantic"]
    assert baseline["observed_calls"] == 360
    assert abs(baseline["accounted_cost_usd_per_call"] - 1.3779135 / 360) < 1e-12
    assert abs(preflight["scenarios"]["method_development_only"]["cost_projection_usd"]["point"] - 2.411348625) < 1e-9
    assert abs(preflight["scenarios"]["expected_sequential"]["cost_projection_usd"]["point"] - 30.5016463375) < 1e-9
    assert abs(preflight["scenarios"]["worst_case_registered_maxima"]["cost_projection_usd"]["point"] - 55.231366125) < 1e-9


def test_budget_policy_requires_fresh_phase_scoped_authorization():
    preflight = load("data/manifests/p1_v3_successor_runtime_cost_budget_preflight.json")
    policy = preflight["budget_policy"]
    assert policy["fresh_platform_spend_attestation_required_before_any_live_phase"] is True
    assert policy["phase_scoped_authorization_required"] is True
    assert policy["registered_look_scoped_budget_stop_required"] is True
    assert policy["automatic_rollover_between_phases"] is False
    assert preflight["decision"]["whole_study_live_authorized"] is False


def test_audit_records_no_live_side_effect_and_no_execution_permission():
    audit = load("data/manifests/p1_v3_successor_runtime_cost_budget_preflight_audit.json")
    assert audit["status"] == "PASS_OFFLINE_PREFLIGHT"
    assert audit["checks"]["live_side_effects"] == 0
    assert all(value == 0 for key, value in audit["evidence_boundary"].items() if key.endswith(("generated", "fits", "calls", "materialized")))
    assert audit["authorization"]["method_development_execution_authorized"] is False
    assert audit["authorization"]["scene_materialization_authorized"] is False
    assert audit["authorization"]["semantic_api_calls_authorized"] is False


def test_preflight_replays_byte_for_byte():
    result = subprocess.run(
        [sys.executable, "scripts/build_p1_v3_successor_runtime_cost_budget_preflight.py", "--check"],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
