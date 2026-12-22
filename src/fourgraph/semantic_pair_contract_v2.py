"""Stable A/B whole-graph response contract for the P1-v3 pilot v2.

This module is pure and offline: it renders prompts and validates already
materialized responses, but never imports a provider SDK or performs I/O.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Mapping, Sequence

from fourgraph.p1_stories import DIRECTIONAL_CLAUSE


RESPONSE_SCHEMA = "fourgraph.semantic_whole_graph_response.v2"
PROMPT_IDS = ("P1", "P2", "P3", "P4", "P5", "P6")
DIRECTIONS = ("A_TO_B", "B_TO_A", "UNDETERMINED")


class StablePairContractError(ValueError):
    """Raised when pair identity, response coverage, or evidence is invalid."""


@dataclass(frozen=True)
class StablePair:
    pair_id: str
    node_a_alias: str
    node_b_alias: str
    node_a_id: str
    node_b_id: str

    def validate(self) -> None:
        values = (self.pair_id, self.node_a_alias, self.node_b_alias, self.node_a_id, self.node_b_id)
        if any(not isinstance(value, str) or not value for value in values):
            raise StablePairContractError("stable-pair fields must be non-empty strings")
        if self.node_a_alias == self.node_b_alias:
            raise StablePairContractError("A and B aliases must be distinct")
        if self.node_a_id >= self.node_b_id:
            raise StablePairContractError("canonical node IDs must anchor A before B")

    def public_record(self) -> dict[str, str]:
        self.validate()
        return {"pair_id": self.pair_id, "A": self.node_a_alias, "B": self.node_b_alias}


_QUERY = {
    "P1": "For every pair, determine whether A directly causes B, B directly causes A, or the direction is undetermined.",
    "P2": "For every pair, consider B before A; encode the result relative to the unchanged A/B anchors.",
    "P3": "For every pair, decide whether the story explicitly establishes A directly influences B, B directly influences A, or neither.",
    "P4": "For every pair, test B directly influences A before A directly influences B; encode the result relative to the unchanged anchors.",
    "P5": "Assign a direct causal direction to every anchored A/B pair only when an exact story sentence establishes it.",
    "P6": "Review every pair in B/A mention order, but encode the result using its permanent A/B identity.",
}


def validate_pairs(pairs: Sequence[StablePair]) -> tuple[StablePair, ...]:
    materialized = tuple(pairs)
    if not materialized:
        raise StablePairContractError("at least one requested pair is required")
    by_id: dict[str, StablePair] = {}
    by_nodes: set[tuple[str, str]] = set()
    for pair in materialized:
        if not isinstance(pair, StablePair):
            raise StablePairContractError("requested pair must be StablePair")
        pair.validate()
        if pair.pair_id in by_id or (pair.node_a_id, pair.node_b_id) in by_nodes:
            raise StablePairContractError("pair IDs and canonical pairs must be unique")
        by_id[pair.pair_id] = pair
        by_nodes.add((pair.node_a_id, pair.node_b_id))
    return materialized


def render_stable_pair_prompt(
    *, prompt_id: str, story: str, pairs: Sequence[StablePair]
) -> str:
    if prompt_id not in PROMPT_IDS:
        raise StablePairContractError("unknown prompt variant")
    if not isinstance(story, str) or not story:
        raise StablePairContractError("story must be non-empty text")
    materialized = validate_pairs(pairs)
    public_pairs = [pair.public_record() for pair in materialized]
    return (
        "Use only the supplied public story. Do not use general world knowledge. "
        "Select a direct direction only when an exact story sentence establishes it. "
        "Association, indirect paths, variable order, and ambiguous connections are insufficient. "
        "Each pair has permanent A and B anchors which never change across prompts. "
        "Return every pair_id exactly once. direction must be A_TO_B, B_TO_A, or UNDETERMINED. "
        "A directed answer requires the exact shortest supporting story sentence as evidence_quote. "
        "UNDETERMINED requires evidence_quote null. Return only the registered JSON schema.\n\n"
        f"QUERY VARIANT {prompt_id}:\n{_QUERY[prompt_id]}\n\n"
        f"PUBLIC STORY:\n{story}\n\n"
        "STABLE REQUESTED PAIRS:\n"
        + json.dumps(public_pairs, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    )


def validate_stable_pair_response(
    response: Mapping[str, object], pairs: Sequence[StablePair], story: str
) -> dict[str, str]:
    if not isinstance(story, str) or not story:
        raise StablePairContractError("story must be non-empty text")
    materialized = validate_pairs(pairs)
    pair_by_id = {pair.pair_id: pair for pair in materialized}
    if not isinstance(response, Mapping) or set(response) != {"schema_version", "judgments"}:
        raise StablePairContractError("response root fields do not match v2 contract")
    if response["schema_version"] != RESPONSE_SCHEMA:
        raise StablePairContractError("response schema version mismatch")
    judgments = response["judgments"]
    if not isinstance(judgments, list) or len(judgments) != len(pair_by_id):
        raise StablePairContractError("response must contain every requested pair exactly once")
    normalized: dict[str, str] = {}
    for row in judgments:
        if not isinstance(row, Mapping) or set(row) != {"pair_id", "direction", "evidence_quote"}:
            raise StablePairContractError("judgment fields do not match v2 contract")
        pair_id = row["pair_id"]
        if not isinstance(pair_id, str) or pair_id not in pair_by_id or pair_id in normalized:
            raise StablePairContractError("unknown or duplicate pair_id")
        direction = row["direction"]
        if direction not in DIRECTIONS:
            raise StablePairContractError("invalid direction label")
        quote = row["evidence_quote"]
        pair = pair_by_id[pair_id]
        if direction == "UNDETERMINED":
            if quote is not None:
                raise StablePairContractError("UNDETERMINED requires null evidence_quote")
            normalized[pair_id] = direction
            continue
        if not isinstance(quote, str) or not quote or quote not in story:
            raise StablePairContractError("directed evidence_quote must be an exact story substring")
        if pair.node_a_alias not in quote or pair.node_b_alias not in quote:
            raise StablePairContractError("evidence_quote must mention both anchored aliases")
        match = DIRECTIONAL_CLAUSE.fullmatch(quote)
        if match is None:
            raise StablePairContractError("association-only or malformed quote cannot support direction")
        expected = (
            (pair.node_a_alias, pair.node_b_alias)
            if direction == "A_TO_B"
            else (pair.node_b_alias, pair.node_a_alias)
        )
        if (match.group("source"), match.group("target")) != expected:
            raise StablePairContractError("direction conflicts with evidence_quote")
        normalized[pair_id] = str(direction)
    if set(normalized) != set(pair_by_id):
        raise StablePairContractError("response pair coverage mismatch")
    return normalized


def derive_cause_effect(pair: StablePair, direction: str) -> tuple[str, str] | None:
    pair.validate()
    if direction == "A_TO_B":
        return pair.node_a_alias, pair.node_b_alias
    if direction == "B_TO_A":
        return pair.node_b_alias, pair.node_a_alias
    if direction == "UNDETERMINED":
        return None
    raise StablePairContractError("invalid direction label")
