"""Freeze exact successor identities and split roles without generating scenes."""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.successor_cohort_freeze import (  # noqa: E402
    COMPONENTS,
    CohortMaterializationForbidden,
    SuccessorCohortFreezeError,
    allocate_identity_role,
    build_exact_split,
    canonical_json_bytes,
    content_sha256,
    materialize_scene,
    validate_identity_records,
)
from fourgraph.successor_generation_reference import reference_assignment  # noqa: E402


CONFIG = ROOT / "configs/p1_v3_successor_exact_split_freeze.yaml"


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest().upper()


def sha256(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def jsonl_bytes(rows: list[dict[str, Any]]) -> bytes:
    return b"".join(canonical_json_bytes(row) + b"\n" for row in rows)


def normalized_targets(row: dict[str, Any], field: str) -> dict[Any, int]:
    values = row["targets"][field]
    return {
        (int(key) if field == "node_count" else str(key)): int(value)
        for key, value in values.items()
    }


def count_dimension(records: list[dict[str, Any]], field: str) -> dict[Any, int]:
    record_field = {
        "node_count": "node_count",
        "primary_motif": "assigned_primary_motif",
        "noise_family": "noise_family",
        "query_stratum": "query_target_stratum",
    }[field]
    return dict(Counter(record[record_field] for record in records))


def allocate_all(config: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, int]]:
    records: list[dict[str, Any]] = []
    counts = {
        "role_count_checks": 0,
        "exact_marginal_checks": 0,
        "reference_assignment_checks": 0,
        "deterministic_identity_replays": 0,
        "materialization_guard_checks": 0,
    }
    field_components = {
        "node_count": "allocation_node_count",
        "primary_motif": "allocation_primary_motif",
        "noise_family": "allocation_noise_family",
        "query_stratum": "allocation_query_stratum",
    }
    for role, row in config["roles"].items():
        plans = allocate_identity_role(
            role=role,
            namespace=row["namespace"],
            scene_count=row["scene_count"],
            scene_number_start=row["scene_number_start"],
            master_seed=row["master_seed"],
            targets=row["targets"],
        )
        replay = allocate_identity_role(
            role=role,
            namespace=row["namespace"],
            scene_count=row["scene_count"],
            scene_number_start=row["scene_number_start"],
            master_seed=row["master_seed"],
            targets=row["targets"],
        )
        materialized = [plan.to_dict() for plan in plans]
        if materialized != [plan.to_dict() for plan in replay]:
            raise RuntimeError(f"identity replay mismatch for {role}")
        counts["deterministic_identity_replays"] += len(materialized)
        if len(materialized) != row["scene_count"]:
            raise RuntimeError(f"role count mismatch for {role}")
        counts["role_count_checks"] += 1
        ids = [record["study_id"] for record in materialized]
        by_id = {record["study_id"]: record for record in materialized}
        for field, component in field_components.items():
            targets = normalized_targets(row, field)
            if count_dimension(materialized, field) != targets:
                raise RuntimeError(f"exact marginal mismatch: {role}/{field}")
            counts["exact_marginal_checks"] += 1
            expected = reference_assignment(ids, targets, row["master_seed"], component)
            observed_field = {
                "node_count": "node_count",
                "primary_motif": "assigned_primary_motif",
                "noise_family": "noise_family",
                "query_stratum": "query_target_stratum",
            }[field]
            observed = {study_id: by_id[study_id][observed_field] for study_id in ids}
            if observed != expected:
                raise RuntimeError(f"production/reference assignment mismatch: {role}/{field}")
            counts["reference_assignment_checks"] += 1
        try:
            materialize_scene(role=role)
        except CohortMaterializationForbidden:
            counts["materialization_guard_checks"] += 1
        else:
            raise RuntimeError("materialization guard unexpectedly allowed scene generation")
        records.extend(materialized)
    validate_identity_records(records)
    return records, counts


def rehash(record: dict[str, Any]) -> dict[str, Any]:
    record["identity_sha256"] = content_sha256(
        {key: value for key, value in record.items() if key != "identity_sha256"}
    )
    return record


