from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data/manifests/p1_v3_comparison_runtime_cost_pilot_final_go_no_go.json"
AUDIT = ROOT / "data/manifests/p1_v3_comparison_runtime_cost_pilot_final_go_no_go_audit.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_final_decision_replays_byte_exact() -> None:
    result = subprocess.run(
        [sys.executable, "scripts/freeze_p1_v3_comparison_runtime_cost_pilot_final_go_no_go.py", "--check"],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "execution remains forbidden" in result.stdout


def test_go_is_ready_but_not_authorized() -> None:
    manifest, audit = load(MANIFEST), load(AUDIT)
    assert manifest["status"] == "GO_READY_EXECUTION_FORBIDDEN"
    assert manifest["decision"]["decision"] == "GO_READY_NOT_AUTHORIZED"
    assert all(manifest["checks"].values())
    assert manifest["authorization"]["pilot_execution_authorized"] is False
    assert manifest["authorization"]["creates_live_authorization"] is False
    assert audit["verdict"]["all_go_criteria_passed"] is True
    assert audit["verdict"]["pilot_execution_authorized"] is False


def test_balance_was_fresh_and_sufficient_at_decision() -> None:
    manifest = load(MANIFEST)
    decision = datetime.fromisoformat(manifest["decision"]["evaluated_at_utc"])
    expiry = datetime.fromisoformat(manifest["decision"]["attestation_expires_at_utc"])
    assert decision <= expiry
    budget = manifest["budget"]
    assert budget["current_spend_usd"] == pytest.approx(5.68)
    assert budget["headroom_usd"] == pytest.approx(9.32)
    assert budget["headroom_to_conservative_reserve_ratio"] > 1.0
    assert budget["hard_limit_enforced"] == "not_attested"


def test_exact_scope_and_zero_execution_boundary() -> None:
    manifest = load(MANIFEST)
    workload = manifest["registered_workload"]
    assert workload["pilot_scenes"] == 9
    assert workload["single_boss_fits"] == 9
    assert workload["bootstrap_measured_fits"] == 270
    assert workload["semantic_logical_calls"] == 180
    assert workload["provider_attempt_ceiling"] == 200
    assert workload["scientific_bootstrap_repetitions"] == 0
    assert manifest["evidence_boundary"] == {
        "pilot_scenes_materialized": 0,
        "scientific_scenes_materialized": 0,
        "single_boss_fits": 0,
        "bootstrap_boss_fits": 0,
        "semantic_api_calls": 0,
        "input_tokens": 0,
        "output_tokens": 0,
        "new_spend_usd": 0.0,
        "final_holdout_accessed": False,
    }
    assert manifest["checks"]["live_authorization_absent"] is True
    assert manifest["checks"]["raw_execution_root_absent"] is True
