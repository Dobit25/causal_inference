from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/manifests/p1_v3_comparison_runtime_cost_pilot_live_preflight.json"
AUDIT = ROOT / "data/manifests/p1_v3_comparison_runtime_cost_pilot_live_preflight_audit.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_preflight_replays_byte_exact() -> None:
    result = subprocess.run(
        [sys.executable, "scripts/freeze_p1_v3_comparison_runtime_cost_pilot_live_preflight.py", "--check"],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "execution remains forbidden" in result.stdout


def test_runner_preflight_is_read_only_and_exact() -> None:
    raw = ROOT / "results/raw/p1_v3_comparison_runtime_cost_pilot"
    before = sorted((path.relative_to(raw).as_posix(), path.stat().st_size) for path in raw.rglob("*") if path.is_file())
    result = subprocess.run(
        [sys.executable, "scripts/run_p1_v3_comparison_runtime_cost_pilot.py"],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr
    record = json.loads(result.stdout)
    assert record == {
        "mode": "offline_preflight",
        "pilot_identity_plans": 9,
        "registered_single_boss_fits": 9,
        "registered_bootstrap_fits": 270,
        "registered_semantic_calls": 180,
        "api_calls": 0,
        "scenes_materialized": 0,
        "execution_authorized": False,
    }
    after = sorted((path.relative_to(raw).as_posix(), path.stat().st_size) for path in raw.rglob("*") if path.is_file())
    assert after == before


def test_runner_execute_guard_was_recorded_at_preflight() -> None:
    audit = load(AUDIT)
    assert audit["verdict"]["runner_execution_guard_passed"] is True
    assert audit["verdict"]["pilot_execution_authorized"] is False


def test_fresh_attestation_and_capacity_are_recorded_without_authorization() -> None:
    manifest, audit = load(MANIFEST), load(AUDIT)
    attestation = manifest["balance_attestation"]
    assert attestation["current_project_spend_usd"] == pytest.approx(5.68)
    assert attestation["project_spend_limit_usd"] == pytest.approx(15.0)
    assert attestation["calculated_headroom_usd"] == pytest.approx(9.32)
    assert attestation["fresh_at_freeze"] is True
    assert attestation["hard_limit_unknown_warning"] is True
    assert manifest["environment"]["capacity_passed"] is True
    assert manifest["environment"]["secret_values_captured"] is False
    assert manifest["authorization"]["pilot_execution_authorized"] is False
    assert audit["verdict"]["offline_preflight_passed"] is True
    assert audit["verdict"]["pilot_execution_authorized"] is False


def test_zero_execution_boundary_and_registered_ceilings() -> None:
    manifest = load(MANIFEST)
    assert manifest["workload"]["semantic_logical_calls"] == 180
    assert manifest["workload"]["provider_attempt_ceiling"] == 200
    assert manifest["workload"]["bootstrap_measured_fits"] == 270
    assert manifest["evidence_boundary"] == {
        "pilot_scenes_materialized": 0,
        "scientific_scenes_materialized": 0,
        "single_boss_fits": 0,
        "bootstrap_boss_fits": 0,
        "semantic_api_calls": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "final_holdout_accessed": False,
    }


def test_runner_safe_rate_limits_are_below_attested_limits() -> None:
    limits = load(MANIFEST)["rate_limits"]
    assert limits["runner_safe_rpm"] < limits["attested_project_rpm"]
    assert limits["runner_safe_tpm"] < limits["attested_project_tpm"]
    assert limits["runner_safe_rpm"] == 15
    assert limits["runner_safe_tpm"] == 45000
