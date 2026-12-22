"""Pure prompt adapter for the S1 story + Single-BOSS CPDAG diagnostic."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Mapping, Sequence

from fourgraph.partial_graph import PartialGraph, validate_cpdag
from fourgraph.semantic_pair_contract_v2 import StablePair
from fourgraph.semantic_pair_contract_v3 import render_cause_effect_prompt


class CpdagConditionedPromptError(ValueError):
    pass


def public_cpdag_edges(graph: PartialGraph, alias_by_node: Mapping[str, str]) -> dict[str, list[list[str]]]:
    validate_cpdag(graph)
    if set(alias_by_node) != set(graph.nodes) or len(set(alias_by_node.values())) != len(graph.nodes):
        raise CpdagConditionedPromptError("alias map must cover the CPDAG node universe one-to-one")
    # PartialGraph uses set-like storage internally.  Sort before serialization
    # so edge order and downstream pair identifiers are process-independent.
    directed = [[alias_by_node[a], alias_by_node[b]] for a, b in sorted(graph.directed)]
    undirected = [[alias_by_node[a], alias_by_node[b]] for a, b in sorted(graph.undirected)]
    return {"directed": directed, "undirected": undirected}


def render_cpdag_conditioned_prompt(
    *, prompt_id: str, story: str, pairs: Sequence[StablePair], graph: PartialGraph,
    alias_by_node: Mapping[str, str], context_template: str,
) -> str:
    if context_template.count("{{DIRECTED_EDGES_JSON}}") != 1 \
            or context_template.count("{{UNDIRECTED_EDGES_JSON}}") != 1:
        raise CpdagConditionedPromptError("CPDAG context placeholders changed")
    edges = public_cpdag_edges(graph, alias_by_node)
    requested = {(pair.node_a_id, pair.node_b_id) for pair in pairs}
    if requested != set(graph.undirected):
        raise CpdagConditionedPromptError("S1 requested pairs must equal all Single-BOSS undirected edges")
    block = context_template.replace(
        "{{DIRECTED_EDGES_JSON}}",
        json.dumps(edges["directed"], ensure_ascii=False, sort_keys=True, separators=(",", ":")),
    ).replace(
        "{{UNDIRECTED_EDGES_JSON}}",
        json.dumps(edges["undirected"], ensure_ascii=False, sort_keys=True, separators=(",", ":")),
    ).strip()
    base = render_cause_effect_prompt(prompt_id=prompt_id, story=story, pairs=pairs)
    marker = "PUBLIC STORY:\n"
    if base.count(marker) != 1:
        raise CpdagConditionedPromptError("base prompt marker changed")
    return base.replace(marker, block + "\n\n" + marker)


def load_context_template(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        raise CpdagConditionedPromptError("CPDAG context template is empty")
    return text
