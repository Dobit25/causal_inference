import json
from pathlib import Path

import pytest

from fourgraph.semantic_pair_contract_v2 import (
    StablePair,
    StablePairContractError,
    derive_cause_effect,
    render_stable_pair_prompt,
    validate_stable_pair_response,
)


ROOT = Path(__file__).resolve().parents[1]
PAIR = StablePair("pair_008", "Fallow index", "Amber index", "X000", "X001")
STORY = "Within this process, changes in Fallow index directly influence Amber index."


def test_stable_direction_derives_cause_effect_in_code():
    response = {
        "schema_version": "fourgraph.semantic_whole_graph_response.v2",
        "judgments": [{"pair_id": "pair_008", "direction": "A_TO_B", "evidence_quote": STORY}],
    }
    assert validate_stable_pair_response(response, [PAIR], STORY) == {"pair_008": "A_TO_B"}
    assert derive_cause_effect(PAIR, "A_TO_B") == ("Fallow index", "Amber index")


def test_pilot_v1_quote_direction_contradiction_fails_closed():
    response = {
        "schema_version": "fourgraph.semantic_whole_graph_response.v2",
        "judgments": [{"pair_id": "pair_008", "direction": "B_TO_A", "evidence_quote": STORY}],
    }
    with pytest.raises(StablePairContractError, match="direction conflicts"):
        validate_stable_pair_response(response, [PAIR], STORY)


def test_six_prompts_keep_same_public_pair_anchors():
    for prompt_id in ("P1", "P2", "P3", "P4", "P5", "P6"):
        prompt = render_stable_pair_prompt(prompt_id=prompt_id, story=STORY, pairs=[PAIR])
        assert '"A":"Fallow index"' in prompt
        assert '"B":"Amber index"' in prompt
        assert "X000" not in prompt and "X001" not in prompt


def test_conformance_audit_is_offline_and_complete():
    audit = json.loads((ROOT / "data/manifests/p1_v3_pilot_v2_stable_pair_conformance_audit.json").read_text(encoding="utf-8"))
    assert audit["counts"]["valid_cases"] == 120
    assert audit["counts"]["prompt_renders"] == 720
    assert audit["counts"]["production_reference_expected_agreements"] == 120
    assert audit["counts"]["production_invalid_rejections"] == 84
    assert audit["counts"]["reference_invalid_rejections"] == 84
    assert audit["evidence_boundary"]["api_or_model_calls"] == 0
    assert audit["evidence_boundary"]["boss_or_bootstrap_runs"] == 0
    assert audit["evidence_boundary"]["successor_scenes_generated"] == 0
    assert audit["evidence_boundary"]["final_holdout_accessed"] is False
    assert audit["verdict"]["live_smoke_authorized"] is False


def test_v2_schema_is_provider_strict_shape():
    schema = json.loads((ROOT / "schemas/semantic_whole_graph_response_v2.schema.json").read_text(encoding="utf-8"))
    assert schema["type"] == "object"
    assert schema["additionalProperties"] is False
    assert schema["properties"]["schema_version"]["type"] == "string"
    item = schema["properties"]["judgments"]["items"]
    assert item["additionalProperties"] is False
    assert set(item["required"]) == {"pair_id", "direction", "evidence_quote"}
