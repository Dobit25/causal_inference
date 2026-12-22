import json
from pathlib import Path

from fourgraph.semantic_pair_contract_v2 import StablePair
from fourgraph.semantic_pair_contract_v3 import validate_response_by_pair

ROOT = Path(__file__).resolve().parents[1]


def test_cause_effect_is_mapped_by_code_not_model():
    pair = StablePair("p", "Cobalt index", "Fallow index", "X000", "X001")
    quote = "Within this process, changes in Fallow index directly influence Cobalt index."
    response = {"schema_version": "fourgraph.semantic_whole_graph_response.v3", "judgments": [
        {"pair_id": "p", "status": "DIRECTED", "cause": "Fallow index", "effect": "Cobalt index", "evidence_quote": quote}
    ]}
    result = validate_response_by_pair(response, [pair], quote)
    assert result["response_valid"] is True
    assert result["pairs"][0]["direction"] == "B_TO_A"


def test_false_no_evidence_is_detected_for_registered_story_clause():
    pair = StablePair("p", "Cobalt index", "Fallow index", "X000", "X001")
    story = "Within this process, changes in Fallow index directly influence Cobalt index."
    response = {"schema_version": "fourgraph.semantic_whole_graph_response.v3", "judgments": [
        {"pair_id": "p", "status": "NO_EVIDENCE", "cause": None, "effect": None, "evidence_quote": None}
    ]}
    result = validate_response_by_pair(response, [pair], story)
    assert result["response_valid"] is False
    assert "false NO_EVIDENCE" in result["pairs"][0]["invalid_reason"]


def test_offline_conformance_passed_without_api():
    audit = json.loads((ROOT / "data/manifests/p1_v3_cause_effect_conformance_audit.json").read_text(encoding="utf-8"))
    assert audit["status"] == "PASS"
    assert audit["counts"] == {"cases": 96, "cases_per_class": 24, "prompt_renders": 576,
                                "production_reference_agreements": 96, "invalid_rejections_by_both": 96}
    assert audit["evidence_boundary"]["api_or_model_calls"] == 0
