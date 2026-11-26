"""Offline unit tests for P1V5 v5.6 statistical discovery pipeline (0 API)."""
from __future__ import annotations

import numpy as np

from fourgraph.p1_v5_scm_generator import generate_cohort_scenes
from fourgraph.p1_v5_statistical_pipeline import (
    PRIOR_THRESHOLD_LABELS,
    aggregate_bootstrap_cpdag_stats,
    bootstrap_cpdag_directional_baseline,
    build_llm_prior_thresholds,
    deduplicate_prior_thresholds,
    run_scene_statistical_parents,
    tie_group_greedy_filter,
)
from fourgraph.partial_graph import PartialGraph, unshielded_colliders


def test_tie_group_greedy_filter_preserves_compelled_and_resolves_tie_conflicts() -> None:
    # Parent CPDAG: chain X0 -- X1 -- X2 -- X5 and compelled collider X2 -> X4 <- X3
    nodes = ("X0", "X1", "X2", "X3", "X4", "X5")
    parent = PartialGraph.build(
        nodes,
        directed=[("X2", "X4"), ("X3", "X4")],
        undirected=[("X0", "X1"), ("X1", "X2"), ("X2", "X5")],
    )
    scored = [
        # Contradicting a compelled edge is abstained without stopping lower edges
        (("X4", "X2"), (5, 0.99)),
        # Adding X0->X1 and X2->X1 jointly creates unshielded collider X0->X1<-X2 (abstained as ambiguous tie)
        (("X0", "X1"), (4, 0.80)),
        (("X2", "X1"), (4, 0.80)),
        # Lower tie X2->X5 is valid; X0--X1 and X1--X2 must stay undirected (no Meek propagation!)
        (("X2", "X5"), (3, 0.70)),
    ]
    res = tie_group_greedy_filter(parent, scored)
    assert [e for e, _ in res["accepted"]] == [("X2", "X5")]
    reasons = {e: r for e, _, r in res["abstained"]}
    assert reasons[("X4", "X2")] == "contradicts_compelled"
    assert reasons[("X0", "X1")] == "ambiguous_tie_group_conflict"
    assert reasons[("X2", "X1")] == "ambiguous_tie_group_conflict"
    assert res["overlay"].directed == frozenset({("X2", "X4"), ("X3", "X4"), ("X2", "X5")})
    # Meek propagation must NOT force X0->X1 or X1->X2 into overlay
    assert ("X0", "X1") in res["overlay"].undirected
    assert ("X1", "X2") in res["overlay"].undirected
    assert unshielded_colliders(res["overlay"]) == unshielded_colliders(parent)


def test_bootstrap_aggregation_and_directional_baseline() -> None:
    nodes = ("X0", "X1", "X2")
    g_ab = PartialGraph.build(nodes, directed=[], undirected=[("X0", "X1"), ("X1", "X2")])
    g_dir = PartialGraph.build(nodes, directed=[("X0", "X2"), ("X1", "X2")], undirected=[])
    boot_cpdags = [g_ab, g_ab, g_ab, g_dir, g_dir]  # 5 resamples: X0-X1 in 3/5=0.60, X1-X2 in 5/5=1.0, X0-X2 in 2/5=0.40
    agg = aggregate_bootstrap_cpdag_stats(nodes, boot_cpdags, adjacency_threshold=0.80)
    assert agg["skeleton"] == frozenset({("X1", "X2")})
    assert agg["edge_stats"][("X1", "X2")]["f_b_to_a"] == 0.0
    assert agg["edge_stats"][("X1", "X2")]["f_a_to_b"] == 0.40

    parent = PartialGraph.build(nodes, directed=[], undirected=[("X0", "X1"), ("X1", "X2")])
    base = bootstrap_cpdag_directional_baseline(parent, agg["edge_stats"])
    # X0-X1 has f_ab == f_ba == 0 -> equal_directional_frequency abstention; X1->X2 accepted
    assert [e for e, _ in base["accepted"]] == [("X1", "X2")]
    assert any(r == "equal_directional_frequency" for _, _, r in base["abstained"])


def test_build_llm_prior_thresholds_nested_and_acyclic() -> None:
    nodes = ("X0", "X1", "X2", "X3")
    # m* = 1
    p1 = build_llm_prior_thresholds(
        nodes, 1,
        {("X0", "X1"): [(("X0", "X1"), 5)], ("X1", "X2"): [(("X1", "X2"), 3)], ("X2", "X3"): [(None, 4)]},
    )
    for i in range(len(PRIOR_THRESHOLD_LABELS) - 1):
        assert set(p1[PRIOR_THRESHOLD_LABELS[i]]).issubset(set(p1[PRIOR_THRESHOLD_LABELS[i + 1]]))
    assert p1["L1"] == [("X0", "X1")]
    assert p1["L3"] == [("X0", "X1"), ("X1", "X2")]

    # m* = 2 including 1-vs-1 conflict tie-breaking by verbalized tier
    p2 = build_llm_prior_thresholds(
        nodes, 2,
        {
            ("X0", "X1"): [(("X0", "X1"), 5), (("X0", "X1"), 4)],   # a=2, v=4.5 -> L1..L5
            ("X1", "X2"): [(("X1", "X2"), 5), (("X2", "X1"), 2)],   # conflict resolved to X1->X2 (v=5) -> L4..L5
            ("X2", "X3"): [(("X2", "X3"), 3), (("X3", "X2"), 3)],   # equal tie -> abstained
        },
    )
    assert p2["L1"] == [("X0", "X1")]
    assert p2["L3"] == [("X0", "X1")]
    assert p2["L4"] == [("X0", "X1"), ("X1", "X2")]
    assert p2["L5"] == [("X0", "X1"), ("X1", "X2")]

    # m* = 3 + cohort deduplication retaining strictest label
    p3 = build_llm_prior_thresholds(
        nodes, 3,
        {("X0", "X1"): [(("X0", "X1"), 5), (("X0", "X1"), 4), (("X1", "X0"), 2)]},
    )
    # a=2, v_bar=4.5 -> L4 and L5 are identical; L1, L2, L3 are empty (identical)
    dedup = deduplicate_prior_thresholds({"S0": p3})
    assert dedup == ("L1", "L4")


def test_run_scene_statistical_parents_mock_integration() -> None:
    scene = generate_cohort_scenes("STAT", avg_degree=2.5, scenes_per_stratum=1)[0]
    nodes = scene.dag.nodes
    e1 = (nodes[0], nodes[1])
    e2 = (nodes[1], nodes[2])

    class _MockTetrad:
        def run_single_boss(self, sc, values):
            return PartialGraph.build(nodes, undirected=[e1, e2]), 0.01

        def run_pc(self, sc, values):
            return PartialGraph.build(nodes, undirected=[e1, e2]), 0.01

        def run_fges(self, sc, values):
            return PartialGraph.build(nodes, undirected=[e1]), 0.01

        def run_constrained_boss(self, sc, values, allowed):
            assert allowed == frozenset({e1, e2})
            return PartialGraph.build(nodes, undirected=[e1]), 0.01

    class _MockMMPC:
        def run(self, sc, values):
            return frozenset({e2}), 0.01

    obs = np.random.default_rng(7).normal(size=(100, scene.node_count))
    res = run_scene_statistical_parents(scene, obs, tetrad=_MockTetrad(), mmpc=_MockMMPC(), bootstrap_b=4)
    assert res["majority_3_of_5"] == frozenset({e1, e2})
    assert res["union_skeleton"] == frozenset({e1, e2})
    assert res["bootstrap_b"] == 4
