"""Independent reference checks for cause/effect synthetic conformance."""

from __future__ import annotations

import re
from typing import Mapping

_D = re.compile(r"^Within this process, changes in (.+?) directly influence (.+?)\.$")
_S = re.compile(r"^(.+?) and (.+?) are directly connected in the process, but this description does not establish which one influences the other\.$")


def reference_validate(row: Mapping[str, object], pair: Mapping[str, str], story: str) -> str:
    if set(row) != {"pair_id", "status", "cause", "effect", "evidence_quote"} or row["pair_id"] != pair["pair_id"]:
        raise ValueError("shape")
    status, cause, effect, quote = row["status"], row["cause"], row["effect"], row["evidence_quote"]
    relevant = []
    for raw in story.split("."):
        sentence = raw.strip()
        if not sentence:
            continue
        sentence += "."
        dm, sm = _D.fullmatch(sentence), _S.fullmatch(sentence)
        names = set(dm.groups()) if dm else set(sm.groups()) if sm else set()
        if names == {pair["A"], pair["B"]}:
            relevant.append((sentence, dm, sm))
    if status == "NO_EVIDENCE":
        if relevant or any(x is not None for x in (cause, effect, quote)):
            raise ValueError("no-evidence")
        return "UNDETERMINED"
    if status == "PROCESSING_UNCERTAIN":
        if cause is not None or effect is not None or not isinstance(quote, str) or quote not in story or not relevant:
            raise ValueError("uncertain")
        return "UNDETERMINED"
    if status != "DIRECTED" or not isinstance(quote, str) or quote not in story:
        raise ValueError("directed")
    match = _D.fullmatch(quote)
    if match is None or match.groups() != (cause, effect) or {cause, effect} != {pair["A"], pair["B"]}:
        raise ValueError("direction")
    return "A_TO_B" if (cause, effect) == (pair["A"], pair["B"]) else "B_TO_A"
