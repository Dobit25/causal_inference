import importlib.util
import json
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


def load_runner():
    path = ROOT / "scripts/run_p1_v3_runtime_cost_pilot_v2.py"
    spec = importlib.util.spec_from_file_location("pilot_v2_runner", path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_preflight_exact_input_and_smoke_counts():
    audit = json.loads((ROOT / "data/manifests/p1_v3_pilot_v2_preflight_audit.json").read_text(encoding="utf-8"))
    assert audit["counts"]["semantic_scenes"] == 6
    assert audit["counts"]["story_inputs"] == 18
    assert audit["counts"]["logical_calls"] == 108
    assert audit["counts"]["smoke_calls"] == 12
    assert audit["counts"]["pair_judgments_if_completed"] == 1656
    assert audit["counts"]["api_calls"] == 0


def test_smoke_manifest_is_exact_balanced_subset():
    rows = [json.loads(line) for line in (ROOT / "data/manifests/p1_v3_pilot_v2_smoke_manifest.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [row["smoke_order"] for row in rows] == list(range(1, 13))
    assert {(row["pilot_id"], row["story_variant"], row["node_count"]) for row in rows} == {
        ("SYNPILOT004", "full", 5), ("SYNPILOT006", "ambiguous", 7)
    }
    assert {row["prompt_variant"] for row in rows} == {"P1", "P2", "P3", "P4", "P5", "P6"}


def test_runner_preflight_reconstructs_all_hashes_without_api():
    runner = load_runner()
    config, inputs, smoke = runner.validate_preflight(ROOT / "configs/p1_v3_runtime_cost_pilot_v2_preflight.yaml")
    assert len(inputs) == 108 and len(smoke) == 12
    assert config["authorization_after_freeze"]["live_smoke"] is False
    assert config["authorization_after_freeze"]["api_calls"] is False


def test_execute_requires_separate_authorization_artifact(tmp_path):
    runner = load_runner()
    config, _, _ = runner.validate_preflight(ROOT / "configs/p1_v3_runtime_cost_pilot_v2_preflight.yaml")
    with pytest.raises(RuntimeError, match="authorization artifact is missing"):
        runner.require_live_authorization(tmp_path / "missing.json", config, mode="smoke")


def test_retry_cache_budget_policy_is_frozen_fail_closed():
    audit = json.loads((ROOT / "data/manifests/p1_v3_pilot_v2_preflight_audit.json").read_text(encoding="utf-8"))
    policy = audit["retry_cache_budget"]
    assert policy["sdk_internal_retries"] == 0
    assert policy["semantic_contract_retry"] is False
    assert policy["maximum_total_provider_attempts"] == 120
    assert policy["hard_cost_cap_usd"] == 1.5
    assert policy["smoke_cache_reused_by_full"] is True
    assert policy["fresh_balance_attestation_required"] is True
    assert policy["official_rate_reverification_required"] is True
    assert audit["verdict"]["live_smoke_authorized"] is False
    assert audit["verdict"]["final_holdout_access_authorized"] is False
