import importlib.util
import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_runtime_cost_pilot_v3_successor.yaml"


def load_runner():
    path = ROOT / "scripts/run_p1_v3_runtime_cost_pilot_v3.py"
    spec = importlib.util.spec_from_file_location("pilot_v3_successor_runner", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_successor_reuses_exact_parent_lineage_without_api():
    runner = load_runner()
    config, _, inputs, parent = runner.validate_successor(CONFIG)
    input_map = {row["call_id"]: row for row in inputs}
    classifications = [runner.classify_response(row["raw_text"], input_map[row["call_id"]])[0] for row in parent]
    assert classifications.count("VALID") == 19
    assert classifications.count("INVALID") == 1
    assert len(inputs) - len(parent) == 88
    assert config["authorization_after_freeze"]["live_remaining_88"] is False


def test_direction_quote_contradiction_becomes_invalid_not_repaired():
    runner = load_runner()
    _, _, inputs, parent = runner.validate_successor(CONFIG)
    input_map = {row["call_id"]: row for row in inputs}
    failed = next(row for row in parent if row["status"] == "terminal_response_contract_error")
    classification, error = runner.classify_response(failed["raw_text"], input_map[failed["call_id"]])
    assert classification == "INVALID"
    assert error == "StablePairContractError: direction conflicts with evidence_quote"


def test_successor_policy_keeps_invalid_in_denominator_and_uses_no_direction():
    freeze = json.loads((ROOT / "data/manifests/p1_v3_pilot_v3_successor_protocol_freeze.json").read_text(encoding="utf-8"))
    policy = freeze["response_handling"]
    assert policy["semantic_contract_failure"] == "mark_response_INVALID_and_continue"
    assert policy["corrective_retry"] is False
    assert policy["provider_recall_of_invalid_parent_response"] is False
    assert policy["use_invalid_directions"] is False
    assert policy["repair_direction_from_evidence_quote"] is False
    assert freeze["metrics"]["reporting_rule"] == "invalid_responses_remain_in_denominators_and_cannot_be_silently_dropped"


def test_successor_execution_stays_fail_closed_without_separate_authorization(tmp_path):
    runner = load_runner()
    config, _, _, _ = runner.validate_successor(CONFIG)
    with pytest.raises(RuntimeError, match="authorization is missing"):
        runner.require_live_authorization(tmp_path / "missing.json", config)


def test_successor_offline_audit_passes_and_preserves_boundaries():
    audit = json.loads((ROOT / "data/manifests/p1_v3_pilot_v3_successor_protocol_audit.json").read_text(encoding="utf-8"))
    assert audit["status"] == "PASS_OFFLINE_PROTOCOL_ONLY"
    assert all(audit["checks"].values())
    assert audit["verdict"]["protocol_ready"] is True
    assert audit["verdict"]["live_execution_authorized"] is False
    assert audit["evidence_boundary"]["api_or_model_calls_in_protocol_freeze"] == 0
    assert audit["evidence_boundary"]["final_holdout_accessed"] is False
