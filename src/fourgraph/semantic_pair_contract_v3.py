"""Cause/effect semantic extraction contract for the paired P1-v3 pilot.

The model extracts public cause/effect names and evidence. Deterministic code
validates those fields and maps them to stable A/B directions. This module is
pure and performs no provider calls.
"""

from __future__ import annotations

import json
from collections import defaultdict
from typing import Mapping, Sequence

from fourgraph.p1_stories import DIRECTIONAL_CLAUSE, SYMMETRIC_CLAUSE
from fourgraph.semantic_pair_contract_v2 import StablePair, validate_pairs


RESPONSE_SCHEMA = "fourgraph.semantic_whole_graph_response.v3"
PROMPT_IDS = ("P1", "P2", "P3", "P4", "P5", "P6")
STATUSES = ("DIRECTED", "NO_EVIDENCE", "PROCESSING_UNCERTAIN")


class CauseEffectContractError(ValueError):
    pass


_QUERY = {
    "P1": "Inspect A before B; extract actual public cause/effect names only when direct direction is explicit.",
    "P2": "Inspect B before A; return actual public cause/effect names, never an A/B direction code.",
    "P3": "Locate exact direct-pair evidence, then classify it as directed, direction-ambiguous, or absent.",
    "P4": "Consider B before A while locating evidence; report actual public cause/effect names if explicit.",
    "P5": "Assign public cause/effect roles only from an exact direct causal sentence.",
    "P6": "Review B before A, but return actual public cause/effect names and distinguish ambiguity from absence.",
}


