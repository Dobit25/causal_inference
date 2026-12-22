"""Live runner for the separately authorized A1/B/C engineering pilot.

Without both ``--execute`` and a later hash-pinned authorization artifact this
program is read-only and performs no generation, BOSS fit, or provider call.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from collections import deque
from itertools import combinations
from pathlib import Path
from typing import Any

import numpy as np
import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.bootstrap_boss import iter_bootstrap_indices, standardize_bootstrap_sample
from fourgraph.causalds_scd import CandidateSpec, SceneData, TetradBackend
from fourgraph.comparison_runtime_pilot import (
    build_pilot_stability_candidates,
    common_union_edges,
    deterministic_nonedge_sample,
    generate_pilot_blueprint,
    validate_pilot_plans,
)
from fourgraph.graph_contract import canonical_json_bytes, sha256_hex
from fourgraph.p1_generation import sample_observations, scene_scm_record, standardize
from fourgraph.p1_stories import build_story_bundle, public_builder_view, validate_story_bundle
from fourgraph.p1_t21 import parse_preference_response, render_preference_prompt
from fourgraph.partial_graph import PartialGraph
from fourgraph.runtime_cost_pilot import cost_usd
from fourgraph.semantic_pair_contract_v2 import StablePair
from fourgraph.semantic_pair_contract_v3 import PROMPT_IDS, render_cause_effect_prompt, validate_response_by_pair


DEFAULT_CONFIG = ROOT / "configs/p1_v3_comparison_runtime_cost_pilot_live_preflight.yaml"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def rows(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def append_row(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")


def provider_schema(value: Any) -> Any:
    if isinstance(value, dict):
        result = {key: provider_schema(item) for key, item in value.items()}
        if "const" in result and "type" not in result:
            result["type"] = "string" if isinstance(result["const"], str) else "integer"
        return result
    if isinstance(value, list):
        return [provider_schema(item) for item in value]
    return value


def validate_frozen(config_path: Path) -> tuple[dict[str, Any], tuple[Any, ...]]:
    cfg = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    for row in cfg["dependencies"]:
        target = ROOT / row["path"]
        if digest(target) != row["sha256"]:
            raise RuntimeError(f"dependency drift: {row['path']}")
    checkpoint = json.loads((ROOT / cfg["parent"]["checkpoint_manifest"]).read_text(encoding="utf-8"))
    if digest(ROOT / cfg["parent"]["checkpoint_manifest"]) != cfg["parent"]["checkpoint_manifest_sha256"]:
        raise RuntimeError("checkpoint manifest drift")
    if checkpoint["authorization"]["pilot_execution_eligible"] is not False:
        raise RuntimeError("parent checkpoint unexpectedly authorized execution")
    plans = validate_pilot_plans(cfg["pilot"]["exact_plans"])
    if [p.pilot_id for p in plans] != checkpoint["pilot_panel"]["pilot_ids"]:
        raise RuntimeError("live pilot IDs differ from registered checkpoint")
    if cfg["workload"]["semantic_logical_calls"] != 180 or cfg["workload"]["provider_attempt_ceiling"] != 200:
        raise RuntimeError("semantic workload drift")
    if cfg["workload"]["bootstrap_measured_fits"] != 270:
        raise RuntimeError("Bootstrap workload drift")
    return cfg, plans


def require_live_authorization(cfg: dict[str, Any], config_path: Path) -> dict[str, Any]:
    path = ROOT / cfg["authorization"]["artifact"]
    if not path.exists():
        raise RuntimeError("separate live authorization artifact is absent")
    record = json.loads(path.read_text(encoding="utf-8"))
    required_true = ("pilot_scene_materialization", "single_boss_execution", "bootstrap_boss_execution", "semantic_api_calls")
    if any(record.get(key) is not True for key in required_true):
        raise RuntimeError("live authorization does not enable every pilot sub-scope")
    required_false = ("materialize_840_successor_scenes", "access_existing_80_holdout", "scientific_threshold_selection")
    if any(record.get(key) is not False for key in required_false):
        raise RuntimeError("live authorization expands beyond engineering pilot")
    if record.get("preflight_audit_sha256") != digest(ROOT / cfg["outputs"]["preflight_audit"]):
        raise RuntimeError("authorization does not pin current preflight")
    if record.get("config_sha256") != digest(config_path):
        raise RuntimeError("authorization does not pin current config")
    if record.get("semantic_logical_call_ceiling") != 180 or record.get("provider_attempt_ceiling") != 200:
        raise RuntimeError("authorization workload ceiling mismatch")
    return record


def build_blueprints(cfg: dict[str, Any], plans: tuple[Any, ...]) -> dict[str, Any]:
    return {
        plan.pilot_id: generate_pilot_blueprint(
            plan,
            master_seed=cfg["pilot"]["master_seed"],
            edge_count_ranges={int(key): value for key, value in cfg["pilot"]["edge_count_ranges"].items()},
        )[0]
        for plan in plans
    }


def materialize(cfg: dict[str, Any], blueprints: dict[str, Any]) -> tuple[dict[str, np.ndarray], dict[str, Any], list[dict[str, Any]]]:
    root = ROOT / cfg["outputs"]["raw_root"] / "scenes"
    story_cfg = yaml.safe_load((ROOT / cfg["pilot"]["story_config"]).read_text(encoding="utf-8"))
    values, bundles, metrics = {}, {}, []
    for pilot_id, blueprint in blueprints.items():
        scene_dir = root / pilot_id
        obs_path = scene_dir / "observations.npy"
        started = time.perf_counter()
        if obs_path.exists():
            matrix = np.load(obs_path, allow_pickle=False)
        else:
            matrix = sample_observations(blueprint, cfg["pilot"]["master_seed"], 2000)
            scene_dir.mkdir(parents=True, exist_ok=True)
            np.save(obs_path, matrix, allow_pickle=False)
            (scene_dir / "scm.json").write_bytes(canonical_json_bytes(scene_scm_record(blueprint)) + b"\n")
        bundle = build_story_bundle(scene_scm_record(blueprint), story_cfg)
        validate_story_bundle(bundle, story_cfg)
        for record in bundle.public_records:
            path = scene_dir / f"story_{record['evidence_variant']}.json"
            if not path.exists():
                path.write_bytes(canonical_json_bytes(record) + b"\n")
        values[pilot_id], bundles[pilot_id] = matrix, bundle
        metrics.append({"pilot_id": pilot_id, "rows": int(matrix.shape[0]), "columns": int(matrix.shape[1]),
                        "observation_sha256": sha256_hex(matrix.astype("<f8", copy=False).tobytes()),
                        "elapsed_seconds": round(time.perf_counter() - started, 6)})
    return values, bundles, metrics


def boss_backend(cfg: dict[str, Any]) -> tuple[TetradBackend, CandidateSpec]:
    env = json.loads((ROOT / cfg["environment"]["snapshot"]).read_text(encoding="utf-8"))
    jvm = Path(env["java"]["jvm_path"])
    os.environ["JAVA_HOME"] = str(jvm.parents[3])
    backend = TetradBackend(ROOT / env["tetrad"]["jar"], env["tetrad"]["sha256"])
    spec = CandidateSpec("boss_basis_bic__comparison_pilot", "boss_basis_bic", True,
                         {"penalty_discount": 1.0, "truncation_limit": 3})
    return backend, spec


def run_statistical(cfg: dict[str, Any], blueprints: dict[str, Any], values: dict[str, np.ndarray]) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    cache_path = ROOT / cfg["outputs"]["raw_root"] / "statistical_fits.jsonl"
    cached = rows(cache_path)
    by_key = {(row["pilot_id"], row["kind"], int(row["repetition"])): row for row in cached}
    if len(by_key) != len(cached):
        raise RuntimeError("duplicate statistical cache key")
    backend, spec = boss_backend(cfg)
    single, bootstrap_graphs, metrics = {}, {}, list(cached)
    for pilot_id, blueprint in blueprints.items():
        node_names = blueprint.dag.nodes
        key = (pilot_id, "single", -1)
        if key not in by_key:
            matrix = standardize(values[pilot_id])
            data = SceneData(blueprint.contract_scene_id, node_names, tuple(False for _ in node_names), matrix)
            started = time.perf_counter(); graph, elapsed = backend.run(backend.to_java_dataset(data), spec)
            row = {"pilot_id": pilot_id, "kind": "single", "repetition": -1, "success": True,
                   "fit_seconds": elapsed, "outer_seconds": time.perf_counter() - started, "graph": graph.to_dict()}
            append_row(cache_path, row); by_key[key] = row; metrics.append(row)
        single[pilot_id] = PartialGraph.build(**by_key[key]["graph"])
        graph_rows = []
        for repetition, indices in iter_bootstrap_indices(blueprint.contract_scene_id, repetitions=30):
            key = (pilot_id, "bootstrap", repetition)
            if key not in by_key:
                matrix = standardize_bootstrap_sample(values[pilot_id], indices)
                data = SceneData(blueprint.contract_scene_id, node_names, tuple(False for _ in node_names), matrix)
                started = time.perf_counter(); graph, elapsed = backend.run(backend.to_java_dataset(data), spec)
                row = {"pilot_id": pilot_id, "kind": "bootstrap", "repetition": repetition, "success": True,
                       "fit_seconds": elapsed, "outer_seconds": time.perf_counter() - started, "graph": graph.to_dict()}
                append_row(cache_path, row); by_key[key] = row; metrics.append(row)
            graph_rows.append(PartialGraph.build(**by_key[key]["graph"]))
        bootstrap_graphs[pilot_id] = build_pilot_stability_candidates(blueprint.contract_scene_id, node_names, graph_rows)
    return single, bootstrap_graphs, metrics


def stable_pairs(edges: tuple[tuple[str, str], ...], alias_by_node: dict[str, str]) -> tuple[StablePair, ...]:
    return tuple(
        StablePair(f"pair_{index:03d}", alias_by_node[left], alias_by_node[right], left, right)
        for index, (left, right) in enumerate(sorted(edges), 1)
    )


def build_semantic_inputs(cfg: dict[str, Any], blueprints: dict[str, Any], bundles: dict[str, Any], single: dict[str, Any], bootstrap: dict[str, Any]) -> list[dict[str, Any]]:
    old_template = (ROOT / cfg["semantic"]["A1_prompt"]).read_text(encoding="utf-8")
    inputs: list[dict[str, Any]] = []
    primary_ids = cfg["pilot"]["primary_semantic_scene_ids"]
    for pilot_id in primary_ids:
        bundle = bundles[pilot_id]; alias = dict(bundle.alias_map)
        _, candidates = bootstrap[pilot_id]
        union = common_union_edges(single[pilot_id], candidates)
        pair_objects = stable_pairs(union, alias)
        for story_record in bundle.public_records:
            variant = story_record["evidence_variant"]; story = public_builder_view(story_record)["story"]
            a1_prompt = render_preference_prompt(story, alias, single[pilot_id], old_template)
            inputs.append({"call_id": f"{pilot_id}:{variant}:A1", "kind": "A1", "pilot_id": pilot_id,
                           "story_variant": variant, "prompt_variant": "A1", "story": story,
                           "prompt": a1_prompt, "pairs": [], "parent_graph": single[pilot_id].to_dict(),
                           "alias_by_node": alias})
            for prompt_id in PROMPT_IDS:
                inputs.append({"call_id": f"{pilot_id}:{variant}:BC:{prompt_id}", "kind": "BC", "pilot_id": pilot_id,
                               "story_variant": variant, "prompt_variant": prompt_id, "story": story,
                               "prompt": render_cause_effect_prompt(prompt_id=prompt_id, story=story, pairs=pair_objects),
                               "pairs": [pair.__dict__ for pair in pair_objects]})
    for pilot_id in cfg["pilot"]["nonedge_diagnostic_scene_ids"]:
        blueprint = blueprints[pilot_id]; bundle = bundles[pilot_id]; alias = dict(bundle.alias_map)
        _, candidates = bootstrap[pilot_id]
        nonedges = deterministic_nonedge_sample(blueprint.dag.nodes, single[pilot_id], candidates)
        pair_objects = stable_pairs(nonedges, alias)
        for story_record in bundle.public_records:
            variant = story_record["evidence_variant"]; story = public_builder_view(story_record)["story"]
            for prompt_id in PROMPT_IDS:
                inputs.append({"call_id": f"{pilot_id}:{variant}:NONEDGE:{prompt_id}", "kind": "NONEDGE", "pilot_id": pilot_id,
                               "story_variant": variant, "prompt_variant": prompt_id, "story": story,
                               "prompt": render_cause_effect_prompt(prompt_id=prompt_id, story=story, pairs=pair_objects),
                               "pairs": [pair.__dict__ for pair in pair_objects]})
    if len(inputs) != 180 or len({row["call_id"] for row in inputs}) != 180:
        raise RuntimeError("dynamic semantic workload must contain exactly 180 unique calls")
    return inputs


class RollingLimiter:
    def __init__(self, rpm: int, tpm: int):
        self.rpm, self.tpm = rpm, tpm
        self.window: deque[tuple[float, int]] = deque()

    def wait(self, reserved_tokens: int) -> None:
        while True:
            now = time.monotonic()
            while self.window and now - self.window[0][0] >= 60:
                self.window.popleft()
            if len(self.window) < self.rpm and sum(tokens for _, tokens in self.window) + reserved_tokens <= self.tpm:
                self.window.append((now, reserved_tokens)); return
            time.sleep(min(2.0, max(0.1, 60 - (now - self.window[0][0]))))


def retryable(exc: Exception) -> bool:
    status = getattr(exc, "status_code", None)
    return status == 429 or (isinstance(status, int) and status >= 500) or type(exc).__name__ in {"APIConnectionError", "APITimeoutError"}


def run_semantic(cfg: dict[str, Any], inputs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    from openai import OpenAI
    load_dotenv(ROOT / ".env", override=True)
    key = os.environ.get("OPENAI_API_KEY", "")
    if not key:
        raise RuntimeError("OPENAI_API_KEY is absent")
    client = OpenAI(api_key=key, timeout=cfg["semantic"]["timeout_seconds"], max_retries=0)
    raw_path = ROOT / cfg["outputs"]["raw_root"] / "openai_calls.jsonl"
    cache = rows(raw_path)
    by_call: dict[str, list[dict[str, Any]]] = {}
    for row in cache:
        by_call.setdefault(row["call_id"], []).append(row)
    limiter = RollingLimiter(cfg["rate_limits"]["safe_rpm"], cfg["rate_limits"]["safe_tpm"])
    schemas = {
        "A1": provider_schema(json.loads((ROOT / cfg["semantic"]["A1_schema"]).read_text(encoding="utf-8"))),
        "BC": provider_schema(json.loads((ROOT / cfg["semantic"]["BC_schema"]).read_text(encoding="utf-8"))),
        "NONEDGE": provider_schema(json.loads((ROOT / cfg["semantic"]["BC_schema"]).read_text(encoding="utf-8"))),
    }
    for item in inputs:
        existing = sorted(by_call.get(item["call_id"], []), key=lambda row: row["attempt"])
        if any(row["status"].startswith("completed_") for row in existing):
            continue
        attempt = len(existing)
        while True:
            if len(cache) >= cfg["workload"]["provider_attempt_ceiling"]:
                raise RuntimeError("provider-attempt ceiling reached")
            # One UTF-8 byte is conservatively reserved as one input token.
            reserved = len(item["prompt"].encode("utf-8")) + cfg["semantic"]["max_output_tokens"]
            limiter.wait(reserved)
            started = time.perf_counter(); response = None
            try:
                response = client.responses.create(
                    model=cfg["semantic"]["model_snapshot"], input=item["prompt"],
                    max_output_tokens=cfg["semantic"]["max_output_tokens"], temperature=0,
                    reasoning={"effort": "none"}, service_tier="default", store=False,
                    text={"format": {"type": "json_schema", "name": f"comparison_{item['kind'].lower()}",
                                     "schema": schemas[item["kind"]], "strict": True}},
                    metadata={"task": cfg["task"], "call_id": item["call_id"], "attempt": str(attempt)},
                )
                if response.status != "completed" or response.model != cfg["semantic"]["model_snapshot"] or not response.output_text:
                    raise RuntimeError("provider completion/model/output mismatch")
                parsed = json.loads(response.output_text)
                if item["kind"] == "A1":
                    parent = PartialGraph.build(**item["parent_graph"])
                    parse_preference_response(response.output_text, item["alias_by_node"], parent)
                else:
                    pair_objects = tuple(StablePair(**row) for row in item["pairs"])
                    validation = validate_response_by_pair(parsed, pair_objects, item["story"])
                usage = response.usage; cached_tokens = int(usage.input_tokens_details.cached_tokens or 0)
                rates = cfg["rate_card"]["rates_usd_per_million_tokens"]
                amount = cost_usd(input_tokens=int(usage.input_tokens), cached_input_tokens=cached_tokens,
                                  output_tokens=int(usage.output_tokens), uncached_input_rate=rates["input"],
                                  cached_input_rate=rates["cached_input"], output_rate=rates["output_including_reasoning"])
                pair_valid = True if item["kind"] == "A1" else bool(validation["response_valid"])
                record = {"call_id": item["call_id"], "attempt": attempt,
                          "status": "completed_valid" if pair_valid else "completed_pair_invalid",
                          "model_snapshot": response.model, "request_id": getattr(response, "_request_id", None),
                          "input_tokens": int(usage.input_tokens), "cached_input_tokens": cached_tokens,
                          "output_tokens": int(usage.output_tokens),
                          "reasoning_tokens": int(usage.output_tokens_details.reasoning_tokens or 0),
                          "latency_ms": round((time.perf_counter() - started) * 1000),
                          "accounted_cost_usd": amount, "raw_text": response.output_text}
                append_row(raw_path, record); cache.append(record); by_call.setdefault(item["call_id"], []).append(record); break
            except Exception as exc:
                can_retry = response is None and retryable(exc) and attempt < cfg["semantic"]["maximum_transport_retries_per_call"]
                record = {"call_id": item["call_id"], "attempt": attempt, "status": "provider_error",
                          "retryable": can_retry, "error_type": type(exc).__name__, "error_message": str(exc)[:500],
                          "latency_ms": round((time.perf_counter() - started) * 1000), "accounted_cost_usd": 0.0}
                append_row(raw_path, record); cache.append(record); by_call.setdefault(item["call_id"], []).append(record)
                if not can_retry:
                    raise
                attempt += 1
    return cache


def execute(cfg: dict[str, Any], plans: tuple[Any, ...]) -> dict[str, Any]:
    blueprints = build_blueprints(cfg, plans)
    values, bundles, generation = materialize(cfg, blueprints)
    single, bootstrap, statistical = run_statistical(cfg, blueprints, values)
    inputs = build_semantic_inputs(cfg, blueprints, bundles, single, bootstrap)
    semantic = run_semantic(cfg, inputs)
    completed = [row for row in semantic if row["status"].startswith("completed_")]
    return {"status": "COMPLETE_ENGINEERING_MEASUREMENT", "pilot_scenes": len(generation),
            "single_boss_fits": sum(row["kind"] == "single" for row in statistical),
            "bootstrap_boss_fits": sum(row["kind"] == "bootstrap" for row in statistical),
            "semantic_logical_calls": len(completed), "provider_attempts": len(semantic),
            "input_tokens": sum(row.get("input_tokens", 0) for row in semantic),
            "cached_input_tokens": sum(row.get("cached_input_tokens", 0) for row in semantic),
            "output_tokens": sum(row.get("output_tokens", 0) for row in semantic),
            "reasoning_tokens": sum(row.get("reasoning_tokens", 0) for row in semantic),
            "cost_usd": sum(row.get("accounted_cost_usd", 0.0) for row in semantic),
            "scientific_claims_authorized": False, "materialized_840_scenes": 0, "final_holdout_accessed": False}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    config_path = args.config if args.config.is_absolute() else ROOT / args.config
    cfg, plans = validate_frozen(config_path)
    if not args.execute:
        print(json.dumps({"mode": "offline_preflight", "pilot_identity_plans": len(plans),
                          "registered_single_boss_fits": 9, "registered_bootstrap_fits": 270,
                          "registered_semantic_calls": 180, "api_calls": 0, "scenes_materialized": 0,
                          "execution_authorized": False}, indent=2))
        return 0
    require_live_authorization(cfg, config_path)
    print(json.dumps(execute(cfg, plans), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