def invalid_fixtures(config: dict[str, Any], valid: list[dict[str, Any]]) -> list[dict[str, Any]]:
    kinds = (
        "wrong_namespace", "target_sum", "duplicate_identity", "materialized_scene",
        "duplicate_component_seed", "unknown_role", "missing_target_dimension", "duplicate_story_instance",
    )
    rows: list[dict[str, Any]] = []
    base_role = copy.deepcopy(config["roles"]["method_development"])
    for index in range(config["conformance_gates"]["invalid_fixtures_rejected"]):
        kind = kinds[index % len(kinds)]
        rejected = False
        error = ""
        try:
            if kind == "wrong_namespace":
                allocate_identity_role(
                    role="method_development", namespace="P1V3C",
                    scene_count=base_role["scene_count"], scene_number_start=base_role["scene_number_start"],
                    master_seed=base_role["master_seed"], targets=base_role["targets"],
                )
            elif kind == "target_sum":
                broken = copy.deepcopy(base_role["targets"])
                broken["node_count"][5] -= 1
                allocate_identity_role(
                    role="method_development", namespace=base_role["namespace"],
                    scene_count=base_role["scene_count"], scene_number_start=base_role["scene_number_start"],
                    master_seed=base_role["master_seed"], targets=broken,
                )
            elif kind == "duplicate_identity":
                broken = copy.deepcopy(valid)
                broken[1] = copy.deepcopy(broken[0])
                validate_identity_records(broken)
            elif kind == "materialized_scene":
                broken = copy.deepcopy(valid)
                broken[0]["scene_materialized"] = True
                rehash(broken[0])
                validate_identity_records(broken)
            elif kind == "duplicate_component_seed":
                broken = copy.deepcopy(valid)
                first_key = next(iter(broken[1]["component_seeds"]))
                broken[1]["component_seeds"][first_key] = next(iter(broken[0]["component_seeds"].values()))
                rehash(broken[1])
                validate_identity_records(broken)
            elif kind == "unknown_role":
                allocate_identity_role(
                    role="final_holdout", namespace="P1V3H", scene_count=1,
                    scene_number_start=123000, master_seed=44001,
                    targets={
                        "node_count": {5: 1, 6: 0, 7: 0},
                        "primary_motif": {"chain": 1, "fork": 0, "collider": 0, "mediator": 0, "diamond": 0},
                        "noise_family": {"laplace": 1, "logistic": 0, "student_t_df5": 0},
                        "query_stratum": {"valid_empty": 1, "one_minimal_nonempty": 0, "multiple_minimal": 0, "no_valid_adjustment_set": 0},
                    },
                )
            elif kind == "missing_target_dimension":
                broken = copy.deepcopy(base_role["targets"])
                del broken["noise_family"]
                allocate_identity_role(
                    role="method_development", namespace=base_role["namespace"],
                    scene_count=base_role["scene_count"], scene_number_start=base_role["scene_number_start"],
                    master_seed=base_role["master_seed"], targets=broken,
                )
            else:
                broken = copy.deepcopy(valid)
                broken[1]["story_template_instance_id"] = broken[0]["story_template_instance_id"]
                rehash(broken[1])
                validate_identity_records(broken)
        except (SuccessorCohortFreezeError, CohortMaterializationForbidden, ValueError) as exc:
            rejected, error = True, str(exc)
        if not rejected:
            raise RuntimeError(f"invalid identity fixture accepted: {kind}")
        rows.append(
            {
                "schema_version": "fourgraph.p1_v3_successor_exact_split_invalid.v1",
                "fixture_id": f"SPLITINVALID{index:03d}",
                "fixture_type": kind,
                "rejected": True,
                "error": error,
            }
        )
    return rows


def dependency(path: str) -> dict[str, Any]:
    target = ROOT / path
    return {"path": path, "sha256": sha256(target), "bytes": target.stat().st_size}


