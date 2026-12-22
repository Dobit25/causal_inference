import hashlib
import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_sentence_id_union_nano_medium_diagnostic.yaml"


def _audit():
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    return json.loads((ROOT / cfg["outputs"]["audit"]).read_text(encoding="utf-8"))


def test_nano_medium_reuses_the_exact_factorial_inputs():
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    assert cfg["model"]["model_snapshot"] == "gpt-5.4-nano-2026-03-17"
    assert cfg["model"]["reasoning_effort"] == "medium"
    assert cfg["model"]["temperature_parameter"] == "omitted_unsupported_with_medium"
    path = ROOT / cfg["outputs"]["input_manifest"]
    assert hashlib.sha256(path.read_bytes()).hexdigest().upper() == "9898C34EC96C057A28706AE142838E4E854121D70FAFA06DE4B4A3073AF9B4E6"


def test_execution_and_production_reference_validation_complete():
    audit = _audit()
    assert audit["status"] == "PASS_CONTROLLED_NANO_MINI_MEDIUM_ABLATION_V2_COMPLETE"
    assert audit["counts"]["logical_calls"] == 108
    assert audit["counts"]["provider_attempts"] == 108
    assert audit["counts"]["provider_error_attempts"] == 0
    assert audit["counts"]["production_reference_pair_agreements"] == 702
    assert audit["usage"]["reasoning_tokens"] == 56530


def test_primary_medium_model_comparison_has_exact_denominators():
    comparison = _audit()["controlled_medium_model_comparison"]
    assert comparison["pair_validity"]["nano_medium"] == 640 / 702
    assert comparison["pair_validity"]["mini_medium"] == 667 / 702
    assert comparison["balanced_automatic"]["nano_medium"]["answered"] == 33
    assert comparison["balanced_automatic"]["nano_medium"]["correct"] == 33
    assert comparison["balanced_automatic"]["mini_medium"]["answered"] == 50
    assert comparison["diagnostic_success_criteria"]["ambiguous_automatic_directions"]["observed"] == 0
    assert comparison["all_diagnostic_criteria_passed"] is False


def test_full_two_by_two_matrix_is_present_and_still_diagnostic():
    audit = _audit(); matrix = audit["two_by_two_matrix"]
    assert set(matrix) == {"nano_none", "mini_none", "nano_medium", "mini_medium"}
    assert matrix["nano_none"]["automatic_answered"] == 23
    assert matrix["mini_none"]["automatic_answered"] == 37
    assert matrix["nano_medium"]["automatic_answered"] == 33
    assert matrix["mini_medium"]["automatic_answered"] == 50
    assert audit["verdict"]["development_diagnostic_only"] is True
    assert audit["verdict"]["final_holdout_authorized"] is False
