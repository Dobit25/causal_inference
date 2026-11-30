"""P1V5 v5.6 LLM semantic extractor, strict Tier-1 schema validator, provider adapters, and budget helpers."""
from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Mapping, Sequence

from fourgraph.partial_graph import Edge

PRIMARY_OPENAI_MODEL = "gpt-5.4-mini-2026-03-17"
PRIMARY_REASONING_EFFORT = "medium"
OPENAI_DAILY_FREE_TOKEN_CAP = 2_500_000
OPENAI_RESERVE_USD = 18.0
TIER2B_SAFETY_MULTIPLIER = 1.5
TIER2B_WALLET_CAP_USD = 10.0

_RAW_ID_RE = re.compile(r"\bX\d{2,}\b")
_VALID_DIRECTIONS = frozenset({"A_TO_B", "B_TO_A", "ABSTAIN"})


def _sha_hex(payload: str) -> str:
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _canon_pair(u: str, v: str) -> Edge:
    return (u, v) if u < v else (v, u)


def assemble_scene_passage(scene_id: str, blocks: Sequence[Mapping[str, Any]]) -> str:
    """Deterministically shuffle and format scene text blocks without leaking node ID order."""
    ordered = sorted(
        blocks,
        key=lambda b: _sha_hex(f"P1V5_PASSAGE_ORDER|{scene_id}|{b['block_id']}"),
    )
    if not ordered:
        return "(No relational statements provided for variables in this system.)"
    lines = [f"- {str(b['text']).strip()}" for b in ordered]
    passage = "\n".join(lines)
    if _RAW_ID_RE.search(passage):
        raise ValueError(f"Canonical node ID leaked into passage for {scene_id}")
    return passage


def build_p1_request_spec(
    *,
    scene_id: str,
    nodes: Sequence[str],
    neutral_aliases: Mapping[str, str],
    union_skeleton: Sequence[Sequence[str]],
    blocks: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Build P1 structured extraction prompt & strict JSON schema over Single-BOSS union Constrained-BOSS."""
    passage = assemble_scene_passage(scene_id, blocks)
    alias_to_canon = {str(neutral_aliases[n]): str(n) for n in nodes}
    if len(alias_to_canon) != len(nodes):
        raise ValueError(f"Duplicate neutral alias mapping in {scene_id}")

    ordered_pairs = sorted(
        [_canon_pair(str(u), str(v)) for u, v in union_skeleton],
        key=lambda p: _sha_hex(f"P1V5_QUERY_ORDER|{scene_id}|{p[0]}__{p[1]}"),
    )
    queried_pairs: list[dict[str, str]] = []
    pair_lines: list[str] = []
    for idx, (ca, cb) in enumerate(ordered_pairs, start=1):
        pid = f"P{idx:02d}"
        aa, ab = str(neutral_aliases[ca]), str(neutral_aliases[cb])
        queried_pairs.append({"pair_id": pid, "canon_a": ca, "canon_b": cb, "alias_a": aa, "alias_b": ab})
        pair_lines.append(f"- {pid}: A = {aa}, B = {ab}")

    pairs_text = "\n".join(pair_lines) if pair_lines else "(None)"
    prompt = (
        "You are extracting direct causal directions strictly from the empirical text passage below.\n"
        "For EACH candidate variable pair (P01..PK) listed below:\n"
        "- Output 'A_TO_B' ONLY if the passage explicitly supports a direct causal effect from A to B.\n"
        "- Output 'B_TO_A' ONLY if the passage explicitly supports a direct causal effect from B to A.\n"
        "- Output 'ABSTAIN' if evidence for the pair is negated/retracted, hypothetical/speculative/unconfirmed, "
        "purely correlational/indirect/confounded, contradictory/unresolved across sources, or absent.\n"
        "- Provide an integer confidence_tier from 1 (lowest) to 5 (highest).\n"
        "Return every candidate pair_id once using the required JSON schema.\n\n"
        f"Passage:\n{passage}\n\nCandidate Pairs:\n{pairs_text}\n"
    )
    if _RAW_ID_RE.search(prompt):
        raise ValueError(f"Canonical node ID leaked into P1 prompt for {scene_id}")

    json_schema = {
        "type": "object",
        "additionalProperties": False,
        "required": ["predictions"],
        "properties": {
            "predictions": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["pair_id", "direction", "confidence_tier"],
                    "properties": {
                        "pair_id": {"type": "string"},
                        "direction": {"type": "string", "enum": ["A_TO_B", "B_TO_A", "ABSTAIN"]},
                        "confidence_tier": {"type": "integer", "enum": [1, 2, 3, 4, 5]},
                    },
                },
            }
        },
    }
    return {
        "scene_id": scene_id,
        "method": "P1",
        "prompt": prompt,
        "schema_name": "p1_v5_pair_orientations",
        "json_schema": json_schema,
        "queried_pairs": queried_pairs,
        "alias_to_canon": alias_to_canon,
    }


def build_llm_only_request_spec(
    *,
    scene_id: str,
    nodes: Sequence[str],
    neutral_aliases: Mapping[str, str],
    blocks: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Build passage-only causal DAG extraction prompt & strict JSON schema with 5-level tier."""
    passage = assemble_scene_passage(scene_id, blocks)
    alias_to_canon = {str(neutral_aliases[n]): str(n) for n in nodes}
    if len(alias_to_canon) != len(nodes):
        raise ValueError(f"Duplicate neutral alias mapping in {scene_id}")
    variables = sorted(alias_to_canon)
    vars_text = ", ".join(variables)

    prompt = (
        "You are identifying direct causal edges among the named system variables strictly from the text passage below.\n"
        f"Variables: {vars_text}\n"
        "Rules:\n"
        "- Output a directed edge {cause, effect, confidence_tier} ONLY if the passage explicitly supports a direct causal effect.\n"
        "- Abstain (omit the pair) if the claim is negated/retracted, hypothetical/unconfirmed, correlational/indirect/confounded, "
        "contradictory/unresolved, or absent.\n"
        "- Output at most one directed edge per unordered pair (no self-loops or cycles) using exact variable names above.\n"
        "- Assign integer confidence_tier from 1 (lowest) to 5 (highest).\n\n"
        f"Passage:\n{passage}\n"
    )
    if _RAW_ID_RE.search(prompt):
        raise ValueError(f"Canonical node ID leaked into LLM-only prompt for {scene_id}")

    json_schema = {
        "type": "object",
        "additionalProperties": False,
        "required": ["edges"],
        "properties": {
            "edges": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["cause", "effect", "confidence_tier"],
                    "properties": {
                        "cause": {"type": "string"},
                        "effect": {"type": "string"},
                        "confidence_tier": {"type": "integer", "enum": [1, 2, 3, 4, 5]},
                    },
                },
            }
        },
    }
    return {
        "scene_id": scene_id,
        "method": "LLM-only",
        "prompt": prompt,
        "schema_name": "p1_v5_llm_only_dag",
        "json_schema": json_schema,
        "variables": variables,
        "alias_to_canon": alias_to_canon,
    }


