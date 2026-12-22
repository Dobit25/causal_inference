import hashlib
import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_sentence_id_union_mini_medium_v2_diagnostic.yaml"


def test_successor_reuses_exact_inputs_and_changes_reasoning_effort():
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    assert cfg["model"]["model_snapshot"] == "gpt-5.4-mini-2026-03-17"
    assert cfg["model"]["reasoning_effort"] == "medium"
    assert cfg["model"]["temperature_parameter"] == "omitted_unsupported_with_medium"
    assert cfg["model"]["max_output_tokens"] == 8192
    path = ROOT / cfg["outputs"]["input_manifest"]
    assert hashlib.sha256(path.read_bytes()).hexdigest().upper() == "9898C34EC96C057A28706AE142838E4E854121D70FAFA06DE4B4A3073AF9B4E6"


def test_predecessor_incident_is_preserved_as_pre_inference_failure():
    incident = json.loads((ROOT / "data/manifests/p1_v3_sentence_id_union_mini_medium_v1_execution_incident.json").read_text(encoding="utf-8"))
    assert incident["api_inference_responses"] == 0
    assert incident["scientific_outputs_generated"] == 0
    assert incident["accounted_cost_usd"] == 0.0
    assert incident["error"]["parameter"] == "temperature"


def test_smoke_and_full_execution_are_complete_and_replayable():
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    smoke = json.loads((ROOT / cfg["outputs"]["smoke_audit"]).read_text(encoding="utf-8"))
    audit = json.loads((ROOT / cfg["outputs"]["audit"]).read_text(encoding="utf-8"))
    assert smoke["status"] == "PASS_SMOKE"
    assert smoke["counts"]["completed_calls"] == 12
    assert smoke["counts"]["incomplete_or_truncated"] == 0
    assert audit["status"] == "PASS_CONTROLLED_MINI_NONE_MEDIUM_ABLATION_V2_COMPLETE"
    assert audit["counts"]["logical_calls"] == 108
    assert audit["counts"]["provider_attempts"] == 108
    assert audit["counts"]["provider_error_attempts"] == 0
    assert audit["counts"]["production_reference_pair_agreements"] == 702


def test_medium_improves_false_no_evidence_and_coverage_without_ambiguous_directions():
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    audit = json.loads((ROOT / cfg["outputs"]["audit"]).read_text(encoding="utf-8"))
    comparison = audit["controlled_none_medium_comparison"]
    assert comparison["pair_validity"]["none"] == 433 / 702
    assert comparison["pair_validity"]["medium"] == 667 / 702
    assert comparison["validator_status_counts"]["none"]["INVALID_FALSE_NO_EVIDENCE"] == 220
    assert comparison["validator_status_counts"]["medium"]["INVALID_FALSE_NO_EVIDENCE"] == 20
    assert comparison["balanced_automatic"]["medium"]["answered"] == 50
    assert comparison["balanced_automatic"]["medium"]["correct"] == 50
    assert comparison["diagnostic_success_criteria"]["ambiguous_automatic_directions"]["observed"] == 0
    assert comparison["all_diagnostic_criteria_passed"] is True


def test_result_remains_development_diagnostic():
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    audit = json.loads((ROOT / cfg["outputs"]["audit"]).read_text(encoding="utf-8"))
    assert audit["verdict"]["development_diagnostic_only"] is True
    assert audit["verdict"]["independent_confirmation_required"] is True
    assert audit["verdict"]["final_holdout_authorized"] is False
