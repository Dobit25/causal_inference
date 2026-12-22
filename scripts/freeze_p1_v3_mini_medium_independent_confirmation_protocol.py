"""Freeze twenty fresh SCM identities and exact public stories without live work."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Mapping

import numpy as np
import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.graph_contract import canonical_json_bytes, sha256_hex  # noqa: E402
from fourgraph.p1_generation import scene_scm_record, seed64  # noqa: E402
from fourgraph.p1_stories import build_story_bundle, public_builder_view, validate_story_bundle  # noqa: E402
from fourgraph.p1_validation_generation import generate_validation_blueprints  # noqa: E402
from fourgraph.semantic_sentence_id_contract import number_story  # noqa: E402


CONFIG = ROOT / "configs/p1_v3_mini_medium_independent_confirmation_protocol.yaml"
SCRIPT = Path(__file__).resolve()
CANONICAL_ID = re.compile(r"\bX[0-9]{3}\b")


def canonical_line(value: Any) -> bytes:
    return canonical_json_bytes(value) + b"\n"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def dependency(relative: str) -> dict[str, Any]:
    path = ROOT / relative
    if not path.is_file():
        raise RuntimeError(f"missing dependency: {relative}")
    return {"path": relative, "bytes": path.stat().st_size, "sha256": digest(path)}


def story_config(cfg: Mapping[str, Any]) -> dict[str, Any]:
    stories = cfg["semantic_stories"]
    return {
        "randomness": {"master_seed": cfg["randomness"]["master_seed"]},
        "aliases": {"lexicon": stories["aliases"]["lexicon"]},
        "stories": {
            "directional_template": stories["directional_template"],
            "symmetric_template": stories["symmetric_template"],
        },
    }


def assert_config(cfg: dict[str, Any]) -> None:
    if cfg["status"] != "offline_protocol_freeze_authorized":
        raise RuntimeError("independent-confirmation freeze not authorized")
    if np.__version__ != str(cfg["randomness"]["numpy_version"]):
        raise RuntimeError(f"NumPy drift: {np.__version__}")
    parent = ROOT / cfg["parent"]["pilot_checkpoint"]
    if digest(parent) != cfg["parent"]["pilot_checkpoint_sha256"]:
        raise RuntimeError("pilot checkpoint hash drift")
    parent_data = json.loads(parent.read_text(encoding="utf-8"))
    if parent_data["status"] != "FROZEN_COMPLETE":
        raise RuntimeError("pilot checkpoint is not frozen")
    roles = parent_data["frozen_roles"]
    if roles["primary_semantic_candidate"] != "mini_medium" or roles["cost_sensitive_comparator"] != "nano_medium":
        raise RuntimeError("frozen semantic roles drift")
    boundary = cfg["execution_boundary"]
    forbidden = (
        boundary["api_calls"], boundary["provider_sdk_imports"], boundary["observations_materialized"],
        boundary["single_boss_fits"], boundary["bootstrap_boss_fits"], boundary["semantic_calls"],
        boundary["oracle_scoring_access"], boundary["existing_p1_holdout_access"],
        boundary["live_execution_authorized"],
    )
    if any(forbidden):
        raise RuntimeError("offline boundary drift")
    if cfg["models"]["primary"]["snapshot"] != "gpt-5.4-mini-2026-03-17":
        raise RuntimeError("primary model drift")
    if cfg["models"]["primary"]["reasoning_effort"] != "medium":
        raise RuntimeError("primary reasoning effort drift")
    if cfg["models"]["optional_comparator"]["snapshot"] != "gpt-5.4-nano-2026-03-17":
        raise RuntimeError("comparator model drift")
    if cfg["confirmation_gates"]["no_threshold_selection_on_confirmation_scenes"] is not True:
        raise RuntimeError("confirmation threshold-tuning guard drift")
    if sum(cfg["graph_generation"]["node_count_allocation"].values()) != 20:
        raise RuntimeError("node allocation drift")
    if sum(cfg["graph_generation"]["primary_motif_allocation"].values()) != 20:
        raise RuntimeError("motif allocation drift")
    if sum(cfg["scm"]["noise_family_allocation"].values()) != 20:
        raise RuntimeError("noise allocation drift")
    if sum(cfg["query_strata"]["allocation"].values()) != 20:
        raise RuntimeError("query-stratum allocation drift")
    if len(cfg["dependencies"]) != len(set(cfg["dependencies"])):
        raise RuntimeError("duplicate dependency")
    for relative in cfg["dependencies"]:
        dependency(relative)


def generator_view(cfg: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "identifiers": cfg["identifiers"],
        "randomness": cfg["randomness"],
        "graph_generation": cfg["graph_generation"],
        "scm": {"noise_family_allocation": cfg["scm"]["noise_family_allocation"]},
        "tasks": {"query_stratum_allocation": cfg["query_strata"]["allocation"]},
    }


def report(audit: Mapping[str, Any]) -> bytes:
    counts = audit["counts"]
    lines = [
        "# P1-v3 — Mini-medium independent-confirmation protocol freeze", "",
        "Protocol này khóa trước một cohort xác nhận độc lập gồm 20 fresh synthetic SCMs. Cohort không trùng sáu pilot scenes, T18 P1S hoặc T21-v3C P1V.", "",
        f"- Exact scenes: {counts['scenes']}/20 (`P1IC000–P1IC019`, `scene_130000–scene_130019`).",
        f"- Exact public stories: {counts['stories']}/60 (full/partial/ambiguous).",
        f"- SCM commitments và seed records: {counts['scm_commitments']}/20; Oracle graph không được ghi vào versioned artifacts.",
        "- Primary semantic candidate: `gpt-5.4-mini-2026-03-17`, reasoning `medium`.",
        "- Optional cost comparator: `gpt-5.4-nano-2026-03-17`, reasoning `medium`.",
        "- Prompt, sentence-ID schema, validators và six-vote aggregation được giữ nguyên từ pilot.", "",
        "## Evidence boundary", "",
        "Generator dùng SCM truth trong bộ nhớ chỉ để tạo deterministic story và hash commitment. Không Oracle edge nào nằm trong public/versioned story artifacts; không chấm điểm, chọn threshold hoặc xem kết quả Oracle trước khi toàn bộ responses đã được hash-freeze và có checkpoint unseal riêng.", "",
        "Checkpoint này không gọi API, không materialize observations, không chạy Single-BOSS/Bootstrap-BOSS và không truy cập P1 holdout. Live execution vẫn bị khóa.", "",
    ]
    return "\n".join(lines).encode("utf-8")


def build() -> dict[Path, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    assert_config(cfg)
    blueprints, solver_agreements = generate_validation_blueprints(generator_view(cfg))
    expected_ids = [f"P1IC{index:03d}" for index in range(20)]
    expected_scene_ids = [f"scene_{130000 + index:06d}" for index in range(20)]
    if [scene.study_id for scene in blueprints] != expected_ids:
        raise RuntimeError("exact independent study IDs drift")
    if [scene.contract_scene_id for scene in blueprints] != expected_scene_ids:
        raise RuntimeError("exact independent scene IDs drift")
    if solver_agreements != 100:
        raise RuntimeError("production/reference task solver disagreement")
    if set(expected_ids) & set(cfg["parent"]["pilot_scenes_forbidden"]):
        raise RuntimeError("pilot-scene overlap")

    s_cfg = story_config(cfg)
    scene_rows: list[dict[str, Any]] = []
    story_rows: list[dict[str, Any]] = []
    seals: list[dict[str, Any]] = []
    directional_counts: Counter[str] = Counter()
    all_component_seeds: set[int] = set()
    for scene in blueprints:
        scm = scene_scm_record(scene)
        scm_bytes = canonical_json_bytes(scm)
        bundle = build_story_bundle(scm, s_cfg)
        story_counts = validate_story_bundle(bundle, s_cfg)
        directional_counts.update(story_counts)
        component_seeds = dict(scene.component_seeds)
        for component in ("semantic_aliases", "semantic_partial_edges", "semantic_clause_order", "bootstrap_boss", "cluster_bootstrap_analysis"):
            component_seeds[component] = seed64(int(cfg["randomness"]["master_seed"]), scene.study_id, component)
        if set(component_seeds.values()) & all_component_seeds:
            raise RuntimeError("component-seed collision")
        all_component_seeds.update(component_seeds.values())
        alias_payload = canonical_json_bytes({"mapping": list(bundle.alias_map)})
        truth_payload = canonical_json_bytes(bundle.truth_record)
        oracle_payload = canonical_json_bytes({"oracle_dag": scm["oracle_dag"], "oracle_cpdag": scm["oracle_cpdag"]})
        scene_rows.append({
            "schema_version": "fourgraph.p1_v3_independent_confirmation_scene.v1",
            "study_id": scene.study_id,
            "scene_id": scene.contract_scene_id,
            "role": cfg["identifiers"]["role"],
            "master_seed": cfg["randomness"]["master_seed"],
            "component_seeds": dict(sorted(component_seeds.items())),
            "node_count": scene.node_count,
            "assigned_primary_motif": scene.assigned_primary_motif,
            "noise_family": scene.noise_family,
            "query_target_stratum": scene.query_target_stratum,
            "generation_attempt": scene.generation_attempt,
            "scm_commitment_sha256": sha256_hex(scm_bytes),
            "alias_map_commitment_sha256": sha256_hex(alias_payload),
            "story_truth_commitment_sha256": sha256_hex(truth_payload),
            "oracle_commitment_sha256": sha256_hex(oracle_payload),
            "oracle_edges_persisted": False,
            "observations_materialized": False,
        })
        for record in bundle.public_records:
            story = public_builder_view(record)["story"]
            if CANONICAL_ID.search(story):
                raise RuntimeError("canonical ID leaked into public story")
            sentences = [item.__dict__ for item in number_story(story)]
            story_rows.append({
                "schema_version": "fourgraph.p1_v3_independent_confirmation_story.v1",
                "artifact_id": record["artifact_id"],
                "study_id": scene.study_id,
                "scene_id": scene.contract_scene_id,
                "story_variant": record["evidence_variant"],
                "story": story,
                "numbered_sentences": sentences,
                "story_sha256": sha256_hex(story.encode("utf-8")),
                "public_model_input": True,
                "oracle_edges_in_record": False,
            })
        seals.append({
            "study_id": scene.study_id,
            "scene_id": scene.contract_scene_id,
            "scm_commitment_sha256": sha256_hex(scm_bytes),
            "oracle_commitment_sha256": sha256_hex(oracle_payload),
            "story_truth_commitment_sha256": sha256_hex(truth_payload),
            "oracle_materialized_to_disk": False,
            "unseal_state": "SEALED_UNTIL_ALL_AUTHORIZED_RESPONSES_FROZEN",
        })

    scene_rows.sort(key=lambda row: row["study_id"])
    variant_order = {"full": 0, "partial": 1, "ambiguous": 2}
    story_rows.sort(key=lambda row: (row["study_id"], variant_order[row["story_variant"]]))
    seals.sort(key=lambda row: row["study_id"])
    if len(scene_rows) != 20 or len(story_rows) != 60 or len(seals) != 20:
        raise RuntimeError("independent-confirmation artifact cardinality drift")
    scenes_body = b"".join(canonical_line(row) for row in scene_rows)
    stories_body = b"".join(canonical_line(row) for row in story_rows)
    seal = {
        "schema_version": "fourgraph.p1_v3_independent_confirmation_oracle_seal.v1",
        "status": "SEALED",
        "scenes": seals,
        "oracle_graphs_persisted": False,
        "oracle_scoring_accessed": False,
        "unseal_requirements": cfg["oracle_embargo"]["unseal_requires"],
    }
    seal_body = canonical_line(seal)
    deps = [dependency(path) for path in cfg["dependencies"]]
    deps.append(dependency(SCRIPT.relative_to(ROOT).as_posix()))
    deps.sort(key=lambda row: row["path"])
    manifest = {
        "schema_version": "fourgraph.p1_v3_mini_medium_independent_confirmation_protocol_freeze.v1",
        "task": cfg["task"],
        "status": "FROZEN_OFFLINE",
        "exact_cohort": {
            "role": cfg["identifiers"]["role"],
            "study_ids": expected_ids,
            "scene_ids": expected_scene_ids,
            "master_seed": cfg["randomness"]["master_seed"],
            "scene_count": 20,
            "story_count": 60,
        },
        "frozen_roles": {
            "primary_semantic_candidate": "mini_medium",
            "cost_sensitive_comparator": "nano_medium",
        },
        "semantic_contract": cfg["semantic_contract"],
        "models": cfg["models"],
        "confirmation_gates": cfg["confirmation_gates"],
        "statistical_analysis": cfg["statistical_analysis"],
        "statistical_pair_pool": cfg["statistical_pair_pool"],
        "oracle_embargo": cfg["oracle_embargo"],
        "artifact_hashes": {
            "scenes": hashlib.sha256(scenes_body).hexdigest().upper(),
            "stories": hashlib.sha256(stories_body).hexdigest().upper(),
            "oracle_seal": hashlib.sha256(seal_body).hexdigest().upper(),
        },
        "dependencies": deps,
        "evidence_boundary": cfg["execution_boundary"],
        "config_sha256": digest(CONFIG),
    }
    manifest_body = canonical_line(manifest)
    audit = {
        "schema_version": "fourgraph.p1_v3_mini_medium_independent_confirmation_protocol_audit.v1",
        "task": cfg["task"],
        "status": "PASS_OFFLINE_PROTOCOL_FREEZE",
        "counts": {
            "scenes": len(scene_rows),
            "stories": len(story_rows),
            "scm_commitments": len(seals),
            "component_seeds": len(all_component_seeds),
            "task_solver_agreements_used_for_generation_acceptance": solver_agreements,
            "directional_claims_by_variant": dict(sorted(directional_counts.items())),
        },
        "checks": {
            "fresh_namespace_and_scene_range": True,
            "no_overlap_with_six_pilot_scenes": True,
            "exact_ids_seeds_and_story_text_frozen": True,
            "public_stories_contain_no_canonical_ids": True,
            "oracle_graphs_absent_from_versioned_artifacts": True,
            "oracle_scoring_not_accessed": True,
            "prompt_schema_validators_and_six_vote_rules_unchanged": True,
            "mini_medium_primary": True,
            "nano_medium_optional_cost_comparator": True,
            "no_threshold_tuning_on_confirmation_scenes": True,
            "live_execution_authorized": False,
        },
        "hashes": {
            "scenes": hashlib.sha256(scenes_body).hexdigest().upper(),
            "stories": hashlib.sha256(stories_body).hexdigest().upper(),
            "oracle_seal": hashlib.sha256(seal_body).hexdigest().upper(),
            "protocol_freeze": hashlib.sha256(manifest_body).hexdigest().upper(),
        },
        "api_calls": 0,
        "single_boss_fits": 0,
        "bootstrap_boss_fits": 0,
        "observations_materialized": 0,
        "holdout_accessed": False,
        "next_action": cfg["execution_boundary"]["next_action"],
    }
    audit_body = canonical_line(audit)
    outputs = cfg["artifacts"]
    return {
        ROOT / outputs["scenes"]: scenes_body,
        ROOT / outputs["stories"]: stories_body,
        ROOT / outputs["oracle_seal"]: seal_body,
        ROOT / outputs["protocol_freeze"]: manifest_body,
        ROOT / outputs["audit"]: audit_body,
        ROOT / outputs["report"]: report(audit),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generated = build()
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("independent-confirmation protocol reproduces byte-for-byte; API calls=0")
    else:
        for path, body in generated.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
        cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
        audit_path = ROOT / cfg["artifacts"]["audit"]
        print(json.dumps(json.loads(audit_path.read_text(encoding="utf-8")), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
