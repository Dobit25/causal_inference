"""Offline pair-level semantic validator v4 and six-vote aggregation.

This module is provider-free. It validates public-text evidence only and never
uses an Oracle, private graph metadata, or a study response cache.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from typing import Mapping, Sequence

from fourgraph.p1_stories import DIRECTIONAL_CLAUSE, SYMMETRIC_CLAUSE
from fourgraph.semantic_pair_contract_v2 import StablePair, validate_pairs

RESPONSE_SCHEMA = "fourgraph.semantic_whole_graph_response.v4"
MODEL_STATUSES = ("DIRECTED", "NO_DIRECT_DIRECTION_EVIDENCE", "PROCESSING_UNCERTAIN")
VALIDATOR_STATUSES = (
    "INVALID_SCHEMA", "INVALID_MAPPING", "INVALID_QUOTE",
    "INVALID_FALSE_NO_EVIDENCE", "VALID",
)
PROMPT_IDS = ("P1", "P2", "P3", "P4", "P5", "P6")
_FIELDS = {"pair_id", "status", "cause", "effect", "evidence_quote"}


def normalize_legacy_status(status: object) -> object:
    """Return a candidate status without mutating the raw provider record."""
    return "NO_DIRECT_DIRECTION_EVIDENCE" if status == "NO_EVIDENCE" else status


def _sentences(story: str) -> list[str]:
    return [part.strip() + "." for part in story.split(".") if part.strip()]


def _pair_evidence(story: str, pair: StablePair) -> list[dict[str, object]]:
    evidence: list[dict[str, object]] = []
    wanted = {pair.node_a_alias, pair.node_b_alias}
    for sentence in _sentences(story):
        directed = DIRECTIONAL_CLAUSE.fullmatch(sentence)
        if directed and {directed.group("source"), directed.group("target")} == wanted:
            evidence.append({"kind": "directed", "quote": sentence,
                             "cause": directed.group("source"), "effect": directed.group("target")})
            continue
        symmetric = SYMMETRIC_CLAUSE.fullmatch(sentence)
        if symmetric and {symmetric.group("left"), symmetric.group("right")} == wanted:
            evidence.append({"kind": "ambiguous", "quote": sentence, "cause": None, "effect": None})
    return evidence


def _invalid(pair: StablePair, status: str, model_status: object = None) -> dict[str, object]:
    return {"pair_id": pair.pair_id, "pair_valid": False, "validator_status": status,
            "model_status": model_status, "direction": None, "cause": None,
            "effect": None, "evidence_quote": None}


def validate_pair_judgment(row: object, pair: StablePair, story: str) -> dict[str, object]:
    """Validate one judgment using the protocol's frozen precedence."""
    if not isinstance(row, Mapping) or set(row) != _FIELDS or row.get("pair_id") != pair.pair_id:
        return _invalid(pair, "INVALID_SCHEMA")
    raw_status = row.get("status")
    status = normalize_legacy_status(raw_status)
    if status not in MODEL_STATUSES:
        return _invalid(pair, "INVALID_SCHEMA", status)
    cause, effect, quote = row.get("cause"), row.get("effect"), row.get("evidence_quote")
    evidence = _pair_evidence(story, pair)

    # Mapping precedes quote validation by preregistration.
    if status == "DIRECTED":
        if not isinstance(cause, str) or not isinstance(effect, str) or cause == effect \
                or {cause, effect} != {pair.node_a_alias, pair.node_b_alias}:
            return _invalid(pair, "INVALID_MAPPING", status)
    elif cause is not None or effect is not None:
        return _invalid(pair, "INVALID_MAPPING", status)

    if status == "DIRECTED":
        if not isinstance(quote, str) or not quote or quote not in story:
            return _invalid(pair, "INVALID_QUOTE", status)
        match = DIRECTIONAL_CLAUSE.fullmatch(quote)
        if match is None or (match.group("source"), match.group("target")) != (cause, effect):
            return _invalid(pair, "INVALID_QUOTE", status)
        direction = "A_TO_B" if (cause, effect) == (pair.node_a_alias, pair.node_b_alias) else "B_TO_A"
    elif status == "PROCESSING_UNCERTAIN":
        if not isinstance(quote, str) or not quote or quote not in story \
                or pair.node_a_alias not in quote or pair.node_b_alias not in quote:
            return _invalid(pair, "INVALID_QUOTE", status)
        matching = [item for item in evidence if item["quote"] == quote]
        directed_directions = {(item["cause"], item["effect"]) for item in evidence if item["kind"] == "directed"}
        is_ambiguous = any(item["kind"] == "ambiguous" for item in matching)
        is_conflicting = len(directed_directions) > 1 and any(item["kind"] == "directed" for item in matching)
        if not (is_ambiguous or is_conflicting):
            return _invalid(pair, "INVALID_QUOTE", status)
        direction = "UNDETERMINED"
    else:
        if quote is not None:
            return _invalid(pair, "INVALID_QUOTE", status)
        if any(item["kind"] == "directed" for item in evidence):
            return _invalid(pair, "INVALID_FALSE_NO_EVIDENCE", status)
        direction = "UNDETERMINED"

    return {"pair_id": pair.pair_id, "pair_valid": True, "validator_status": "VALID",
            "model_status": status, "raw_model_status": raw_status, "direction": direction,
            "cause": cause, "effect": effect, "evidence_quote": quote}