def render_cause_effect_prompt(*, prompt_id: str, story: str, pairs: Sequence[StablePair]) -> str:
    if prompt_id not in PROMPT_IDS:
        raise CauseEffectContractError("unknown prompt variant")
    if not isinstance(story, str) or not story:
        raise CauseEffectContractError("story must be non-empty")
    materialized = validate_pairs(pairs)
    public_pairs = [pair.public_record() for pair in materialized]
    return (
        "Use only the supplied public story; do not use general world knowledge. "
        "For every requested pair, inspect exact statements about a direct relationship. "
        "Return DIRECTED only when an exact sentence explicitly says one requested public variable directly influences the other; "
        "then copy the public names verbatim into cause/effect and copy the exact shortest sentence into evidence_quote. "
        "Return PROCESSING_UNCERTAIN when the story directly connects the pair but leaves direction ambiguous or conflicting; "
        "cause/effect must be null and evidence_quote must contain the exact relevant story text. "
        "Return NO_EVIDENCE only when the story contains no direct-connection statement for that pair; "
        "cause/effect/evidence_quote must all be null. Association, indirect paths, variable order and general knowledge are insufficient. "
        "Never output A_TO_B or B_TO_A: deterministic code performs that mapping. Return every pair_id exactly once and only the registered JSON schema.\n\n"
        f"QUERY VARIANT {prompt_id}:\n{_QUERY[prompt_id]}\n\n"
        f"PUBLIC STORY:\n{story}\n\n"
        "STABLE REQUESTED PAIRS:\n"
        + json.dumps(public_pairs, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    )


def _story_pair_evidence(story: str, pair: StablePair) -> list[tuple[str, str, str | None, str | None]]:
    """Parse the registered synthetic story clauses relevant to one public pair."""
    found: list[tuple[str, str, str | None, str | None]] = []
    for sentence in [part.strip() + "." for part in story.split(".") if part.strip()]:
        directed = DIRECTIONAL_CLAUSE.fullmatch(sentence)
        if directed and {directed.group("source"), directed.group("target")} == {pair.node_a_alias, pair.node_b_alias}:
            found.append(("directional", sentence, directed.group("source"), directed.group("target")))
            continue
        symmetric = SYMMETRIC_CLAUSE.fullmatch(sentence)
        if symmetric and {symmetric.group("left"), symmetric.group("right")} == {pair.node_a_alias, pair.node_b_alias}:
            found.append(("symmetric", sentence, None, None))
    return found


def validate_judgment(row: Mapping[str, object], pair: StablePair, story: str) -> dict[str, object]:
    fields = {"pair_id", "status", "cause", "effect", "evidence_quote"}
    if not isinstance(row, Mapping) or set(row) != fields:
        raise CauseEffectContractError("judgment fields do not match v3 contract")
    if row["pair_id"] != pair.pair_id:
        raise CauseEffectContractError("pair identity mismatch")
    status, cause, effect, quote = row["status"], row["cause"], row["effect"], row["evidence_quote"]
    if status not in STATUSES:
        raise CauseEffectContractError("invalid status")
    evidence = _story_pair_evidence(story, pair)
    if status == "NO_EVIDENCE":
        if any(value is not None for value in (cause, effect, quote)):
            raise CauseEffectContractError("NO_EVIDENCE requires null cause/effect/evidence_quote")
        if evidence:
            raise CauseEffectContractError("false NO_EVIDENCE: story contains direct-pair evidence")
        return {"status": status, "direction": "UNDETERMINED", "cause": None, "effect": None, "evidence_quote": None}
    if status == "PROCESSING_UNCERTAIN":
        if cause is not None or effect is not None:
            raise CauseEffectContractError("PROCESSING_UNCERTAIN requires null cause/effect")
        if not isinstance(quote, str) or not quote or quote not in story:
            raise CauseEffectContractError("PROCESSING_UNCERTAIN requires exact story evidence")
        if pair.node_a_alias not in quote or pair.node_b_alias not in quote:
            raise CauseEffectContractError("uncertain evidence must mention both requested variables")
        if not evidence:
            raise CauseEffectContractError("PROCESSING_UNCERTAIN requires direct-pair evidence")
        return {"status": status, "direction": "UNDETERMINED", "cause": None, "effect": None, "evidence_quote": quote}
    if not all(isinstance(value, str) and value for value in (cause, effect, quote)):
        raise CauseEffectContractError("DIRECTED requires non-null cause/effect/evidence_quote")
    if {cause, effect} != {pair.node_a_alias, pair.node_b_alias} or cause == effect:
        raise CauseEffectContractError("DIRECTED cause/effect must be the requested public pair")
    if quote not in story:
        raise CauseEffectContractError("DIRECTED evidence_quote must be an exact story substring")
    match = DIRECTIONAL_CLAUSE.fullmatch(quote)
    if match is None or (match.group("source"), match.group("target")) != (cause, effect):
        raise CauseEffectContractError("DIRECTED cause/effect conflicts with evidence_quote")
    direction = "A_TO_B" if (cause, effect) == (pair.node_a_alias, pair.node_b_alias) else "B_TO_A"
    return {"status": status, "direction": direction, "cause": cause, "effect": effect, "evidence_quote": quote}


def validate_response_by_pair(response: Mapping[str, object], pairs: Sequence[StablePair], story: str) -> dict[str, object]:
    materialized = validate_pairs(pairs)
    if not isinstance(response, Mapping) or set(response) != {"schema_version", "judgments"}:
        return {"response_valid": False, "response_error": "root_contract", "pairs": [_invalid(p, "root_contract") for p in materialized]}
    if response.get("schema_version") != RESPONSE_SCHEMA or not isinstance(response.get("judgments"), list):
        return {"response_valid": False, "response_error": "schema_contract", "pairs": [_invalid(p, "schema_contract") for p in materialized]}
    grouped: dict[str, list[object]] = defaultdict(list)
    known = {p.pair_id for p in materialized}
    unknown = False
    for row in response["judgments"]:
        if not isinstance(row, Mapping) or row.get("pair_id") not in known:
            unknown = True
        else:
            grouped[str(row["pair_id"])].append(row)
    records: list[dict[str, object]] = []
    for pair in materialized:
        candidates = grouped[pair.pair_id]
        if len(candidates) != 1:
            records.append(_invalid(pair, "missing_or_duplicate_pair"))
            continue
        try:
            normalized = validate_judgment(candidates[0], pair, story)
            records.append({"pair_id": pair.pair_id, "pair_valid": True, "invalid_reason": None, **normalized})
        except CauseEffectContractError as exc:
            records.append(_invalid(pair, str(exc)))
    valid = not unknown and len(response["judgments"]) == len(materialized) and all(r["pair_valid"] for r in records)
    return {"response_valid": valid, "response_error": None if valid else "one_or_more_pair_judgments_invalid", "pairs": records}


def _invalid(pair: StablePair, reason: str) -> dict[str, object]:
    return {"pair_id": pair.pair_id, "pair_valid": False, "invalid_reason": reason, "status": None,
            "direction": None, "cause": None, "effect": None, "evidence_quote": None}
