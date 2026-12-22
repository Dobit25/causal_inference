"""Compact pair-context prompt used by the S2a controlled diagnostic."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Sequence

from fourgraph.semantic_pair_contract_v2 import StablePair, validate_pairs


PROMPT_IDS = ("P1", "P2", "P3", "P4", "P5", "P6")
QUERY = {
    "P1": "Inspect A before B.",
    "P2": "Inspect B before A.",
    "P3": "Locate direct evidence before classifying the pair; inspect A before B.",
    "P4": "Locate direct evidence before classifying the pair; inspect B before A.",
    "P5": "Assign cause/effect roles only from direct story evidence; inspect A before B.",
    "P6": "Assign cause/effect roles only from direct story evidence; inspect B before A.",
}


class CompactPromptError(ValueError):
    pass


def load_template(path: Path) -> str:
    value = path.read_text(encoding="utf-8").strip()
    if not value:
        raise CompactPromptError("compact prompt template is empty")
    return value


def render_compact_prompt(
    *, prompt_id: str, story: str, pairs: Sequence[StablePair], template: str
) -> str:
    if prompt_id not in PROMPT_IDS:
        raise CompactPromptError("unknown prompt variant")
    if not story:
        raise CompactPromptError("story must be non-empty")
    materialized = validate_pairs(pairs)
    public_pairs = [pair.public_record() for pair in materialized]
    return (
        f"{template}\n\nQUERY VARIANT {prompt_id}:\n{QUERY[prompt_id]}\n\n"
        "UNRESOLVED BOSS PAIRS:\n"
        + json.dumps(public_pairs, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        + f"\n\nPUBLIC STORY:\n{story}"
    )
