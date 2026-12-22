"""Fail-closed Oracle scorer for the frozen Mini-medium confirmation responses."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.graph_contract import canonical_json_bytes, sha256_hex  # noqa: E402
from fourgraph.p1_generation import scene_scm_record  # noqa: E402
from fourgraph.p1_validation_generation import generate_validation_blueprints  # noqa: E402


CONFIG = ROOT / "configs/p1_v3_mini_medium_independent_confirmation_oracle_scoring_authorization.yaml"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def encoded(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def generator_view(protocol: dict[str, Any]) -> dict[str, Any]:
    return {
        "identifiers": protocol["identifiers"],
        "randomness": protocol["randomness"],
        "graph_generation": protocol["graph_generation"],
        "scm": {"noise_family_allocation": protocol["scm"]["noise_family_allocation"]},
        "tasks": {"query_stratum_allocation": protocol["query_strata"]["allocation"]},
    }


def one_sided_wilson_lower(correct: int, total: int) -> float:
    if total == 0:
        return 0.0
    z = 1.6448536269514722
    p = correct / total
    denominator = 1 + z * z / total
    center = p + z * z / (2 * total)
    radius = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total))
    return (center - radius) / denominator


def preflight(cfg: dict[str, Any], authorization: dict[str, Any]) -> dict[str, Any]:
    groups = rows(ROOT / cfg["parents"]["six_vote_groups"])
    candidates = [row for row in groups if row["automatic_candidate"]]
    return {
        "status": "PASS_OFFLINE_ORACLE_SCORING_PREFLIGHT",
        "authorization_status": authorization["status"],
        "groups": len(groups),
        "authorized_candidates": len(candidates),
        "oracle_materialized": False,
        "oracle_scored": False,
        "api_calls": 0,
    }


def execute(cfg: dict[str, Any], authorization: dict[str, Any]) -> dict[str, Any]:
    if authorization["status"] != cfg["decision"]["pass_status"] or not authorization["oracle_scoring_authorized"]:
        raise RuntimeError("Oracle scoring is not authorized")
    if authorization["automatic_execution"]:
        raise RuntimeError("automatic execution must remain false")
    for path, expected in authorization["frozen_input_hashes"].items():
        if digest(ROOT / path) != expected:
            raise RuntimeError(f"frozen input drift: {path}")

    protocol_cfg = yaml.safe_load((ROOT / "configs/p1_v3_mini_medium_independent_confirmation_protocol.yaml").read_text(encoding="utf-8"))
    blueprints, agreements = generate_validation_blueprints(generator_view(protocol_cfg))
    if agreements != 100:
        raise RuntimeError("generator solver agreement drift")
    seal = json.loads((ROOT / cfg["parents"]["oracle_seal"]).read_text(encoding="utf-8"))
    sealed = {row["study_id"]: row for row in seal["scenes"]}
    oracle_edges: dict[str, set[tuple[str, str]]] = {}
    for blueprint in blueprints:
        scm = scene_scm_record(blueprint)
        payload = canonical_json_bytes({"oracle_dag": scm["oracle_dag"], "oracle_cpdag": scm["oracle_cpdag"]})
        if sha256_hex(payload) != sealed[blueprint.study_id]["oracle_commitment_sha256"]:
            raise RuntimeError(f"Oracle commitment mismatch: {blueprint.study_id}")
        oracle_edges[blueprint.study_id] = {tuple(edge) for edge in scm["oracle_dag"]["directed"]}

    pair_rows = rows(ROOT / cfg["parents"]["pair_records"])
    pair_nodes: dict[tuple[str, str, str], tuple[str, str]] = {}
    for row in pair_rows:
        key = (row["study_id"], row["story_variant"], row["pair_id"])
        value = (row["node_a_id"], row["node_b_id"])
        if key in pair_nodes and pair_nodes[key] != value:
            raise RuntimeError(f"pair mapping drift: {key}")
        pair_nodes[key] = value
    groups = rows(ROOT / cfg["parents"]["six_vote_groups"])
    candidates = [row for row in groups if row["automatic_candidate"]]
    scored: list[dict[str, Any]] = []
    for group in candidates:
        key = (group["study_id"], group["story_variant"], group["pair_id"])
        a, b = pair_nodes[key]
        predicted = (a, b) if group["candidate_direction"] == "A_TO_B" else (b, a)
        reverse = (predicted[1], predicted[0])
        edges = oracle_edges[group["study_id"]]
        relationship = "MATCH" if predicted in edges else "REVERSED" if reverse in edges else "FALSE_ADJACENCY"
        scored.append({
            "schema_version": "fourgraph.p1_v3_independent_confirmation_oracle_score.v1",
            "study_id": group["study_id"], "story_variant": group["story_variant"],
            "pair_id": group["pair_id"], "node_a_id": a, "node_b_id": b,
            "agreement": group["agreement"], "candidate_direction": group["candidate_direction"],
            "predicted_source": predicted[0], "predicted_target": predicted[1],
            "oracle_relationship": relationship, "correct": relationship == "MATCH",
        })
    scored.sort(key=lambda row: (row["study_id"], row["story_variant"], row["pair_id"]))

    total, correct = len(scored), sum(row["correct"] for row in scored)
    by_variant = {}
    for variant in ("full", "partial", "ambiguous"):
        subset = [row for row in scored if row["story_variant"] == variant]
        by_variant[variant] = {"answered": len(subset), "correct": sum(row["correct"] for row in subset),
                               "precision": sum(row["correct"] for row in subset) / len(subset) if subset else None}
    scene_totals: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for row in scored:
        scene_totals[row["study_id"]][0] += int(row["correct"])
        scene_totals[row["study_id"]][1] += 1
    rng = np.random.Generator(np.random.PCG64DXSM(int(cfg["analysis"]["cluster_bootstrap_seed"])))
    scene_ids = sorted(scene_totals)
    bootstrap = []
    for _ in range(int(cfg["analysis"]["cluster_bootstrap_resamples"])):
        sample = rng.choice(scene_ids, size=len(scene_ids), replace=True)
        c = sum(scene_totals[s][0] for s in sample)
        n = sum(scene_totals[s][1] for s in sample)
        bootstrap.append(c / n if n else 0.0)
    gates = cfg["registered_gates"]
    precision = correct / total if total else 0.0
    coverage = total / len(groups)
    checks = {
        "point_precision": precision >= gates["automatic_point_precision_minimum"],
        "wilson_lower": one_sided_wilson_lower(correct, total) >= gates["automatic_precision_one_sided_95_wilson_lower_minimum"],
        "minimum_answered": total >= gates["automatic_minimum_answered_groups"],
        "minimum_coverage": coverage >= gates["automatic_minimum_coverage"],
        "ambiguous_directions": by_variant["ambiguous"]["answered"] <= gates["ambiguous_automatic_directions_maximum"],
    }
    scores_path = ROOT / cfg["outputs"]["future_scores"]
    audit_path = ROOT / cfg["outputs"]["future_audit"]
    report_path = ROOT / cfg["outputs"]["future_report"]
    scores_body = b"".join(encoded(row) for row in scored)
    audit = {
        "schema_version": "fourgraph.p1_v3_independent_confirmation_oracle_scoring_audit.v1",
        "status": "PASS_CONFIRMATION_GATES" if all(checks.values()) else "FAIL_CONFIRMATION_GATES",
        "checks": checks, "answered": total, "correct": correct, "precision": precision,
        "coverage": coverage, "wilson_one_sided_95_lower": one_sided_wilson_lower(correct, total),
        "cluster_bootstrap_precision_interval": [float(np.quantile(bootstrap, 0.025)), float(np.quantile(bootstrap, 0.975))],
        "by_story_variant": by_variant, "oracle_commitments_verified": 20,
        "threshold_selection": False, "api_calls": 0, "existing_p1_holdout_access": False,
        "scores_sha256": hashlib.sha256(scores_body).hexdigest().upper(),
    }
    report = ("# Independent-confirmation Oracle scoring\n\n"
              f"Status: **{audit['status']}**. Frozen automatic candidates: {correct}/{total} correct "
              f"({precision:.2%}); coverage {coverage:.2%}; one-sided Wilson lower "
              f"{audit['wilson_one_sided_95_lower']:.2%}.\n").encode("utf-8")
    for path, body in ((scores_path, scores_body), (audit_path, encoded(audit)), (report_path, report)):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    return audit


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    auth_path = ROOT / cfg["outputs"]["authorization"]
    if not auth_path.is_file():
        raise SystemExit("Oracle scoring authorization artifact is missing")
    authorization = json.loads(auth_path.read_text(encoding="utf-8"))
    result = execute(cfg, authorization) if args.execute else preflight(cfg, authorization)
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
