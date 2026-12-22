"""Build deterministic synthetic A1/B/C conformance artifacts offline."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.hybrid_h2 import PREFERENCE_SCHEMA, graph_sha256  # noqa: E402
from fourgraph.p1_v3_comparison import (  # noqa: E402
    P1ComparisonContractError,
    build_common_semantic_cache,
    build_union_pair_universe,
    canonical_json_bytes,
    run_A1_B_C_comparison,
    threshold_candidate_ids,
    validate_common_semantic_cache,
)
from fourgraph.p1_v3_comparison_reference import (  # noqa: E402
    reference_A1,
    reference_branch,
    reference_union,
)
from fourgraph.partial_graph import PartialGraph, validate_cpdag  # noqa: E402


CONFIG = ROOT / "configs/p1_v3_A1_B_C_conformance.yaml"


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest().upper()


def sha256(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def jsonl_bytes(rows: list[dict[str, Any]]) -> bytes:
    return b"".join(canonical_json_bytes(row) + b"\n" for row in rows)


def graph_catalog(nodes: tuple[str, ...]) -> dict[str, PartialGraph]:
    graphs = {
        "path": PartialGraph.build(nodes, undirected=[(nodes[i], nodes[i + 1]) for i in range(len(nodes) - 1)]),
        "star": PartialGraph.build(nodes, undirected=[(nodes[0], nodes[i]) for i in range(1, len(nodes))]),
        "single": PartialGraph.build(nodes, undirected=[(nodes[0], nodes[1])]),
        "empty": PartialGraph.build(nodes),
        "collider": PartialGraph.build(nodes, directed=[(nodes[0], nodes[1]), (nodes[2], nodes[1])]),
    }
    for graph in graphs.values():
        validate_cpdag(graph)
    return graphs


def bootstrap_candidates(case_index: int, catalog: dict[str, PartialGraph]) -> dict[str, PartialGraph | None]:
    names = ("path", "star", "single", "empty", "collider")
    output: dict[str, PartialGraph | None] = {}
    invalid_slot = case_index % 15
    for index, candidate_id in enumerate(threshold_candidate_ids()):
        output[candidate_id] = None if index == invalid_slot else catalog[names[(case_index + index) % len(names)]]
    return output


def semantic_row(edge: tuple[str, str], pattern_index: int) -> dict[str, Any]:
    patterns = (
        ({"A_to_B": 6, "B_to_A": 0, "undetermined": 0}, 0, "very_high", "A_TO_B", "certified_auto"),
        ({"A_to_B": 0, "B_to_A": 5, "undetermined": 1}, 0, "high", "B_TO_A", "certified_auto"),
        ({"A_to_B": 4, "B_to_A": 0, "undetermined": 2}, 0, "medium", None, "review_required"),
        ({"A_to_B": 3, "B_to_A": 0, "undetermined": 3}, 0, "uncertain", None, "unassigned"),
        ({"A_to_B": 3, "B_to_A": 3, "undetermined": 0}, 0, "conflict", None, "unassigned"),
        ({"A_to_B": 6, "B_to_A": 0, "undetermined": 0}, 0, "very_high", "A_TO_B", "sensitivity_only"),
    )
    votes, invalid_votes, agreement, direction, tier = patterns[pattern_index % len(patterns)]
    return {
        "edge": list(edge),
        "votes": votes,
        "invalid_votes": invalid_votes,
        "agreement_class": agreement,
        "published_direction": direction,
        "risk_tier": tier,
    }


def old_preference_artifact(parent: PartialGraph, case_index: int) -> dict[str, Any]:
    preferences = []
    for index, (left, right) in enumerate(sorted(parent.undirected)):
        probability = (0.999, 0.001, 0.5)[(case_index + index) % 3]
        preferences.append(
            {"left": left, "right": right, "probability_left_causes_right": probability}
        )
    return {
        "schema_version": PREFERENCE_SCHEMA,
        "parent_graph_sha256": graph_sha256(parent),
        "preferences": preferences,
    }


def compare_branch(production: dict[str, Any], reference: dict[str, Any]) -> None:
    if production["output_graph"] != reference["output_graph"]:
        raise RuntimeError("production/reference branch output graph disagreement")
    if production["edge_provenance"] != reference["edge_provenance"]:
        raise RuntimeError("production/reference branch provenance disagreement")
    if production["consistent_extension_count"] != reference["consistent_extension_count"]:
        raise RuntimeError("production/reference extension count disagreement")
    if production["compatible_extensions_after_selection"] != reference["compatible_extensions_after_selection"]:
        raise RuntimeError("production/reference compatible-extension count disagreement")


def build_cases(config: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, int]]:
    rows: list[dict[str, Any]] = []
    counts = {
        "union_agreements": 0,
        "A1_agreements": 0,
        "B_agreements": 0,
        "C_agreements": 0,
        "cache_identity_passes": 0,
        "parent_identity_passes": 0,
        "comparison_isolation_passes": 0,
        "coverage_checks": 0,
        "invalid_candidate_slots": 0,
    }
    parent_names = ("path", "star", "single")
    for case_index in range(config["suite"]["synthetic_cases"]):
        node_count = config["suite"]["node_counts"][case_index % len(config["suite"]["node_counts"])]
        nodes = tuple(f"X{index:03d}" for index in range(node_count))
        catalog = graph_catalog(nodes)
        single = catalog[parent_names[case_index % len(parent_names)]]
        candidates = bootstrap_candidates(case_index, catalog)
        universe = build_union_pair_universe(single, candidates)
        if universe != reference_union(single, candidates):
            raise RuntimeError("production/reference pair-universe disagreement")
        counts["union_agreements"] += 1
        semantic_records = [semantic_row(edge, case_index + index) for index, edge in enumerate(universe)]
        source_hash = sha256_bytes(canonical_json_bytes({"case": case_index, "records": semantic_records}))
        cache = build_common_semantic_cache(
            scene_id=f"ABCSYN{case_index:03d}",
            pair_universe=universe,
            records=semantic_records,
            source_bundle_sha256=source_hash,
        )
        old = old_preference_artifact(single, case_index)
        result = run_A1_B_C_comparison(
            scene_id=f"ABCSYN{case_index:03d}",
            single_parent=single,
            bootstrap_candidates=candidates,
            old_preference_artifact=old,
            semantic_cache=cache,
        )

        a1_reference = reference_A1(single, old)
        a1_core = [
            {
                "left": row["left"], "right": row["right"],
                "source": row["source"], "target": row["target"],
                "direction_source": row["direction_source"],
            }
            for row in result["branches"]["A1"]["edge_provenance"]
        ]
        if (
            result["branches"]["A1"]["output_graph"] != a1_reference["output_graph"]
            or a1_core != a1_reference["edge_provenance_core"]
        ):
            raise RuntimeError("production/reference A1 disagreement")
        counts["A1_agreements"] += 1

        b_reference = reference_branch(single, cache["records"])
        compare_branch(result["branches"]["B"], b_reference)
        counts["B_agreements"] += 1
        counts["coverage_checks"] += 1

        for candidate_id, parent in candidates.items():
            if parent is None:
                counts["invalid_candidate_slots"] += 1
                continue
            production = result["branches"]["C"][candidate_id]
            reference = reference_branch(parent, cache["records"])
            compare_branch(production, reference)
            counts["C_agreements"] += 1
            if production["semantic_cache_sha256"] != result["branches"]["B"]["semantic_cache_sha256"]:
                raise RuntimeError("B/C did not reuse the identical semantic cache")
            counts["cache_identity_passes"] += 1
            counts["coverage_checks"] += 1

        if not result["comparability"]["A1_B_same_single_parent"]:
            raise RuntimeError("A1/B parent identity failed")
        counts["parent_identity_passes"] += 1
        if not all(
            value
            for key, value in result["comparability"].items()
            if key != "A1_threshold_retuned"
        ) or result["comparability"]["A1_threshold_retuned"] is not False:
            raise RuntimeError("comparison isolation flag failed")
        counts["comparison_isolation_passes"] += 1
        for coverage in [result["coverage"]["B"], *result["coverage"]["C"].values()]:
            if not all(0.0 <= coverage[name] <= 1.0 for name in ("method_relative", "common_universe", "intersection")):
                raise RuntimeError("coverage denominator produced an invalid rate")
        rows.append(
            {
                "schema_version": "fourgraph.p1_v3_A1_B_C_conformance_case.v1",
                "case_id": f"ABCSYN{case_index:03d}",
                "node_count": node_count,
                "single_parent": single.to_dict(),
                "bootstrap_candidate_parent_hashes": {
                    key: graph_sha256(value) if value is not None else None
                    for key, value in candidates.items()
                },
                "semantic_patterns": [row["agreement_class"] + ":" + row["risk_tier"] for row in semantic_records],
                "comparison": result,
                "production_reference_agreement": True,
                "synthetic_only": True,
            }
        )
    return rows, counts


def build_invalid(config: dict[str, Any]) -> list[dict[str, Any]]:
    nodes = ("X000", "X001", "X002")
    catalog = graph_catalog(nodes)
    single = catalog["path"]
    candidates = bootstrap_candidates(0, catalog)
    universe = build_union_pair_universe(single, candidates)
    records = [semantic_row(edge, index) for index, edge in enumerate(universe)]
    source_hash = "A" * 64
    cache = build_common_semantic_cache(
        scene_id="INVALID_BASE", pair_universe=universe, records=records,
        source_bundle_sha256=source_hash,
    )
    fixture_types = (
        "cache_hash_mutation", "missing_cache_record", "wrong_agreement",
        "wrong_publication", "candidate_order", "candidate_node_universe",
    )
    output: list[dict[str, Any]] = []
    for index in range(config["suite"]["invalid_mutations"]):
        kind = fixture_types[index % len(fixture_types)]
        rejected = False
        error = ""
        try:
            if kind == "cache_hash_mutation":
                broken = copy.deepcopy(cache)
                broken["semantic_cache_sha256"] = "0" * 64
                validate_common_semantic_cache(broken)
            elif kind == "missing_cache_record":
                build_common_semantic_cache(
                    scene_id="INVALID_BASE", pair_universe=universe,
                    records=records[:-1], source_bundle_sha256=source_hash,
                )
            elif kind == "wrong_agreement":
                broken = copy.deepcopy(records)
                broken[0]["agreement_class"] = "medium"
                build_common_semantic_cache(
                    scene_id="INVALID_BASE", pair_universe=universe,
                    records=broken, source_bundle_sha256=source_hash,
                )
            elif kind == "wrong_publication":
                broken = copy.deepcopy(records)
                broken[0]["published_direction"] = "B_TO_A"
                build_common_semantic_cache(
                    scene_id="INVALID_BASE", pair_universe=universe,
                    records=broken, source_bundle_sha256=source_hash,
                )
            elif kind == "candidate_order":
                build_union_pair_universe(single, dict(reversed(list(candidates.items()))))
            else:
                broken_candidates = dict(candidates)
                first = threshold_candidate_ids()[0]
                broken_candidates[first] = PartialGraph.build(("X000", "X001"), undirected=[("X000", "X001")])
                build_union_pair_universe(single, broken_candidates)
        except (P1ComparisonContractError, ValueError) as exc:
            rejected, error = True, str(exc)
        if not rejected:
            raise RuntimeError(f"invalid comparison mutation accepted: {kind}")
        output.append(
            {
                "schema_version": "fourgraph.p1_v3_A1_B_C_invalid_fixture.v1",
                "fixture_id": f"ABCINVALID{index:03d}",
                "fixture_type": kind,
                "rejected": True,
                "error": error,
            }
        )
    return output


def dependency(path: str) -> dict[str, Any]:
    target = ROOT / path
    return {"path": path, "sha256": sha256(target), "bytes": target.stat().st_size}


def build() -> tuple[bytes, bytes, bytes, bytes]:
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    frozen = {
        "protocol": config["parent"]["protocol_sha256"],
        "freeze_manifest": config["parent"]["freeze_manifest_sha256"],
        "prompt": config["frozen_dependencies"]["prompt_sha256"],
        "response_schema": config["frozen_dependencies"]["response_schema_sha256"],
        "bootstrap_conformance_audit": config["frozen_dependencies"]["bootstrap_conformance_audit_sha256"],
        "semantic_veto_conformance_audit": config["frozen_dependencies"]["semantic_veto_conformance_audit_sha256"],
    }
    paths = {
        "protocol": config["parent"]["protocol"],
        "freeze_manifest": config["parent"]["freeze_manifest"],
        "prompt": config["frozen_dependencies"]["prompt"],
        "response_schema": config["frozen_dependencies"]["response_schema"],
        "bootstrap_conformance_audit": config["frozen_dependencies"]["bootstrap_conformance_audit"],
        "semantic_veto_conformance_audit": config["frozen_dependencies"]["semantic_veto_conformance_audit"],
    }
    for key, path in paths.items():
        if sha256(ROOT / path) != frozen[key]:
            raise RuntimeError(f"frozen dependency drifted: {key}")

    rows, counts = build_cases(config)
    invalid = build_invalid(config)
    expected = config["gates"]
    gate_map = {
        "production_reference_union_agreement": counts["union_agreements"],
        "production_reference_A1_agreement": counts["A1_agreements"],
        "production_reference_B_agreement": counts["B_agreements"],
        "production_reference_C_agreement": counts["C_agreements"],
        "common_B_C_cache_identity": counts["cache_identity_passes"],
        "A1_B_single_parent_identity": counts["parent_identity_passes"],
        "comparison_isolation_passes": counts["comparison_isolation_passes"],
        "coverage_denominator_checks": counts["coverage_checks"],
        "invalid_mutations_rejected": len(invalid),
    }
    for gate, observed in gate_map.items():
        if observed != expected[gate]:
            raise RuntimeError(f"conformance gate failed: {gate}={observed}, expected={expected[gate]}")

    cases_bytes = jsonl_bytes(rows)
    invalid_bytes = jsonl_bytes(invalid)
    report = f"""# P1-v3 A1/B/C offline implementation and conformance

