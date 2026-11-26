"""Offline unit tests for P1V5 v5.6 8-20 node SCM generator and Cell A/B allocators (0 API)."""
from __future__ import annotations

from collections import Counter
import hashlib
import numpy as np

from fourgraph.p1_v5_scm_generator import (
    CANDIDATE_DEGREES,
    NODE_STRATA,
    PHENOMENON_NAMESPACE,
    PHENOMENON_STRATA,
    TEXT_BEARING_STRATA,
    allocate_cell_a_strata,
    classify_cell_b_candidates,
    dag_to_cpdag_chickering,
    generate_cohort_scenes,
    run_density_sweep,
    sample_p1v5_observations,
    select_cell_b_injections,
)
from fourgraph.partial_graph import PartialGraph, dag_to_cpdag_exact


def test_chickering_matches_exact_cpdag_across_random_and_motif_dags() -> None:
    motif_dags = [
        # Chain X0 -> X1 -> X2 (all reversible)
        PartialGraph.build(["X0", "X1", "X2"], directed=[("X0", "X1"), ("X1", "X2")]),
        # Fork X0 -> X1, X0 -> X2 (all reversible)
        PartialGraph.build(["X0", "X1", "X2"], directed=[("X0", "X1"), ("X0", "X2")]),
        # Unshielded collider X0 -> X2 <- X1 (both compelled)
        PartialGraph.build(["X0", "X1", "X2"], directed=[("X0", "X2"), ("X1", "X2")]),
        # Shielded collider X0 -> X2 <- X1, X0 -> X1 (all reversible)
        PartialGraph.build(["X0", "X1", "X2"], directed=[("X0", "X1"), ("X0", "X2"), ("X1", "X2")]),
        # Meek R1 + R2 pattern: X0 -> X2 <- X1, X2 -> X3, X0 -> X3
        PartialGraph.build(["X0", "X1", "X2", "X3"], directed=[("X0", "X2"), ("X1", "X2"), ("X2", "X3"), ("X0", "X3")]),
    ]
    for dag in motif_dags:
        assert dag_to_cpdag_chickering(dag) == dag_to_cpdag_exact(dag)

    rng = np.random.Generator(np.random.PCG64(20261126))
    for trial in range(40):
        n = int(rng.integers(3, 8))
        nodes = [f"X{i}" for i in range(n)]
        order = [str(x) for x in rng.permutation(nodes)]
        possible = [(order[i], order[j]) for i in range(n) for j in range(i + 1, n)]
        k = int(rng.integers(0, len(possible) + 1))
        chosen = rng.choice(len(possible), size=k, replace=False) if k else []
        dag = PartialGraph.build(nodes, directed=[possible[int(i)] for i in chosen])
        got = dag_to_cpdag_chickering(dag)
        exp = dag_to_cpdag_exact(dag)
        assert got == exp, f"Mismatch on random DAG trial={trial}"


def test_generate_cohort_scenes_nesting_and_observations() -> None:
    scenes_d2 = generate_cohort_scenes("UNIT", avg_degree=2.0, scenes_per_stratum=2)
    scenes_d3 = generate_cohort_scenes("UNIT", avg_degree=3.0, scenes_per_stratum=2)
    assert len(scenes_d2) == 8
    assert Counter(sc.stratum_id for sc in scenes_d2) == {sid: 2 for sid, _ in NODE_STRATA}

    for sc2, sc3 in zip(scenes_d2, scenes_d3):
        assert sc2.scene_id == sc3.scene_id
        assert sc2.node_count == sc3.node_count
        assert sc2.topological_order == sc3.topological_order
        assert sc2.noise_family == sc3.noise_family
        assert sc2.dag.directed.issubset(sc3.dag.directed)
        assert len(sc2.neutral_aliases) == sc2.node_count
        assert len(set(sc2.neutral_aliases.values())) == sc2.node_count
        # Validate exact Chickering output matches 20-node scale cleanly without errors
        assert sc3.oracle_cpdag.skeleton == sc3.dag.skeleton

    obs = sample_p1v5_observations(scenes_d3[-1], rows=1000)
    assert obs.shape == (1000, scenes_d3[-1].node_count)
    assert obs.dtype == np.dtype("<f8")
    assert np.isfinite(obs).all()
    assert np.allclose(obs.mean(axis=0), 0.0, atol=1e-10)
    assert np.allclose(obs.std(axis=0, ddof=0), 1.0, atol=1e-10)


