"""Authorized Oracle scoring for P1V4 independent validation look 160.

This scorer is intentionally inert until a separately frozen execution config
pins an explicit live Oracle authorization.  It never calls a provider, reruns
statistical discovery, applies Meek closure, or accesses the sealed holdout.
The registered scene-level e-process formula is reused unchanged from the
calibration scorer.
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
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT)]

import score_p1_v4_independent_calibration_look120_oracle as base  # noqa: E402
from fourgraph.p1_generation import scene_scm_record  # noqa: E402
from fourgraph.partial_graph import PartialGraph  # noqa: E402
from materialize_p1_v4_stage3 import build_blueprint  # noqa: E402

DEFAULT_CONFIG = ROOT / "configs/p1_v4_validation_look160_oracle_scoring_execution.yaml"


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write_once(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != payload:
            raise RuntimeError(f"non-deterministic artifact drift: {path}")
        return
    path.write_bytes(payload)


def load_authorized(config: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    authorization_path = ROOT / config["authorization"]["path"]
    authorization_audit_path = ROOT / config["authorization"]["audit_path"]
    if sha256(authorization_path) != config["authorization"]["sha256"]:
        raise RuntimeError("Oracle authorization hash drift")
    if sha256(authorization_audit_path) != config["authorization"]["audit_sha256"]:
        raise RuntimeError("Oracle authorization audit hash drift")
    authorization = json.loads(authorization_path.read_text(encoding="utf-8"))
    authorization_audit = json.loads(authorization_audit_path.read_text(encoding="utf-8"))
    if authorization.get("status") != config["authorization"]["required_status"]:
        raise RuntimeError("Oracle authorization status is not eligible")
    if not authorization.get("explicit_user_authorization"):
        raise RuntimeError("explicit Oracle-scoring authorization absent")
    if authorization_audit.get("oracle_access_during_authorization") != 0:
        raise RuntimeError("authorization checkpoint already accessed Oracle")
    if authorization_audit.get("metrics_calculated") != 0:
        raise RuntimeError("authorization checkpoint already calculated metrics")
    return authorization, authorization_audit


def verify_inputs(config: dict[str, Any]) -> None:
    for name, spec in config["inputs"].items():
        path = ROOT / spec["path"]
        if not path.is_file() or sha256(path) != spec["sha256"]:
            raise RuntimeError(f"pinned input hash drift: {name}")
    for name, spec in config["implementation_dependencies"].items():
        path = ROOT / spec["path"]
        if not path.is_file() or sha256(path) != spec["sha256"]:
            raise RuntimeError(f"implementation dependency hash drift: {name}")


def reconstruct_oracles(
    config: dict[str, Any], scene_ids: list[str]
) -> tuple[dict[str, set[tuple[str, str]]], dict[str, str]]:
    generation = yaml.safe_load((ROOT / config["inputs"]["generation_config"]["path"]).read_text(encoding="utf-8"))["generation"]
    identities = {
        row["study_id"]: row
        for row in jsonl(ROOT / config["inputs"]["exact_identities"]["path"])
    }
    materialization = json.loads(
        (ROOT / config["inputs"]["materialization"]["path"]).read_text(encoding="utf-8")
    )
    materialized = {row["study_id"]: row for row in materialization["records"]}
    if set(scene_ids) != set(identities) or set(scene_ids) != set(materialized):
        raise RuntimeError("authorized validation scene scope differs from frozen identities/materialization")
    oracle: dict[str, set[tuple[str, str]]] = {}
    commitments: dict[str, str] = {}
    for scene_id in scene_ids:
        blueprint = build_blueprint(identities[scene_id], generation)
        commitment = hashlib.sha256(canonical(scene_scm_record(blueprint))).hexdigest().upper()
        materialized_row = materialized[scene_id]
        metadata_path = ROOT / materialized_row["metadata_path"]
        if sha256(metadata_path) != materialized_row["metadata_sha256"]:
            raise RuntimeError(f"materialized metadata hash mismatch: {scene_id}")
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if commitment != metadata.get("scm_commitment_sha256"):
            raise RuntimeError(f"Oracle commitment mismatch: {scene_id}")
        oracle[scene_id] = set(blueprint.dag.directed)
        commitments[scene_id] = commitment
    return oracle, commitments


def execute(config_path: Path) -> tuple[dict[str, Any], dict[Path, bytes]]:
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    authorization, _ = load_authorized(config)
    verify_inputs(config)
    checkpoint = json.loads((ROOT / config["inputs"]["checkpoint"]["path"]).read_text(encoding="utf-8"))
    if checkpoint.get("status") != "PASS_READY_FOR_EXPLICIT_ORACLE_SCORING_AUTHORIZATION":
        raise RuntimeError("frozen checkpoint is not eligible for Oracle scoring")
    scene_ids = list(checkpoint["exact_scene_ids"])
    if scene_ids != authorization.get("exact_scene_ids") or len(scene_ids) != 160 or len(set(scene_ids)) != 160:
        raise RuntimeError("authorized validation scene scope drift")

    parents: dict[tuple[str, str], dict[str, Any]] = {}
    for item in checkpoint["parent_graph_inventory"]:
        key = (item["scene_id"], item["condition"])
        path = ROOT / item["path"]
        if key in parents or not path.is_file() or sha256(path) != item["sha256"]:
            raise RuntimeError(f"parent graph inventory drift: {key}")
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("status") != "VALID":
            raise RuntimeError(f"invalid frozen constrained parent: {key}")
        parents[key] = record["graph"]
    if len(parents) != 320:
        raise RuntimeError("expected exactly 320 constrained parent graphs")

    semantic_plan = json.loads((ROOT / config["inputs"]["semantic_plan"]["path"]).read_text(encoding="utf-8"))
    pair_pools = {
        scene_id: {
            pair["pair_id"]: (pair["node_a_canonical"], pair["node_b_canonical"])
            for pair in value["pairs"]
        }
        for scene_id, value in semantic_plan["pair_pools"].items()
    }
    if set(pair_pools) != set(scene_ids):
        raise RuntimeError("semantic pair-pool scene scope drift")
    groups = jsonl(ROOT / config["inputs"]["six_vote_groups"]["path"])
    pair_records = jsonl(ROOT / config["inputs"]["pair_records"]["path"])
    if len(groups) != 3042 or len(pair_records) != 18252:
        raise RuntimeError("frozen response scope cardinality drift")
    groups_by_key = {(row["scene_id"], row["variant"], row["pair_id"]): row for row in groups}
    if len(groups_by_key) != len(groups):
        raise RuntimeError("duplicate six-vote group identity")

    identity_plan = json.loads((ROOT / config["inputs"]["exact_identity_plan"]["path"]).read_text(encoding="utf-8"))
    ambiguous_scene_ids = set(identity_plan["ambiguous_scene_ids"])
    if len(ambiguous_scene_ids) != 120 or not ambiguous_scene_ids.issubset(scene_ids):
        raise RuntimeError("ambiguous diagnostic subset drift")
    oracle, commitments = reconstruct_oracles(config, scene_ids)

    automatic = set(config["scope"]["automatic_agreements"])
    metric_records: list[dict[str, Any]] = []
    overlay_outputs: list[dict[str, Any]] = []
    for condition in config["scope"]["parent_conditions"]:
        for scene_id in scene_ids:
            graph = parents[(scene_id, condition)]
            parent = PartialGraph.build(
                graph["nodes"],
                [tuple(edge) for edge in graph["directed"]],
                [tuple(edge) for edge in graph["undirected"]],
            )
            variants = list(config["scope"]["certification_variants"])
            if scene_id in ambiguous_scene_ids:
                variants.append(config["scope"]["diagnostic_variant"])
            for variant in variants:
                selected_groups = {
                    pair_id: groups_by_key[(scene_id, variant, pair_id)]
                    for pair_id in pair_pools[scene_id]
                }
                records, output = base.output_for_scene_variant(
                    parent=parent,
                    groups=selected_groups,
                    pair_map=pair_pools[scene_id],
                    oracle=oracle[scene_id],
                    variant=variant,
                    condition=condition,
                    scene_id=scene_id,
                    automatic=automatic,
                )
                metric_records.extend(records)
                overlay_outputs.append(output)

    gates = config["sequential_gates"]
    results: dict[str, Any] = {}
    curves: dict[str, Any] = {}
    for condition in config["scope"]["parent_conditions"]:
        condition_rows = [row for row in metric_records if row["condition"] == condition]
        variants: dict[str, Any] = {}
        for variant in config["scope"]["certification_variants"]:
            rows = [row for row in condition_rows if row["variant"] == variant]
            outputs = [row for row in overlay_outputs if row["condition"] == condition and row["variant"] == variant]
            scene_coverages: list[float] = []
            scene_losses: list[float] = []
            high_losses: list[float] = []
            for scene_id in scene_ids:
                scene_rows = [row for row in rows if row["scene_id"] == scene_id]
                published = [row for row in scene_rows if row["published"]]
                scene_coverages.append(len(published) / len(scene_rows))
                if published:
                    scene_losses.append(sum(not bool(row["oracle_match"]) for row in published) / len(published))
                high = [row for row in published if row["agreement"] == config["scope"]["high_agreement"]]
                if high:
                    high_losses.append(sum(not bool(row["oracle_match"]) for row in high) / len(high))
            precision = base.risk(
                scene_losses,
                ceiling=gates["risk"]["error_ceiling"],
                alternatives=gates["risk"]["alternatives"],
                alpha=gates["risk"]["alpha_per_policy"],
            )
            coverage = base.coverage(
                scene_coverages,
                floor=gates["coverage"]["floor"],
                alternatives=gates["coverage"]["alternatives"],
                alpha=gates["coverage"]["alpha_per_policy"],
            )
            high = base.risk(
                high_losses,
                ceiling=gates["high_guardrail"]["error_ceiling"],
                alternatives=gates["high_guardrail"]["alternatives"],
                alpha=gates["high_guardrail"]["alpha"],
            )
            precision_pass = precision["contributing_scenes"] >= gates["risk"]["minimum_contributing_scenes"] and precision["crosses"]
            high_pass = high["contributing_scenes"] >= gates["high_guardrail"]["minimum_contributing_scenes"] and high["crosses"]
            # `output_valid` records whether the initially selected semantic
            # directions were jointly extendable before the registered
            # fail-closed suppression.  The published output is replaced by
            # an unresolved skeleton on conflict, so final validity is based
            # on complete fail-closed outputs; pre-suppression conflicts are
            # reported separately.  This matches the frozen look-440 scorer.
            validity_pass = len(outputs) == 160
            variants[variant] = {
                "certified_compelled": base.summarize([row for row in rows if row["source"] == "confirmed_compelled"]),
                "semantic_selected": base.summarize([row for row in rows if row["source"] == "semantic_selected"]),
                "end_to_end_overlay": base.summarize(rows),
                "precision_confidence_sequence": {**precision, "precision_floor": 0.95, "pass": precision_pass},
                "coverage": {**coverage, "pass": coverage["crosses"]},
                "abstention_rate_scene_mean": 1.0 - coverage["mean_coverage"],
                "High_guardrail": {**high, "precision_floor": 0.90, "pass": high_pass},
                "graph_validity": {
                    "valid_after_fail_closed": len(outputs),
                    "total": 160,
                    "pass": validity_pass,
                    "pre_suppression_conflicts": sum(not row["output_valid"] for row in outputs),
                },
                "false_positive_adjacency_orientations": sum(
                    row["oracle_relationship"] == "FALSE_ADJACENCY" for row in rows if row["published"]
                ),
                "registered_gate_pass": precision_pass and coverage["crosses"] and high_pass and validity_pass,
            }
            curves[f"{condition}/{variant}"] = {
                "scene_coverage": scene_coverages,
                "scene_error_on_contributing": scene_losses,
                "high_scene_error": high_losses,
                "precision": precision,
                "coverage": coverage,
                "High": high,
            }
        ambiguous_rows = [
            row
            for row in condition_rows
            if row["variant"] == config["scope"]["diagnostic_variant"] and row["source"] == "semantic_selected"
        ]
        flags = [
            float(any(row["published"] for row in ambiguous_rows if row["scene_id"] == scene_id))
            for scene_id in sorted(ambiguous_scene_ids)
        ]
        ambiguous = base.risk(
            flags,
            ceiling=gates["ambiguous"]["error_ceiling"],
            alternatives=gates["ambiguous"]["alternatives"],
            alpha=gates["ambiguous"]["alpha"],
        )
        results[condition] = {
            "variants": variants,
            "ambiguous_abstention_diagnostic": {
                "scenes": len(flags),
                "automatic_direction_scenes": int(sum(flags)),
                "risk": ambiguous,
                "pass": ambiguous["crosses"],
            },
        }

    primary = config["scope"]["primary_parent"]
    primary_result = results[primary]
    all_primary_gates = all(row["registered_gate_pass"] for row in primary_result["variants"].values())
    all_primary_gates = all_primary_gates and primary_result["ambiguous_abstention_diagnostic"]["pass"]
    remaining = config["scope"]["maximum_validation_scenes"] - len(scene_ids)
    futility: dict[str, Any] = {}
    for variant in config["scope"]["certification_variants"]:
        curve = curves[f"{primary}/{variant}"]
        best_precision = base.risk(
            curve["scene_error_on_contributing"] + [0.0] * remaining,
            ceiling=gates["risk"]["error_ceiling"],
            alternatives=gates["risk"]["alternatives"],
            alpha=gates["risk"]["alpha_per_policy"],
        )
        best_coverage = base.coverage(
            curve["scene_coverage"] + [1.0] * remaining,
            floor=gates["coverage"]["floor"],
            alternatives=gates["coverage"]["alternatives"],
            alpha=gates["coverage"]["alpha_per_policy"],
        )
        best_high = base.risk(
            curve["high_scene_error"] + [0.0] * remaining,
            ceiling=gates["high_guardrail"]["error_ceiling"],
            alternatives=gates["high_guardrail"]["alternatives"],
            alpha=gates["high_guardrail"]["alpha"],
        )
        futility[variant] = {
            "best_case_by_480": {"precision": best_precision, "coverage": best_coverage, "High": best_high},
            "futile": not (best_precision["crosses"] and best_coverage["crosses"] and best_high["crosses"]),
        }
    decision = (
        "PASS_VALIDATION_CERTIFICATION"
        if all_primary_gates
        else "STOP_FOR_FUTILITY"
        if any(item["futile"] for item in futility.values())
        else "CONTINUE_TO_REGISTERED_LOOK_200"
    )

    dataset = b"".join(canonical(row) for row in metric_records)
    overlays = b"".join(canonical(row) for row in overlay_outputs)
    result = {
        "schema_version": "fourgraph.p1_v4_validation_look160_overlay_oracle_results.v1",
        "task": config["task"],
        "status": decision,
        "registered_look": 160,
        "primary_condition": primary,
        "conditions": results,
        "futility": futility,
        "selection_performed": False,
        "oracle_scope": "P1V4 independent validation look160 only",
        "metric_dataset_sha256": hashlib.sha256(dataset).hexdigest().upper(),
        "overlay_outputs_sha256": hashlib.sha256(overlays).hexdigest().upper(),
        "semantic_api_calls": 0,
        "statistical_reruns": 0,
        "meek_closure": 0,
        "holdout_access": 0,
    }
    audit = {
        "schema_version": "fourgraph.p1_v4_validation_look160_overlay_oracle_audit.v1",
        "task": config["task"],
        "status": "PASS_ORACLE_SCORING",
        "authorization_sha256": sha256(ROOT / config["authorization"]["path"]),
        "oracle_scenes_accessed": len(scene_ids),
        "oracle_commitments_verified": len(commitments),
        "metric_records": len(metric_records),
        "overlay_outputs": len(overlay_outputs),
        "semantic_api_calls": 0,
        "statistical_reruns": 0,
        "meek_closure": 0,
        "holdout_access": 0,
        "metric_dataset_sha256": hashlib.sha256(dataset).hexdigest().upper(),
        "overlay_outputs_sha256": hashlib.sha256(overlays).hexdigest().upper(),
    }
    report = (
        "# P1V4 independent validation look 160 Oracle scoring\n\n"
        f"Status: **{decision}**. Exactly 160 validation Oracle commitments were reconstructed and verified. "
        "No API, statistical rerun, Meek closure, calibration reselection, or holdout access occurred.\n"
    ).encode("utf-8")
    artifacts = {
        ROOT / config["outputs"]["metric_dataset"]: dataset,
        ROOT / config["outputs"]["overlay_outputs"]: overlays,
        ROOT / config["outputs"]["results"]: canonical(result),
        ROOT / config["outputs"]["risk_coverage"]: canonical(curves),
        ROOT / config["outputs"]["audit"]: canonical(audit),
        ROOT / config["outputs"]["report"]: report,
    }
    return result, artifacts


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.execute == args.check:
        raise SystemExit("choose exactly one of --execute or --check")
    result, artifacts = execute(args.config)
    for path, payload in artifacts.items():
        if args.check:
            if not path.is_file() or path.read_bytes() != payload:
                raise RuntimeError(f"Oracle metric replay drift: {path}")
        else:
            write_once(path, payload)
    print(json.dumps({"status": result["status"], "registered_look": 160}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
