"""Materialize and freeze independent-confirmation statistical parents offline.

The command performs no provider import or API call.  The first run may execute
the registered BOSS fits; ``--check`` only replays versioned artifacts from the
append-only statistical cache and verifies them byte for byte.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any, Mapping

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.bootstrap_boss import (  # noqa: E402
    ADJACENCY_GRID,
    DIRECTION_GRID,
    BootstrapBossContractError,
    BootstrapGraphRun,
    aggregate_bootstrap_graphs,
    build_stability_parent,
    iter_bootstrap_indices,
    standardize_bootstrap_sample,
)
from fourgraph.causalds_scd import CandidateSpec, SceneData, TetradBackend  # noqa: E402
from fourgraph.graph_contract import canonical_json_bytes, sha256_hex  # noqa: E402
from fourgraph.p1_generation import sample_observations, scene_scm_record, standardize  # noqa: E402
from fourgraph.p1_stories import build_story_bundle, public_builder_view, validate_story_bundle  # noqa: E402
from fourgraph.p1_validation_generation import generate_validation_blueprints  # noqa: E402
from fourgraph.partial_graph import PartialGraph, validate_cpdag  # noqa: E402
from fourgraph.semantic_pair_contract_v2 import StablePair  # noqa: E402
from fourgraph.semantic_sentence_id_contract import (  # noqa: E402
    PROMPT_IDS,
    number_story,
    render_sentence_id_prompt,
)


CONFIG = ROOT / "configs/p1_v3_mini_medium_independent_confirmation_statistical_parent_preflight.yaml"
PROTOCOL_CONFIG = ROOT / "configs/p1_v3_mini_medium_independent_confirmation_protocol.yaml"
SCRIPT = Path(__file__).resolve()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def canonical_line(value: Any) -> bytes:
    return canonical_json_bytes(value) + b"\n"


def jsonl_bytes(rows: list[dict[str, Any]]) -> bytes:
    return b"".join(canonical_line(row) for row in rows)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def append_jsonl(path: Path, row: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("ab") as handle:
        handle.write(canonical_line(dict(row)))


def dependency(relative: str) -> dict[str, Any]:
    path = ROOT / relative
    if not path.is_file():
        raise RuntimeError(f"missing dependency: {relative}")
    return {"path": relative, "bytes": path.stat().st_size, "sha256": digest(path)}


def generator_view(cfg: Mapping[str, Any]) -> dict[str, Any]:
    parent = yaml.safe_load(PROTOCOL_CONFIG.read_text(encoding="utf-8"))
    return {
        "identifiers": parent["identifiers"],
        "randomness": parent["randomness"],
        "graph_generation": parent["graph_generation"],
        "scm": {"noise_family_allocation": parent["scm"]["noise_family_allocation"]},
        "tasks": {"query_stratum_allocation": parent["query_strata"]["allocation"]},
    }


def story_config() -> dict[str, Any]:
    parent = yaml.safe_load(PROTOCOL_CONFIG.read_text(encoding="utf-8"))
    stories = parent["semantic_stories"]
    return {
        "randomness": {"master_seed": parent["randomness"]["master_seed"]},
        "aliases": {"lexicon": stories["aliases"]["lexicon"]},
        "stories": {
            "directional_template": stories["directional_template"],
            "symmetric_template": stories["symmetric_template"],
        },
    }


def validate_config(cfg: dict[str, Any]) -> None:
    if cfg["status"] != "offline_statistical_parent_preflight_authorized":
        raise RuntimeError("statistical-parent preflight is not authorized")
    for key in ("protocol_freeze", "scenes", "stories"):
        if digest(ROOT / cfg["parent"][key]) != cfg["parent"][f"{key}_sha256"]:
            raise RuntimeError(f"parent {key} drift")
    env = cfg["statistical_parent"]
    if digest(ROOT / env["environment_snapshot"]) != env["environment_snapshot_sha256"]:
        raise RuntimeError("environment snapshot drift")
    if tuple(map(float, env["threshold_grid"]["adjacency_stability"])) != ADJACENCY_GRID:
        raise RuntimeError("adjacency threshold grid drift")
    if tuple(map(float, env["threshold_grid"]["direction_stability"])) != DIRECTION_GRID:
        raise RuntimeError("direction threshold grid drift")
    if env["bootstrap"]["repetitions"] != 200 or env["bootstrap"]["sample_size"] != 2000:
        raise RuntimeError("Bootstrap-BOSS workload drift")
    boundary = cfg["execution_boundary"]
    if boundary["api_calls"] or boundary["provider_sdk_imports"] or boundary["semantic_responses"]:
        raise RuntimeError("offline API boundary drift")
    if boundary["oracle_pair_selection"] or boundary["oracle_graph_scoring"] \
            or boundary["existing_p1_holdout_access"] or boundary["live_semantic_execution_authorized"]:
        raise RuntimeError("evidence boundary drift")
    future = cfg["future_semantic_inputs"]
    if digest(ROOT / future["prompt"]) != future["prompt_sha256"]:
        raise RuntimeError("prompt drift")
    if digest(ROOT / future["response_schema"]) != future["response_schema_sha256"]:
        raise RuntimeError("response schema drift")


def load_frozen_rows(cfg: Mapping[str, Any]) -> tuple[dict[str, Any], dict[tuple[str, str], Any]]:
    scenes = {row["study_id"]: row for row in read_jsonl(ROOT / cfg["parent"]["scenes"])}
    stories = {(row["study_id"], row["story_variant"]): row for row in read_jsonl(ROOT / cfg["parent"]["stories"])}
    if list(scenes) != cfg["cohort"]["study_ids"] or len(stories) != 60:
        raise RuntimeError("frozen cohort cardinality/order drift")
    return scenes, stories


def regenerate(cfg: Mapping[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    scenes, stories = load_frozen_rows(cfg)
    blueprints, agreements = generate_validation_blueprints(generator_view(cfg))
    if agreements != 100:
        raise RuntimeError("generator solver agreement drift")
    by_id, bundles = {}, {}
    s_cfg = story_config()
    for blueprint in blueprints:
        frozen = scenes[blueprint.study_id]
        scm_hash = sha256_hex(canonical_json_bytes(scene_scm_record(blueprint)))
        if blueprint.contract_scene_id != frozen["scene_id"] or scm_hash != frozen["scm_commitment_sha256"]:
            raise RuntimeError(f"SCM commitment drift: {blueprint.study_id}")
        bundle = build_story_bundle(scene_scm_record(blueprint), s_cfg)
        validate_story_bundle(bundle, s_cfg)
        for record in bundle.public_records:
            key = (blueprint.study_id, record["evidence_variant"])
            story = public_builder_view(record)["story"]
            if story != stories[key]["story"] or sha256_hex(story.encode("utf-8")) != stories[key]["story_sha256"]:
                raise RuntimeError(f"story drift: {key}")
        by_id[blueprint.study_id] = blueprint
        bundles[blueprint.study_id] = bundle
    if list(by_id) != cfg["cohort"]["study_ids"]:
        raise RuntimeError("regenerated scene order drift")
    return by_id, bundles


def materialize_observations(cfg: Mapping[str, Any], blueprints: Mapping[str, Any], *, check: bool) -> tuple[dict[str, np.ndarray], dict[str, str]]:
    matrices, hashes = {}, {}
    root = ROOT / cfg["artifacts"]["observations"]
    for study_id, blueprint in blueprints.items():
        path = root / study_id / "observations.npy"
        expected = sample_observations(blueprint, int(cfg["cohort"]["master_seed"]), 2000)
        if check:
            if not path.is_file():
                raise RuntimeError(f"missing frozen observations: {study_id}")
            matrix = np.load(path, allow_pickle=False)
            if not np.array_equal(matrix, expected):
                raise RuntimeError(f"observation replay drift: {study_id}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.exists():
                matrix = np.load(path, allow_pickle=False)
                if not np.array_equal(matrix, expected):
                    raise RuntimeError(f"existing observations conflict: {study_id}")
            else:
                np.save(path, expected, allow_pickle=False)
                matrix = expected
        if matrix.shape != (2000, blueprint.node_count) or not np.isfinite(matrix).all():
            raise RuntimeError(f"invalid observation matrix: {study_id}")
        matrices[study_id] = matrix
        hashes[study_id] = sha256_hex(matrix.astype("<f8", copy=False).tobytes())
    return matrices, hashes


def backend(cfg: Mapping[str, Any]) -> tuple[TetradBackend, CandidateSpec]:
    snapshot = json.loads((ROOT / cfg["statistical_parent"]["environment_snapshot"]).read_text(encoding="utf-8"))
    jvm = Path(snapshot["java"]["jvm_path"])
    os.environ["JAVA_HOME"] = str(jvm.parents[3])
    return (
        TetradBackend(ROOT / snapshot["tetrad"]["jar"], snapshot["tetrad"]["sha256"]),
        CandidateSpec(
            "boss_basis_bic__independent_confirmation",
            "boss_basis_bic",
            True,
            {"penalty_discount": 1.0, "truncation_limit": 3},
        ),
    )


def run_or_load_fits(cfg: Mapping[str, Any], blueprints: Mapping[str, Any], matrices: Mapping[str, np.ndarray], *, check: bool) -> dict[tuple[str, str, int], dict[str, Any]]:
    path = ROOT / cfg["artifacts"]["statistical_cache"]
    cached = read_jsonl(path)
    by_key = {(row["study_id"], row["kind"], int(row["repetition"])): row for row in cached}
    if len(by_key) != len(cached):
        raise RuntimeError("duplicate statistical cache key")
    expected_keys = {
        (study_id, kind, repetition)
        for study_id in blueprints
        for kind, repetitions in (("single", (-1,)), ("bootstrap", tuple(range(200))))
        for repetition in repetitions
    }
    if check:
        if set(by_key) != expected_keys:
            raise RuntimeError(f"statistical cache mismatch: {len(by_key)}/{len(expected_keys)}")
        return by_key
    tetrad, spec = backend(cfg)
    for scene_number, (study_id, blueprint) in enumerate(blueprints.items(), 1):
        nodes = blueprint.dag.nodes
        tasks = [("single", -1, standardize(matrices[study_id]))]
        tasks.extend(
            ("bootstrap", repetition, standardize_bootstrap_sample(matrices[study_id], indices))
            for repetition, indices in iter_bootstrap_indices(blueprint.contract_scene_id, repetitions=200)
        )
        for kind, repetition, matrix in tasks:
            key = (study_id, kind, repetition)
            if key in by_key:
                continue
            data = SceneData(blueprint.contract_scene_id, nodes, tuple(False for _ in nodes), matrix)
            started = time.perf_counter()
            graph, fit_seconds = tetrad.run(tetrad.to_java_dataset(data), spec)
            validate_cpdag(graph)
            row = {
                "schema_version": "fourgraph.p1_v3_independent_confirmation_statistical_fit.v1",
                "study_id": study_id,
                "scene_id": blueprint.contract_scene_id,
                "kind": kind,
                "repetition": repetition,
                "fit_seconds": fit_seconds,
                "outer_seconds": time.perf_counter() - started,
                "graph": graph.to_dict(),
            }
            append_jsonl(path, row)
            by_key[key] = row
        print(f"statistical parent progress: {scene_number}/20 scenes; cached fits={len(by_key)}/4020", flush=True)
    if set(by_key) != expected_keys:
        raise RuntimeError("statistical execution did not produce exact workload")
    return by_key


def stable_pairs(edges: set[tuple[str, str]], aliases: Mapping[str, str]) -> tuple[StablePair, ...]:
    return tuple(
        StablePair(f"pair_{index:03d}", aliases[left], aliases[right], left, right)
        for index, (left, right) in enumerate(sorted(edges), 1)
    )


def derive_artifacts(cfg: Mapping[str, Any], blueprints: Mapping[str, Any], bundles: Mapping[str, Any], observations_sha: Mapping[str, str], fits: Mapping[tuple[str, str, int], Mapping[str, Any]]) -> dict[Path, bytes]:
    aggregates, parents, pools, inputs = [], [], [], []
    config_sha = digest(CONFIG)
    seed_sha = cfg["parent"]["scenes_sha256"]
    valid_counts: Counter[str] = Counter()
    pair_total = 0
    for study_id, blueprint in blueprints.items():
        single = PartialGraph.build(**fits[(study_id, "single", -1)]["graph"])
        validate_cpdag(single)
        runs = [
            BootstrapGraphRun(repetition, PartialGraph.build(**fits[(study_id, "bootstrap", repetition)]["graph"]))
            for repetition in range(200)
        ]
        aggregate = aggregate_bootstrap_graphs(blueprint.contract_scene_id, blueprint.dag.nodes, runs)
        aggregates.append({"study_id": study_id, "aggregate": aggregate})
        valid_graphs: list[PartialGraph] = []
        for tau_adj in ADJACENCY_GRID:
            for tau_dir in DIRECTION_GRID:
                candidate_id = f"adj_{int(tau_adj*100):03d}_dir_{int(tau_dir*100):03d}"
                try:
                    parent = build_stability_parent(
                        aggregate,
                        tau_adjacency=tau_adj,
                        tau_direction=tau_dir,
                        config_sha256=config_sha,
                        observations_sha256=observations_sha[study_id],
                        seed_manifest_sha256=seed_sha,
                    )
                    graph = PartialGraph.build(**parent["parent_graph"])
                    validate_cpdag(graph)
                    valid, error = True, None
                    valid_graphs.append(graph)
                    valid_counts[candidate_id] += 1
                except (BootstrapBossContractError, ValueError) as exc:
                    parent, valid, error = None, False, type(exc).__name__
                parents.append({
                    "schema_version": "fourgraph.p1_v3_independent_confirmation_candidate_parent.v1",
                    "study_id": study_id,
                    "scene_id": blueprint.contract_scene_id,
                    "candidate_id": candidate_id,
                    "tau_adjacency": tau_adj,
                    "tau_direction": tau_dir,
                    "valid_completed_pdag": valid,
                    "failure_type": error,
                    "parent": parent,
                })
        union = set(single.undirected)
        for graph in valid_graphs:
            union.update(graph.undirected)
        alias_map = dict(bundles[study_id].alias_map)
        pair_objects = stable_pairs(union, alias_map) if union else ()
        pair_total += len(pair_objects)
        pools.append({
            "schema_version": "fourgraph.p1_v3_independent_confirmation_pair_pool.v1",
            "study_id": study_id,
            "scene_id": blueprint.contract_scene_id,
            "single_boss": single.to_dict(),
            "valid_bootstrap_candidates": len(valid_graphs),
            "invalid_bootstrap_candidates": 15 - len(valid_graphs),
            "pair_count": len(pair_objects),
            "pairs": [
                {"pair_id": pair.pair_id, "node_a_id": pair.node_a_id, "node_b_id": pair.node_b_id,
                 "node_a_alias": pair.node_a_alias, "node_b_alias": pair.node_b_alias}
                for pair in pair_objects
            ],
            "oracle_used_for_selection": False,
        })
        if not pair_objects:
            continue
        public = {row["evidence_variant"]: public_builder_view(row)["story"] for row in bundles[study_id].public_records}
        for variant in cfg["future_semantic_inputs"]["story_variants"]:
            story = public[variant]
            numbered = [item.__dict__ for item in number_story(story)]
            for prompt_id in PROMPT_IDS:
                prompt = render_sentence_id_prompt(prompt_id=prompt_id, story=story, pairs=pair_objects)
                inputs.append({
                    "schema_version": "fourgraph.p1_v3_independent_confirmation_semantic_input.v1",
                    "call_id": f"{study_id}:{variant}:{prompt_id}",
                    "study_id": study_id,
                    "scene_id": blueprint.contract_scene_id,
                    "story_variant": variant,
                    "prompt_variant": prompt_id,
                    "story": story,
                    "story_sha256": sha256_hex(story.encode("utf-8")),
                    "numbered_sentences": numbered,
                    "pairs": [pair.__dict__ for pair in pair_objects],
                    "prompt": prompt,
                    "prompt_sha256": sha256_hex(prompt.encode("utf-8")),
                    "oracle_fields_present": False,
                })
    aggregates.sort(key=lambda row: row["study_id"])
    parents.sort(key=lambda row: (row["study_id"], row["candidate_id"]))
    pools.sort(key=lambda row: row["study_id"])
    inputs.sort(key=lambda row: (row["study_id"], ("full", "partial", "ambiguous").index(row["story_variant"]), PROMPT_IDS.index(row["prompt_variant"])))
    smoke_pattern = {
        "P1": ("full", "partial"), "P2": ("ambiguous", "full"),
        "P3": ("partial", "ambiguous"), "P4": ("full", "partial"),
        "P5": ("ambiguous", "full"), "P6": ("partial", "ambiguous"),
    }
    smoke = []
    for prompt_id, variants in smoke_pattern.items():
        for variant in variants:
            eligible = [row for row in inputs if row["prompt_variant"] == prompt_id and row["story_variant"] == variant]
            chosen = min(eligible, key=lambda row: hashlib.sha256(row["call_id"].encode()).hexdigest())
            smoke.append({"call_id": chosen["call_id"], "study_id": chosen["study_id"], "story_variant": variant,
                          "prompt_variant": prompt_id, "prompt_sha256": chosen["prompt_sha256"]})
    smoke.sort(key=lambda row: row["call_id"])
    aggregate_body, parent_body = jsonl_bytes(aggregates), jsonl_bytes(parents)
    pool_body, input_body, smoke_body = jsonl_bytes(pools), jsonl_bytes(inputs), jsonl_bytes(smoke)
    primary = cfg["planning_rate_from_frozen_pilot"]["primary_mini_medium"]
    comparator = cfg["planning_rate_from_frozen_pilot"]["optional_nano_medium"]
    planned_calls = len(inputs)
    estimate = lambda source, field: source[field] / source["observed_calls"] * planned_calls
    cache_path = ROOT / cfg["artifacts"]["statistical_cache"]
    fit_rows = list(fits.values())
    fit_times = [float(row["fit_seconds"]) for row in fit_rows]
    frozen_dependencies = [
        dependency(path) for path in (
            "configs/p1_v3_mini_medium_independent_confirmation_statistical_parent_preflight.yaml",
            "configs/p1_v3_mini_medium_independent_confirmation_protocol.yaml",
            "configs/p1_v3_comparison_runtime_cost_pilot_environment.json",
            "data/manifests/p1_v3_mini_medium_independent_confirmation_protocol_freeze.json",
            "data/manifests/p1_v3_mini_medium_independent_confirmation_scenes.jsonl",
            "data/manifests/p1_v3_mini_medium_independent_confirmation_stories.jsonl",
            "prompts/p1_semantic_sentence_ids_v1.md",
            "schemas/semantic_sentence_id_response_v1.schema.json",
            SCRIPT.relative_to(ROOT).as_posix(),
            "src/fourgraph/bootstrap_boss.py",
            "src/fourgraph/causalds_scd.py",
            "src/fourgraph/p1_generation.py",
            "src/fourgraph/p1_stories.py",
            "src/fourgraph/p1_validation_generation.py",
            "src/fourgraph/partial_graph.py",
            "src/fourgraph/semantic_sentence_id_contract.py",
        )
    ]
    frozen_dependencies.sort(key=lambda row: row["path"])
    freeze = {
        "schema_version": "fourgraph.p1_v3_independent_confirmation_statistical_parent_preflight_freeze.v1",
        "task": cfg["task"],
        "status": "FROZEN_OFFLINE_PREFLIGHT",
        "exact_cohort": {"study_ids": cfg["cohort"]["study_ids"], "scene_ids": cfg["cohort"]["scene_ids"],
                         "scenes": 20, "rows_per_scene": 2000},
        "statistical_workload": {"single_boss_fits": 20, "bootstrap_boss_fits": 4000,
                                 "candidate_parents": 300, "valid_candidate_parents": sum(valid_counts.values()),
                                 "invalid_candidate_parents": 300 - sum(valid_counts.values())},
        "semantic_plan": {"nonempty_scenes": sum(row["pair_count"] > 0 for row in pools),
                          "shared_pair_groups": pair_total, "exact_inputs_per_model": planned_calls,
                          "primary_model": cfg["future_semantic_inputs"]["primary_model"],
                          "comparator_enabled": False, "smoke_calls": 12},
        "planning_estimates": {
            "primary_mini_medium": {"input_tokens": estimate(primary, "observed_input_tokens"),
                                    "output_tokens": estimate(primary, "observed_output_tokens"),
                                    "reasoning_tokens": estimate(primary, "observed_reasoning_tokens"),
                                    "cost_usd": estimate(primary, "observed_cost_usd")},
            "optional_nano_medium_if_separately_enabled": {"input_tokens": estimate(comparator, "observed_input_tokens"),
                                    "output_tokens": estimate(comparator, "observed_output_tokens"),
                                    "reasoning_tokens": estimate(comparator, "observed_reasoning_tokens"),
                                    "cost_usd": estimate(comparator, "observed_cost_usd")},
        },
        "hashes": {"config": config_sha, "statistical_cache": digest(cache_path),
                   "aggregates": sha256_hex(aggregate_body), "candidate_parents": sha256_hex(parent_body),
                   "pair_pool": sha256_hex(pool_body), "semantic_inputs": sha256_hex(input_body),
                   "smoke_manifest": sha256_hex(smoke_body)},
        "frozen_dependencies": frozen_dependencies,
        "evidence_boundary": {"api_calls": 0, "semantic_responses": 0, "oracle_pair_selection": False,
                              "oracle_graph_scoring": False, "existing_p1_holdout_access": False,
                              "live_semantic_execution_authorized": False},
        "next_action": cfg["execution_boundary"]["next_action"],
    }
    freeze_body = canonical_line(freeze)
    audit = {
        "schema_version": "fourgraph.p1_v3_independent_confirmation_statistical_parent_preflight_audit.v1",
        "task": cfg["task"], "status": "PASS_OFFLINE_PREFLIGHT_FREEZE",
        "counts": {"observations": 20, "observation_rows": 40000, "single_boss_fits": 20,
                   "bootstrap_boss_fits": 4000, "statistical_fit_records": len(fits),
                   "candidate_parents": 300, "valid_candidate_parents": sum(valid_counts.values()),
                   "invalid_candidate_parents": 300 - sum(valid_counts.values()),
                   "shared_pair_groups": pair_total, "semantic_inputs_per_model": planned_calls,
                   "smoke_inputs": len(smoke)},
        "checks": {"scm_and_story_commitments_reproduced": True, "exact_20_scene_cohort": True,
                   "exact_n2000_per_scene": True, "exact_200_bootstrap_runs_per_scene": True,
                   "single_and_bootstrap_graphs_are_valid_cpdags": True,
                   "invalid_candidate_fail_no_repair": True, "pair_pool_is_oracle_blind": True,
                   "semantic_inputs_contain_no_oracle_fields": True, "no_provider_sdk_import": True,
                   "api_calls_zero": True, "semantic_live_execution_locked": True,
                   "existing_p1_holdout_not_accessed": True},
        "fit_time_seconds": {"total": sum(fit_times), "median": float(np.median(fit_times)),
                             "p95": float(np.percentile(fit_times, 95)), "maximum": max(fit_times),
                             "fits_over_60_seconds": sum(value > 60 for value in fit_times)},
        "execution_incidents": [
            {"type": "extreme_fit_latency", "study_id": row["study_id"], "kind": row["kind"],
             "repetition": row["repetition"], "fit_seconds": row["fit_seconds"],
             "handling": "retained_as_observed_no_rerun_no_result_selection"}
            for row in fit_rows if float(row["fit_seconds"]) > 60
        ],
        "valid_candidates_per_threshold": dict(sorted(valid_counts.items())),
        "artifact_hashes": {**freeze["hashes"], "preflight_freeze": sha256_hex(freeze_body)},
        "next_action": cfg["execution_boundary"]["next_action"],
    }
    audit_body = canonical_line(audit)
    report = "\n".join([
        "# P1-v3 — independent confirmation statistical-parent preflight", "",
        "Checkpoint offline đã tái sinh đúng 20 SCM commitments, materialize N=2.000 và chạy statistical parents đã đăng ký.", "",
        f"- Single-BOSS: 20/20 fits; Bootstrap-BOSS: 4.000/4.000 fits.",
        f"- Candidate parents: {sum(valid_counts.values())}/300 valid completed PDAGs; {300-sum(valid_counts.values())} fail-closed, không sửa tự động.",
        f"- Shared oracle-blind pair groups: {pair_total}; exact semantic inputs/model: {planned_calls}; smoke: 12.",
        f"- Planning-only Mini-medium cost: ${freeze['planning_estimates']['primary_mini_medium']['cost_usd']:.4f}.", "",
        f"Runtime incident được giữ nguyên: {sum(value > 60 for value in fit_times)} fit vượt 60 giây; không rerun hay chọn kết quả thay thế.", "",
        "Không semantic API call nào được thực hiện. Oracle không tham gia chọn pair, chấm graph hay chọn threshold; 80-scene holdout cũ không được truy cập.", "",
    ]).encode("utf-8")
    outputs = cfg["artifacts"]
    return {
        ROOT / outputs["aggregates"]: aggregate_body,
        ROOT / outputs["candidate_parents"]: parent_body,
        ROOT / outputs["pair_pool"]: pool_body,
        ROOT / outputs["semantic_inputs"]: input_body,
        ROOT / outputs["smoke_manifest"]: smoke_body,
        ROOT / outputs["preflight_freeze"]: freeze_body,
        ROOT / outputs["audit"]: audit_body,
        ROOT / outputs["report"]: report,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    validate_config(cfg)
    blueprints, bundles = regenerate(cfg)
    matrices, observation_hashes = materialize_observations(cfg, blueprints, check=args.check)
    fits = run_or_load_fits(cfg, blueprints, matrices, check=args.check)
    generated = derive_artifacts(cfg, blueprints, bundles, observation_hashes, fits)
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("statistical-parent preflight reproduces byte-for-byte; API calls=0")
    else:
        for path, body in generated.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
        audit = json.loads((ROOT / cfg["artifacts"]["audit"]).read_text(encoding="utf-8"))
        print(json.dumps(audit, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
