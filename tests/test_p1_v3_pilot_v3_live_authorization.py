import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_runtime_cost_pilot_v3_successor.yaml"
AUTH = ROOT / "data/manifests/p1_v3_pilot_v3_live_authorization.json"
AUDIT = ROOT / "data/manifests/p1_v3_pilot_v3_live_authorization_audit.json"


def load_runner():
    path = ROOT / "scripts/run_p1_v3_runtime_cost_pilot_v3.py"
    spec = importlib.util.spec_from_file_location("pilot_v3_live_authorized_runner", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_authorization_is_limited_to_exact_remaining_scope():
    record = json.loads(AUTH.read_text(encoding="utf-8"))
    assert record["authorization_status"] == "eligible_waiting_for_separate_remaining_88_run_order"
    assert record["frozen_logical_inputs"] == 108
    assert record["parent_processed_responses"] == 20
    assert record["parent_valid_responses"] == 19
    assert record["parent_invalid_responses"] == 1
    assert record["maximum_new_logical_calls"] == 88
    assert record["live_remaining_88"] is True
    assert record["automatic_execution"] is False
    assert record["execution_started"] is False


def test_runner_accepts_authorization_without_starting_workload():
    runner = load_runner()
    config, _, inputs, parent = runner.validate_successor(CONFIG)
    accepted = runner.require_live_authorization(AUTH, config)
    assert accepted["live_remaining_88"] is True
    assert len(inputs) == 108 and len(parent) == 20
    # The immutable checkpoint proves it did not start execution. A later,
    # separately authorized run may legitimately create the successor cache.
    assert accepted["execution_started"] is False
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert audit["evidence_boundary"]["successor_execution_started"] is False


def test_budget_cap_is_shared_and_not_reset():
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    budget = audit["budget"]
    assert abs(budget["shared_hard_cap_usd"] - budget["cumulative_v2_cost_usd"] - budget["remaining_internal_cap_usd"]) < 1e-12
    assert abs(budget["original_attested_headroom_usd"] - budget["cumulative_v2_cost_usd"] - budget["conservative_headroom_after_v2_usd"]) < 1e-12
    assert budget["conservative_headroom_after_v2_usd"] > budget["remaining_internal_cap_usd"]


def test_checkpoint_has_zero_api_activity_and_closed_scientific_boundaries():
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert audit["status"] == "remaining_88_eligible_waiting_for_separate_run_order"
    assert audit["evidence_boundary"]["api_or_model_calls_in_checkpoint"] == 0
    assert audit["evidence_boundary"]["new_input_tokens_in_checkpoint"] == 0
    assert audit["evidence_boundary"]["new_output_tokens_in_checkpoint"] == 0
    assert audit["evidence_boundary"]["successor_execution_started"] is False
    assert audit["verdict"]["automatic_execution_authorized"] is False
    assert audit["verdict"]["boss_or_bootstrap_authorized"] is False
    assert audit["verdict"]["successor_generation_authorized"] is False
    assert audit["verdict"]["final_holdout_access_authorized"] is False


def test_invalid_parent_policy_is_preserved_by_authorization():
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert audit["policy"] == {
        "completed_semantic_failure": "INVALID_and_continue",
        "parent_INVALID_recalled": False,
        "retry_or_repair_INVALID": False,
        "use_INVALID_directions": False,
    }