def validate_response_by_pair(response: object, pairs: Sequence[StablePair], story: str) -> dict[str, object]:
    materialized = validate_pairs(pairs)
    if not isinstance(story, str) or not story:
        raise ValueError("story must be non-empty")
    if not isinstance(response, Mapping) or set(response) != {"schema_version", "judgments"} \
            or response.get("schema_version") != RESPONSE_SCHEMA or not isinstance(response.get("judgments"), list):
        records = [_invalid(pair, "INVALID_SCHEMA") for pair in materialized]
        return {"response_valid": False, "response_status": "INVALID_SCHEMA", "pairs": records}
    known = {pair.pair_id for pair in materialized}
    grouped: dict[str, list[object]] = defaultdict(list)
    unknown = False
    for row in response["judgments"]:
        if not isinstance(row, Mapping) or row.get("pair_id") not in known:
            unknown = True
        else:
            grouped[str(row["pair_id"])].append(row)
    records = []
    for pair in materialized:
        rows = grouped[pair.pair_id]
        records.append(validate_pair_judgment(rows[0], pair, story) if len(rows) == 1
                       else _invalid(pair, "INVALID_SCHEMA"))
    response_valid = (not unknown and len(response["judgments"]) == len(materialized)
                      and all(record["pair_valid"] for record in records))
    return {"response_valid": response_valid,
            "response_status": "VALID" if response_valid else "PAIR_LEVEL_INVALID",
            "pairs": records}


def aggregate_six_votes(votes: Sequence[Mapping[str, object]]) -> dict[str, object]:
    if len(votes) != 6 or {vote.get("prompt_id") for vote in votes} != set(PROMPT_IDS):
        raise ValueError("six uniquely identified P1-P6 votes are required")
    valid = [vote for vote in votes if vote.get("validator_status") == "VALID" and vote.get("pair_valid") is True]
    n_valid = len(valid)
    completeness = "COMPLETE" if n_valid == 6 else "NEAR_COMPLETE" if n_valid == 5 else "INCOMPLETE"
    counts = Counter(str(vote.get("direction")) for vote in valid)
    a, b = counts["A_TO_B"], counts["B_TO_A"]
    abstain = counts["UNDETERMINED"]
    if completeness == "NEAR_COMPLETE":
        agreement = "NEAR_COMPLETE_DIAGNOSTIC_ONLY"
    elif completeness == "INCOMPLETE":
        agreement = "INCOMPLETE_ABSTAIN"
    elif a and b:
        agreement = "CONFLICT"
    elif max(a, b) == 6:
        agreement = "VERY_HIGH"
    elif max(a, b) == 5 and abstain == 1:
        agreement = "HIGH"
    elif max(a, b) == 4 and abstain == 2:
        agreement = "MEDIUM"
    else:
        agreement = "UNCERTAIN"
    selected = agreement in {"VERY_HIGH", "HIGH"}
    direction = "A_TO_B" if selected and a > b else "B_TO_A" if selected and b > a else None
    return {"intended_votes": 6, "valid_votes": n_valid, "invalid_votes": 6 - n_valid,
            "completeness": completeness, "agreement": agreement,
            "vote_counts": {"A_TO_B": a, "B_TO_A": b, "UNDETERMINED": abstain,
                            "INVALID": 6 - n_valid},
            "semantic_candidate": selected, "candidate_direction": direction,
            "automatically_published": False}
