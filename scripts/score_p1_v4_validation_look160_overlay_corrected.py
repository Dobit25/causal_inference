"""Successor Oracle scorer for the frozen P1V4 validation look 160.

The original scorer and its artifacts are immutable incident evidence.  This
entry point uses the already registered evidence-annotated overlay scene
function.  Its preflight never reconstructs Oracle data.  Execution requires a
NEW, hash-pinned, explicit authorization artifact.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

import score_p1_v4_validation_look160_oracle as historical  # noqa: E402
import score_p1_v4_independent_calibration_look120_oracle as formulas  # noqa: E402
from replay_p1_v4_independent_calibration_look120_overlay_oracle import scene_output  # noqa: E402
from fourgraph.partial_graph import PartialGraph, validate_cpdag  # noqa: E402

CONFIG = ROOT / "configs/p1_v4_validation_look160_overlay_scorer_correction.yaml"
REQUEST = ROOT / "configs/p1_v4_validation_look160_corrected_overlay_oracle_replay_authorization_request.yaml"
EXPECTED_STATUS = "AUTHORIZED_P1_V4_VALIDATION_LOOK160_CORRECTED_OVERLAY_ORACLE_REPLAY"


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_frozen() -> tuple[dict[str, Any], dict[str, Any], list[str], dict, dict, dict]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    if cfg.get("status") != "FROZEN_OFFLINE_AWAITING_NEW_ORACLE_AUTHORIZATION":
        raise RuntimeError("successor scorer config is not frozen")
    for name, spec in cfg["pinned_artifacts"].items():
        path = ROOT / spec["path"]
        if not path.is_file() or sha(path) != spec["sha256"]:
            raise RuntimeError(f"amendment input drift: {name}")
    if sha(Path(__file__)) != cfg["scorer_sha256"]:
        raise RuntimeError("successor scorer source hash drift")
    old = yaml.safe_load((ROOT / cfg["pinned_artifacts"]["historical_execution_config"]["path"]).read_text(encoding="utf-8"))
    historical.verify_inputs(old)
    checkpoint = json.loads((ROOT / old["inputs"]["checkpoint"]["path"]).read_text(encoding="utf-8"))
    scene_ids = list(checkpoint["exact_scene_ids"])
    if len(scene_ids) != len(set(scene_ids)) or len(scene_ids) != 160:
        raise RuntimeError("validation scene scope drift")
    if old["scope"]["output_contract"] != "evidence_annotated_overlay_on_immutable_parent_cpdag":
        raise RuntimeError("original contract was not evidence-annotated overlay")
    if old["scope"]["automatic_agreements"] != ["VERY_HIGH", "HIGH"]:
        raise RuntimeError("automatic policy drift")
    if old["scope"]["certification_variants"] != ["full", "partial"] or old["scope"]["diagnostic_variant"] != "ambiguous":
        raise RuntimeError("story variant policy drift")
    if old["scope"]["closure"] != "forbidden":
        raise RuntimeError("closure policy drift")
    if set(old["scope"]["parent_conditions"]) != {"Constrained-BOSS", "Constrained-FGES"}:
        raise RuntimeError("parent condition drift")

    parents = {}
    for item in checkpoint["parent_graph_inventory"]:
        path = ROOT / item["path"]
        if sha(path) != item["sha256"]:
            raise RuntimeError(f"parent artifact hash drift: {item['scene_id']}/{item['condition']}")
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("status") != "VALID":
            raise RuntimeError("parent artifact status invalid")
        graph = record["graph"]
        parent = PartialGraph.build(graph["nodes"], map(tuple, graph["directed"]), map(tuple, graph["undirected"]))
        validate_cpdag(parent)
        key = (item["scene_id"], item["condition"])
        if key in parents:
            raise RuntimeError("duplicate parent graph")
        parents[key] = parent
    if len(parents) != 320:
        raise RuntimeError("expected 320 parent graphs")

    semantic_plan = json.loads((ROOT / old["inputs"]["semantic_plan"]["path"]).read_text(encoding="utf-8"))
    pools = {sid: {r["pair_id"]: (r["node_a_canonical"], r["node_b_canonical"]) for r in part["pairs"]} for sid, part in semantic_plan["pair_pools"].items()}
    if set(pools) != set(scene_ids):
        raise RuntimeError("pair-pool scene scope drift")
    groups = load_jsonl(ROOT / old["inputs"]["six_vote_groups"]["path"])
    pairs = load_jsonl(ROOT / old["inputs"]["pair_records"]["path"])
    if len(groups) != 3042 or len(pairs) != 18252:
        raise RuntimeError("frozen semantic cardinality drift")
    indexed = {(r["scene_id"], r["variant"], r["pair_id"]): r for r in groups}
    if len(indexed) != len(groups):
        raise RuntimeError("duplicate six-vote group")
    ambiguous = set(checkpoint["ambiguous_scene_ids"])
    if len(ambiguous) != 120 or not ambiguous.issubset(scene_ids):
        raise RuntimeError("ambiguous subset drift")
    expected_edge_records = 0
    expected_scene_outputs = 0
    for (scene_id, _), parent in parents.items():
        by_skeleton = {tuple(sorted(pair)): pair_id for pair_id, pair in pools[scene_id].items()}
        if len(by_skeleton) != len(pools[scene_id]):
            raise RuntimeError("duplicate canonical pair identity")
        variants = ["full", "partial"] + (["ambiguous"] if scene_id in ambiguous else [])
        expected_scene_outputs += len(variants)
        for variant in variants:
            for edge in list(parent.directed) + list(parent.undirected):
                pair_id = by_skeleton.get(tuple(sorted(edge)))
                if pair_id is None or (scene_id, variant, pair_id) not in indexed:
                    raise RuntimeError(f"missing frozen semantic group for parent edge: {scene_id}/{variant}/{edge}")
                expected_edge_records += 1
    if expected_edge_records != 5998 or expected_scene_outputs != 880:
        raise RuntimeError("frozen edge/variant denominator drift")
    return cfg, old, scene_ids, parents, pools, indexed


def verify_new_authorization(path: Path, cfg: dict[str, Any], scene_ids: list[str]) -> dict[str, Any]:
    if not path.is_file():
        raise RuntimeError("separate corrected Oracle authorization missing")
    authorization = json.loads(path.read_text(encoding="utf-8"))
    if authorization.get("status") != EXPECTED_STATUS or authorization.get("explicit_user_authorization") is not True:
        raise RuntimeError("explicit corrected Oracle replay authorization missing")
    if authorization.get("scorer_config_sha256") != sha(CONFIG):
        raise RuntimeError("authorization does not pin corrected scorer config")
    if authorization.get("scorer_sha256") != cfg["scorer_sha256"]:
        raise RuntimeError("authorization does not pin corrected scorer")
    if authorization.get("authorization_request_sha256") != sha(REQUEST):
        raise RuntimeError("authorization does not pin pending request")
    audit_spec = authorization.get("authorization_audit")
    if not isinstance(audit_spec, dict) or not isinstance(audit_spec.get("path"), str) or not isinstance(audit_spec.get("sha256"), str):
        raise RuntimeError("new authorization audit pin missing")
    audit_path = ROOT / audit_spec["path"]
    if not audit_path.is_file() or sha(audit_path) != audit_spec["sha256"]:
        raise RuntimeError("new authorization audit hash drift")
    auth_audit = json.loads(audit_path.read_text(encoding="utf-8"))
    if auth_audit.get("status") != "PASS_AUTHORIZATION_CHECKPOINT" or auth_audit.get("oracle_access_during_authorization") != 0 or auth_audit.get("metrics_calculated") != 0:
        raise RuntimeError("new authorization checkpoint did not pass cleanly")
    if authorization.get("exact_scene_ids") != scene_ids:
        raise RuntimeError("authorization scene scope drift")
    if authorization.get("boundary") != {"semantic_api_calls": 0, "statistical_reruns": 0, "holdout_access": 0, "meek_closure": 0, "new_scenes": 0}:
        raise RuntimeError("authorization boundary drift")
    return authorization


def compute(cfg: dict[str, Any], old: dict[str, Any], scene_ids: list[str], parents: dict, pools: dict, groups: dict, oracles: dict) -> tuple[dict, dict[Path, bytes]]:
    checkpoint = json.loads((ROOT / old["inputs"]["checkpoint"]["path"]).read_text(encoding="utf-8"))
    ambiguous = set(checkpoint["ambiguous_scene_ids"])
    if len(ambiguous) != 120 or not ambiguous.issubset(scene_ids):
        raise RuntimeError("ambiguous diagnostic subset drift")
    automatic = set(old["scope"]["automatic_agreements"])
    records: list[dict] = []
    overlays: list[dict] = []
    for condition in old["scope"]["parent_conditions"]:
        for scene_id in scene_ids:
            parent = parents[(scene_id, condition)]
            variants = ["full", "partial"] + (["ambiguous"] if scene_id in ambiguous else [])
            for variant in variants:
                scene_groups = {pair_id: groups[(scene_id, variant, pair_id)] for pair_id in pools[scene_id]}
                scored, overlay = scene_output(parent, pools[scene_id], scene_groups, oracles[scene_id], scene_id=scene_id, condition=condition, variant=variant, automatic=automatic)
                records.extend(scored)
                overlays.append(overlay)
    if len(records) != 5998 or len(overlays) != 880:
        raise RuntimeError("corrected output cardinality drift")

    gates = old["sequential_gates"]
    conditions, curves = {}, {}
    for condition in old["scope"]["parent_conditions"]:
        all_rows = [r for r in records if r["condition"] == condition]
        variants = {}
        for variant in ("full", "partial"):
            rows = [r for r in all_rows if r["variant"] == variant]
            outputs = [o for o in overlays if o["condition"] == condition and o["variant"] == variant]
            scene_coverages, scene_losses, high_losses = [], [], []
            for scene_id in scene_ids:
                scene_rows = [r for r in rows if r["scene_id"] == scene_id]
                if not scene_rows:
                    raise RuntimeError("missing scene metric denominator")
                published = [r for r in scene_rows if r["published"]]
                scene_coverages.append(len(published) / len(scene_rows))
                if published:
                    scene_losses.append(sum(r["oracle_match"] is not True for r in published) / len(published))
                high = [r for r in published if r["agreement"] == old["scope"]["high_agreement"]]
                if high:
                    high_losses.append(sum(r["oracle_match"] is not True for r in high) / len(high))
            risk = formulas.risk(scene_losses, ceiling=gates["risk"]["error_ceiling"], alternatives=gates["risk"]["alternatives"], alpha=gates["risk"]["alpha_per_policy"])
            coverage = formulas.coverage(scene_coverages, floor=gates["coverage"]["floor"], alternatives=gates["coverage"]["alternatives"], alpha=gates["coverage"]["alpha_per_policy"])
            high = formulas.risk(high_losses, ceiling=gates["high_guardrail"]["error_ceiling"], alternatives=gates["high_guardrail"]["alternatives"], alpha=gates["high_guardrail"]["alpha"])
            precision_pass = risk["contributing_scenes"] >= gates["risk"]["minimum_contributing_scenes"] and risk["crosses"]
            high_pass = high["contributing_scenes"] >= gates["high_guardrail"]["minimum_contributing_scenes"] and high["crosses"]
            validity_pass = len(outputs) == 160 and all(o["parent_immutable"] for o in outputs)
            variants[variant] = {
                "certified_compelled": formulas.summarize([r for r in rows if r["source"] == "certified_compelled"]),
                "semantic_selected": formulas.summarize([r for r in rows if r["source"] == "semantic_selected"]),
                "end_to_end_overlay": formulas.summarize(rows),
                "precision_confidence_sequence": {**risk, "precision_floor": 0.95, "pass": precision_pass},
                "coverage": {**coverage, "pass": coverage["crosses"]},
                "abstention_rate_scene_mean": 1 - coverage["mean_coverage"],
                "High_guardrail": {**high, "precision_floor": 0.90, "pass": high_pass},
                "graph_validity": {"valid_published_overlays": len(outputs), "total": 160, "pass": validity_pass, "pre_suppression_semantic_conflicts": sum(not o["semantic_overlay_valid"] for o in outputs)},
                "false_positive_adjacency_orientations": sum(r["oracle_relationship"] == "FALSE_ADJACENCY" for r in rows if r["published"]),
                "registered_gate_pass": precision_pass and coverage["crosses"] and high_pass and validity_pass,
            }
            curves[f"{condition}/{variant}"] = {"scene_coverage": scene_coverages, "scene_error_on_contributing": scene_losses, "high_scene_error": high_losses, "precision": risk, "coverage": coverage, "High": high}
        ambiguous_rows = [r for r in all_rows if r["variant"] == "ambiguous" and r["source"] == "semantic_selected"]
        flags = [float(any(r["published"] for r in ambiguous_rows if r["scene_id"] == scene_id)) for scene_id in sorted(ambiguous)]
        ambiguous_risk = formulas.risk(flags, ceiling=gates["ambiguous"]["error_ceiling"], alternatives=gates["ambiguous"]["alternatives"], alpha=gates["ambiguous"]["alpha"])
        conditions[condition] = {"variants": variants, "ambiguous_abstention_diagnostic": {"scenes": len(flags), "automatic_direction_scenes": int(sum(flags)), "risk": ambiguous_risk, "pass": ambiguous_risk["crosses"]}}

    primary = old["scope"]["primary_parent"]
    primary_result = conditions[primary]
    all_pass = all(v["registered_gate_pass"] for v in primary_result["variants"].values()) and primary_result["ambiguous_abstention_diagnostic"]["pass"]
    remaining = old["scope"]["maximum_validation_scenes"] - len(scene_ids)
    futility = {}
    for variant in ("full", "partial"):
        curve = curves[f"{primary}/{variant}"]
        best_risk = formulas.risk(curve["scene_error_on_contributing"] + [0.0] * remaining, ceiling=gates["risk"]["error_ceiling"], alternatives=gates["risk"]["alternatives"], alpha=gates["risk"]["alpha_per_policy"])
        best_coverage = formulas.coverage(curve["scene_coverage"] + [1.0] * remaining, floor=gates["coverage"]["floor"], alternatives=gates["coverage"]["alternatives"], alpha=gates["coverage"]["alpha_per_policy"])
        best_high = formulas.risk(curve["high_scene_error"] + [0.0] * remaining, ceiling=gates["high_guardrail"]["error_ceiling"], alternatives=gates["high_guardrail"]["alternatives"], alpha=gates["high_guardrail"]["alpha"])
        futility[variant] = {"best_case_by_480": {"precision": best_risk, "coverage": best_coverage, "High": best_high}, "futile": not (best_risk["crosses"] and best_coverage["crosses"] and best_high["crosses"])}
    decision = "PASS_VALIDATION_CERTIFICATION" if all_pass else "STOP_FOR_FUTILITY" if any(v["futile"] for v in futility.values()) else "CONTINUE_TO_REGISTERED_LOOK_200"

    dataset = b"".join(canonical(r) for r in records)
    visible = b"".join(canonical(o) for o in overlays)
    results = {"schema_version": "fourgraph.p1_v4_validation_look160_corrected_overlay_results.v1", "status": decision, "registered_look": 160, "primary_condition": primary, "conditions": conditions, "futility": futility, "selection_performed": False, "oracle_scope": "P1V4 independent validation look160 only", "metric_dataset_sha256": hashlib.sha256(dataset).hexdigest().upper(), "overlay_outputs_sha256": hashlib.sha256(visible).hexdigest().upper(), "semantic_api_calls": 0, "statistical_reruns": 0, "meek_closure": 0, "holdout_access": 0}
    audit = {"schema_version": "fourgraph.p1_v4_validation_look160_corrected_overlay_audit.v1", "status": "PASS_CORRECTED_ORACLE_REPLAY", "oracle_scenes_accessed": len(scene_ids), "metric_records": len(records), "overlay_outputs": len(overlays), "semantic_api_calls": 0, "statistical_reruns": 0, "meek_closure": 0, "holdout_access": 0, "metric_dataset_sha256": results["metric_dataset_sha256"], "overlay_outputs_sha256": results["overlay_outputs_sha256"]}
    report = f"# Corrected look-160 overlay Oracle replay\n\nStatus: **{decision}**. Scorer correction only; historical results preserved.\n".encode("utf-8")
    output_names = ("metric_dataset", "overlay_outputs", "results", "risk_coverage", "audit", "report")
    payloads = (dataset, visible, canonical(results), canonical(curves), canonical(audit), report)
    outputs = {ROOT / cfg["outputs"][name]: payload for name, payload in zip(output_names, payloads)}
    return results, outputs


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["preflight", "execute", "check"])
    parser.add_argument("--authorization", type=Path)
    args = parser.parse_args()
    cfg, old, scenes, parents, pools, groups = load_frozen()
    if set(cfg["outputs"].values()) & set(old["outputs"].values()):
        raise RuntimeError("corrected outputs would overwrite historical artifacts")
    if args.mode == "preflight":
        if args.authorization is not None:
            raise RuntimeError("preflight must not receive an Oracle authorization")
        print(json.dumps({"status": "PASS_ORACLE_FREE_PREFLIGHT", "scenes": len(scenes), "parents": len(parents), "groups": len(groups), "oracle_access": 0}))
        return 0
    if args.authorization is None:
        raise RuntimeError("corrected Oracle replay requires a new separate authorization file")
    verify_new_authorization(args.authorization, cfg, scenes)
    oracles, commitments = historical.reconstruct_oracles(old, scenes)
    if len(commitments) != 160:
        raise RuntimeError("Oracle commitment scope drift")
    result, outputs = compute(cfg, old, scenes, parents, pools, groups, oracles)
    for path, payload in outputs.items():
        if args.mode == "check":
            if not path.is_file() or path.read_bytes() != payload:
                raise RuntimeError(f"corrected Oracle replay drift: {path}")
        else:
            historical.write_once(path, payload)
    print(json.dumps({"status": result["status"], "scenes": 160, "oracle_commitments_verified": len(commitments)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