def test_allocate_cell_a_strata_quotas_and_hash_order() -> None:
    scenes = generate_cohort_scenes("QUOTA", avg_degree=2.5, scenes_per_stratum=5)
    assigns, summary = allocate_cell_a_strata(scenes)
    assert summary["total_reference_edges"] == sum(len(sc.dag.directed) for sc in scenes)
    assert summary["text_coverage_fraction"] > 0.55

    # Check exact hash ordering in first stratum
    stratum0 = [sc for sc in scenes if sc.stratum_id == NODE_STRATA[0][0]]
    ranked = sorted(
        ((sc.scene_id, e) for sc in stratum0 for e in sc.dag.directed),
        key=lambda item: hashlib.sha256(
            f"{PHENOMENON_NAMESPACE}|{item[0]}|{min(item[1])}__{max(item[1])}".encode("utf-8")
        ).hexdigest(),
    )
    assigned_seq = [assigns[sid][edge] for sid, edge in ranked]
    first_absent = assigned_seq.index("absent")
    assert all(st != "absent" for st in assigned_seq[:first_absent])
    assert all(st == "absent" for st in assigned_seq[first_absent:])
    for st in PHENOMENON_STRATA:
        assert summary["by_node_stratum"][NODE_STRATA[0][0]][st] >= 1


def test_cell_b_gt_classification_analytic_fixtures() -> None:
    # Fixture 1: Unshielded collider X0 -> X2 <- X1 (both GT-i)
    cpdag1 = dag_to_cpdag_chickering(
        PartialGraph.build(["X0", "X1", "X2"], directed=[("X0", "X2"), ("X1", "X2")])
    )
    c1 = classify_cell_b_candidates(cpdag1, [("X0", "X2"), ("X1", "X2")])
    assert c1["GT-i"] == (("X0", "X2"), ("X1", "X2"))
    assert c1["GT-ii"] == () and c1["GT-iii"] == ()

    # Fixture 2: Chain X0 -> X1 -> X2 (all reversible). Both edges covered:
    # Reversing X0 -> X1 creates X0 <- X1 -> X2 (fork) OR if X1 -> X2 is ALSO reversed (X2 -> X1),
    # wait: keeping X1 -> X2 fixed gives X1 -> X0 and X1 -> X2, which IS Markov equivalent to X0 -- X1 -- X2!
    # Wait: how do we get GT-ii in X0 -- X1 -- X2? Make X0 -- X1 -- X2 WITH true DAG X0 -> X1 <- ... no,
    # if true DAG is X0 -> X1 -> X2 and BOTH (X0, X1) and (X1, X2) are covered: wait, in X0 -- X1 -- X2
    # there is an unshielded triple, so X0 -> X1 <- X2 would create a NEW unshielded collider!
    # Check reversing (X0, X1) -> (X1, X0) while neighbor (X1, X2) is oriented truly as X1 -> X2:
    # X0 <- X1 -> X2 is a fork (NO collider!), so BOTH X0 -> X1 and X1 -> X2 are GT-iii!
    # Whereas if true DAG is X0 -> X1 <- ... wait: fork X1 -> X0, X1 -> X2!
    # If true DAG is fork X1 -> X0, X1 -> X2 and BOTH (X1, X0) and (X1, X2) are covered:
    # Reversing (X1, X0) -> (X0, X1) while keeping neighbor (X1, X2) -> fork becomes X0 -> X1 -> X2 (compatible, GT-iii).
    # What creates GT-ii? True chain X0 -> X1 -> X2 where NEIGHBORS force a collider!
    # Namely in a 3-node chain: (X1, X0) reversed + neighbor oriented into middle!
    #Wait: X0 -> X1 (covered) and X2 -> X1? Wait if X2 -> X1 and X0 -> X1, X1 is an unshielded collider so compelled.
    # For GT-ii, take chordal 3-clique or 4-chain? In X0 -> X1 -> X2 (no, X1 -> X0 and X2 -> X1 is chain reverse!):
    # In DAG X0 -> X1 -> X2, take edge (X1, X2): reversed is (X2, X1). Neighbor true is (X0, X1).
    # Together: X0 -> X1 <- X2 creates a NEW unshielded collider at X1! So (X1, X2) MUST be GT-ii!!
    cpdag2 = dag_to_cpdag_chickering(
        PartialGraph.build(["X0", "X1", "X2"], directed=[("X0", "X1"), ("X1", "X2")])
    )
    c2 = classify_cell_b_candidates(cpdag2, [("X0", "X1"), ("X1", "X2")])
    assert c2["GT-ii"] == (("X1", "X2"),)
    assert c2["GT-iii"] == (("X0", "X1"),)
    assert c2["GT-i"] == ()


def test_select_cell_b_disjoint_and_sweep_smoke() -> None:
    scenes = generate_cohort_scenes("SEL", avg_degree=2.5, scenes_per_stratum=2)
    cell_a, _ = allocate_cell_a_strata(scenes)
    for sc in scenes:
        snap = dict(cell_a[sc.scene_id])
        inj = select_cell_b_injections(sc, cell_a[sc.scene_id])
        assert cell_a[sc.scene_id] == snap
        chosen = [tuple(e) for e in inj["selected"].values()]
        assert len(chosen) == len(set(chosen))
        for e in chosen:
            assert cell_a[sc.scene_id][e] in TEXT_BEARING_STRATA

    sweep = run_density_sweep(cohort="SMKSWEEP", scenes_per_stratum=2, min_eligible=1)
    assert sweep["status"] == "PASS_DENSITY_FEASIBLE"
    assert sweep["selected_avg_degree"] in CANDIDATE_DEGREES

