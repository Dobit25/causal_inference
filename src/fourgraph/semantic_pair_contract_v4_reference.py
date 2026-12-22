"""Independent reference implementation for pair-level v4 conformance."""

from __future__ import annotations

import re
from collections import Counter
from typing import Mapping, Sequence

_DIRECT = re.compile(r"^Within this process, changes in (.+?) directly influence (.+?)\.$")
_AMBIG = re.compile(r"^(.+?) and (.+?) are directly connected in the process, but this description does not establish which one influences the other\.$")
_FIELDS = {"pair_id", "status", "cause", "effect", "evidence_quote"}


def _clauses(text: str, a: str, b: str) -> list[tuple[str, str, str | None, str | None]]:
    out = []
    for fragment in text.split("."):
        sentence = fragment.strip()
        if not sentence:
            continue
        sentence += "."
        dm, am = _DIRECT.fullmatch(sentence), _AMBIG.fullmatch(sentence)
        if dm and set(dm.groups()) == {a, b}:
            out.append(("D", sentence, dm.group(1), dm.group(2)))
        elif am and set(am.groups()) == {a, b}:
            out.append(("U", sentence, None, None))
    return out


def reference_validate(row: object, pair: Mapping[str, str], story: str) -> dict[str, object]:
    base = {"pair_id": pair["pair_id"], "pair_valid": False, "direction": None}
    if not isinstance(row, Mapping) or set(row) != _FIELDS or row.get("pair_id") != pair["pair_id"]:
        return {**base, "validator_status": "INVALID_SCHEMA"}
    status = "NO_DIRECT_DIRECTION_EVIDENCE" if row["status"] == "NO_EVIDENCE" else row["status"]
    if status not in {"DIRECTED", "NO_DIRECT_DIRECTION_EVIDENCE", "PROCESSING_UNCERTAIN"}:
        return {**base, "validator_status": "INVALID_SCHEMA"}
    cause, effect, quote = row["cause"], row["effect"], row["evidence_quote"]
    if status == "DIRECTED":
        if not isinstance(cause, str) or not isinstance(effect, str) or cause == effect or {cause, effect} != {pair["A"], pair["B"]}:
            return {**base, "validator_status": "INVALID_MAPPING"}
    elif cause is not None or effect is not None:
        return {**base, "validator_status": "INVALID_MAPPING"}
    clauses = _clauses(story, pair["A"], pair["B"])
    if status == "DIRECTED":
        match = _DIRECT.fullmatch(quote) if isinstance(quote, str) and quote in story else None
        if match is None or match.groups() != (cause, effect):
            return {**base, "validator_status": "INVALID_QUOTE"}
        direction = "A_TO_B" if (cause, effect) == (pair["A"], pair["B"]) else "B_TO_A"
    elif status == "PROCESSING_UNCERTAIN":
        same = [item for item in clauses if item[1] == quote]
        dirs = {(item[2], item[3]) for item in clauses if item[0] == "D"}
        okay = isinstance(quote, str) and quote in story and pair["A"] in quote and pair["B"] in quote \
            and (any(item[0] == "U" for item in same) or (len(dirs) > 1 and any(item[0] == "D" for item in same)))
        if not okay:
            return {**base, "validator_status": "INVALID_QUOTE"}
        direction = "UNDETERMINED"
    else:
        if quote is not None:
            return {**base, "validator_status": "INVALID_QUOTE"}
        if any(item[0] == "D" for item in clauses):
            return {**base, "validator_status": "INVALID_FALSE_NO_EVIDENCE"}
        direction = "UNDETERMINED"
    return {**base, "pair_valid": True, "validator_status": "VALID", "direction": direction,
            "model_status": status}


def reference_aggregate(votes: Sequence[Mapping[str, object]]) -> dict[str, object]:
    if len(votes) != 6 or sorted(str(v["prompt_id"]) for v in votes) != [f"P{i}" for i in range(1, 7)]:
        raise ValueError("bad vote identities")
    usable = [v for v in votes if v.get("pair_valid") is True and v.get("validator_status") == "VALID"]
    count = Counter(v.get("direction") for v in usable)
    n = len(usable)
    completeness = "COMPLETE" if n == 6 else "NEAR_COMPLETE" if n == 5 else "INCOMPLETE"
    left, right, none = count["A_TO_B"], count["B_TO_A"], count["UNDETERMINED"]
    if n == 5:
        label = "NEAR_COMPLETE_DIAGNOSTIC_ONLY"
    elif n < 5:
        label = "INCOMPLETE_ABSTAIN"
    elif left > 0 and right > 0:
        label = "CONFLICT"
    elif 6 in (left, right):
        label = "VERY_HIGH"
    elif max(left, right) == 5 and none == 1:
        label = "HIGH"
    elif max(left, right) == 4 and none == 2:
        label = "MEDIUM"
    else:
        label = "UNCERTAIN"
    candidate = label in {"VERY_HIGH", "HIGH"}
    return {"valid_votes": n, "completeness": completeness, "agreement": label,
            "semantic_candidate": candidate,
            "candidate_direction": "A_TO_B" if candidate and left > right else "B_TO_A" if candidate else None}