def validate_p1_response(spec: Mapping[str, Any], parsed: Any) -> dict[str, Any]:
    """Tier-1 mechanical validation only for P1 JSON output (zero Tier-2 regex/rule checks)."""
    errors: list[str] = []
    if not isinstance(parsed, Mapping) or not isinstance(parsed.get("predictions"), list):
        return {"valid": False, "errors": ["missing_predictions_list"], "candidates": [], "abstained_pairs": []}

    by_pid = {row["pair_id"]: row for row in spec["queried_pairs"]}
    seen_pids: set[str] = set()
    candidates: list[tuple[Edge, int]] = []
    abstained: list[Edge] = []

    for item in parsed["predictions"]:
        if not isinstance(item, Mapping):
            errors.append("non_object_prediction")
            continue
        pid = item.get("pair_id")
        if pid not in by_pid:
            errors.append(f"unknown_pair_id:{pid}")
            continue
        if pid in seen_pids:
            errors.append(f"duplicate_pair_id:{pid}")
            continue
        seen_pids.add(pid)
        direction = item.get("direction")
        if direction not in _VALID_DIRECTIONS:
            errors.append(f"invalid_direction:{pid}:{direction}")
            continue
        tier = item.get("confidence_tier")
        if not isinstance(tier, int) or isinstance(tier, bool) or not 1 <= tier <= 5:
            errors.append(f"invalid_confidence_tier:{pid}:{tier}")
            continue
        meta = by_pid[pid]
        ca, cb = meta["canon_a"], meta["canon_b"]
        if direction == "A_TO_B":
            candidates.append(((ca, cb), tier))
        elif direction == "B_TO_A":
            candidates.append(((cb, ca), tier))
        else:
            abstained.append((ca, cb))

    missing = sorted(set(by_pid) - seen_pids)
    if missing:
        errors.append(f"missing_pair_ids:{','.join(missing)}")

    return {
        "valid": not errors,
        "errors": errors,
        "candidates": candidates,
        "abstained_pairs": abstained,
    }


