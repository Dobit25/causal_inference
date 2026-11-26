"""P1V5 v5.6 8-20 node linear non-Gaussian SCM generator, Cell A/B allocator, and offline density sweep."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
import hashlib
import math
from typing import Any, Iterable, Mapping, Sequence

import numpy as np

from fourgraph.p1_generation import NOISE_FAMILIES, _noise, standardize
from fourgraph.partial_graph import (
    Edge,
    PartialGraph,
    consistent_extension,
    unshielded_colliders,
)

NODE_STRATA: tuple[tuple[str, tuple[int, ...]], ...] = (
    ("8_10", (8, 9, 10)),
    ("11_13", (11, 12, 13)),
    ("14_16", (14, 15, 16)),
    ("17_20", (17, 18, 19, 20)),
)
CANDIDATE_DEGREES: tuple[float, ...] = (2.0, 2.5, 3.0, 3.5)
DEFAULT_N_ROWS = 1000
PHENOMENON_NAMESPACE = "P1V54_STRATA"
PHENOMENON_STRATA: tuple[str, ...] = (
    "direct_paraphrase_passive",
    "multisentence",
    "negation_retraction",
    "hypothesis",
    "association_indirect",
    "internal_conflict",
    "absent",
)
PHENOMENON_WEIGHTS: tuple[int, ...] = (10, 10, 10, 10, 10, 10, 40)
SUPPORTED_STRATA: frozenset[str] = frozenset({"direct_paraphrase_passive", "multisentence"})
TEXT_BEARING_STRATA: frozenset[str] = frozenset(PHENOMENON_STRATA[:-1])
CELL_B_CLASSES: tuple[str, ...] = ("GT-i", "GT-ii", "GT-iii")
MIN_ELIGIBLE_SCENES_PER_CLASS = 60

NEUTRAL_VARIABLE_POOL: tuple[str, ...] = (
    "Aethel", "Bramin", "Caelor", "Davor", "Elowen",
    "Falen", "Garrick", "Halon", "Isora", "Jorik",
    "Kaelen", "Liora", "Maren", "Nolan", "Orin",
    "Perrin", "Quen", "Rolen", "Soren", "Talin",
)


@dataclass(frozen=True)
class P1V5Scene:
    cohort: str
    scene_id: str
    stratum_id: str
    node_count: int
    avg_degree: float
    noise_family: str
    topological_order: tuple[str, ...]
    dag: PartialGraph
    oracle_cpdag: PartialGraph
    edge_weights: tuple[tuple[str, str, float], ...]
    neutral_aliases: dict[str, str]


def _canon_pair(u: str, v: str) -> Edge:
    return (u, v) if u < v else (v, u)


def _pair_id(u: str, v: str) -> str:
    a, b = _canon_pair(u, v)
    return f"{a}__{b}"


def _sha_seed64(*parts: object) -> int:
    payload = "|".join(str(p) for p in parts).encode("utf-8")
    return int.from_bytes(hashlib.sha256(payload).digest()[:8], "big")


def _topological_sort(dag: PartialGraph) -> tuple[str, ...]:
    indegree = {node: 0 for node in dag.nodes}
    children: dict[str, list[str]] = {node: [] for node in dag.nodes}
    for u, v in dag.directed:
        children[u].append(v)
        indegree[v] += 1
    ready = sorted(node for node, deg in indegree.items() if deg == 0)
    order: list[str] = []
    while ready:
        cur = ready.pop(0)
        order.append(cur)
        for nxt in sorted(children[cur]):
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                ready.append(nxt)
                ready.sort()
    if len(order) != len(dag.nodes):
        raise ValueError("Graph contains a cycle")
    return tuple(order)


def dag_to_cpdag_chickering(dag: PartialGraph) -> PartialGraph:
    """Exact polynomial-time DAG-to-CPDAG via Chickering (1995) Algorithm 1."""
    if dag.undirected:
        raise ValueError("dag_to_cpdag_chickering requires a pure DAG")
    order = _topological_sort(dag)
    pos = {node: idx for idx, node in enumerate(order)}
    parents: dict[str, set[str]] = {node: set() for node in dag.nodes}
    incoming: dict[str, list[Edge]] = {node: [] for node in dag.nodes}
    for u, v in dag.directed:
        parents[v].add(u)
        incoming[v].append((u, v))

    ordered_edges = sorted(dag.directed, key=lambda e: (pos[e[1]], -pos[e[0]]))
    labels: dict[Edge, str] = {e: "unknown" for e in ordered_edges}

    for edge in ordered_edges:
        if labels[edge] != "unknown":
            continue
        x, y = edge
        compelled_into_y = False
        for w in parents[x]:
            if labels[(w, x)] != "compelled":
                continue
            if w not in parents[y]:
                for inc in incoming[y]:
                    labels[inc] = "compelled"
                compelled_into_y = True
                break
            labels[(w, y)] = "compelled"
        if compelled_into_y:
            continue

        has_nonparent_collider = any(z != x and z not in parents[x] for z in parents[y])
        fill_label = "compelled" if has_nonparent_collider else "reversible"
        labels[edge] = fill_label
        for inc in incoming[y]:
            if labels[inc] == "unknown":
                labels[inc] = fill_label

    directed = [e for e, lbl in labels.items() if lbl == "compelled"]
    undirected = [e for e, lbl in labels.items() if lbl == "reversible"]
    return PartialGraph.build(dag.nodes, directed=directed, undirected=undirected)


def _balanced_values(
    items: Sequence[str], choices: Sequence[Any], cohort: str, stream: str,
) -> dict[str, Any]:
    counts: dict[Any, int] = {c: len(items) // len(choices) for c in choices}
    rem = len(items) % len(choices)
    for c in choices[:rem]:
        counts[c] += 1
    ranked = sorted(items, key=lambda sid: hashlib.sha256(f"{cohort}|{stream}|{sid}".encode("utf-8")).hexdigest())
    slots = [c for c in choices for _ in range(counts[c])]
    return dict(zip(ranked, slots))


def _edge_weights_from_dag(
    dag: PartialGraph, cohort: str, scene_id: str,
) -> tuple[tuple[str, str, float], ...]:
    edges = sorted(dag.directed)
    indeg: dict[str, int] = defaultdict(int)
    for _, v in edges:
        indeg[v] += 1
    rng = np.random.Generator(np.random.PCG64(_sha_seed64("P1V5_SCM", cohort, scene_id, "weights")))
    magnitudes = rng.uniform(0.45, 0.90, size=len(edges))
    signs = np.array([1.0 if i % 2 == 0 else -1.0 for i in range(len(edges))], dtype=np.float64)
    rng.shuffle(signs)
    return tuple(
        (u, v, float(mag * sgn / math.sqrt(max(1, indeg[v]))))
        for (u, v), mag, sgn in zip(edges, magnitudes, signs)
    )


def generate_cohort_scenes(
    cohort: str,
    *,
    avg_degree: float = 2.5,
    scenes_per_stratum: int = 20,
    scene_offset: int = 0,
) -> tuple[P1V5Scene, ...]:
    """Generate deterministic 8-20 node SCM scenes reusing predetermined seeds across degree steps."""
    if avg_degree not in CANDIDATE_DEGREES:
        raise ValueError(f"Unsupported avg_degree={avg_degree}; expected one of {CANDIDATE_DEGREES}")
    if scenes_per_stratum < 1:
        raise ValueError("scenes_per_stratum must be >= 1")

    total = scenes_per_stratum * len(NODE_STRATA)
    scene_ids = [f"{cohort}_{scene_offset + i:04d}" for i in range(total)]
    stratum_map: dict[str, tuple[str, tuple[int, ...]]] = {}
    for s_idx, (stratum_id, sizes) in enumerate(NODE_STRATA):
        for k in range(scenes_per_stratum):
            sid = scene_ids[s_idx * scenes_per_stratum + k]
            stratum_map[sid] = (stratum_id, sizes)

    noise_map = _balanced_values(scene_ids, NOISE_FAMILIES, cohort, "noise")
    node_count_map: dict[str, int] = {}
    for stratum_id, sizes in NODE_STRATA:
        stratum_sids = [sid for sid in scene_ids if stratum_map[sid][0] == stratum_id]
        node_count_map.update(_balanced_values(stratum_sids, sizes, cohort, f"nodes_{stratum_id}"))

    scenes: list[P1V5Scene] = []
    for sid in scene_ids:
        stratum_id, _ = stratum_map[sid]
        n = int(node_count_map[sid])
        nodes = tuple(f"X{i:03d}" for i in range(n))
        topo_rng = np.random.Generator(np.random.PCG64(_sha_seed64("P1V5_SCM", cohort, sid, "topology")))
        order = tuple(str(x) for x in topo_rng.permutation(nodes))

        # Predetermined weakly connected backbone + priority list of remaining edges so stepping
        # avg_degree across {2.0, 2.5, 3.0, 3.5} reuses exact seeds and nests edges monotonically.
        backbone: list[Edge] = []
        backbone_set: set[Edge] = set()
        for child_pos in range(1, n):
            parent_pos = int(topo_rng.integers(0, child_pos))
            e = (order[parent_pos], order[child_pos])
            backbone.append(e)
            backbone_set.add(e)

        extra_pool = [
            (order[i], order[j])
            for i in range(n)
            for j in range(i + 1, n)
            if (order[i], order[j]) not in backbone_set
        ]
        perm_idx = topo_rng.permutation(len(extra_pool))
        ordered_extras = [extra_pool[int(idx)] for idx in perm_idx]

        max_edges = n * (n - 1) // 2
        target_edges = max(n - 1, min(max_edges, int(round(n * avg_degree / 2.0))))
        edges = backbone + ordered_extras[: target_edges - (n - 1)]

        dag = PartialGraph.build(nodes, directed=edges)
        cpdag = dag_to_cpdag_chickering(dag)
        weights = _edge_weights_from_dag(dag, cohort, sid)

        alias_rng = np.random.Generator(np.random.PCG64(_sha_seed64("P1V5_SCM", cohort, sid, "aliases")))
        picked_names = [str(x) for x in alias_rng.choice(NEUTRAL_VARIABLE_POOL, size=n, replace=False)]
        aliases = dict(zip(nodes, picked_names))

        scenes.append(
            P1V5Scene(
                cohort=cohort,
                scene_id=sid,
                stratum_id=stratum_id,
                node_count=n,
                avg_degree=avg_degree,
                noise_family=str(noise_map[sid]),
                topological_order=order,
                dag=dag,
                oracle_cpdag=cpdag,
                edge_weights=weights,
                neutral_aliases=aliases,
            )
        )
    return tuple(scenes)


def sample_p1v5_observations(
    scene: P1V5Scene, *, rows: int = DEFAULT_N_ROWS, standardize_cols: bool = True,
) -> np.ndarray:
    """Sample N linear non-Gaussian observations from a P1V5Scene."""
    if rows < 1:
        raise ValueError("rows must be >= 1")
    nodes = scene.dag.nodes
    idx_of = {node: i for i, node in enumerate(nodes)}
    rng = np.random.Generator(
        np.random.PCG64(_sha_seed64("P1V5_SCM", scene.cohort, scene.scene_id, "observations"))
    )
    errors = _noise(rng, scene.noise_family, (rows, len(nodes)))
    values = np.zeros_like(errors, dtype=np.float64)
    parent_weights: dict[str, list[tuple[str, float]]] = {node: [] for node in nodes}
    for u, v, w in scene.edge_weights:
        parent_weights[v].append((u, w))
    for node in scene.topological_order:
        col = errors[:, idx_of[node]].copy()
        for parent, w in parent_weights[node]:
            col += w * values[:, idx_of[parent]]
        values[:, idx_of[node]] = col
    if not np.isfinite(values).all():
        raise RuntimeError(f"Non-finite observations in {scene.scene_id}")
    arr = np.asarray(values, dtype="<f8")
    return standardize(arr) if standardize_cols else arr


def _largest_remainder_quotas(total: int, weights: Sequence[int]) -> tuple[int, ...]:
    w_sum = sum(weights)
    raw = [(total * w) / w_sum for w in weights]
    floors = [int(math.floor(x)) for x in raw]
    rem = total - sum(floors)
    # Break exact remainder ties in listed order per Section 4 ("Phenomenon allocation")
    indices = sorted(range(len(weights)), key=lambda i: (-(raw[i] - floors[i]), i))
    for i in indices[:rem]:
        floors[i] += 1
    return tuple(floors)


def allocate_cell_a_strata(
    scenes: Sequence[P1V5Scene],
) -> tuple[dict[str, dict[Edge, str]], dict[str, Any]]:
    """Assign each true reference edge to exactly one of the 7 Axis A strata per P1V54_STRATA."""
    by_stratum: dict[str, list[P1V5Scene]] = defaultdict(list)
    for sc in scenes:
        by_stratum[sc.stratum_id].append(sc)

    assignments: dict[str, dict[Edge, str]] = {sc.scene_id: {} for sc in scenes}
    per_node_stratum_counts: dict[str, dict[str, int]] = {}
    pooled_counts: dict[str, int] = {st: 0 for st in PHENOMENON_STRATA}

    for stratum_id, stratum_scenes in sorted(by_stratum.items()):
        pooled_edges: list[tuple[str, str, Edge]] = []
        for sc in stratum_scenes:
            for u, v in sorted(sc.dag.directed):
                pid = _pair_id(u, v)
                key = hashlib.sha256(
                    f"{PHENOMENON_NAMESPACE}|{sc.scene_id}|{pid}".encode("utf-8")
                ).hexdigest()
                pooled_edges.append((key, sc.scene_id, (u, v)))
        pooled_edges.sort(key=lambda item: (item[0], item[1], item[2]))
        quotas = _largest_remainder_quotas(len(pooled_edges), PHENOMENON_WEIGHTS)
        per_node_stratum_counts[stratum_id] = dict(zip(PHENOMENON_STRATA, quotas))

        offset = 0
        for st_name, q in zip(PHENOMENON_STRATA, quotas):
            pooled_counts[st_name] += q
            for _, sid, edge in pooled_edges[offset : offset + q]:
                assignments[sid][edge] = st_name
            offset += q

    total_edges = sum(pooled_counts.values())
    text_bearing = sum(pooled_counts[st] for st in TEXT_BEARING_STRATA)
    supported = sum(pooled_counts[st] for st in SUPPORTED_STRATA)
    summary = {
        "total_reference_edges": total_edges,
        "text_bearing_edges": text_bearing,
        "supported_edges": supported,
        "text_coverage_fraction": text_bearing / total_edges if total_edges else 0.0,
        "supported_fraction": supported / total_edges if total_edges else 0.0,
        "pooled_counts": pooled_counts,
        "by_node_stratum": per_node_stratum_counts,
    }
    return assignments, summary


def _has_consistent_extension(cpdag: PartialGraph, forced_directed: Iterable[Edge]) -> bool:
    """Return True iff orienting forced_directed inside cpdag admits a Markov-equivalent DAG."""
    directed = set(cpdag.directed)
    undirected = set(cpdag.undirected)
    for u, v in forced_directed:
        pair = _canon_pair(u, v)
        if (v, u) in directed:
            return False
        if pair not in undirected and (u, v) not in directed:
            raise ValueError(f"Edge {(u, v)} not in CPDAG skeleton")
        undirected.discard(pair)
        directed.add((u, v))
    try:
        pdag = PartialGraph.build(cpdag.nodes, directed=directed, undirected=undirected)
        ext = consistent_extension(pdag)
    except ValueError:
        return False
    return unshielded_colliders(ext) == unshielded_colliders(cpdag)


def classify_cell_b_candidates(
    cpdag: PartialGraph,
    text_bearing_edges: Iterable[Edge],
) -> dict[str, tuple[Edge, ...]]:
    """Classify text-bearing true edges into Cell B insertion classes GT-i, GT-ii, GT-iii."""
    covered = tuple(sorted(set(text_bearing_edges)))
    gt_i: list[Edge] = []
    gt_ii: list[Edge] = []
    gt_iii: list[Edge] = []

    for edge in covered:
        u, v = edge
        pair = _canon_pair(u, v)
        if edge in cpdag.directed:
            gt_i.append(edge)
            continue
        if pair not in cpdag.undirected:
            raise ValueError(f"True edge {edge} missing from oracle CPDAG")

        neighbors = [other for other in covered if other != edge and (other[0] in {u, v} or other[1] in {u, v})]
        if not _has_consistent_extension(cpdag, [(v, u), *neighbors]):
            gt_ii.append(edge)
            continue

        all_others = [other for other in covered if other != edge]
        if _has_consistent_extension(cpdag, [(v, u), *all_others]):
            gt_iii.append(edge)

    return {"GT-i": tuple(gt_i), "GT-ii": tuple(gt_ii), "GT-iii": tuple(gt_iii)}


def select_cell_b_injections(
    scene: P1V5Scene,
    cell_a_scene_strata: Mapping[Edge, str],
) -> dict[str, Any]:
    """Select up to 1 GT-i + 1 GT-ii + 1 GT-iii edge without mutating Cell A quotas."""
    text_bearing = [e for e, st in cell_a_scene_strata.items() if st in TEXT_BEARING_STRATA]
    candidates = classify_cell_b_candidates(scene.oracle_cpdag, text_bearing)
    selected: dict[str, Edge] = {}
    used_edges: set[Edge] = set()
    ineligible: list[str] = []

    for cls in CELL_B_CLASSES:
        avail = [e for e in candidates[cls] if e not in used_edges]
        if not avail:
            ineligible.append(cls)
            continue
        avail.sort(
            key=lambda e: hashlib.sha256(
                f"P1V5_CELLB|{scene.cohort}|{scene.scene_id}|{cls}|{_pair_id(*e)}".encode("utf-8")
            ).hexdigest()
        )
        chosen = avail[0]
        selected[cls] = chosen
        used_edges.add(chosen)

    return {
        "scene_id": scene.scene_id,
        "selected": {cls: list(edge) for cls, edge in selected.items()},
        "injected_reversed": {cls: [edge[1], edge[0]] for cls, edge in selected.items()},
        "ineligible_classes": ineligible,
        "candidate_counts": {cls: len(edges) for cls, edges in candidates.items()},
    }


def run_density_sweep(
    *,
    cohort: str = "SWEEP",
    scenes_per_stratum: int = 20,
    min_eligible: int = MIN_ELIGIBLE_SCENES_PER_CLASS,
) -> dict[str, Any]:
    """Run offline 0-API Step 3.1 density sweep over {2.0, 2.5, 3.0, 3.5}."""
    results_by_degree: dict[str, dict[str, Any]] = {}
    selected_degree: float | None = None

    for degree in CANDIDATE_DEGREES:
        scenes = generate_cohort_scenes(cohort, avg_degree=degree, scenes_per_stratum=scenes_per_stratum)
        cell_a, a_summary = allocate_cell_a_strata(scenes)
        eligible_counts = {cls: 0 for cls in CELL_B_CLASSES}
        for sc in scenes:
            inj = select_cell_b_injections(sc, cell_a[sc.scene_id])
            for cls in inj["selected"]:
                eligible_counts[cls] += 1
        feasible = all(eligible_counts[cls] >= min_eligible for cls in CELL_B_CLASSES)
        results_by_degree[str(degree)] = {
            "avg_degree": degree,
            "scene_count": len(scenes),
            "eligible_scenes_by_class": eligible_counts,
            "feasible": feasible,
            "cell_a_summary": a_summary,
        }
        if feasible and selected_degree is None:
            selected_degree = degree

    return {
        "cohort": cohort,
        "candidate_degrees": list(CANDIDATE_DEGREES),
        "min_eligible_required": min_eligible,
        "selected_avg_degree": selected_degree,
        "status": "PASS_DENSITY_FEASIBLE" if selected_degree is not None else "STOP_DENSITY_INFEASIBLE",
        "by_degree": results_by_degree,
    }

