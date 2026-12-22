"""Offline pair-level validation and six-vote agreement rescoring.

This module never calls a model and never repairs a model-authored judgment.
"""

from __future__ import annotations

from collections import Counter
from typing import Mapping, Sequence

from fourgraph.p1_stories import DIRECTIONAL_CLAUSE
from fourgraph.semantic_pair_contract_v2 import DIRECTIONS, RESPONSE_SCHEMA, StablePair, validate_pairs


def _invalid(pair: StablePair, reason: str) -> dict[str, object]:
    return {
        "pair_id": pair.pair_id,
        "pair_valid": False,
        "invalid_reason": reason,
        "direction": None,
        "evidence_quote": None,
    }


def validate_response_by_pair(
    response: Mapping[str, object], pairs: Sequence[StablePair], story: str
) -> dict[str, object]:
    """Validate each expected pair independently while retaining response integrity."""
    materialized = validate_pairs(pairs)
    if not isinstance(story, str) or not story:
        raise ValueError("story must be non-empty")
    if not isinstance(response, Mapping) or set(response) != {"schema_version", "judgments"}:
        records = [_invalid(pair, "response_root_contract_failure") for pair in materialized]
        return {"response_valid": False, "response_error": "response_root_contract_failure", "pairs": records}
    if response["schema_version"] != RESPONSE_SCHEMA or not isinstance(response["judgments"], list):
        records = [_invalid(pair, "response_schema_contract_failure") for pair in materialized]
        return {"response_valid": False, "response_error": "response_schema_contract_failure", "pairs": records}

    expected = {pair.pair_id: pair for pair in materialized}
    grouped: dict[str, list[object]] = {pair_id: [] for pair_id in expected}
    unknown_or_malformed = False
    for row in response["judgments"]:
        if not isinstance(row, Mapping) or not isinstance(row.get("pair_id"), str):
            unknown_or_malformed = True
            continue
        pair_id = str(row["pair_id"])
        if pair_id not in grouped:
            unknown_or_malformed = True
            continue
        grouped[pair_id].append(row)

    records: list[dict[str, object]] = []
    for pair in materialized:
        candidates = grouped[pair.pair_id]
        if len(candidates) == 0:
            records.append(_invalid(pair, "missing_pair_judgment"))
            continue
        if len(candidates) > 1:
            records.append(_invalid(pair, "duplicate_pair_judgment"))
            continue
        row = candidates[0]
        if set(row) != {"pair_id", "direction", "evidence_quote"}:
            records.append(_invalid(pair, "judgment_field_contract_failure"))
            continue
        direction = row["direction"]
        quote = row["evidence_quote"]
        if direction not in DIRECTIONS:
            records.append(_invalid(pair, "invalid_direction_label"))
            continue
        if direction == "UNDETERMINED":
            if quote is not None:
                records.append(_invalid(pair, "undetermined_requires_null_evidence_quote"))
                continue
            records.append({"pair_id": pair.pair_id, "pair_valid": True, "invalid_reason": None,
                            "direction": direction, "evidence_quote": None})
            continue
        if not isinstance(quote, str) or not quote or quote not in story:
            records.append(_invalid(pair, "directed_quote_not_exact_story_substring"))
            continue
        if pair.node_a_alias not in quote or pair.node_b_alias not in quote:
            records.append(_invalid(pair, "evidence_quote_missing_anchored_alias"))
            continue
        match = DIRECTIONAL_CLAUSE.fullmatch(quote)
        if match is None:
            records.append(_invalid(pair, "association_or_malformed_quote"))
            continue
        expected_direction = (
            (pair.node_a_alias, pair.node_b_alias)
            if direction == "A_TO_B"
            else (pair.node_b_alias, pair.node_a_alias)
        )
        if (match.group("source"), match.group("target")) != expected_direction:
            records.append(_invalid(pair, "direction_evidence_quote_conflict"))
            continue
        records.append({"pair_id": pair.pair_id, "pair_valid": True, "invalid_reason": None,
                        "direction": direction, "evidence_quote": quote})

    response_valid = not unknown_or_malformed and len(response["judgments"]) == len(materialized) and all(
        bool(record["pair_valid"]) for record in records
    )
    response_error = None if response_valid else "one_or_more_pair_judgments_invalid"
    return {"response_valid": response_valid, "response_error": response_error, "pairs": records}


def classify_six_votes(pair_records: Sequence[Mapping[str, object]]) -> dict[str, object]:
    records = tuple(pair_records)
    if len(records) != 6:
        raise ValueError("six prompt-variant records are required")
    valid = [record for record in records if record.get("pair_valid") is True]
    if len(valid) != 6:
        return {
            "agreement_class": "incomplete_invalid",
            "published_direction": None,
            "valid_vote_count": len(valid),
            "invalid_vote_count": 6 - len(valid),
            "vote_counts": dict(sorted(Counter(str(record["direction"]) for record in valid).items())),
        }
    counts = Counter(str(record["direction"]) for record in valid)
    a, b, u = counts["A_TO_B"], counts["B_TO_A"], counts["UNDETERMINED"]
    if a and b:
        agreement, direction = "conflict", None
    else:
        direction = "A_TO_B" if a else "B_TO_A" if b else None
        winner = max(a, b)
        if winner == 6:
            agreement = "very_high"
        elif winner == 5 and u == 1:
            agreement = "high"
        elif winner == 4 and u == 2:
            agreement = "medium"
        else:
            agreement = "uncertain"
    published = direction if agreement in {"very_high", "high"} else None
    return {
        "agreement_class": agreement,
        "published_direction": published,
        "valid_vote_count": 6,
        "invalid_vote_count": 0,
        "vote_counts": {key: counts.get(key, 0) for key in DIRECTIONS},
    }
