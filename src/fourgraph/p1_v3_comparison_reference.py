"""Independent brute-force reference rules for P1-v3 A1/B/C conformance."""

from __future__ import annotations

from itertools import combinations
from typing import Any, Mapping, Sequence

from .edge_selective_reference import reference_edge_selective
from .h2_reference import reference_extensions
from .hybrid_h2 import graph_sha256
from .partial_graph import PartialGraph


def reference_union(
    single_parent: PartialGraph,
    bootstrap_candidates: Mapping[str, PartialGraph | None],
) -> tuple[tuple[str, str], ...]:
    pairs = set(single_parent.undirected)
    for graph in bootstrap_candidates.values():
        if graph is not None:
            pairs |= set(graph.undirected)
    return tuple(sorted(pairs))


def _candidate_rows(parent: PartialGraph, records: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    lookup = {tuple(row["edge"]): row for row in records}
    output: list[dict[str, Any]] = []
    for edge in sorted(parent.undirected):
        row = lookup[edge]
        if row["risk_tier"] != "certified_auto" or row["agreement_class"] not in {"very_high", "high"}:
            continue
        direction = row["published_direction"]
        if direction not in {"A_TO_B", "B_TO_A"}:
            continue
        source, target = edge if direction == "A_TO_B" else (edge[1], edge[0])
        output.append(
            {
                "edge": edge,
                "direction": (source, target),
                "agreement_class": row["agreement_class"],
                "strength": 2 if row["agreement_class"] == "very_high" else 1,
            }
        )
    return output


def reference_branch(parent: PartialGraph, records: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    extensions = reference_extensions(parent)
    candidates = _candidate_rows(parent, records)
    feasible: list[tuple[tuple[Any, ...], tuple[dict[str, Any], ...], list[PartialGraph]]] = []
    for size in range(len(candidates) + 1):
        for subset in combinations(candidates, size):
            directions = {row["direction"] for row in subset}
            compatible = [extension for extension in extensions if directions.issubset(extension.directed)]
            if not compatible:
                continue
            key = (
                -sum(row["strength"] for row in subset),
                -len(subset),
                tuple(sorted(row["direction"] for row in subset)),
            )
            feasible.append((key, subset, compatible))
    _, selected, compatible = min(feasible, key=lambda row: row[0])
    directed = {
        edge
        for edge in parent.skeleton
        for edge in (edge, (edge[1], edge[0]))
        if all(edge in extension.directed for extension in compatible)
    }
    undirected = parent.skeleton - {tuple(sorted(edge)) for edge in directed}
    output = PartialGraph.build(parent.nodes, directed, undirected)
    selected_pairs = {row["edge"] for row in selected}
    provenance = []
    for left, right in sorted(parent.skeleton):
        pair = (left, right)
        if pair not in parent.undirected:
            source, target = ((left, right) if (left, right) in parent.directed else (right, left))
            origin = "compelled"
        elif pair in output.undirected:
            source = target = None
            origin = "unresolved"
        elif pair in selected_pairs:
            source, target = ((left, right) if (left, right) in output.directed else (right, left))
            origin = "semantic_selected"
        else:
            source, target = ((left, right) if (left, right) in output.directed else (right, left))
            origin = "closure_propagated"
        provenance.append(
            {"left": left, "right": right, "source": source, "target": target, "direction_source": origin}
        )
    return {
        "output_graph": output.to_dict(),
        "output_graph_sha256": graph_sha256(output),
        "selected_directions": sorted(row["direction"] for row in selected),
        "edge_provenance": provenance,
        "consistent_extension_count": len(extensions),
        "compatible_extensions_after_selection": len(compatible),
    }


def reference_A1(parent: PartialGraph, old_artifact: Mapping[str, Any]) -> dict[str, Any]:
    return reference_edge_selective(
        parent, old_artifact, tau_semantic=0.999, tau_global=0.95
    )
