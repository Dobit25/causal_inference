"""Score frozen look-120 semantic groups against authorized development Oracle DAGs."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fourgraph.sequential_evidence import coverage_e_value, crosses, risk_e_value  # noqa: E402

CONFIG = ROOT / "configs/p1_v3_nano_medium_calibration_look120_oracle_scoring_execution.yaml"
AUTHORIZATION_CONFIG = ROOT / "configs/p1_v3_nano_medium_calibration_look120_oracle_scoring_authorization.yaml"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def encoded(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def one_sided_wilson_lower(correct: int, total: int) -> float:
    if total == 0:
        return 0.0
    z = 1.6448536269514722
    p = correct / total
    denom = 1 + z * z / total
    center = p + z * z / (2 * total)
    radius = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total))
    return (center - radius) / denom


def risk_summary(losses: list[float], *, ceiling: float, alternatives: list[float], alpha: float) -> dict[str, Any]:
    if not losses:
        return {"contributing_scenes": 0, "mean_error": None, "e_value": 0.0, "crosses": False}
    error_sum = sum(losses)
    e_value = float(risk_e_value(error_sum, len(losses), ceiling, alternatives))
    return {"contributing_scenes": len(losses), "mean_error": error_sum / len(losses), "e_value": e_value,
            "crosses": bool(crosses(e_value, alpha))}


def coverage_summary(values: list[float], *, floor: float, alternatives: list[float], alpha: float) -> dict[str, Any]:
    e_value = float(coverage_e_value(sum(values), len(values), floor, alternatives))
    return {"scenes": len(values), "mean_coverage": sum(values) / len(values), "e_value": e_value,
            "crosses": bool(crosses(e_value, alpha))}


def render() -> dict[Path, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    auth_path = ROOT / cfg["authorization"]["path"]
    auth = json.loads(auth_path.read_text(encoding="utf-8"))
    if auth.get("status") != cfg["authorization"]["required_status"] or auth.get("oracle_scoring_authorized") is not True:
        raise RuntimeError("Oracle scoring authorization is not eligible")
    authorization_cfg = yaml.safe_load(AUTHORIZATION_CONFIG.read_text(encoding="utf-8"))
    for name, expected in auth["parent_hashes"].items():
        path = ROOT / authorization_cfg["parents"][name]
        if digest(path) != expected:
            raise RuntimeError(f"authorization parent hash drift: {name}")
    inputs = {name: ROOT / path for name, path in cfg["inputs"].items()}
    groups, pairs = rows(inputs["six_vote_groups"]), rows(inputs["pair_records"])
    scope_ids = list(auth["authorized_scope"]["scene_ids"])
    if len(scope_ids) != cfg["scope"]["scene_count"] or len(set(scope_ids)) != len(scope_ids):
        raise RuntimeError("authorized Oracle scene scope drift")
    if {row["scene_id"] for row in groups} != set(scope_ids):
        raise RuntimeError("six-vote group scene scope drift")
    pair_map: dict[tuple[str, str, str], tuple[str, str]] = {}
    for row in pairs:
        key, value = (row["scene_id"], row["story_variant"], row["pair_id"]), (row["node_a_id"], row["node_b_id"])
        if key in pair_map and pair_map[key] != value:
            raise RuntimeError(f"pair identity drift: {key}")
        pair_map[key] = value
    oracle_edges: dict[str, set[tuple[str, str]]] = {}
    oracle_hashes: dict[str, str] = {}
    for scene_id in scope_ids:
        path = inputs["scene_root"] / scene_id / cfg["scope"]["oracle_file"]
        if not path.is_file():
            raise RuntimeError(f"missing authorized Oracle record: {scene_id}")
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("study_id") != scene_id:
            raise RuntimeError(f"Oracle study identity drift: {scene_id}")
        oracle_edges[scene_id] = {tuple(edge) for edge in record["oracle_dag"]["directed"]}
        oracle_hashes[scene_id] = digest(path)

    metric_rows: list[dict[str, Any]] = []
    group_by_scene_variant: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for group in groups:
        key = (group["scene_id"], group["story_variant"], group["pair_id"])
        if key not in pair_map:
            raise RuntimeError(f"missing pair mapping: {key}")
        a, b = pair_map[key]
        automatic = bool(group["automatic_candidate"])
        predicted = None
        relationship = "ABSTAIN"
        correct = None
        if automatic:
            predicted = (a, b) if group["candidate_direction"] == "A_TO_B" else (b, a)
            reverse = (predicted[1], predicted[0])
            relationship = "MATCH" if predicted in oracle_edges[group["scene_id"]] else "REVERSED" if reverse in oracle_edges[group["scene_id"]] else "FALSE_ADJACENCY"
            correct = relationship == "MATCH"
        row = {"schema_version": "fourgraph.p1_v3_nano_medium_calibration_oracle_metric.v1", "scene_id": group["scene_id"],
               "story_variant": group["story_variant"], "pair_id": group["pair_id"], "node_a_id": a, "node_b_id": b,
               "agreement": group["agreement"], "completeness": group["completeness"], "automatic_candidate": automatic,
               "candidate_direction": group["candidate_direction"], "oracle_relationship": relationship, "correct": correct}
        metric_rows.append(row); group_by_scene_variant[(row["scene_id"], row["story_variant"])].append(row)
    metric_rows.sort(key=lambda row: (scope_ids.index(row["scene_id"]), row["story_variant"], row["pair_id"]))

    gate = cfg["sequential_gates"]
    policy_results: dict[str, Any] = {}
    risk_coverage: dict[str, Any] = {}
    for name, policy in cfg["scope"]["certification_policies"].items():
        variant = policy["story_variant"]
        scene_values, scored = [], []
        high_losses = []
        for scene_id in scope_ids:
            all_rows = group_by_scene_variant[(scene_id, variant)]
            candidates = [row for row in all_rows if row["agreement"] in policy["agreements"] and row["automatic_candidate"]]
            scene_values.append(len(candidates) / len(all_rows))
            scored.extend(candidates)
            if candidates:
                scene_error = sum(not bool(row["correct"]) for row in candidates) / len(candidates)
                contribution = scene_error
            else:
                contribution = None
            high = [row for row in candidates if row["agreement"] == "HIGH"]
            if high:
                high_losses.append(sum(not bool(row["correct"]) for row in high) / len(high))
            if contribution is not None:
                # Stored after all scenes so zero-answer scenes never enter precision risk denominator.
                pass
        contributing_losses = []
        for scene_id in scope_ids:
            candidates = [row for row in group_by_scene_variant[(scene_id, variant)] if row["agreement"] in policy["agreements"] and row["automatic_candidate"]]
            if candidates:
                contributing_losses.append(sum(not bool(row["correct"]) for row in candidates) / len(candidates))
        correct = sum(bool(row["correct"]) for row in scored)
        risk = risk_summary(contributing_losses, ceiling=float(gate["risk"]["error_ceiling"]), alternatives=gate["risk"]["alternatives"], alpha=float(gate["risk"]["alpha_per_policy"]))
        coverage = coverage_summary(scene_values, floor=float(gate["coverage"]["floor"]), alternatives=gate["coverage"]["alternatives"], alpha=float(gate["coverage"]["alpha_per_policy"]))
        high_risk = risk_summary(high_losses, ceiling=float(gate["high_guardrail"]["error_ceiling"]), alternatives=gate["high_guardrail"]["alternatives"], alpha=float(gate["high_guardrail"]["alpha"]))
        high_pass = high_risk["contributing_scenes"] >= int(gate["high_guardrail"]["minimum_contributing_scenes"]) and high_risk["crosses"]
        passed = (risk["contributing_scenes"] >= int(gate["risk"]["minimum_contributing_scenes"]) and risk["crosses"] and coverage["crosses"] and high_pass)
        policy_results[name] = {"answered": len(scored), "correct": correct, "point_precision": correct / len(scored) if scored else None,
                                "one_sided_95_wilson_lower_diagnostic": one_sided_wilson_lower(correct, len(scored)), "risk": risk,
                                "coverage": coverage, "high_guardrail": {**high_risk, "pass": high_pass}, "pass": passed}
        risk_coverage[name] = {"scene_coverage": scene_values, "scene_error_on_contributing": contributing_losses,
                               "high_scene_error": high_losses, "risk": risk, "coverage": coverage}

    ambiguous_failures = []
    for scene_id in scope_ids:
        selected = any(row["automatic_candidate"] for row in group_by_scene_variant[(scene_id, cfg["scope"]["ambiguous_story_variant"])])
        ambiguous_failures.append(float(selected))
    ambiguous = risk_summary(ambiguous_failures, ceiling=float(gate["ambiguous"]["error_ceiling"]), alternatives=gate["ambiguous"]["alternatives"], alpha=float(gate["ambiguous"]["alpha"]))
    nonedge_rows = [row for row in metric_rows if row["story_variant"] == cfg["scope"]["nonedge_story_variant"]]
    nonedge_auto = [row for row in nonedge_rows if row["automatic_candidate"]]
    diagnostics = {"ambiguous": {"scenes": len(scope_ids), "automatic_direction_scenes": int(sum(ambiguous_failures)), "risk": ambiguous,
                                  "pass": ambiguous["crosses"]},
                   "nonedge": {"groups": len(nonedge_rows), "automatic_directions": len(nonedge_auto),
                               "false_adjacency_orientations": sum(row["oracle_relationship"] == "FALSE_ADJACENCY" for row in nonedge_auto)}}
    combined_pass = all(value["pass"] for value in policy_results.values()) and diagnostics["ambiguous"]["pass"]
    metric_body = b"".join(encoded(row) for row in metric_rows)
    result = {"schema_version": "fourgraph.p1_v3_nano_medium_calibration_look120_oracle_scoring_results.v1", "task": cfg["task"],
              "status": "PASS_CALIBRATION_LOOK120_GATES" if combined_pass else "CONTINUE_OR_STOP_PER_SEQUENTIAL_RULE",
              "registered_look": 120, "scene_count": len(scope_ids), "policies": policy_results, "diagnostics": diagnostics,
              "selection_performed": False, "oracle_scope": "development_calibration_look_120_only", "holdout_access": False,
              "metric_dataset_sha256": hashlib.sha256(metric_body).hexdigest().upper()}
    audit = {"schema_version": "fourgraph.p1_v3_nano_medium_calibration_look120_oracle_scoring_audit.v1", "task": cfg["task"],
             "status": "PASS_ORACLE_SCORING_EXECUTION", "checks": {"authorization_hashes_verified": True, "exact_scene_scope": True,
             "oracle_records_read": len(oracle_edges) == 120, "api_calls": 0, "statistical_reruns": 0, "look_160_not_run": True,
             "holdout_access": False, "selection_not_performed": True}, "authorization_sha256": digest(auth_path),
             "oracle_record_hashes": oracle_hashes, "result_sha256": hashlib.sha256(encoded(result)).hexdigest().upper(),
             "metric_dataset_sha256": hashlib.sha256(metric_body).hexdigest().upper(), "oracle_access": True, "holdout_access": False,
             "semantic_api_calls": 0, "next_action": "sequential_look120_review_and_continue_or_stop_decision"}
    report = "\n".join(["# Nano-medium calibration look 120: Oracle scoring", "", f"Status: **{result['status']}**.", "",
                         *[f"- {name}: {value['correct']}/{value['answered']} correct; precision {value['point_precision']:.2%} if value['point_precision'] is not None else f'- {name}: no automatic directions.'" for name, value in policy_results.items()],
                         f"- Ambiguous automatic-direction scenes: {diagnostics['ambiguous']['automatic_direction_scenes']}/{len(scope_ids)}.",
                         "- No API, statistical rerun, threshold/candidate selection, look 160, or holdout access occurred.", ""]).encode("utf-8")
    out = {name: ROOT / path for name, path in cfg["outputs"].items()}
    return {out["metric_dataset"]: metric_body, out["results"]: encoded(result), out["risk_coverage"]: encoded(risk_coverage), out["audit"]: encoded(audit), out["report"]: report}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--execute", action="store_true"); parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if not args.execute and not args.check:
        print(json.dumps({"status": "PASS_ORACLE_SCORING_PREFLIGHT", "api_calls": 0, "oracle_access": False}, indent=2)); return
    generated = render()
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("Oracle-scoring artifacts reproduce byte-for-byte; API calls=0; holdout access=0"); return
    for path, body in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(body)
    print(json.dumps(json.loads((ROOT / yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["outputs"]["audit"]).read_text(encoding="utf-8")), indent=2))


if __name__ == "__main__":
    main()
