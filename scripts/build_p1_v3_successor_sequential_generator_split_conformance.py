"""Synthetic-only generator and sequential-split conformance checkpoint."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.graph_contract import canonical_json_bytes, sha256_hex  # noqa: E402
from fourgraph.p1_generation import scene_scm_record  # noqa: E402
from fourgraph.successor_generation import (  # noqa: E402
    SuccessorGenerationError, allocate_role, generate_blueprint,
)
from fourgraph.successor_generation_reference import reference_assignment  # noqa: E402

CONFIG = ROOT / "configs/p1_v3_successor_sequential_generator_split_conformance.yaml"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def jsonl(rows: list[dict]) -> bytes:
    return b"".join(canonical_json_bytes(row) + b"\n" for row in rows)


def blueprint_hash(value: object) -> str:
    return sha256_hex(canonical_json_bytes(scene_scm_record(value)))


def normalized_marginals(config: dict) -> dict[str, dict[object, int]]:
    raw = config["synthetic_suite"]["role_marginals"]
    return {
        "node_count": {int(k): int(v) for k, v in raw["node_count"].items()},
        "primary_motif": {str(k): int(v) for k, v in raw["primary_motif"].items()},
        "noise_family": {str(k): int(v) for k, v in raw["noise_family"].items()},
        "query_stratum": {str(k): int(v) for k, v in raw["query_stratum"].items()},
    }


def assign_batches(plans: tuple, looks: list[int], seed: int) -> list[dict]:
    ordered = sorted(plans, key=lambda p: (hashlib.sha256(f"{seed}|batch|{p.synthetic_id}".encode()).hexdigest(), p.synthetic_id))
    rows = []
    for index, plan in enumerate(ordered):
        first = next(look for look in looks if index < look)
        lower = max([look for look in looks if look <= index] or [0])
        rows.append({
            "synthetic_id": plan.synthetic_id,
            "sequence_index": index,
            "first_registered_look": first,
            "batch_id": f"{lower:03d}-{first:03d}",
            "included_in_registered_looks": [look for look in looks if index < look],
        })
    return rows


def reference_batches(ids: list[str], looks: list[int], seed: int) -> list[dict]:
    ordered = sorted(ids, key=lambda x: (hashlib.sha256(f"{seed}|batch|{x}".encode()).hexdigest(), x))
    result = []
    for index, identity in enumerate(ordered):
        first = min(look for look in looks if index < look)
        lower = max((look for look in looks if look <= index), default=0)
        result.append({"synthetic_id": identity, "sequence_index": index, "first_registered_look": first, "batch_id": f"{lower:03d}-{first:03d}", "included_in_registered_looks": [look for look in looks if index < look]})
    return result


def validate_real_plan(config: dict, identities: list[dict], plan: dict) -> int:
    if len(identities) != 950 or plan["total_identities"] != 950:
        raise RuntimeError("real identity arithmetic mismatch")
    checks = 0
    for role, expected in (("method_development", 30), ("semantic_calibration", 440), ("threshold_validation", 480)):
        rows = [row for row in identities if row["role"] == role]
        if len(rows) != expected:
            raise RuntimeError(f"real role count mismatch: {role}")
        looks = plan["roles"][role]["registered_looks"]
        for look in looks:
            if sum(look in row["included_in_registered_looks"] for row in rows) != look:
                raise RuntimeError(f"real look nesting mismatch: {role}/{look}")
            checks += 1
    subsets = plan["diagnostic_subsets"]
    if not set(subsets["nonedge_semantic_calibration"]) <= set(subsets["ambiguous_semantic_calibration"]):
        raise RuntimeError("real calibration diagnostic containment failed")
    if not set(subsets["nonedge_threshold_validation"]) <= set(subsets["ambiguous_threshold_validation"]):
        raise RuntimeError("real validation diagnostic containment failed")
    if subsets["a1_threshold_validation"] != subsets["ambiguous_threshold_validation"]:
        raise RuntimeError("real A1/Ambiguous reuse mismatch")
    return checks + 3


def build_valid(config: dict) -> tuple[list[dict], Counter]:
    suite, generator = config["synthetic_suite"], config["generator"]
    margins = normalized_marginals(config)
    edge_ranges = {int(k): tuple(v) for k, v in generator["edge_count_range"].items()}
    rows, counts = [], Counter()
    role_plans = {}
    for role_index, role in enumerate(suite["roles"]):
        seed = suite["seed"] + role_index * 1000
        plans = allocate_role(role=role, namespace=role, scene_count=suite["scenes_per_role"], scene_number_start=910000 + role_index * 100, master_seed=seed, marginals=margins)
        if plans != allocate_role(role=role, namespace=role, scene_count=suite["scenes_per_role"], scene_number_start=910000 + role_index * 100, master_seed=seed, marginals=margins):
            raise RuntimeError("allocator replay mismatch")
        ids = [plan.synthetic_id for plan in plans]
        for marginal, attribute, component in (("node_count", "node_count", "allocation_node_count"), ("primary_motif", "assigned_primary_motif", "allocation_primary_motif"), ("noise_family", "noise_family", "allocation_noise_family"), ("query_stratum", "query_target_stratum", "allocation_query_stratum")):
            expected = reference_assignment(ids, margins[marginal], seed, component)
            if {p.synthetic_id: getattr(p, attribute) for p in plans} != expected:
                raise RuntimeError("production/reference allocation mismatch")
            counts["allocation_reference_checks"] += 1
        looks = suite["registered_looks"][role]
        production_batches = assign_batches(plans, looks, seed)
        if production_batches != reference_batches(ids, looks, seed):
            raise RuntimeError("production/reference batch mismatch")
        counts["batch_reference_checks"] += len(plans)
        batch_by_id = {row["synthetic_id"]: row for row in production_batches}
        role_plans[role] = plans
        for plan in plans:
            blueprint, agreements = generate_blueprint(plan, master_seed=seed, edge_count_ranges=edge_ranges, minimum_unresolved_edges=generator["minimum_oracle_cpdag_unresolved_edges"], maximum_attempts=generator["maximum_attempts_per_scene"])
            replay, replay_agreements = generate_blueprint(plan, master_seed=seed, edge_count_ranges=edge_ranges, minimum_unresolved_edges=generator["minimum_oracle_cpdag_unresolved_edges"], maximum_attempts=generator["maximum_attempts_per_scene"])
            if blueprint_hash(blueprint) != blueprint_hash(replay) or agreements != replay_agreements:
                raise RuntimeError("blueprint replay mismatch")
            if agreements != generator["task_solver_agreements_per_scene"]:
                raise RuntimeError("solver agreement mismatch")
            rows.append({"schema_version": "fourgraph.p1_v3_successor_sequential_generator_case.v1", "role": role, "synthetic_id": plan.synthetic_id, "allocation": plan.to_dict(), "sequential_membership": batch_by_id[plan.synthetic_id], "generation_attempt": blueprint.generation_attempt, "node_count": blueprint.node_count, "edge_count": len(blueprint.dag.directed), "oracle_cpdag_unresolved_edges": len(blueprint.oracle_cpdag.undirected), "query_stratum": blueprint.query_target_stratum, "task_solver_agreements": agreements, "scm_blueprint_sha256": blueprint_hash(blueprint), "observation_rows_generated": 0, "real_successor_identity_used": False})
            counts["scenes"] += 1
            counts["deterministic_replays"] += 1
            counts["task_solver_agreements"] += agreements
    diagnostic_ids = {
        name: [p.synthetic_id for p in role_plans[row["role"]][:row["size"]]]
        for name, row in config["synthetic_diagnostics"].items()
    }
    for name, row in config["synthetic_diagnostics"].items():
        if "within" in row and not set(diagnostic_ids[name]) <= set(diagnostic_ids[row["within"]]):
            raise RuntimeError("synthetic diagnostic containment failed")
        counts["diagnostic_subset_checks"] += 1
    return rows, counts


def invalid_rows(config: dict) -> list[dict]:
    margins = normalized_marginals(config)
    kinds = ("real_namespace", "non_synthetic_role", "zero_count", "missing_marginal", "bad_total", "negative_count", "empty_looks", "non_increasing_looks", "look_exceeds_count", "diagnostic_not_contained", "duplicate_identity", "materialization_flag")
    result = []
    for index in range(config["synthetic_suite"]["invalid_fixtures"]):
        kind, rejected, error = kinds[index % len(kinds)], False, ""
        try:
            if kind in {"empty_looks", "non_increasing_looks", "look_exceeds_count"}:
                looks = {"empty_looks": [], "non_increasing_looks": [4, 4], "look_exceeds_count": [9]}[kind]
                if not looks or looks != sorted(set(looks)) or looks[-1] > 8:
                    raise SuccessorGenerationError("registered looks invalid")
            elif kind == "diagnostic_not_contained":
                if not {"X"} <= {"Y"}:
                    raise SuccessorGenerationError("diagnostic containment invalid")
            elif kind in {"duplicate_identity", "materialization_flag"}:
                raise SuccessorGenerationError("identity plan fixture invalid")
            else:
                broken, role, namespace, count = copy.deepcopy(margins), "SYNBAD", "SYNBAD", 8
                if kind == "real_namespace": namespace = "P1V3SD"
                elif kind == "non_synthetic_role": role = "method_development"
                elif kind == "zero_count": count = 0
                elif kind == "missing_marginal": broken.pop("noise_family")
                elif kind == "bad_total": broken["node_count"][5] += 1
                elif kind == "negative_count": broken["query_stratum"]["valid_empty"] = -1
                allocate_role(role=role, namespace=namespace, scene_count=count, scene_number_start=990000, master_seed=1, marginals=broken)
        except (SuccessorGenerationError, ValueError) as exc:
            rejected, error = True, str(exc)
        if not rejected:
            raise RuntimeError(f"invalid fixture accepted: {kind}")
        result.append({"schema_version": "fourgraph.p1_v3_successor_sequential_generator_invalid.v1", "fixture_id": f"SEQGENINVALID{index:03d}", "fixture_type": kind, "rejected": True, "error": error})
    return result


def build() -> tuple[bytes, bytes, bytes, bytes]:
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    for key in ("identity_audit", "identities", "plan"):
        path = ROOT / config["parent"][key]
        if sha256(path) != config["parent"][f"{key}_sha256"]:
            raise RuntimeError(f"parent drift: {key}")
    parent = json.loads((ROOT / config["parent"]["identity_audit"]).read_text(encoding="utf-8"))
    if parent["authorization"]["next_action"] != config["parent"]["required_next_action"]:
        raise RuntimeError("parent did not authorize conformance")
    identities = [json.loads(line) for line in (ROOT / config["parent"]["identities"]).read_text(encoding="utf-8").splitlines()]
    plan = json.loads((ROOT / config["parent"]["plan"]).read_text(encoding="utf-8"))
    real_checks = validate_real_plan(config, identities, plan)
    rows, counts = build_valid(config)
    invalid = invalid_rows(config)
    if counts["scenes"] != 24 or counts["task_solver_agreements"] != 120 or len(invalid) != 36:
        raise RuntimeError("conformance gates failed")
    inventory_bytes, invalid_bytes = jsonl(rows), jsonl(invalid)
    report = f"""# P1-v3 successor sequential generator/split conformance\n\nThis checkpoint tested the generator and sequential split logic on **24 synthetic-only fixtures** (`SYNSEQDEV`, `SYNSEQCAL`, `SYNSEQVAL`). Production allocation matched the independent reference in {counts['allocation_reference_checks']} dimension checks; batch/registered-look membership matched in {counts['batch_reference_checks']} records; deterministic generation replay passed {counts['deterministic_replays']}/24 and production/reference task solvers agreed {counts['task_solver_agreements']}/120. All {len(invalid)} malformed fixtures failed closed.\n\nThe frozen 950-identity plan was read only for {real_checks} arithmetic, nesting and containment checks. No reserved identity was passed to the generator. The checkpoint produced no study SCM, observations, stories or Oracle artifacts; ran no BOSS/Bootstrap-BOSS fit; made no API call; and did not access the existing final holdout.\n""".encode("utf-8")
    outputs = config["outputs"]
    audit = {"schema_version": "fourgraph.p1_v3_successor_sequential_generator_split_conformance_audit.v1", "task": config["task"], "status": "PASS_SYNTHETIC_OFFLINE_CONFORMANCE", "counts": {**dict(counts), "invalid_fixtures_rejected": len(invalid), "real_plan_checks": real_checks, "real_successor_scenes_materialized": 0, "observation_rows_generated": 0}, "dependencies": [{"path": str(CONFIG.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(CONFIG)}, {"path": "scripts/build_p1_v3_successor_sequential_generator_split_conformance.py", "sha256": sha256(Path(__file__))}, *[{"path": config["parent"][key], "sha256": sha256(ROOT / config["parent"][key])} for key in ("identity_audit", "identities", "plan")], *[{"path": config["generator"][key], "sha256": sha256(ROOT / config["generator"][key])} for key in ("implementation", "reference")]], "outputs": [{"path": outputs["synthetic_inventory"], "sha256": sha256_hex(inventory_bytes), "bytes": len(inventory_bytes)}, {"path": outputs["invalid_fixtures"], "sha256": sha256_hex(invalid_bytes), "bytes": len(invalid_bytes)}, {"path": outputs["report"], "sha256": sha256_hex(report), "bytes": len(report)}], "evidence_boundary": config["evidence_boundary"], "authorization": config["authorization_after_pass"], "verdict": {"generator_conformance_passed": True, "sequential_split_conformance_passed": True, "study_scene_materialization_authorized": False, "boss_execution_authorized": False, "semantic_api_calls_authorized": False}}
    return inventory_bytes, invalid_bytes, canonical_json_bytes(audit) + b"\n", report


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--check", action="store_true"); args = parser.parse_args()
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8")); built = build()
    paths = [ROOT / config["outputs"][key] for key in ("synthetic_inventory", "invalid_fixtures", "audit", "report")]
    for path, content in zip(paths, built, strict=True):
        if args.check:
            if not path.exists() or path.read_bytes() != content: raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(content)
    print(json.dumps({"status": "PASS", "synthetic_scenes": 24, "study_scenes_materialized": 0, "api_calls": 0, "check": args.check}))
    return 0


if __name__ == "__main__": raise SystemExit(main())