def build() -> tuple[bytes, bytes, bytes, bytes, bytes]:
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    for path_key, hash_key in (
        ("comparison_audit", "comparison_audit_sha256"),
        ("cohort_design", "cohort_design_sha256"),
        ("power_design", "power_design_sha256"),
    ):
        path = ROOT / config["parent"][path_key]
        if sha256(path) != config["parent"][hash_key]:
            raise RuntimeError(f"parent dependency drifted: {path_key}")
    parent = json.loads((ROOT / config["parent"]["comparison_audit"]).read_text(encoding="utf-8"))
    if parent["authorization"]["next_action"] != config["parent"]["required_next_action"]:
        raise RuntimeError("A1/B/C audit did not authorize this offline checkpoint")

    identities, counts = allocate_all(config)
    split = build_exact_split(identities)
    invalid = invalid_fixtures(config, identities)
    unique_seeds = {
        value for record in identities for value in record["component_seeds"].values()
    }
    unique_templates = {record["story_template_instance_id"] for record in identities}
    gates = {
        "exact_identity_records": len(identities),
        "role_count_checks": counts["role_count_checks"],
        "exact_marginal_checks": counts["exact_marginal_checks"],
        "independent_reference_assignment_checks": counts["reference_assignment_checks"],
        "deterministic_identity_replays": counts["deterministic_identity_replays"],
        "globally_unique_component_seeds": len(unique_seeds),
        "unique_story_template_instances": len(unique_templates),
        "materialization_guard_checks": counts["materialization_guard_checks"],
        "invalid_fixtures_rejected": len(invalid),
    }
    for gate, observed in gates.items():
        if observed != config["conformance_gates"][gate]:
            raise RuntimeError(f"exact-split gate failed: {gate}={observed}")

    identity_bytes = jsonl_bytes(identities)
    split_bytes = canonical_json_bytes(split) + b"\n"
    invalid_bytes = jsonl_bytes(invalid)
    report = f"""# P1-v3 successor exact identity and split freeze

This checkpoint freezes exactly {len(identities)} future scene identities: 40 method-development, 400 semantic-calibration and 400 threshold-validation records. Every identity has a fixed role, public ID, contract scene ID, four exact stratification assignments, a unique story-template-instance ID and six deterministic component seeds.

The freeze is identity-only. It generated zero DAGs, SCMs, Oracle graphs, observation rows or stories; it ran zero Single-BOSS/Bootstrap-BOSS fits and made zero semantic API calls. The 80-scene final holdout remains sealed. Calling the materialization entry point failed closed in {counts['materialization_guard_checks']}/{counts['materialization_guard_checks']} role checks.

Production allocations matched an independent SHA-256-rank reference on {counts['reference_assignment_checks']}/{counts['reference_assignment_checks']} role-dimension assignments. Exact marginals passed {counts['exact_marginal_checks']}/{counts['exact_marginal_checks']}, all {len(unique_seeds)} component seeds and {len(unique_templates)} story instances are unique, deterministic replay passed for {counts['deterministic_identity_replays']} identities and {len(invalid)}/{len(invalid)} malformed fixtures were rejected.
""".encode("utf-8")

    outputs = config["outputs"]
    dependencies = [
        dependency("configs/p1_v3_successor_exact_split_freeze.yaml"),
        dependency("schemas/p1_v3_successor_identity_plan_v1.schema.json"),
        dependency(config["parent"]["comparison_audit"]),
        dependency(config["parent"]["cohort_design"]),
        dependency(config["parent"]["power_design"]),
        dependency(config["generator_contract"]["implementation_parent"]),
        dependency("src/fourgraph/successor_cohort_freeze.py"),
        dependency("src/fourgraph/successor_generation_reference.py"),
    ]
    audit = {
        "schema_version": "fourgraph.p1_v3_successor_exact_split_audit.v1",
        "task": config["task"],
        "status": "PASS_OFFLINE_IDENTITY_FREEZE",
        "counts": {
            **gates,
            "real_scene_artifacts_generated": 0,
            "observation_rows_generated": 0,
            "graphs_generated": 0,
            "stories_generated": 0,
        },
        "dependencies": dependencies,
        "outputs": [
            {"path": outputs["identity_manifest"], "sha256": sha256_bytes(identity_bytes), "bytes": len(identity_bytes)},
            {"path": outputs["exact_split"], "sha256": sha256_bytes(split_bytes), "bytes": len(split_bytes)},
            {"path": outputs["invalid_fixtures"], "sha256": sha256_bytes(invalid_bytes), "bytes": len(invalid_bytes)},
            {"path": outputs["report"], "sha256": sha256_bytes(report), "bytes": len(report)},
        ],
        "implementation": dependency("scripts/freeze_p1_v3_successor_exact_split.py"),
        "evidence_boundary": config["evidence_boundary"],
        "authorization": config["authorization_after_pass"],
        "verdict": {
            "exact_identity_split_frozen": True,
            "generator_contract_frozen": True,
            "scene_materialization_authorized": False,
            "boss_execution_authorized": False,
            "semantic_api_calls_authorized": False,
            "final_holdout_access_authorized": False,
        },
    }
    return identity_bytes, split_bytes, invalid_bytes, canonical_json_bytes(audit) + b"\n", report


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
    identity, split, invalid, audit, report = build()
    for path, content in (
        (ROOT / config["outputs"]["identity_manifest"], identity),
        (ROOT / config["outputs"]["exact_split"], split),
        (ROOT / config["outputs"]["invalid_fixtures"], invalid),
        (ROOT / config["outputs"]["audit"], audit),
        (ROOT / config["outputs"]["report"], report),
    ):
        write_or_check(path, content, args.check)
    print(json.dumps({
        "status": "PASS_OFFLINE_IDENTITY_FREEZE",
        "check": args.check,
        "identity_records": 840,
        "scene_artifacts_generated": 0,
        "observations_generated": 0,
        "boss_runs": 0,
        "api_calls": 0,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
