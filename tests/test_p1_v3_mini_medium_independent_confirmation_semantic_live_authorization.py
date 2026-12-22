import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUTH = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_semantic_live_authorization.json"
AUDIT = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_semantic_live_authorization_audit.json"


def test_checkpoint_pins_scope_but_denies_stale_budget():
    auth = json.loads(AUTH.read_text(encoding="utf-8"))
    assert auth["status"] == "DENY_PENDING_FRESH_SPEND_AND_LIMIT_ATTESTATION"
    assert auth["semantic_smoke_authorized"] is False
    assert auth["authorized_logical_calls"] == 0
    assert auth["registered_future_smoke_logical_calls"] == 12
    assert auth["registered_future_provider_attempt_ceiling"] == 16
    assert len(auth["smoke_call_ids"]) == 12
    assert auth["automatic_full_run_authorized"] is False
    assert auth["oracle_scoring_access"] is False


def test_audit_records_zero_side_effects_and_official_rate():
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert audit["status"] == "PASS_CHECKPOINT_FAIL_CLOSED"
    assert audit["checks"]["budget_attestation_fresh"] is False
    assert audit["checks"]["live_execution_remains_blocked"] is True
    assert audit["evidence_boundary"]["api_calls"] == 0
    auth = json.loads(AUTH.read_text(encoding="utf-8"))
    assert auth["rate_card"]["rates"] == {
        "uncached_input": 0.75,
        "cached_input": 0.075,
        "output_including_reasoning": 4.5,
    }


def test_runner_preflight_and_execute_guard():
    runner = ROOT / "scripts/run_p1_v3_mini_medium_independent_confirmation_semantic.py"
    preflight = subprocess.run([sys.executable, str(runner)], cwd=ROOT, capture_output=True, text=True, check=True)
    result = json.loads(preflight.stdout)
    assert result["api_calls"] == 0
    assert result["semantic_smoke_authorized"] is False
    blocked = subprocess.run([sys.executable, str(runner), "--execute-smoke"], cwd=ROOT, capture_output=True, text=True)
    assert blocked.returncode != 0
    assert "semantic smoke remains fail-closed" in blocked.stderr
