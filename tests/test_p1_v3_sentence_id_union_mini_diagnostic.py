import hashlib
import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_sentence_id_union_mini_diagnostic.yaml"


def _rows(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def test_mini_candidate_changes_only_registered_model_factor():
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    assert cfg["model"]["model_snapshot"] == "gpt-5.4-mini-2026-03-17"
    assert cfg["model"]["reasoning_effort"] == "none"
    assert cfg["model"]["max_output_tokens"] == 2400
    assert cfg["design"]["controlled_change_only"] == "model_snapshot_and_registered_rate_card"
    input_path = ROOT / cfg["outputs"]["input_manifest"]
    assert hashlib.sha256(input_path.read_bytes()).hexdigest().upper() == "9898C34EC96C057A28706AE142838E4E854121D70FAFA06DE4B4A3073AF9B4E6"


def test_smoke_and_full_execution_completed_without_provider_error():
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    smoke = json.loads((ROOT / cfg["outputs"]["smoke_audit"]).read_text(encoding="utf-8"))
    audit = json.loads((ROOT / cfg["outputs"]["audit"]).read_text(encoding="utf-8"))
    assert smoke["status"] == "PASS_SMOKE"
    assert smoke["counts"]["first_attempt_schema_success"] == 12
    assert audit["status"] == "PASS_CONTROLLED_NANO_MINI_ABLATION_COMPLETE"
    assert audit["counts"]["logical_calls"] == 108
    assert audit["counts"]["provider_attempts"] == 108
    assert audit["counts"]["provider_error_attempts"] == 0
    assert audit["counts"]["production_reference_pair_agreements"] == 702


def test_paired_metrics_have_exact_denominators_and_no_ambiguous_publication():
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    audit = json.loads((ROOT / cfg["outputs"]["audit"]).read_text(encoding="utf-8"))
    comparison = audit["controlled_nano_mini_comparison"]
    assert comparison["pair_validity"]["nano"] == 334 / 702
    assert comparison["pair_validity"]["mini"] == 433 / 702
    assert comparison["balanced_automatic"]["mini"]["answered"] == 37
    assert comparison["balanced_automatic"]["mini"]["correct"] == 37
    assert comparison["diagnostic_success_criteria"]["ambiguous_automatic_directions"]["observed"] == 0
    groups = _rows(ROOT / cfg["outputs"]["paired_groups"])
    assert len(groups) == 117
    assert len({row["group_id"] for row in groups}) == 117


def test_result_remains_diagnostic_not_final_certification():
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    audit = json.loads((ROOT / cfg["outputs"]["audit"]).read_text(encoding="utf-8"))
    criteria = audit["controlled_nano_mini_comparison"]["diagnostic_success_criteria"]
    assert criteria["false_no_evidence_relative_reduction"]["passed"] is False
    assert audit["controlled_nano_mini_comparison"]["all_diagnostic_criteria_passed"] is False
    assert audit["verdict"]["development_diagnostic_only"] is True
    assert audit["verdict"]["final_holdout_authorized"] is False
