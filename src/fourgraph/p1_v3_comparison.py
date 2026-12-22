"""Offline A1/B/C orchestration for the frozen P1-v3 comparison.

The module accepts already-built synthetic/statistical parents and already-
observed semantic votes.  It never loads observations, runs BOSS, generates a
cohort, or contacts a model provider.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from itertools import combinations
from typing import Any, Mapping, Sequence

from .edge_selective import meek_closure, solve_edge_selective
from .hybrid_h2 import enumerate_consistent_extensions, graph_sha256
from .partial_graph import PartialGraph, consistent_extension, validate_cpdag
from .semantic_reliability import classify_vote_counts


CACHE_SCHEMA = "fourgraph.p1_v3_common_semantic_cache.v1"
BRANCH_SCHEMA = "fourgraph.p1_v3_evidence_selective_branch.v1"
COMPARISON_SCHEMA = "fourgraph.p1_v3_A1_B_C_comparison.v1"
AGREEMENT_CLASSES = {
    "very_high", "high", "medium", "uncertain", "conflict", "incomplete_invalid"
}
RISK_TIERS = {"certified_auto", "review_required", "sensitivity_only", "unassigned"}
AUTOMATIC_CLASSES = {"very_high", "high"}


class P1ComparisonContractError(ValueError):
    pass


def canonical_json_bytes(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def content_sha256(value: object) -> str:
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest().upper()


def canonical_pair(left: str, right: str) -> tuple[str, str]:
    if left == right:
        raise P1ComparisonContractError("self-pairs are forbidden")
    return (left, right) if left < right else (right, left)


def threshold_candidate_ids() -> tuple[str, ...]:
    return tuple(
        f"adj_{int(round(adjacency * 100)):03d}_dir_{int(round(direction * 100)):03d}"
        for adjacency in (0.60, 0.70, 0.80, 0.90, 0.95)
        for direction in (0.80, 0.90, 0.95)
    )


def build_union_pair_universe(
    single_parent: PartialGraph,
    bootstrap_candidates: Mapping[str, PartialGraph | None],
) -> tuple[tuple[str, str], ...]:
    validate_cpdag(single_parent)
    expected = threshold_candidate_ids()
    if tuple(bootstrap_candidates) != expected:
        raise P1ComparisonContractError("bootstrap candidates must be the ordered frozen 15-candidate grid")
    union = set(single_parent.undirected)
    for graph in bootstrap_candidates.values():
        if graph is None:
            continue
        if graph.nodes != single_parent.nodes:
            raise P1ComparisonContractError("candidate changed the scene node universe")
        validate_cpdag(graph)
        union.update(graph.undirected)
    return tuple(sorted(union))


def _record_direction(record: Mapping[str, Any]) -> str | None:
    votes = record["votes"]
    valid_total = votes["A_to_B"] + votes["B_to_A"] + votes["undetermined"]
    invalid_votes = record["invalid_votes"]
    if valid_total + invalid_votes != 6:
        raise P1ComparisonContractError("semantic record must account for all six prompt votes")
    if invalid_votes:
        if record["agreement_class"] != "incomplete_invalid" or record["published_direction"] is not None:
            raise P1ComparisonContractError("an incomplete vote group cannot publish a direction")
        return None
    agreement, direction = classify_vote_counts(
        votes["A_to_B"], votes["B_to_A"], votes["undetermined"]
    )
    if record["agreement_class"] != agreement:
        raise P1ComparisonContractError("agreement class does not match six valid votes")
    expected = direction if agreement in AUTOMATIC_CLASSES else None
    if record["published_direction"] != expected:
        raise P1ComparisonContractError("published direction violates frozen agreement rule")
    return expected


def build_common_semantic_cache(
    *,
    scene_id: str,
    pair_universe: Sequence[tuple[str, str]],
    records: Sequence[Mapping[str, Any]],
    source_bundle_sha256: str,
) -> dict[str, Any]:
    pairs = tuple(sorted(canonical_pair(*pair) for pair in pair_universe))
    if len(pairs) != len(set(pairs)):
        raise P1ComparisonContractError("pair universe contains duplicates")
    if len(source_bundle_sha256) != 64:
        raise P1ComparisonContractError("source bundle hash must be SHA-256")
    normalized: list[dict[str, Any]] = []
    for row in records:
        required = {
            "edge", "votes", "invalid_votes", "agreement_class",
            "published_direction", "risk_tier",
        }
        if set(row) != required:
            raise P1ComparisonContractError("semantic record fields mismatch")
        edge = canonical_pair(*row["edge"])
        if edge not in pairs:
            raise P1ComparisonContractError("semantic record is outside the frozen union universe")
        votes = row["votes"]
        if set(votes) != {"A_to_B", "B_to_A", "undetermined"} or any(
            isinstance(value, bool) or not isinstance(value, int) or value < 0
            for value in votes.values()
        ):
            raise P1ComparisonContractError("invalid vote counts")
        if row["agreement_class"] not in AGREEMENT_CLASSES or row["risk_tier"] not in RISK_TIERS:
            raise P1ComparisonContractError("unknown agreement class or risk tier")
        direction = _record_direction(row)
        if direction not in (None, "A_TO_B", "B_TO_A"):
            raise P1ComparisonContractError("unknown direction")
        normalized.append(
            {
                "edge": list(edge),
                "votes": dict(votes),
                "invalid_votes": row["invalid_votes"],
                "agreement_class": row["agreement_class"],
                "published_direction": row["published_direction"],
                "risk_tier": row["risk_tier"],
            }
        )
    normalized.sort(key=lambda row: tuple(row["edge"]))
    if [tuple(row["edge"]) for row in normalized] != list(pairs):
        raise P1ComparisonContractError("semantic cache must cover every union pair exactly once")
    payload: dict[str, Any] = {
        "schema_version": CACHE_SCHEMA,
        "scene_id": scene_id,
        "pair_universe": [list(pair) for pair in pairs],
        "records": normalized,
        "source_bundle_sha256": source_bundle_sha256,
    }
    payload["semantic_cache_sha256"] = content_sha256(payload)
    return validate_common_semantic_cache(payload)


def validate_common_semantic_cache(cache: Mapping[str, Any]) -> dict[str, Any]:
    required = {
        "schema_version", "scene_id", "pair_universe", "records",
        "source_bundle_sha256", "semantic_cache_sha256",
    }
    if set(cache) != required or cache.get("schema_version") != CACHE_SCHEMA:
        raise P1ComparisonContractError("semantic cache root contract mismatch")
    claimed = cache["semantic_cache_sha256"]
    if not isinstance(claimed, str) or len(claimed) != 64:
        raise P1ComparisonContractError("semantic cache hash is invalid")
    unhashed = {key: value for key, value in cache.items() if key != "semantic_cache_sha256"}
    if content_sha256(unhashed) != claimed:
        raise P1ComparisonContractError("semantic cache hash mismatch")
    # The field-level checks below deliberately avoid recursive rebuilding.
    pairs = [canonical_pair(*pair) for pair in cache["pair_universe"]]
    if pairs != sorted(set(pairs)):
        raise P1ComparisonContractError("semantic cache pair universe is not canonical")
    if len(cache["records"]) != len(pairs):
        raise P1ComparisonContractError("semantic cache record count mismatch")
    for pair, row in zip(pairs, cache["records"]):
        if set(row) != {
            "edge", "votes", "invalid_votes", "agreement_class",
            "published_direction", "risk_tier",
        }:
            raise P1ComparisonContractError("semantic cache record fields mismatch")
        if tuple(row.get("edge", ())) != pair:
            raise P1ComparisonContractError("semantic cache record ordering mismatch")
        _record_direction(row)
    return dict(cache)


@dataclass(frozen=True)
class _Candidate:
    edge: tuple[str, str]
    direction: tuple[str, str]
    agreement_class: str
    strength: int


def _semantic_candidates(parent: PartialGraph, cache: Mapping[str, Any]) -> tuple[_Candidate, ...]:
    lookup = {tuple(row["edge"]): row for row in cache["records"]}
    candidates: list[_Candidate] = []
    for edge in sorted(parent.undirected):
        row = lookup.get(edge)
        if row is None:
            raise P1ComparisonContractError("parent undirected edge is absent from common cache")
        direction = _record_direction(row)
        if (
            direction is None
            or row["agreement_class"] not in AUTOMATIC_CLASSES
            or row["risk_tier"] != "certified_auto"
        ):
            continue
        source, target = edge if direction == "A_TO_B" else (edge[1], edge[0])
        candidates.append(
            _Candidate(edge, (source, target), row["agreement_class"], 2 if row["agreement_class"] == "very_high" else 1)
        )
    return tuple(candidates)


def _edge_provenance(
    parent: PartialGraph,
    output: PartialGraph,
    selected: Sequence[_Candidate],
) -> list[dict[str, Any]]:
    selected_pairs = {row.edge for row in selected}
    rows: list[dict[str, Any]] = []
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
        rows.append(
            {"left": left, "right": right, "source": source, "target": target, "direction_source": origin}
        )
    return rows


def solve_evidence_selective_branch(
    *,
    branch: str,
    parent: PartialGraph,
    semantic_cache: Mapping[str, Any],
) -> dict[str, Any]:
    if branch not in {"B_single_boss_new_semantic", "C_bootstrap_boss_new_semantic"}:
        raise P1ComparisonContractError("unknown successor branch")
    validate_cpdag(parent)
    cache = validate_common_semantic_cache(semantic_cache)
    universe = {tuple(pair) for pair in cache["pair_universe"]}
    if not set(parent.undirected).issubset(universe):
        raise P1ComparisonContractError("branch parent requests an edge outside common semantic cache")
    candidates = _semantic_candidates(parent, cache)
    extensions = enumerate_consistent_extensions(parent)

    ranked: list[tuple[tuple[Any, ...], PartialGraph, tuple[_Candidate, ...]]] = []
    for extension in extensions:
        supported = tuple(row for row in candidates if row.direction in extension.directed)
        key = (
            -sum(row.strength for row in supported),
            -len(supported),
            tuple(sorted(row.direction for row in supported)),
            tuple(sorted(extension.directed)),
        )
        ranked.append((key, extension, supported))
    _, _, selected = min(ranked, key=lambda item: item[0])
    selected_directions = {row.direction for row in selected}
    compatible = tuple(
        extension for extension in extensions if selected_directions.issubset(extension.directed)
    )
    output, trace = meek_closure(parent, selected_directions)
    if not any(output.directed.issubset(extension.directed) for extension in compatible):
        raise P1ComparisonContractError("closure output has no compatible DAG extension")
    provenance = _edge_provenance(parent, output, selected)
    counts = {
        source: sum(row["direction_source"] == source for row in provenance)
        for source in ("compelled", "semantic_selected", "closure_propagated", "unresolved")
    }
    result: dict[str, Any] = {
        "schema_version": BRANCH_SCHEMA,
        "branch": branch,
        "parent_graph_sha256": graph_sha256(parent),
        "semantic_cache_sha256": cache["semantic_cache_sha256"],
        "eligible_unresolved_edges": len(parent.undirected),
        "candidate_directions": [
            {"edge": list(row.edge), "source": row.direction[0], "target": row.direction[1], "agreement_class": row.agreement_class}
            for row in candidates
        ],
        "selected_directions": [
            {"edge": list(row.edge), "source": row.direction[0], "target": row.direction[1], "agreement_class": row.agreement_class}
            for row in selected
        ],
        "consistent_extension_count": len(extensions),
        "compatible_extensions_after_selection": len(compatible),
        "closure_trace": list(trace),
        "output_graph": output.to_dict(),
        "output_graph_sha256": graph_sha256(output),
        "edge_provenance": provenance,
        "direction_counts": counts,
        "selection_rule": "max_agreement_strength_then_count_then_lexicographic_consistent_extension",
    }
    result["artifact_sha256"] = content_sha256(result)
    validate_branch_result(parent, result)
    return result


def validate_branch_result(parent: PartialGraph, result: Mapping[str, Any]) -> PartialGraph:
    claimed = result.get("artifact_sha256")
    unhashed = {key: value for key, value in result.items() if key != "artifact_sha256"}
    if claimed != content_sha256(unhashed):
        raise P1ComparisonContractError("branch artifact hash mismatch")
    if result.get("schema_version") != BRANCH_SCHEMA or result.get("parent_graph_sha256") != graph_sha256(parent):
        raise P1ComparisonContractError("branch identity mismatch")
    graph_row = result.get("output_graph")
    output = PartialGraph.build(graph_row["nodes"], graph_row["directed"], graph_row["undirected"])
    if output.skeleton != parent.skeleton or not parent.directed.issubset(output.directed):
        raise P1ComparisonContractError("branch changed skeleton or compelled directions")
    consistent_extension(output)
    if result.get("output_graph_sha256") != graph_sha256(output):
        raise P1ComparisonContractError("branch output graph hash mismatch")
    return output


def _answered_pairs(result: Mapping[str, Any]) -> set[tuple[str, str]]:
    return {
        (row["left"], row["right"])
        for row in result["edge_provenance"]
        if row["direction_source"] in {"semantic_selected", "closure_propagated"}
    }


def _coverage(
    result: Mapping[str, Any],
    own_edges: set[tuple[str, str]],
    universe: set[tuple[str, str]],
    intersection: set[tuple[str, str]],
) -> dict[str, Any]:
    answered = _answered_pairs(result)
    return {
        "answered_edges": len(answered),
        "method_relative": len(answered) / len(own_edges) if own_edges else 0.0,
        "common_universe": len(answered) / len(universe) if universe else 0.0,
        "intersection": len(answered & intersection) / len(intersection) if intersection else 0.0,
        "intersection_answered_edges": len(answered & intersection),
    }


def run_A1_B_C_comparison(
    *,
    scene_id: str,
    single_parent: PartialGraph,
    bootstrap_candidates: Mapping[str, PartialGraph | None],
    old_preference_artifact: Mapping[str, Any],
    semantic_cache: Mapping[str, Any],
) -> dict[str, Any]:
    universe = build_union_pair_universe(single_parent, bootstrap_candidates)
    cache = validate_common_semantic_cache(semantic_cache)
    if cache["scene_id"] != scene_id or tuple(map(tuple, cache["pair_universe"])) != universe:
        raise P1ComparisonContractError("common semantic cache does not match the derived scene universe")
    a1 = solve_edge_selective(
        single_parent, old_preference_artifact, tau_semantic=0.999, tau_global=0.95
    )
    b = solve_evidence_selective_branch(
        branch="B_single_boss_new_semantic", parent=single_parent, semantic_cache=cache
    )
    c: dict[str, Any] = {}
    invalid: list[str] = []
    for candidate_id, parent in bootstrap_candidates.items():
        if parent is None:
            invalid.append(candidate_id)
            continue
        c[candidate_id] = solve_evidence_selective_branch(
            branch="C_bootstrap_boss_new_semantic", parent=parent, semantic_cache=cache
        )
    valid_parents = [parent for parent in bootstrap_candidates.values() if parent is not None]
    common_intersection = set(single_parent.undirected)
    if valid_parents:
        common_intersection &= set.intersection(*(set(parent.undirected) for parent in valid_parents))
    coverages = {
        "B": _coverage(b, set(single_parent.undirected), set(universe), common_intersection),
        "C": {
            candidate_id: _coverage(
                result,
                set(bootstrap_candidates[candidate_id].undirected),
                set(universe),
                set(single_parent.undirected) & set(bootstrap_candidates[candidate_id].undirected),
            )
            for candidate_id, result in c.items()
        },
    }
    payload: dict[str, Any] = {
        "schema_version": COMPARISON_SCHEMA,
        "scene_id": scene_id,
        "pair_universe": [list(pair) for pair in universe],
        "semantic_cache_sha256": cache["semantic_cache_sha256"],
        "branches": {"A1": a1, "B": b, "C": c},
        "invalid_bootstrap_candidates": invalid,
        "coverage": coverages,
        "comparability": {
            "A1_B_same_single_parent": a1["parent_graph_sha256"] == b["parent_graph_sha256"],
            "B_C_same_semantic_cache": all(
                result["semantic_cache_sha256"] == b["semantic_cache_sha256"] for result in c.values()
            ),
            "B_C_only_statistical_parent_differs": True,
            "A0_excluded_from_inferential_comparison": True,
            "A1_threshold_retuned": False,
        },
    }
    if not all(
        value
        for key, value in payload["comparability"].items()
        if key != "A1_threshold_retuned"
    ) or payload["comparability"]["A1_threshold_retuned"] is not False:
        raise P1ComparisonContractError("comparison isolation invariant failed")
    payload["artifact_sha256"] = content_sha256(payload)
    return payload
