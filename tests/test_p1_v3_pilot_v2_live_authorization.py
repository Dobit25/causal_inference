import importlib.util
import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
AUTH = ROOT / "data/manifests/p1_v3_pilot_v2_live_authorization.json"
AUDIT = ROOT / "data/manifests/p1_v3_pilot_v2_live_authorization_audit.json"
CONFIG = ROOT / "configs/p1_v3_runtime_cost_pilot_v2_preflight.yaml"


def load_runner():
    path = ROOT / "scripts/run_p1_v3_runtime_cost_pilot_v2.py"
    spec = importlib.util.spec_from_file_location("pilot_v2_runner_authorization", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_checkpoint_authorizes_only_exact_smoke_scope():
    authorization = json.loads(AUTH.read_text(encoding="utf-8"))
    assert authorization["authorization_status"] == "eligible_waiting_for_separate_run_order"
    assert authorization["live_smoke"] is True
    assert authorization["live_full_108"] is False
    assert authorization["automatic_execution"] is False
    assert authorization["execution_started"] is False
    assert len(authorization["exact_smoke_call_ids"]) == 12
    assert authorization["exact_smoke_call_ids"] == [
        *(f"SYNPILOT004:full:P{i}:v2" for i in range(1, 7)),
        *(f"SYNPILOT006:ambiguous:P{i}:v2" for i in range(1, 7)),
    ]
    assert authorization["boss_or_bootstrap_runs"] is False
    assert authorization["successor_cohort_generation"] is False
    assert authorization["final_holdout_access"] is False


def test_checkpoint_records_fresh_headroom_and_explicit_rate_waiver():
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert audit["attestation"]["current_project_spend_usd"] == 5.52
    assert audit["attestation"]["project_spend_limit_usd"] == 15.0
    assert audit["attestation"]["calculated_headroom_usd"] == 9.48
    assert audit["rate_waiver"]["user_explicitly_requested_no_reverification"] is True
    assert audit["rate_waiver"]["current_network_verification_performed"] is False
    assert audit["verdict"]["rate_reverification_waived_and_disclosed"] is True


def test_checkpoint_itself_has_zero_live_activity():
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    boundary = audit["evidence_boundary"]
    assert boundary["api_or_model_calls"] == 0
    assert boundary["input_tokens"] == 0
    assert boundary["output_tokens"] == 0
    assert boundary["live_smoke_started"] is False
    assert boundary["live_full_started"] is False
    assert boundary["boss_or_bootstrap_runs"] == 0
    assert boundary["successor_scenes_generated"] == 0
    assert boundary["final_holdout_accessed"] is False


def test_runner_accepts_smoke_but_rejects_full_execution():
    runner = load_runner()
    config, _, _ = runner.validate_preflight(CONFIG)
    accepted = runner.require_live_authorization(AUTH, config, mode="smoke")
    assert accepted["live_smoke"] is True
    with pytest.raises(RuntimeError, match="live full execution remains forbidden"):
        runner.require_live_authorization(AUTH, config, mode="full")