def validate_llm_only_response(spec: Mapping[str, Any], parsed: Any) -> dict[str, Any]:
    """Tier-1 mechanical validation only for LLM-only JSON output."""
    errors: list[str] = []
    if not isinstance(parsed, Mapping) or not isinstance(parsed.get("edges"), list):
        return {"valid": False, "errors": ["missing_edges_list"], "candidates": []}

    alias_to_canon: Mapping[str, str] = spec["alias_to_canon"]
    seen_pairs: set[frozenset[str]] = set()
    candidates: list[tuple[Edge, int]] = []

    for item in parsed["edges"]:
        if not isinstance(item, Mapping):
            errors.append("non_object_edge")
            continue
        cause, effect = item.get("cause"), item.get("effect")
        if cause not in alias_to_canon or effect not in alias_to_canon:
            errors.append(f"unknown_variable:{cause}->{effect}")
            continue
        if cause == effect:
            errors.append(f"self_loop:{cause}")
            continue
        pair_key = frozenset((str(cause), str(effect)))
        if pair_key in seen_pairs:
            errors.append(f"duplicate_pair:{cause}->{effect}")
            continue
        seen_pairs.add(pair_key)
        tier = item.get("confidence_tier")
        if not isinstance(tier, int) or isinstance(tier, bool) or not 1 <= tier <= 5:
            errors.append(f"invalid_confidence_tier:{cause}->{effect}:{tier}")
            continue
        candidates.append(((str(alias_to_canon[cause]), str(alias_to_canon[effect])), tier))

    return {"valid": not errors, "errors": errors, "candidates": candidates}


class OpenAIResponsesAdapter:
    """OpenAI Responses API adapter enforcing max_retries=0 and exact snapshot verification."""

    def __init__(
        self,
        client: Any,
        *,
        model: str = PRIMARY_OPENAI_MODEL,
        reasoning_effort: str = PRIMARY_REASONING_EFFORT,
    ):
        if getattr(client, "max_retries", None) != 0:
            raise ValueError("OpenAI client must disable automatic retries (max_retries=0)")
        self.client = client
        self.model = model
        self.reasoning_effort = reasoning_effort

    def build_body(self, spec: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "model": self.model,
            "reasoning": {"effort": self.reasoning_effort},
            "input": [{"role": "user", "content": spec["prompt"]}],
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": spec["schema_name"],
                    "schema": spec["json_schema"],
                    "strict": True,
                }
            },
        }

    def __call__(self, spec: Mapping[str, Any]) -> dict[str, Any]:
        body = self.build_body(spec)
        response = self.client.responses.create(**body)
        raw = response.output_text or ""
        try:
            parsed = json.loads(raw)
        except ValueError:
            parsed = None
        usage = getattr(response, "usage", None)
        measured = (
            None
            if usage is None
            else {
                "input_tokens": int(usage.input_tokens),
                "output_tokens": int(usage.output_tokens),
                "total_tokens": int(usage.total_tokens),
                "reasoning_tokens": int(
                    getattr(getattr(usage, "output_tokens_details", None), "reasoning_tokens", 0) or 0
                ),
            }
        )
        resp_model = str(getattr(response, "model", ""))
        resp_status = str(getattr(response, "status", "completed"))
        return {
            "request_id": getattr(response, "_request_id", None),
            "status": resp_status if resp_model == self.model else f"model_mismatch:{resp_model}",
            "model": resp_model,
            "raw_text": raw,
            "response": parsed,
            "usage": measured,
        }


