"""Offline mock tests for P1V5 v5.6 LLM extractor, Tier-1 validators, and budget ladder (0 API)."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from fourgraph.p1_v5_llm_extractor import (
    PRIMARY_OPENAI_MODEL,
    OpenAICompatibleAdapter,
    OpenAIResponsesAdapter,
    build_llm_only_request_spec,
    build_p1_request_spec,
    evaluate_tier2b_budget_ladder,
    project_openai_budget,
    validate_llm_only_response,
    validate_p1_response,
)
from fourgraph.p1_v5_scm_generator import allocate_cell_a_strata, generate_cohort_scenes
from fourgraph.p1_v5_text_and_audit import build_scene_text_blocks


def _sample_spec_inputs():
    scene = generate_cohort_scenes("LLM_UNIT", avg_degree=2.5, scenes_per_stratum=1)[0]
    cell_a, _ = allocate_cell_a_strata([scene])
    blocks = build_scene_text_blocks(scene, cell_a[scene.scene_id], cell="A")
    skeleton = sorted(scene.oracle_cpdag.skeleton)
    return scene, blocks, skeleton


def test_request_specs_zero_node_id_leak_and_deterministic_order() -> None:
    scene, blocks, skeleton = _sample_spec_inputs()
    p1_spec_1 = build_p1_request_spec(
        scene_id=scene.scene_id,
        nodes=scene.dag.nodes,
        neutral_aliases=scene.neutral_aliases,
        union_skeleton=skeleton,
        blocks=blocks,
    )
    p1_spec_2 = build_p1_request_spec(
        scene_id=scene.scene_id,
        nodes=scene.dag.nodes,
        neutral_aliases=scene.neutral_aliases,
        union_skeleton=skeleton,
        blocks=list(reversed(blocks)),
    )
    assert p1_spec_1["prompt"] == p1_spec_2["prompt"]
    assert len(p1_spec_1["queried_pairs"]) == len(skeleton)
    for node_id in scene.dag.nodes:
        assert node_id not in p1_spec_1["prompt"]

    llm_spec = build_llm_only_request_spec(
        scene_id=scene.scene_id,
        nodes=scene.dag.nodes,
        neutral_aliases=scene.neutral_aliases,
        blocks=blocks,
    )
    for node_id in scene.dag.nodes:
        assert node_id not in llm_spec["prompt"]
    assert set(llm_spec["variables"]) == set(scene.neutral_aliases.values())


def test_tier1_mechanical_validators() -> None:
    scene, blocks, skeleton = _sample_spec_inputs()
    p1_spec = build_p1_request_spec(
        scene_id=scene.scene_id,
        nodes=scene.dag.nodes,
        neutral_aliases=scene.neutral_aliases,
        union_skeleton=skeleton,
        blocks=blocks,
    )
    valid_preds = {
        "predictions": [
            {"pair_id": row["pair_id"], "direction": "A_TO_B" if i == 0 else "ABSTAIN", "confidence_tier": 4}
            for i, row in enumerate(p1_spec["queried_pairs"])
        ]
    }
    ok = validate_p1_response(p1_spec, valid_preds)
    assert ok["valid"] is True
    assert len(ok["candidates"]) == 1 and ok["candidates"][0][1] == 4
    assert len(ok["abstained_pairs"]) == len(skeleton) - 1

    # Duplicate / missing / invalid confidence tier rejected mechanically
    bad_p1 = validate_p1_response(
        p1_spec,
        {"predictions": [{"pair_id": p1_spec["queried_pairs"][0]["pair_id"], "direction": "A_TO_B", "confidence_tier": 6}]},
    )
    assert not bad_p1["valid"]

    llm_spec = build_llm_only_request_spec(
        scene_id=scene.scene_id,
        nodes=scene.dag.nodes,
        neutral_aliases=scene.neutral_aliases,
        blocks=blocks,
    )
    v0, v1 = llm_spec["variables"][0], llm_spec["variables"][1]
    ok_llm = validate_llm_only_response(
        llm_spec, {"edges": [{"cause": v0, "effect": v1, "confidence_tier": 5}]}
    )
    assert ok_llm["valid"] is True and len(ok_llm["candidates"]) == 1

    bad_dup = validate_llm_only_response(
        llm_spec,
        {
            "edges": [
                {"cause": v0, "effect": v1, "confidence_tier": 5},
                {"cause": v1, "effect": v0, "confidence_tier": 3},
            ]
        },
    )
    assert not bad_dup["valid"] and any(e.startswith("duplicate_pair:") for e in bad_dup["errors"])

    bad_self = validate_llm_only_response(
        llm_spec, {"edges": [{"cause": v0, "effect": v0, "confidence_tier": 2}]}
    )
    assert not bad_self["valid"] and any(e.startswith("self_loop:") for e in bad_self["errors"])


def test_openai_adapter_guards_and_usage_extraction() -> None:
    scene, blocks, skeleton = _sample_spec_inputs()
    p1_spec = build_p1_request_spec(
        scene_id=scene.scene_id,
        nodes=scene.dag.nodes,
        neutral_aliases=scene.neutral_aliases,
        union_skeleton=skeleton,
        blocks=blocks,
    )

    bad_client = SimpleNamespace(max_retries=2)
    with pytest.raises(ValueError, match="max_retries=0"):
        OpenAIResponsesAdapter(bad_client)

    def fake_create(**kwargs):
        assert kwargs["model"] == PRIMARY_OPENAI_MODEL
        assert kwargs["reasoning"] == {"effort": "medium"}
        return SimpleNamespace(
            _request_id="req_mock_1",
            status="completed",
            model=PRIMARY_OPENAI_MODEL,
            output_text='{"predictions": []}',
            usage=SimpleNamespace(
                input_tokens=500,
                output_tokens=200,
                total_tokens=700,
                output_tokens_details=SimpleNamespace(reasoning_tokens=120),
            ),
        )

    client = SimpleNamespace(max_retries=0, responses=SimpleNamespace(create=fake_create))
    adapter = OpenAIResponsesAdapter(client)
    res = adapter(p1_spec)
    assert res["status"] == "completed"
    assert res["usage"] == {
        "input_tokens": 500,
        "output_tokens": 200,
        "total_tokens": 700,
        "reasoning_tokens": 120,
    }


def test_openrouter_adapter_zdr_and_routing() -> None:
    scene, blocks, skeleton = _sample_spec_inputs()
    p1_spec = build_p1_request_spec(
        scene_id=scene.scene_id,
        nodes=scene.dag.nodes,
        neutral_aliases=scene.neutral_aliases,
        union_skeleton=skeleton,
        blocks=blocks,
    )
    with pytest.raises(ValueError, match="max_retries=0"):
        OpenAICompatibleAdapter(SimpleNamespace(max_retries=1), model="anthropic/claude-haiku-5.5")

    def fake_chat(**kwargs):
        assert kwargs["model"] == "anthropic/claude-haiku-5.5"
        assert kwargs["extra_body"] == {
            "provider": {
                "order": ["Google"],
                "allow_fallbacks": False,
                "zdr": True,
                "data_collection": "deny",
            }
        }
        return SimpleNamespace(
            id="or_mock_1",
            model="anthropic/claude-haiku-5.5",
            provider="Google",
            choices=[SimpleNamespace(message=SimpleNamespace(content='{"predictions": []}'))],
            usage=SimpleNamespace(prompt_tokens=400, completion_tokens=150, total_tokens=550),
        )

    client = SimpleNamespace(max_retries=0, chat=SimpleNamespace(completions=SimpleNamespace(create=fake_chat)))
    adapter = OpenAICompatibleAdapter(
        client,
        model="anthropic/claude-haiku-5.5",
        provider_route="Google",
        zdr=True,
        data_collection="deny",
    )
    res = adapter(p1_spec)
    assert res["status"] == "completed"
    assert res["provider_used"] == "Google"
    assert res["usage"] == {
        "input_tokens": 400,
        "output_tokens": 150,
        "total_tokens": 550,
        "reasoning_tokens": 0,
    }


def test_budget_projection_and_tier2b_fallback_ladder() -> None:
    calls = [
        {"method": "P1", "usage": {"input_tokens": 1000, "output_tokens": 400, "reasoning_tokens": 200, "total_tokens": 1400}},
        {"method": "LLM-only", "usage": {"input_tokens": 900, "output_tokens": 350, "reasoning_tokens": 150, "total_tokens": 1250}},
    ]
    proj = project_openai_budget(calls, input_per_1m_usd=0.25, output_per_1m_usd=2.00)
    assert proj["projections"]["dev_40_x_3"]["calls"] == 240
    assert proj["projections"]["test_80_x_2_m3"]["calls"] == 960

    assert evaluate_tier2b_budget_ladder(0.01, 0.01)["by_m_star"]["m3"]["selected_level"] == "default"
    assert evaluate_tier2b_budget_ladder(0.04, 0.04)["by_m_star"]["m1"]["selected_level"] == "default"
    assert evaluate_tier2b_budget_ladder(0.05, 0.05)["by_m_star"]["m1"]["selected_level"] == "level_1"
    assert evaluate_tier2b_budget_ladder(0.04, 0.04)["by_m_star"]["m2"]["selected_level"] == "level_1"
    assert evaluate_tier2b_budget_ladder(0.05, 0.05)["by_m_star"]["m2"]["selected_level"] == "level_2"
    assert evaluate_tier2b_budget_ladder(0.15, 0.15)["by_m_star"]["m2"]["selected_level"] == "level_3"
    assert evaluate_tier2b_budget_ladder(0.40, 0.40)["by_m_star"]["m2"]["selected_level"] == "INFEASIBLE_CHANGE_MODEL"

