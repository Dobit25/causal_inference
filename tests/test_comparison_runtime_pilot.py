from __future__ import annotations

import pytest

from fourgraph.comparison_runtime_pilot import (
    ComparisonPilotError,
    build_pilot_stability_candidates,
    common_union_edges,
    deterministic_nonedge_sample,
    validate_pilot_plans,
)
from fourgraph.partial_graph import PartialGraph


def valid_plans() -> list[dict]:
    return [
        {"pilot_id": f"CMPILOT{i:03d}", "scene_id": f"scene_983{i:03d}",
         "node_count": 5 + i // 3, "primary_motif": "chain", "noise_family": "laplace",
         "query_stratum": "valid_empty"}
        for i in range(9)
    ]


def test_exact_plan_contract() -> None:
    plans = validate_pilot_plans(valid_plans())
    assert len(plans) == 9
    broken = valid_plans(); broken[8] = dict(broken[0])
    with pytest.raises(ComparisonPilotError):
        validate_pilot_plans(broken)


def test_30_run_engineering_aggregate_is_explicit_and_deterministic() -> None:
    nodes = ("X000", "X001", "X002", "X003", "X004")
    cpdag = PartialGraph.build(nodes, undirected=[("X000", "X001"), ("X001", "X002")])
    aggregate, candidates = build_pilot_stability_candidates("scene_983000", nodes, [cpdag] * 30)
    replay, replay_candidates = build_pilot_stability_candidates("scene_983000", nodes, [cpdag] * 30)
    assert aggregate == replay
    assert aggregate["role"] == "engineering_runtime_cost_only_not_scientific_evidence"
    assert aggregate["bootstrap_runs"] == 30
    assert tuple(candidates) == tuple(replay_candidates)
    assert len(candidates) == 15
    assert common_union_edges(cpdag, candidates) == (("X000", "X001"), ("X001", "X002"))


def test_engineering_aggregate_rejects_any_non_30_count() -> None:
    graph = PartialGraph.build(("X000", "X001"), undirected=[("X000", "X001")])
    with pytest.raises(ComparisonPilotError, match="exactly 30"):
        build_pilot_stability_candidates("scene_983000", graph.nodes, [graph] * 29)


def test_nonedge_diagnostic_is_outside_every_parent() -> None:
    nodes = ("X000", "X001", "X002", "X003", "X004")
    parent = PartialGraph.build(nodes, undirected=[("X000", "X001")])
    candidates = {f"c{i}": parent for i in range(15)}
    selected = deterministic_nonedge_sample(nodes, parent, candidates)
    assert len(selected) == 3
    assert all(pair not in parent.skeleton for pair in selected)