class OpenAICompatibleAdapter:
    """Chat-completions adapter (e.g. OpenRouter) with max_retries=0 and pinned upstream provider route."""

    def __init__(
        self,
        client: Any,
        *,
        model: str,
        provider_route: str | None = None,
        zdr: bool = False,
        data_collection: str | None = None,
        temperature: float | None = None,
    ):
        if getattr(client, "max_retries", None) != 0:
            raise ValueError("Client must disable automatic retries (max_retries=0)")
        self.client = client
        self.model = model
        self.provider_route = provider_route
        self.zdr = bool(zdr)
        self.data_collection = data_collection
        self.temperature = None if temperature is None else float(temperature)

    def build_body(self, spec: Mapping[str, Any]) -> dict[str, Any]:
        body: dict[str, Any] = {
            "model": self.model,
            "messages": [{"role": "user", "content": spec["prompt"]}],
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": spec["schema_name"],
                    "strict": True,
                    "schema": spec["json_schema"],
                },
            },
        }
        if self.temperature is not None:
            body["temperature"] = self.temperature
        provider_cfg: dict[str, Any] = {}
        if self.provider_route:
            provider_cfg["order"] = [self.provider_route]
            provider_cfg["allow_fallbacks"] = False
        if self.zdr:
            provider_cfg["zdr"] = True
        if self.data_collection is not None:
            provider_cfg["data_collection"] = self.data_collection
        if provider_cfg:
            body["extra_body"] = {"provider": provider_cfg}
        return body

    def __call__(self, spec: Mapping[str, Any]) -> dict[str, Any]:
        body = self.build_body(spec)
        response = self.client.chat.completions.create(**body)
        raw = response.choices[0].message.content or ""
        try:
            parsed = json.loads(raw)
        except ValueError:
            parsed = None
        usage = getattr(response, "usage", None)
        measured = (
            None
            if usage is None
            else {
                "input_tokens": int(getattr(usage, "prompt_tokens", 0)),
                "output_tokens": int(getattr(usage, "completion_tokens", 0)),
                "total_tokens": int(getattr(usage, "total_tokens", 0)),
                "reasoning_tokens": int(
                    getattr(getattr(usage, "completion_tokens_details", None), "reasoning_tokens", 0) or 0
                ),
            }
        )
        resp_model = str(getattr(response, "model", ""))
        return {
            "request_id": getattr(response, "id", None),
            "status": "completed" if resp_model == self.model else f"model_mismatch:{resp_model}",
            "model": resp_model,
            "provider_used": getattr(response, "provider", None),
            "raw_text": raw,
            "response": parsed,
            "usage": measured,
        }


class GeminiAdapter:
    """Direct Google Gemini adapter (google.genai) with single-shot call and usage extraction."""

    def __init__(self, client: Any, *, model: str, temperature: float = 0.0):
        self.client = client
        self.model = model
        self.temperature = float(temperature)

    def __call__(self, spec: Mapping[str, Any]) -> dict[str, Any]:
        config = {
            "temperature": self.temperature,
            "response_mime_type": "application/json",
            "response_schema": spec["json_schema"],
        }
        response = self.client.models.generate_content(
            model=self.model,
            contents=spec["prompt"],
            config=config,
        )
        raw = getattr(response, "text", None) or ""
        try:
            parsed = json.loads(raw)
        except ValueError:
            parsed = None
        usage = getattr(response, "usage_metadata", None)
        measured = (
            None
            if usage is None
            else {
                "input_tokens": int(getattr(usage, "prompt_token_count", 0) or 0),
                "output_tokens": int(getattr(usage, "candidates_token_count", 0) or 0),
                "total_tokens": int(getattr(usage, "total_token_count", 0) or 0),
                "reasoning_tokens": int(getattr(usage, "thoughts_token_count", 0) or 0),
            }
        )
        resp_model = str(getattr(response, "model_version", None) or self.model)
        return {
            "request_id": getattr(response, "response_id", None),
            "status": "completed",
            "model": resp_model,
            "raw_text": raw,
            "response": parsed,
            "usage": measured,
        }


def compute_call_cost_usd(
    usage: Mapping[str, Any],
    *,
    input_per_1m_usd: float,
    output_per_1m_usd: float,
) -> float:
    """Compute exact USD cost from token usage (output_tokens already includes reasoning_tokens)."""
    in_tok = float(usage.get("input_tokens", 0))
    out_tok = float(usage.get("output_tokens", 0))
    return (in_tok * input_per_1m_usd + out_tok * output_per_1m_usd) / 1_000_000.0


