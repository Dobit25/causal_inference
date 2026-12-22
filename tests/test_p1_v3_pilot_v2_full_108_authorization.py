import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUTH = ROOT / "data/manifests/p1_v3_pilot_v2_full_108_authorization.json"
AUDIT = ROOT / "data/manifests/p1_v3_pilot_v2_full_108_authorization_audit.json"
PREFLIGHT = ROOT / "configs/p1_v3_runtime_cost_pilot_v2_preflight.yaml"


def load_runner():
    path = ROOT / "scripts/run_p1_v3_runtime_cost_pilot_v2.py"
    spec = importlib.util.spec_from_file_location("pilot_v2_runner_full_authorization", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_full_authorization_pins_cache_and_exact_remaining_scope():
    record = json.loads(AUTH.read_text(encoding="utf-8"))
    assert record["authorization_status"] == "eligible_waiting_for_separate_full_run_order"
    assert record["frozen_logical_inputs"] == 108
    assert record["completed_cached_calls"] == 12
    assert record["maximum_new_logical_calls"] == 96
    assert record["live_full_108"] is True
    assert record["automatic_execution"] is False
    assert record["execution_started"] is False
    assert record["separate_full_execution_order_required"] is True


def test_runner_accepts_new_authorization_for_full_mode_without_execution():
    runner = load_runner()
    config, inputs, smoke = runner.validate_preflight(PREFLIGHT)
    accepted = runner.require_live_authorization(AUTH, config, mode="full")
    assert accepted["live_full_108"] is True
    assert len(inputs) == 108 and len(smoke) == 12


def test_full_checkpoint_has_zero_new_api_activity_and_keeps_boundaries_closed():
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert audit["status"] == "full_108_eligible_waiting_for_separate_run_order"
    assert audit["evidence_boundary"]["api_or_model_calls_in_checkpoint"] == 0
    assert audit["evidence_boundary"]["new_input_tokens_in_checkpoint"] == 0
    assert audit["evidence_boundary"]["new_output_tokens_in_checkpoint"] == 0
    assert audit["evidence_boundary"]["full_108_execution_started"] is False
    assert audit["verdict"]["boss_or_bootstrap_authorized"] is False
    assert audit["verdict"]["successor_generation_authorized"] is False
    assert audit["verdict"]["final_holdout_access_authorized"] is False


def test_budget_is_shared_with_smoke_not_reset():
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    budget = audit["budget"]
    assert budget["smoke_cost_usd"] > 0
    assert abs(budget["shared_hard_cap_usd"] - budget["smoke_cost_usd"] - budget["remaining_internal_cap_usd"]) < 1e-12
    assert budget["conservative_headroom_after_smoke_usd"] > budget["remaining_internal_cap_usd"]
