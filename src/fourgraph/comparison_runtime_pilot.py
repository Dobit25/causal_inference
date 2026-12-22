"""Pure helpers for the A1/B/C comparison runtime/cost engineering pilot.

The 30-run aggregate in this module is deliberately pilot-only.  Scientific
Bootstrap-BOSS evidence continues to require the frozen 200-run production
contract in :mod:`fourgraph.bootstrap_boss`.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from itertools import combinations
from typing import Any, Mapping, Sequence

import numpy as np

from fourgraph.p1_generation import (
    SceneBlueprint,
    _edge_weights,
    _find_query,
    _weakly_connected,
    graph_motifs,
    seed64,
    task_records_for_query,
)
from fourgraph.partial_graph import PartialGraph, dag_to_cpdag_exact, validate_cpdag
from fourgraph.p1_v3_comparison import canonical_pair, threshold_candidate_ids


ADJACENCY_GRID = (0.60, 0.70, 0.80, 0.90, 0.95)
DIRECTION_GRID = (0.80, 0.90, 0.95)
PILOT_BOOTSTRAP_RUNS = 30


class ComparisonPilotError(ValueError):
    pass


def canonical_hash(value: object) -> str:
    body = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(body).hexdigest().upper()


@dataclass(frozen=True)
class PilotPlan:
    pilot_id: str
    scene_id: str
    node_count: int
    primary_motif: str
    noise_family: str
    query_stratum: str


def validate_pilot_plans(rows: Sequence[Mapping[str, Any]]) -> tuple[PilotPlan, ...]:
    plans: list[PilotPlan] = []
    for row in rows:
        required = {"pilot_id", "scene_id", "node_count", "primary_motif", "noise_family", "query_stratum"}
        if set(row) != required:
            raise ComparisonPilotError("pilot plan fields mismatch")
        plan = PilotPlan(
            str(row["pilot_id"]), str(row["scene_id"]), int(row["node_count"]),
            str(row["primary_motif"]), str(row["noise_family"]), str(row["query_stratum"]),
        )
        if not plan.pilot_id.startswith("CMPILOT") or not plan.scene_id.startswith("scene_983"):
            raise ComparisonPilotError("pilot identity outside registered namespace")
        if plan.node_count not in (5, 6, 7):
            raise ComparisonPilotError("pilot node count outside contract")
        plans.append(plan)
    if len(plans) != 9 or len({p.pilot_id for p in plans}) != 9 or len({p.scene_id for p in plans}) != 9:
        raise ComparisonPilotError("expected nine unique pilot identities")
    return tuple(plans)


def generate_pilot_blueprint(
    plan: PilotPlan,
    *,
    master_seed: int,
    edge_count_ranges: Mapping[int, Sequence[int]],
    minimum_unresolved_edges: int = 2,
    maximum_attempts: int = 10_000,
) -> tuple[SceneBlueprint, int]:
    """Generate one registered engineering-pilot SCM without study namespaces."""
    lower, upper = map(int, edge_count_ranges[plan.node_count])
    nodes = tuple(f"X{index:03d}" for index in range(plan.node_count))
    rng = np.random.Generator(np.random.PCG64DXSM(seed64(master_seed, plan.pilot_id, "graph_candidates")))
    accepted = None
    for attempt in range(1, maximum_attempts + 1):
        order = tuple(str(node) for node in rng.permutation(nodes))
        possible = [(order[i], order[j]) for i in range(plan.node_count) for j in range(i + 1, plan.node_count)]
        edge_count = int(rng.integers(lower, upper + 1))
        selected = rng.choice(len(possible), size=edge_count, replace=False)
        dag = PartialGraph.build(nodes, directed=[possible[int(position)] for position in selected])
        if not _weakly_connected(dag):
            continue
        motifs = graph_motifs(dag)
        if plan.primary_motif not in motifs:
            continue
        cpdag = dag_to_cpdag_exact(dag)
        if len(cpdag.undirected) < minimum_unresolved_edges:
            continue
        query = _find_query(dag, plan.pilot_id, plan.scene_id, plan.query_stratum,
                            seed64(master_seed, plan.pilot_id, "query_order"))
        if query is None:
            continue
        accepted = attempt, order, dag, cpdag, motifs, query
        break
    if accepted is None:
        raise ComparisonPilotError("pilot generator exhausted attempts")
    attempt, order, dag, cpdag, motifs, query = accepted
    _, agreements = task_records_for_query(dag, plan.pilot_id, plan.scene_id, query[0], query[1])
    blueprint = SceneBlueprint(
        study_id=plan.pilot_id,
        contract_scene_id=plan.scene_id,
        node_count=plan.node_count,
        assigned_primary_motif=plan.primary_motif,
        noise_family=plan.noise_family,
        query_target_stratum=plan.query_stratum,
        generation_attempt=attempt,
        topological_order=order,
        dag=dag,
        oracle_cpdag=cpdag,
        motifs=motifs,
        query_treatment=query[0],
        query_outcome=query[1],
        edge_weights=_edge_weights(dag, master_seed, plan.pilot_id),
        component_seeds=tuple(
            (component, seed64(master_seed, plan.pilot_id, component))
            for component in ("graph_candidates", "edge_weights", "observations", "query_order")
        ),
    )
    return blueprint, agreements


def _state(graph: PartialGraph, left: str, right: str) -> str:
    if (left, right) in graph.undirected:
        return "undirected"
    if (left, right) in graph.directed:
        return "A_to_B"
    if (right, left) in graph.directed:
        return "B_to_A"
    return "absent"


def build_pilot_stability_candidates(
    scene_id: str,
    nodes: Sequence[str],
    graphs: Sequence[PartialGraph],
) -> tuple[dict[str, Any], dict[str, PartialGraph | None]]:
    """Build 30-run engineering candidates; outputs are forbidden as science."""
    canonical_nodes = tuple(sorted(nodes))
    if len(graphs) != PILOT_BOOTSTRAP_RUNS:
        raise ComparisonPilotError("engineering aggregate requires exactly 30 graphs")
    for graph in graphs:
        if graph.nodes != canonical_nodes:
            raise ComparisonPilotError("bootstrap node universe changed")
        validate_cpdag(graph)
    evidence: list[dict[str, Any]] = []
    for left, right in combinations(canonical_nodes, 2):
        counts = Counter(_state(graph, left, right) for graph in graphs)
        rates = {name: counts[name] / PILOT_BOOTSTRAP_RUNS for name in ("absent", "undirected", "A_to_B", "B_to_A")}
        rates["adjacency_stability"] = 1.0 - rates["absent"]
        evidence.append({"edge": [left, right], "counts": dict(counts), "rates": rates})
    aggregate = {
        "schema_version": "fourgraph.p1_v3_comparison_pilot_aggregate.v1",
        "role": "engineering_runtime_cost_only_not_scientific_evidence",
        "scene_id": scene_id,
        "nodes": list(canonical_nodes),
        "bootstrap_runs": PILOT_BOOTSTRAP_RUNS,
        "edge_evidence": evidence,
    }
    aggregate["aggregate_sha256"] = canonical_hash(aggregate)
    candidates: dict[str, PartialGraph | None] = {}
    for tau_adj in ADJACENCY_GRID:
        for tau_dir in DIRECTION_GRID:
            candidate_id = f"adj_{int(round(tau_adj * 100)):03d}_dir_{int(round(tau_dir * 100)):03d}"
            directed: list[tuple[str, str]] = []
            undirected: list[tuple[str, str]] = []
            for row in evidence:
                left, right = row["edge"]
                rates = row["rates"]
                if rates["adjacency_stability"] < tau_adj:
                    continue
                if rates["A_to_B"] >= tau_dir:
                    directed.append((left, right))
                elif rates["B_to_A"] >= tau_dir:
                    directed.append((right, left))
                else:
                    undirected.append((left, right))
            try:
                graph = PartialGraph.build(canonical_nodes, directed, undirected)
                validate_cpdag(graph)
            except ValueError:
                graph = None
            candidates[candidate_id] = graph
    if tuple(candidates) != threshold_candidate_ids():
        raise ComparisonPilotError("pilot threshold candidate ordering drifted")
    return aggregate, candidates


def common_union_edges(single_parent: PartialGraph, candidates: Mapping[str, PartialGraph | None]) -> tuple[tuple[str, str], ...]:
    pairs = set(single_parent.undirected)
    for graph in candidates.values():
        if graph is not None:
            pairs.update(graph.undirected)
    return tuple(sorted(canonical_pair(*pair) for pair in pairs))


def deterministic_nonedge_sample(
    nodes: Sequence[str],
    single_parent: PartialGraph,
    candidates: Mapping[str, PartialGraph | None],
    *,
    count: int = 3,
) -> tuple[tuple[str, str], ...]:
    present = set(single_parent.skeleton)
    for graph in candidates.values():
        if graph is not None:
            present.update(graph.skeleton)
    absent = [pair for pair in combinations(sorted(nodes), 2) if pair not in present]
    ranked = sorted(absent, key=lambda pair: canonical_hash([single_parent.nodes, pair]))
    if len(ranked) < count:
        raise ComparisonPilotError("not enough statistically excluded pairs for diagnostic")
    return tuple(ranked[:count])