def project_openai_budget(
    calls: Sequence[Mapping[str, Any]],
    *,
    input_per_1m_usd: float,
    output_per_1m_usd: float,
) -> dict[str, Any]:
    """Summarize measured OpenAI token mix and project DEV (240 calls) + TEST m*=1..3 spend."""
    by_method: dict[str, list[Mapping[str, Any]]] = {"P1": [], "LLM-only": []}
    for row in calls:
        by_method[str(row["method"])].append(row)

    summary_by_method: dict[str, dict[str, float]] = {}
    for method, rows in by_method.items():
        if not rows:
            raise ValueError(f"Missing preflight rows for method={method}")
        n = len(rows)
        mean_in = sum(float(r["usage"]["input_tokens"]) for r in rows) / n
        mean_out = sum(float(r["usage"]["output_tokens"]) for r in rows) / n
        mean_reas = sum(float(r["usage"].get("reasoning_tokens", 0)) for r in rows) / n
        mean_tot = sum(float(r["usage"]["total_tokens"]) for r in rows) / n
        mean_cost = sum(
            compute_call_cost_usd(
                r["usage"], input_per_1m_usd=input_per_1m_usd, output_per_1m_usd=output_per_1m_usd
            )
            for r in rows
        ) / n
        summary_by_method[method] = {
            "count": float(n),
            "mean_input_tokens": mean_in,
            "mean_output_tokens": mean_out,
            "mean_reasoning_tokens": mean_reas,
            "mean_total_tokens": mean_tot,
            "mean_cost_usd": mean_cost,
        }

    p1_s = summary_by_method["P1"]
    lo_s = summary_by_method["LLM-only"]
    pair_tokens = p1_s["mean_total_tokens"] + lo_s["mean_total_tokens"]
    pair_cost = p1_s["mean_cost_usd"] + lo_s["mean_cost_usd"]

    dev_tokens = 40 * 3 * pair_tokens
    dev_cost = 40 * 3 * pair_cost
    projections: dict[str, dict[str, Any]] = {
        "dev_40_x_3": {
            "calls": 240,
            "projected_tokens": dev_tokens,
            "projected_cost_usd": dev_cost,
            "fits_daily_free_cap": dev_tokens <= OPENAI_DAILY_FREE_TOKEN_CAP,
        }
    }
    for m_star in (1, 2, 3):
        test_calls = 80 * 2 * m_star * 2
        test_tokens = 80 * 2 * m_star * pair_tokens
        test_cost = 80 * 2 * m_star * pair_cost
        projections[f"test_80_x_2_m{m_star}"] = {
            "calls": test_calls,
            "projected_tokens": test_tokens,
            "projected_cost_usd": test_cost,
            "fits_1_day_free_cap": test_tokens <= OPENAI_DAILY_FREE_TOKEN_CAP,
            "fits_reserve_18_usd": test_cost <= OPENAI_RESERVE_USD,
        }
    return {
        "model": PRIMARY_OPENAI_MODEL,
        "reasoning_effort": PRIMARY_REASONING_EFFORT,
        "rate_card_usd_per_1m": {"input": input_per_1m_usd, "output": output_per_1m_usd},
        "by_method": summary_by_method,
        "projections": projections,
    }


def evaluate_tier2b_budget_ladder(
    mean_p1_cost_usd: float,
    mean_llm_only_cost_usd: float,
    *,
    m_star_values: Sequence[int] = (1, 2, 3),
    cap_usd: float = TIER2B_WALLET_CAP_USD,
    safety_multiplier: float = TIER2B_SAFETY_MULTIPLIER,
) -> dict[str, Any]:
    """Evaluate exact Section 5 deterministic budget fallback ladder enforcing 1.5 * P_proj <= $10.00."""
    results: dict[str, Any] = {}
    for m_star in m_star_values:
        candidates = (
            ("default", 40, 2, mean_p1_cost_usd + mean_llm_only_cost_usd),
            ("level_1", 40, 1, mean_p1_cost_usd + mean_llm_only_cost_usd),
            ("level_2", 20, 1, mean_p1_cost_usd + mean_llm_only_cost_usd),
            ("level_3", 20, 1, mean_p1_cost_usd),
        )
        levels: dict[str, dict[str, Any]] = {}
        selected_level = "INFEASIBLE_CHANGE_MODEL"
        for lvl, n_scenes, n_cells, per_scene_method_cost in candidates:
            p_proj = float(n_scenes * n_cells * m_star * per_scene_method_cost)
            safe_proj = safety_multiplier * p_proj
            fits = safe_proj <= cap_usd + 1e-12
            levels[lvl] = {
                "scenes": n_scenes,
                "cells": n_cells,
                "p_proj_usd": p_proj,
                "safe_1_5x_usd": safe_proj,
                "fits_cap": fits,
            }
            if fits and selected_level == "INFEASIBLE_CHANGE_MODEL":
                selected_level = lvl
        results[f"m{m_star}"] = {"selected_level": selected_level, "levels": levels}
    return {
        "cap_usd": cap_usd,
        "safety_multiplier": safety_multiplier,
        "by_m_star": results,
    }
