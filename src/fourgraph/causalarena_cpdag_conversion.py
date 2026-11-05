"""Registered, label-free DAG completion for matched CausalArena diagnostics.

This is NOT the unreleased CausalArena wrapper's exact orientation routine.
It is a reproducible common conversion for our CPDAG and rerun baselines.
Every added direction is arbitrary scoring-only metadata, never a P1V4 claim.
"""

from __future__ import annotations

import hashlib

from fourgraph.partial_graph import PartialGraph, consistent_extension, unshielded_colliders


RULE_VERSION = "p1v4-causalarena-seeded-consistent-extension-v1"


def seeded_consistent_extension(parent: PartialGraph, source_revision: str,
                                source_relative_path: str) -> tuple[PartialGraph, tuple[tuple[str, str], ...], str]:
    if not source_revision or not source_relative_path or not parent.nodes:
        raise ValueError("Frozen source identity and nonempty graph are required")
    seed = hashlib.sha256(f"{RULE_VERSION}|{source_revision}|{source_relative_path}".encode()).hexdigest().upper()
    ordered = sorted(parent.nodes, key=lambda node: (hashlib.sha256(f"{seed}|{node}".encode()).digest(), node))
    forward = {node: f"N{i:06d}" for i, node in enumerate(ordered)}
    reverse = {value: key for key, value in forward.items()}
    renamed = PartialGraph.build(
        forward.values(),
        ((forward[a], forward[b]) for a, b in parent.directed),
        ((forward[a], forward[b]) for a, b in parent.undirected),
    )
    extension = consistent_extension(renamed)
    dag = PartialGraph.build(parent.nodes, ((reverse[a], reverse[b]) for a, b in extension.directed))
    if dag.skeleton != parent.skeleton or not parent.directed.issubset(dag.directed):
        raise ValueError("Completion changed skeleton or parent-compelled directions")
    if unshielded_colliders(dag) != unshielded_colliders(parent):
        raise ValueError("Completion introduced an unshielded collider")
    arbitrary = tuple(sorted(dag.directed - parent.directed))
    return dag, arbitrary, seed