The offline comparison layer now implements the frozen four-role design: A0 remains descriptive and is not rerun; A1 reuses the historical self-reported-probability H2 algorithm at fixed thresholds `0.999/0.95`; B applies the new six-vote evidence-selective pipeline to Single-BOSS; C applies exactly the same semantic cache and selector to each valid Bootstrap-BOSS threshold parent.

The synthetic suite contains {len(rows)} scenes, {counts['A1_agreements']} A1 branches, {counts['B_agreements']} B branches and {counts['C_agreements']} valid C candidate branches. Production and independently structured reference implementations agreed on every output graph and provenance record. All {counts['cache_identity_passes']} B/C candidate comparisons reused the exact same semantic-cache hash, and all {counts['parent_identity_passes']} A1/B comparisons shared the same Single-BOSS parent. Three coverage denominators were checked on {counts['coverage_checks']} branch outputs. All {len(invalid)}/{len(invalid)} mutated contracts failed closed.

The suite uses only synthetic CPDAGs, synthetic six-vote records and synthetic old-probability artifacts. It generated zero cohort scenes, loaded zero observations, ran zero Single-BOSS/Bootstrap-BOSS fits, made zero semantic API calls and did not access the final holdout.
""".encode("utf-8")

    cases_path = config["outputs"]["cases"]
    invalid_path = config["outputs"]["invalid"]
    report_path = config["outputs"]["report"]
    dependencies = [
        dependency("configs/p1_v3_A1_B_C_conformance.yaml"),
        dependency(config["contracts"]["comparison_output"]),
        dependency(config["parent"]["protocol"]),
        dependency(config["parent"]["freeze_manifest"]),
        dependency(config["frozen_dependencies"]["prompt"]),
        dependency(config["frozen_dependencies"]["response_schema"]),
        dependency(config["frozen_dependencies"]["bootstrap_conformance_audit"]),
        dependency(config["frozen_dependencies"]["semantic_veto_conformance_audit"]),
        dependency("src/fourgraph/p1_v3_comparison.py"),
        dependency("src/fourgraph/p1_v3_comparison_reference.py"),
    ]
    audit = {
        "schema_version": "fourgraph.p1_v3_A1_B_C_conformance_audit.v1",
        "task": config["task"],
        "status": "PASS_OFFLINE",
        "counts": {**counts, "synthetic_cases": len(rows), "invalid_mutations_rejected": len(invalid)},
        "gates": gate_map,
        "dependencies": dependencies,
        "outputs": [
            {"path": cases_path, "sha256": sha256_bytes(cases_bytes), "bytes": len(cases_bytes)},
            {"path": invalid_path, "sha256": sha256_bytes(invalid_bytes), "bytes": len(invalid_bytes)},
            {"path": report_path, "sha256": sha256_bytes(report), "bytes": len(report)},
        ],
        "implementation": dependency("scripts/build_p1_v3_A1_B_C_conformance.py"),
        "evidence_boundary": config["evidence_boundary"],
        "authorization": config["authorization_after_pass"],
        "verdict": {
            "A1_offline_ready": True,
            "B_offline_ready": True,
            "C_offline_ready": True,
            "paired_comparison_isolation_ready": True,
            "synthetic_conformance_passed": True,
            "cohort_generation_authorized": False,
            "boss_execution_authorized": False,
            "semantic_api_calls_authorized": False,
            "final_holdout_access_authorized": False,
        },
    }
    return cases_bytes, invalid_bytes, canonical_json_bytes(audit) + b"\n", report


def write_or_check(path: Path, content: bytes, check: bool) -> None:
    if check:
        if not path.is_file() or path.read_bytes() != content:
            raise RuntimeError(f"output is not byte-for-byte reproducible: {path.relative_to(ROOT)}")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    cases, invalid, audit, report = build()
    for path, content in (
        (ROOT / config["outputs"]["cases"], cases),
        (ROOT / config["outputs"]["invalid"], invalid),
        (ROOT / config["outputs"]["audit"], audit),
        (ROOT / config["outputs"]["report"], report),
    ):
        write_or_check(path, content, args.check)
    print(json.dumps({
        "status": "PASS_OFFLINE",
        "check": args.check,
        "synthetic_cases": 30,
        "A1": 30,
        "B": 30,
        "C_valid_candidates": 420,
        "api_calls": 0,
        "boss_runs": 0,
        "cohorts_generated": 0,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
