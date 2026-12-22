"""Independent reference validator for stable-pair synthetic conformance."""

from __future__ import annotations

import re
from typing import Mapping, Sequence


_CLAUSE = re.compile(r"^Within this process, changes in (.+?) directly influence (.+?)\.$")


def reference_validate(
    response: Mapping[str, object],
    pairs: Sequence[Mapping[str, str]],
    story: str,
) -> dict[str, str]:
    if set(response.keys()) != {"schema_version", "judgments"}:
        raise ValueError("root")
    if response["schema_version"] != "fourgraph.semantic_whole_graph_response.v2":
        raise ValueError("version")
    lookup = {pair["pair_id"]: pair for pair in pairs}
    judgments = response["judgments"]
    if not isinstance(judgments, list) or len(judgments) != len(lookup):
        raise ValueError("coverage")
    answer: dict[str, str] = {}
    for item in judgments:
        if not isinstance(item, Mapping) or set(item.keys()) != {"pair_id", "direction", "evidence_quote"}:
            raise ValueError("fields")
        pair_id = item["pair_id"]
        if pair_id not in lookup or pair_id in answer:
            raise ValueError("identity")
        pair = lookup[pair_id]
        label = item["direction"]
        quote = item["evidence_quote"]
        if label == "UNDETERMINED":
            if quote is not None:
                raise ValueError("null")
        elif label in ("A_TO_B", "B_TO_A"):
            if not isinstance(quote, str) or quote not in story:
                raise ValueError("substring")
            matched = _CLAUSE.fullmatch(quote)
            if matched is None:
                raise ValueError("causal-clause")
            expected = (pair["A"], pair["B"]) if label == "A_TO_B" else (pair["B"], pair["A"])
            if matched.groups() != expected:
                raise ValueError("direction")
        else:
            raise ValueError("label")
        answer[str(pair_id)] = str(label)
    return answer
