"""Evidence-annotated CPDAG contract for the constrained-parent successor.

The module deliberately separates a statistical CPDAG from directions that are
safe to publish automatically.  It never repairs an invalid parent and never
uses Meek closure as a source of certified automatic directions.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping, Sequence

from .partial_graph import PartialGraph, consistent_extension, unshielded_colliders, validate_cpdag


LABELS = {
    "certified_compelled",
    "statistical_only_unpublished",
    "conflict_review_required",
    "certified_semantic_orientation",
    "unresolved",
}


@dataclass(frozen=True)
class VoteGroup:
    left: str
    right: str
    agreement: str
    completeness: str
    direction: str | None

    @property
    def pair(self) -> tuple[str, str]:
        return (self.left, self.right) if self.left < self.right else (self.right, self.left)

    @property
    def directed_edge(self) -> tuple[str, str] | None:
        if self.direction == "A_TO_B":
            return self.left, self.right
        if self.direction == "B_TO_A":
            return self.right, self.left
        return None

    @property
    def automatic(self) -> bool:
        return self.agreement == "VERY_HIGH" and self.completeness == "COMPLETE" and self.directed_edge is not None


def _parse_groups(groups: Iterable[Mapping[str, object]], nodes: set[str]) -> dict[tuple[str, str], VoteGroup]:
    parsed: dict[tuple[str, str], VoteGroup] = {}
    for row in groups:
        left, right = row.get("left"), row.get("right")
        if not isinstance(left, str) or not isinstance(right, str) or left == right or {left, right} - nodes:
            raise ValueError("invalid vote-group endpoints")
        agreement = row.get("agreement")
        completeness = row.get("completeness")
        direction = row.get("direction")
        if agreement not in {"VERY_HIGH", "HIGH", "MEDIUM", "UNCERTAIN", "CONFLICT"}:
            raise ValueError("invalid vote-group agreement")
        if completeness not in {"COMPLETE", "NEAR_COMPLETE", "INCOMPLETE"}:
            raise ValueError("invalid vote-group completeness")
        if direction not in {"A_TO_B", "B_TO_A", None}:
            raise ValueError("invalid vote-group direction")
        group = VoteGroup(left, right, str(agreement), str(completeness), direction if isinstance(direction, str) else None)
        if group.pair in parsed:
            raise ValueError("duplicate vote group")
        parsed[group.pair] = group
    return parsed


def _compatible(parent: PartialGraph, selected: Sequence[tuple[str, str]]) -> bool:
    try:
        proposal = PartialGraph.build(
            parent.nodes,
            set(parent.directed) | set(selected),
            set(parent.undirected) - {tuple(sorted(edge)) for edge in selected},
        )
        extension = consistent_extension(proposal)
    except ValueError:
        return False
    return parent.directed.issubset(extension.directed) and unshielded_colliders(extension) == unshielded_colliders(parent)


def build_evidence_annotated_cpdag(parent: PartialGraph, groups: Iterable[Mapping[str, object]]) -> dict[str, object]:
    """Return deterministic annotations; invalid parents and global conflict fail closed."""
    try:
        validate_cpdag(parent)
    except ValueError as exc:
        return {
            "schema_version": "fourgraph.evidence_annotated_cpdag.v1",
            "status": "FAIL_CLOSED_PARENT",
            "failure_reason": str(exc),
            "statistical_parent": parent.to_dict(),
            "annotations": [],
            "automatic_directions": [],
        }
    vote_map = _parse_groups(groups, set(parent.nodes))
    annotations: list[dict[str, object]] = []
    semantic_candidates: list[tuple[str, str]] = []

    for source, target in sorted(parent.directed):
        group = vote_map.get(tuple(sorted((source, target))))
        if group and group.automatic and group.directed_edge == (source, target):
            label = "certified_compelled"
        elif group and group.automatic and group.directed_edge != (source, target):
            label = "conflict_review_required"
        else:
            label = "statistical_only_unpublished"
        annotations.append({"edge": [source, target], "parent_state": "compelled", "label": label})

    for left, right in sorted(parent.undirected):
        group = vote_map.get((left, right))
        if group and group.automatic:
            semantic_candidates.append(group.directed_edge)  # type: ignore[arg-type]
            label = "certified_semantic_orientation"
        elif group and group.agreement in {"HIGH", "MEDIUM", "CONFLICT"}:
            label = "conflict_review_required"
        else:
            label = "unresolved"
        annotations.append({"edge": [left, right], "parent_state": "undirected", "label": label})

    if semantic_candidates and not _compatible(parent, semantic_candidates):
        for row in annotations:
            if row["parent_state"] == "undirected" and row["label"] == "certified_semantic_orientation":
                row["label"] = "conflict_review_required"
        return {
            "schema_version": "fourgraph.evidence_annotated_cpdag.v1",
            "status": "FAIL_CLOSED_GLOBAL_CONFLICT",
            "failure_reason": "automatic semantic directions lack a parent-equivalence consistent extension",
            "statistical_parent": parent.to_dict(),
            "annotations": annotations,
            "automatic_directions": [list(edge) for edge in sorted(parent.directed) if any(
                item["edge"] == list(edge) and item["label"] == "certified_compelled" for item in annotations
            )],
        }

    automatic = [tuple(row["edge"]) for row in annotations if row["label"] == "certified_compelled"]
    automatic.extend(semantic_candidates)
    return {
        "schema_version": "fourgraph.evidence_annotated_cpdag.v1",
        "status": "PASS",
        "statistical_parent": parent.to_dict(),
        "annotations": annotations,
        "automatic_directions": [list(edge) for edge in sorted(automatic)],
        "automatic_meek_closure": "forbidden",
    }
