from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUTH = ROOT / "data/manifests/p1_v3_comparison_runtime_cost_pilot_live_authorization.json"
AUDIT = ROOT / "data/manifests/p1_v3_comparison_runtime_cost_pilot_live_authorization_audit.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_live_authorization_replays_byte_exact_without_execution() -> None:
    result = subprocess.run(
        [sys.executable, "scripts/freeze_p1_v3_comparison_runtime_cost_pilot_live_authorization.py", "--check"],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "execution not started" in result.stdout


def test_exact_engineering_scope_only() -> None:
    auth = load(AUTH)
    for key in ("pilot_scene_materialization", "single_boss_execution", "bootstrap_boss_execution", "semantic_api_calls"):
        assert auth[key] is True
    for key in ("materialize_840_successor_scenes", "access_existing_80_holdout", "scientific_threshold_selection"):
        assert auth[key] is False
    assert auth["pilot_scenes"] == 9
    assert auth["single_boss_fit_ceiling"] == 9
    assert auth["bootstrap_boss_fit_ceiling"] == 270
    assert auth["semantic_logical_call_ceiling"] == 180
    assert auth["provider_attempt_ceiling"] == 200
    assert auth["automatic_execution"] is False
    assert auth["execution_started_at_freeze"] is False


def test_authorization_does_not_outlive_balance_attestation() -> None:
    auth = load(AUTH)
    parent = load(ROOT / "data/manifests/p1_v3_comparison_runtime_cost_pilot_final_go_no_go.json")
    assert datetime.fromisoformat(auth["authorized_at_utc"]) <= datetime.fromisoformat(auth["expires_at_utc"])
    assert datetime.fromisoformat(auth["expires_at_utc"]) <= datetime.fromisoformat(
        parent["decision"]["attestation_expires_at_utc"]
    )


def test_executor_check_is_read_only() -> None:
    raw_root = ROOT / "results/raw/p1_v3_comparison_runtime_cost_pilot"
    before = sorted((path.relative_to(raw_root).as_posix(), path.stat().st_size) for path in raw_root.rglob("*") if path.is_file())
    result = subprocess.run(
        [sys.executable, "scripts/execute_p1_v3_comparison_runtime_cost_pilot_authorized.py"],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    expiry = datetime.fromisoformat(load(AUTH)["expires_at_utc"])
    if datetime.now(expiry.tzinfo) > expiry:
        assert result.returncode != 0
        assert "live authorization has expired" in result.stderr
    else:
        assert result.returncode == 0, result.stderr
        status = json.loads(result.stdout)
        assert status["status"] == "AUTHORIZED_WAITING_FOR_SEPARATE_EXECUTION_ORDER"
        assert status["execution_started"] is False
    after = sorted((path.relative_to(raw_root).as_posix(), path.stat().st_size) for path in raw_root.rglob("*") if path.is_file())
    assert after == before


def test_checkpoint_has_zero_execution_evidence() -> None:
    audit = load(AUDIT)
    assert audit["authorization"]["exact_pilot_scope_authorized"] is True
    assert audit["authorization"]["automatic_execution"] is False
    assert audit["authorization"]["execution_started"] is False
    assert audit["evidence_boundary"] == {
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
