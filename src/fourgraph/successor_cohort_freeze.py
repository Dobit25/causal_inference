"""Identity-only successor cohort freeze.

This module allocates exact future identities and strata.  It deliberately has
no capability to generate a DAG, SCM, observation, story, BOSS graph, or API
request.  Scene materialization remains a separately authorized future step.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from .p1_generation import NOISE_FAMILIES, PRIMARY_MOTIFS, QUERY_STRATA, balanced_assignment, seed64


IDENTITY_SCHEMA = "fourgraph.p1_v3_successor_identity_plan.v1"
SPLIT_SCHEMA = "fourgraph.p1_v3_successor_exact_split.v1"
ROLE_NAMES = ("method_development", "semantic_calibration", "threshold_validation")
RESERVED_NAMESPACES = ("P1V3D", "P1V3C", "P1V3T")
COMPONENTS = (
    "graph_candidates", "edge_weights", "observations", "query_order",
    "story_template", "bootstrap_boss",
)


class SuccessorCohortFreezeError(ValueError):
    pass


class CohortMaterializationForbidden(RuntimeError):
    pass


def canonical_json_bytes(value: object) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def content_sha256(value: object) -> str:
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest().upper()


def _counts(values: Mapping[Any, Any], allowed: Sequence[Any], total: int, field: str) -> dict[Any, int]:
    normalized = {int(key) if field == "node_count" else str(key): value for key, value in values.items()}
    if set(normalized) != set(allowed):
        raise SuccessorCohortFreezeError(f"{field} categories mismatch")
    if any(isinstance(value, bool) or not isinstance(value, int) or value < 0 for value in normalized.values()):
        raise SuccessorCohortFreezeError(f"{field} targets must be non-negative integers")
    if sum(normalized.values()) != total:
        raise SuccessorCohortFreezeError(f"{field} targets do not sum to role size")
    return normalized


@dataclass(frozen=True)
class FrozenIdentity:
    role: str
    ordinal: int
    study_id: str
    contract_scene_id: str
    master_seed: int
    node_count: int
    assigned_primary_motif: str
    noise_family: str
    query_target_stratum: str
    story_template_instance_id: str
    component_seeds: tuple[tuple[str, int], ...]

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "schema_version": IDENTITY_SCHEMA,
            "role": self.role,
            "ordinal": self.ordinal,
            "study_id": self.study_id,
            "contract_scene_id": self.contract_scene_id,
            "master_seed": self.master_seed,
            "node_count": self.node_count,
            "assigned_primary_motif": self.assigned_primary_motif,
            "noise_family": self.noise_family,
            "query_target_stratum": self.query_target_stratum,
            "story_template_instance_id": self.story_template_instance_id,
            "component_seeds": {key: value for key, value in self.component_seeds},
            "scene_materialized": False,
        }
        payload["identity_sha256"] = content_sha256(payload)
        return payload


def allocate_identity_role(
    *,
    role: str,
    namespace: str,
    scene_count: int,
    scene_number_start: int,
    master_seed: int,
    targets: Mapping[str, Mapping[Any, Any]],
) -> tuple[FrozenIdentity, ...]:
    if role not in ROLE_NAMES:
        raise SuccessorCohortFreezeError("unknown successor role")
    expected_namespace = RESERVED_NAMESPACES[ROLE_NAMES.index(role)]
    if namespace != expected_namespace:
        raise SuccessorCohortFreezeError("role namespace mismatch")
    if isinstance(scene_count, bool) or not isinstance(scene_count, int) or scene_count <= 0:
        raise SuccessorCohortFreezeError("scene_count must be positive")
    if any(isinstance(value, bool) or not isinstance(value, int) for value in (scene_number_start, master_seed)):
        raise SuccessorCohortFreezeError("scene start and master seed must be integers")
    if set(targets) != {"node_count", "primary_motif", "noise_family", "query_stratum"}:
        raise SuccessorCohortFreezeError("target dimensions mismatch")
    node_targets = _counts(targets["node_count"], (5, 6, 7), scene_count, "node_count")
    motif_targets = _counts(targets["primary_motif"], PRIMARY_MOTIFS, scene_count, "primary_motif")
    noise_targets = _counts(targets["noise_family"], NOISE_FAMILIES, scene_count, "noise_family")
    query_targets = _counts(targets["query_stratum"], QUERY_STRATA, scene_count, "query_stratum")

    identifiers = tuple(f"{namespace}{index:03d}" for index in range(scene_count))
    nodes = balanced_assignment(identifiers, node_targets, master_seed, "allocation_node_count")
    motifs = balanced_assignment(identifiers, motif_targets, master_seed, "allocation_primary_motif")
    noises = balanced_assignment(identifiers, noise_targets, master_seed, "allocation_noise_family")
    queries = balanced_assignment(identifiers, query_targets, master_seed, "allocation_query_stratum")
    return tuple(
        FrozenIdentity(
            role=role,
            ordinal=index,
            study_id=study_id,
            contract_scene_id=f"scene_{scene_number_start + index:06d}",
            master_seed=master_seed,
            node_count=int(nodes[study_id]),
            assigned_primary_motif=str(motifs[study_id]),
            noise_family=str(noises[study_id]),
            query_target_stratum=str(queries[study_id]),
            story_template_instance_id=f"{study_id}:story-template-instance",
            component_seeds=tuple(
                (component, seed64(master_seed, study_id, component)) for component in COMPONENTS
            ),
        )
        for index, study_id in enumerate(identifiers)
    )


def validate_identity_records(records: Sequence[Mapping[str, Any]]) -> None:
    if len(records) != 840:
        raise SuccessorCohortFreezeError("exact split must contain 840 identity records")
    study_ids: set[str] = set()
    scene_ids: set[str] = set()
    templates: set[str] = set()
    seeds: set[int] = set()
    role_counts = {role: 0 for role in ROLE_NAMES}
    for record in records:
        if record.get("schema_version") != IDENTITY_SCHEMA or record.get("scene_materialized") is not False:
            raise SuccessorCohortFreezeError("identity is not an unmaterialized plan record")
        claimed = record.get("identity_sha256")
        unhashed = {key: value for key, value in record.items() if key != "identity_sha256"}
        if claimed != content_sha256(unhashed):
            raise SuccessorCohortFreezeError("identity hash mismatch")
        role = record.get("role")
        if role not in role_counts:
            raise SuccessorCohortFreezeError("identity role mismatch")
        role_counts[role] += 1
        for value, registry, label in (
            (record.get("study_id"), study_ids, "study ID"),
            (record.get("contract_scene_id"), scene_ids, "scene ID"),
            (record.get("story_template_instance_id"), templates, "story instance"),
        ):
            if not isinstance(value, str) or value in registry:
                raise SuccessorCohortFreezeError(f"duplicate or invalid {label}")
            registry.add(value)
        component_seeds = record.get("component_seeds")
        if not isinstance(component_seeds, Mapping) or set(component_seeds) != set(COMPONENTS):
            raise SuccessorCohortFreezeError("component seed ledger mismatch")
        for value in component_seeds.values():
            if isinstance(value, bool) or not isinstance(value, int) or value in seeds:
                raise SuccessorCohortFreezeError("component seeds must be globally unique integers")
            seeds.add(value)
    if role_counts != {
        "method_development": 40,
        "semantic_calibration": 400,
        "threshold_validation": 400,
    }:
        raise SuccessorCohortFreezeError("role counts mismatch")


def build_exact_split(records: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    validate_identity_records(records)
    roles: dict[str, Any] = {}
    for role in ROLE_NAMES:
        subset = [record for record in records if record["role"] == role]
        roles[role] = {
            "scene_count": len(subset),
            "first_study_id": subset[0]["study_id"],
            "last_study_id": subset[-1]["study_id"],
            "first_contract_scene_id": subset[0]["contract_scene_id"],
            "last_contract_scene_id": subset[-1]["contract_scene_id"],
            "identity_manifest_sha256": content_sha256(subset),
            "scene_artifacts_materialized": 0,
        }
    payload: dict[str, Any] = {
        "schema_version": SPLIT_SCHEMA,
        "status": "exact_identities_frozen_scenes_unmaterialized",
        "total_identity_records": len(records),
        "roles": roles,
        "split_unit": "scene",
        "identity_overlap_count": 0,
        "component_seed_collision_count": 0,
        "story_template_instance_reuse_count": 0,
        "scene_artifacts_materialized": 0,
        "observations_generated": 0,
        "stories_generated": 0,
        "oracle_graphs_generated": 0,
        "existing_final_holdout": {"scenes": 80, "status": "sealed", "accessed": False},
    }
    payload["split_sha256"] = content_sha256(payload)
    return payload


def materialize_scene(*args: object, **kwargs: object) -> None:
    del args, kwargs
    raise CohortMaterializationForbidden(
        "this checkpoint freezes identities only; scene materialization requires separate authorization"
    )
