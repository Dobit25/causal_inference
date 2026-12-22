"""Independent, exhaustive reference checker for evidence-annotated CPDAGs."""

from __future__ import annotations

from itertools import product
from typing import Mapping, Sequence

from .evidence_annotated_cpdag import VoteGroup, _parse_groups
from .partial_graph import PartialGraph, unshielded_colliders, validate_cpdag


def _has_extension(parent: PartialGraph, selected: Sequence[tuple[str, str]]) -> bool:
    unresolved = sorted(parent.undirected - {tuple(sorted(edge)) for edge in selected})
    target = unshielded_colliders(parent)
    for bits in product((0, 1), repeat=len(unresolved)):
        directed = set(parent.directed) | set(selected)
        for (left, right), bit in zip(unresolved, bits):
            directed.add((left, right) if bit == 0 else (right, left))
        try:
            candidate = PartialGraph.build(parent.nodes, directed)
        except ValueError:
            continue
        if unshielded_colliders(candidate) == target:
            return True
    return False


def reference_status(parent: PartialGraph, groups: Sequence[Mapping[str, object]]) -> str:
    try:
        validate_cpdag(parent)
    except ValueError:
        return "FAIL_CLOSED_PARENT"
    votes = _parse_groups(groups, set(parent.nodes))
    candidates = [group.directed_edge for pair, group in votes.items() if pair in parent.undirected and group.automatic]
    return "PASS" if _has_extension(parent, [edge for edge in candidates if edge is not None]) else "FAIL_CLOSED_GLOBAL_CONFLICT"
