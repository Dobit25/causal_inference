from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import sys
import time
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
from fourgraph.graph_contract import canonical_json_bytes, sha256_hex
from fourgraph.p1_generation import sample_observations, scene_scm_record, standardize
from fourgraph.p1_stories import build_story_bundle, public_builder_view, validate_story_bundle
from fourgraph.runtime_cost_pilot import cost_usd, require_live_authorization
from fourgraph.semantic_reliability import RequestedPair, validate_whole_graph_response
from fourgraph.successor_generation import allocate_role, generate_blueprint
from fourgraph.t21_openai_backend import T21OpenAIBackend

CONFIG = ROOT / "configs/p1_v3_runtime_cost_pilot_execution.yaml"
PREFLIGHT_CONFIG = ROOT / "configs/p1_v3_runtime_cost_pilot_preflight.yaml"
INVENTORY = ROOT / "data/manifests/p1_v3_runtime_cost_pilot_inventory.jsonl"
PROMPT_IDS = ("P1", "P2", "P3", "P4", "P5", "P6")


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def _line(value: object) -> bytes:
    return canonical_json_bytes(value) + b"\n"


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(_line(row) for row in rows))


def _provider_schema(value: Any) -> Any:
    """Add provider-required type information without changing the frozen validator."""
    if isinstance(value, dict):
        result = {key: _provider_schema(item) for key, item in value.items()}
        if "const" in result and "type" not in result:
            constant = result["const"]
            result["type"] = "string" if isinstance(constant, str) else "integer" if isinstance(constant, int) else "number"
        return result
    if isinstance(value, list):
        return [_provider_schema(item) for item in value]
    return value


def _jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def _rss_bytes() -> int | None:
    class Counter(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("PageFaultCount", ctypes.c_ulong),
                    ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                    ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                    ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]
    try:
        counter = Counter(); counter.cb = ctypes.sizeof(counter)
        ok = ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.windll.kernel32.GetCurrentProcess(), ctypes.byref(counter), counter.cb)
        return int(counter.WorkingSetSize) if ok else None
    except Exception:
        return None


def _validate_config(cfg: dict[str, Any]) -> None:
    parent = ROOT / cfg["parent"]["preflight_audit"]
    if _hash(parent) != cfg["parent"]["preflight_audit_sha256"]:
        raise RuntimeError("preflight audit hash drift")
    require_live_authorization(cfg["live_authorization"], cfg["parent"]["preflight_audit_sha256"])
    auth = cfg["live_authorization"]
    if not (auth["pilot_scene_generation"] and auth["pilot_boss_execution"] and auth["semantic_api_calls"]):
        raise RuntimeError("pilot subscopes were not all authorized")
    if auth["successor_cohort_generation"] or auth["study_scene_bootstrap_execution"] or auth["final_holdout_access"]:
        raise RuntimeError("authorization expands beyond pilot")
    for section, key in (("official_rate", "record"), ("runtime", "environment_snapshot"),
                         ("runtime", "story_config"), ("runtime", "prompt"), ("runtime", "response_schema")):
        path = ROOT / cfg[section][key]
        expected = cfg[section][key + "_sha256"]
        if _hash(path) != expected:
            raise RuntimeError(f"dependency hash drift: {path.relative_to(ROOT)}")
    a = cfg["user_attestation"]
    if round(float(a["project_spend_limit_usd"]) - float(a["current_spend_usd"]), 2) != float(a["calculated_headroom_usd"]):
        raise RuntimeError("attested headroom arithmetic mismatch")
    if float(a["calculated_headroom_usd"]) < float(cfg["scope"]["pilot_cost_cap_usd"]):
        raise RuntimeError("attested headroom below pilot cap")
    if cfg["scope"]["semantic_logical_calls"] != 108 or cfg["scope"]["boss_measured_fits"] != 270:
        raise RuntimeError("pilot scope drift")


def _blueprints(cfg: dict[str, Any]) -> list[tuple[Any, Any]]:
    pcfg = yaml.safe_load(PREFLIGHT_CONFIG.read_text(encoding="utf-8")); identity = pcfg["pilot_identity"]
    marginals = {"node_count": {int(k): int(v) for k, v in identity["node_count"].items()},
                 "primary_motif": identity["primary_motif"], "noise_family": identity["noise_family"],
                 "query_stratum": identity["query_stratum"]}
    plans = allocate_role(role=identity["role"], namespace=identity["namespace"], scene_count=identity["scene_count"],
                          scene_number_start=identity["scene_number_start"], master_seed=identity["master_seed"], marginals=marginals)
    expected = {row["pilot_id"]: row for row in _jsonl(INVENTORY)}
    result = []
    for plan in plans:
        blueprint, agreements = generate_blueprint(plan, master_seed=identity["master_seed"],
            edge_count_ranges={int(k): tuple(v) for k, v in identity["edge_count_range"].items()},
            minimum_unresolved_edges=identity["minimum_oracle_cpdag_unresolved_edges"],
            maximum_attempts=identity["maximum_attempts_per_scene"])
        digest = sha256_hex(canonical_json_bytes(scene_scm_record(blueprint)))
        if digest != expected[plan.synthetic_id]["blueprint_sha256"] or agreements != expected[plan.synthetic_id]["task_solver_agreements"]:
            raise RuntimeError(f"pilot blueprint identity drift: {plan.synthetic_id}")
        result.append((plan, blueprint))
    if [p.synthetic_id for p, _ in result] != cfg["scope"]["pilot_ids"]:
        raise RuntimeError("pilot ID drift")
    return result


def _materialize(cfg: dict[str, Any], built: list[tuple[Any, Any]]) -> tuple[list[dict[str, Any]], dict[str, np.ndarray], dict[str, Any]]:
    raw = ROOT / cfg["runtime"]["raw_root"] / "scenes"; raw.mkdir(parents=True, exist_ok=True)
    story_cfg = yaml.safe_load((ROOT / cfg["runtime"]["story_config"]).read_text(encoding="utf-8"))
    pcfg = yaml.safe_load(PREFLIGHT_CONFIG.read_text(encoding="utf-8")); seed = int(pcfg["pilot_identity"]["master_seed"])
    rows, values_by_id, bundles = [], {}, {}
    for plan, blueprint in built:
        start_wall, start_cpu = time.perf_counter(), time.process_time(); rss0 = _rss_bytes() or 0
        values = sample_observations(blueprint, seed, 2000); scm = scene_scm_record(blueprint)
        bundle = build_story_bundle(scm, story_cfg); validate_story_bundle(bundle, story_cfg)
        replay = sample_observations(blueprint, seed, 2000)
        obs_bytes = values.astype("<f8", copy=False).tobytes(order="C")
        replay_match = obs_bytes == replay.astype("<f8", copy=False).tobytes(order="C")
        scene_dir = raw / plan.synthetic_id; scene_dir.mkdir(parents=True, exist_ok=True)
        np.save(scene_dir / "observations.npy", values, allow_pickle=False)
        (scene_dir / "scm.json").write_bytes(_line(scm))
        for rec in bundle.public_records:
            (scene_dir / f"story_{rec['evidence_variant']}.json").write_bytes(_line(rec))
        artifact_bytes = sum(p.stat().st_size for p in scene_dir.iterdir() if p.is_file())
        rows.append({"schema_version": "fourgraph.p1_v3_runtime_cost_pilot_generator_metric.v1",
            "pilot_id": plan.synthetic_id, "scene_id": plan.contract_scene_id, "node_count": blueprint.node_count,
            "wall_seconds": round(time.perf_counter()-start_wall, 6), "cpu_seconds": round(time.process_time()-start_cpu, 6),
            "peak_rss_bytes_observed": max(rss0, _rss_bytes() or 0), "artifact_bytes": artifact_bytes,
            "observation_rows": 2000, "observation_sha256": sha256_hex(obs_bytes), "replay_hash_match": replay_match,
            "story_variants": 3})
        values_by_id[plan.synthetic_id] = values; bundles[plan.synthetic_id] = bundle
    return rows, values_by_id, bundles


def _boss(cfg: dict[str, Any], built: list[tuple[Any, Any]], values: dict[str, np.ndarray]) -> list[dict[str, Any]]:
    env = json.loads((ROOT / cfg["runtime"]["environment_snapshot"]).read_text(encoding="utf-8"))
    jvm = Path(env["java"]["jvm_path"]); os.environ["JAVA_HOME"] = str(jvm.parents[3])
    backend = TetradBackend(ROOT / env["tetrad"]["jar"], env["tetrad"]["sha256"])
    spec = CandidateSpec("boss_basis_bic__p1__t3", "boss_basis_bic", True, {"penalty_discount": 1.0, "truncation_limit": 3})
    by_n = {}; rows = []
    for plan, blueprint in built: by_n.setdefault(blueprint.node_count, (plan, blueprint))
    for node_count in (5, 6, 7):
        plan, blueprint = by_n[node_count]; matrix = standardize(values[plan.synthetic_id])
        data = SceneData(plan.contract_scene_id, blueprint.dag.nodes, tuple(False for _ in blueprint.dag.nodes), matrix)
        started = time.perf_counter(); _, elapsed = backend.run(backend.to_java_dataset(data), spec)
        rows.append({"schema_version": "fourgraph.p1_v3_runtime_cost_pilot_boss_metric.v1", "kind": "warmup",
                     "pilot_id": plan.synthetic_id, "node_count": node_count, "repetition": None,
                     "fit_wall_seconds": round(elapsed, 6), "outer_wall_seconds": round(time.perf_counter()-started, 6),
                     "success": True, "failure_type": None, "rss_bytes_observed": _rss_bytes()})
    for plan, blueprint in built:
        scene_started = time.perf_counter()
        for rep, indices in iter_bootstrap_indices(plan.contract_scene_id, row_count=2000, sample_size=2000, repetitions=30):
            try:
                matrix = standardize_bootstrap_sample(values[plan.synthetic_id], indices)
                data = SceneData(plan.contract_scene_id, blueprint.dag.nodes, tuple(False for _ in blueprint.dag.nodes), matrix)
                started = time.perf_counter(); graph, elapsed = backend.run(backend.to_java_dataset(data), spec)
                rows.append({"schema_version": "fourgraph.p1_v3_runtime_cost_pilot_boss_metric.v1", "kind": "measured",
                    "pilot_id": plan.synthetic_id, "node_count": blueprint.node_count, "repetition": rep,
                    "fit_wall_seconds": round(elapsed, 6), "outer_wall_seconds": round(time.perf_counter()-started, 6),
                    "success": True, "failure_type": None, "rss_bytes_observed": _rss_bytes(),
                    "directed_edges": len(graph.directed), "undirected_edges": len(graph.undirected),
                    "graph_sha256": sha256_hex(canonical_json_bytes(graph.to_dict()))})
            except Exception as exc:
                rows.append({"schema_version": "fourgraph.p1_v3_runtime_cost_pilot_boss_metric.v1", "kind": "measured",
                    "pilot_id": plan.synthetic_id, "node_count": blueprint.node_count, "repetition": rep,
                    "fit_wall_seconds": None, "outer_wall_seconds": None, "success": False,
                    "failure_type": type(exc).__name__, "failure_message": str(exc)[:300], "rss_bytes_observed": _rss_bytes()})
        for row in rows:
            if row["kind"] == "measured" and row["pilot_id"] == plan.synthetic_id:
                row["scene_total_wall_seconds"] = round(time.perf_counter()-scene_started, 6)
    return rows


def _pairs(bundle: Any) -> list[RequestedPair]:
    aliases = dict(bundle.alias_map)
    return [RequestedPair(f"pair_{i:03d}", aliases[a], aliases[b], a, b)
            for i, (a, b) in enumerate(combinations(sorted(aliases), 2), 1)]


def _render(prompt_id: str, story: str, pairs: list[RequestedPair]) -> str:
    order_reverse = prompt_id in ("P2", "P4", "P6")
    wording = {"P1": "Determine the direct causal direction for every requested pair.",
               "P2": "Determine the direct causal direction for every requested pair in the displayed order.",
               "P3": "For each pair, decide whether the story establishes left directly influences right, right directly influences left, or neither.",
               "P4": "For each pair, decide whether the story establishes the first displayed variable directly influences the second, the reverse, or neither.",
               "P5": "Assign cause and effect for every pair only when a direct direction is established.",
               "P6": "Assign direct causal roles for every displayed pair; otherwise return undetermined."}[prompt_id]
    pair_rows = []
    for pair in pairs:
        left, right = (pair.right_alias, pair.left_alias) if order_reverse else (pair.left_alias, pair.right_alias)
        pair_rows.append({"pair_id": pair.pair_id, "first": left, "second": right})
    return ("Use only the supplied public story. Do not use general world knowledge. For every requested pair, "
            "identify a direct causal direction only when the story explicitly states it. Association, an indirect path, "
            "variable order, or an ambiguous connection is insufficient. If direction is absent, ambiguous, or conflicting, "
            "return undetermined with null cause, effect, and evidence_quote. For a directed judgment, cause and effect must be "
            "the exact public names and evidence_quote must be the exact shortest supporting sentence from the story. "
            "Return every pair_id exactly once and satisfy the JSON schema.\n\n" + wording + "\n\nSTORY:\n" + story +
            "\n\nREQUESTED PAIRS:\n" + json.dumps(pair_rows, ensure_ascii=False, separators=(",", ":")))


def _semantic(cfg: dict[str, Any], bundles: dict[str, Any]) -> list[dict[str, Any]]:
    raw_path = ROOT / cfg["runtime"]["raw_root"] / "semantic_calls.jsonl"; raw_path.parent.mkdir(parents=True, exist_ok=True)
    cache_rows = _jsonl(raw_path); cache = {(r["call_id"], int(r["attempt"])): r for r in cache_rows}
    if len(cache) != len(cache_rows): raise RuntimeError("duplicate semantic cache key")
    rates = cfg["official_rate"]; spent = sum(float(r.get("accounted_cost_usd", 0)) for r in cache_rows)
    schema = _provider_schema(json.loads((ROOT / cfg["runtime"]["response_schema"]).read_text(encoding="utf-8")))
    load_dotenv(ROOT / ".env", override=True); key = os.environ.get(cfg["runtime"]["credential_env"], "")
    backend = T21OpenAIBackend(api_key=key, response_schema=schema, schema_name="semantic_whole_graph_response_v1",
        model_snapshot=rates["model_snapshot"], max_output_tokens=2000, timeout_seconds=120, transport_max_retries=2)
    last_call = 0.0; metrics = []
    for pilot_id in cfg["scope"]["semantic_sample_ids"]:
        bundle = bundles[pilot_id]; pairs = _pairs(bundle)
        for record in bundle.public_records:
            variant = record["evidence_variant"]; story = public_builder_view(record)["story"]
            for prompt_id in PROMPT_IDS:
                call_id = f"{pilot_id}:{variant}:{prompt_id}"; success = None
                for attempt in range(3):
                    cached = cache.get((call_id, attempt))
                    if cached is None:
                        # One provider-rejected pre-validation attempt is recorded in the incident log.
                        if len(cache_rows) + 1 >= cfg["scope"]["maximum_api_attempts"]: raise RuntimeError("maximum API attempts reached")
                        prompt = _render(prompt_id, story, pairs)
                        reserve = cost_usd(input_tokens=len(prompt.encode("utf-8")), cached_input_tokens=0, output_tokens=2000,
                                           uncached_input_rate=rates["input_usd_per_million"], cached_input_rate=rates["cached_input_usd_per_million"],
                                           output_rate=rates["output_usd_per_million"])
                        if spent + reserve > cfg["scope"]["pilot_cost_cap_usd"]: raise RuntimeError("next call could exceed pilot cost cap")
                        wait = cfg["runtime"]["minimum_seconds_between_requests"] - (time.perf_counter()-last_call)
                        if wait > 0: time.sleep(wait)
                        result = backend.call(call_id=call_id, prompt=prompt, attempt=attempt); last_call = time.perf_counter()
                        actual = cost_usd(input_tokens=int(result["input_tokens"]), cached_input_tokens=int(result["cached_input_tokens"]),
                                          output_tokens=int(result["output_tokens"]), uncached_input_rate=rates["input_usd_per_million"],
                                          cached_input_rate=rates["cached_input_usd_per_million"], output_rate=rates["output_usd_per_million"])
                        spent += actual; result["accounted_cost_usd"] = actual
                        with raw_path.open("a", encoding="utf-8", newline="\n") as handle: handle.write(json.dumps(result, ensure_ascii=False, sort_keys=True, separators=(",", ":"))+"\n")
                        cache[(call_id, attempt)] = result; cache_rows.append(result); cached = result
                    try:
                        parsed = json.loads(cached["raw_text"]); validate_whole_graph_response(parsed, pairs, story); success = cached; break
                    except Exception:
                        continue
                if success is None: raise RuntimeError(f"terminal semantic validation failure: {call_id}")
                metrics.append({"schema_version": "fourgraph.p1_v3_runtime_cost_pilot_semantic_metric.v1", "call_id": call_id,
                    "pilot_id": pilot_id, "story_variant": variant, "prompt_variant": prompt_id,
                    "attempts": int(success["attempt"])+1, "first_attempt_schema_success": int(success["attempt"]) == 0,
                    "final_schema_success": True, "model_snapshot": success["model_snapshot"], "request_id": success["request_id"],
                    "input_tokens": success["input_tokens"], "cached_input_tokens": success["cached_input_tokens"],
                    "output_tokens": success["output_tokens"], "reasoning_tokens": success["reasoning_tokens"],
                    "latency_ms": success["latency_ms"], "response_bytes": len(success["raw_text"].encode("utf-8")),
                    "accounted_cost_usd": success["accounted_cost_usd"]})
    return metrics


def _summarize(cfg: dict[str, Any], gen: list[dict[str, Any]], boss: list[dict[str, Any]], sem: list[dict[str, Any]]) -> dict[str, Any]:
    measured = [r for r in boss if r["kind"] == "measured"]; successful = [r for r in measured if r["success"]]
    fit_times = sorted(float(r["fit_wall_seconds"]) for r in successful)
    semantic_cost = sum(float(r["accounted_cost_usd"]) for r in sem)
    input_tokens = sum(int(r["input_tokens"]) for r in sem); cached = sum(int(r["cached_input_tokens"]) for r in sem)
    output = sum(int(r["output_tokens"]) for r in sem)
    first = sum(bool(r["first_attempt_schema_success"]) for r in sem)
    projected_calls = 15120
    projected_api = semantic_cost / len(sem) * projected_calls * 1.25
    boss_hours = (sum(fit_times)/len(fit_times))*168000/3600*1.25 if fit_times else float("inf")
    gates = {"generator_successful_scenes": len(gen)==9, "generator_replay_hash_matches": sum(r["replay_hash_match"] for r in gen)==9,
             "boss_successful_measured_fits": len(successful)>=268, "boss_failure_rate": (len(measured)-len(successful))/len(measured)<=0.01,
             "boss_projected_hours": boss_hours<=168, "semantic_completed_calls": len(sem)==108,
             "semantic_final_schema_success": len(sem)==108, "semantic_first_attempt_schema_success": first/len(sem)>=0.95,
             "semantic_retry_rate": (len(sem)-first)/len(sem)<=0.05,
             "semantic_exact_snapshot": all(r["model_snapshot"]==cfg["official_rate"]["model_snapshot"] for r in sem),
             "pilot_cost_cap": semantic_cost<=cfg["scope"]["pilot_cost_cap_usd"],
             "projected_api_cost_within_attested_headroom": projected_api<=cfg["user_attestation"]["calculated_headroom_usd"]}
    return {"schema_version": "fourgraph.p1_v3_runtime_cost_pilot_execution_audit.v1", "task": cfg["task"],
        "status": "PASS" if all(gates.values()) else "REDESIGN_REQUIRED", "counts": {"generator_scenes": len(gen), "generator_replays": 9,
        "observation_rows": sum(r["observation_rows"] for r in gen), "stories": sum(r["story_variants"] for r in gen),
        "boss_warmups": sum(r["kind"]=="warmup" for r in boss), "boss_measured_fits": len(measured),
        "boss_successful_fits": len(successful), "semantic_logical_calls": len(sem), "semantic_api_attempts": sum(r["attempts"] for r in sem)},
        "runtime": {"boss_fit_median_seconds": fit_times[len(fit_times)//2] if fit_times else None,
        "boss_fit_p95_seconds": fit_times[min(len(fit_times)-1, int(len(fit_times)*.95))] if fit_times else None,
        "projected_bootstrap_single_worker_hours_with_reserve": boss_hours},
        "tokens": {"input": input_tokens, "cached_input": cached, "output_including_reasoning": output,
        "reasoning": sum(int(r["reasoning_tokens"] or 0) for r in sem)},
        "cost": {"pilot_actual_usd": semantic_cost, "mean_per_call_usd": semantic_cost/len(sem),
        "projected_15120_calls_with_1_25_reserve_usd": projected_api, "attested_project_headroom_usd": cfg["user_attestation"]["calculated_headroom_usd"]},
        "gates": gates, "all_gates_pass": all(gates.values()),
        "evidence_boundary": {"pilot_only": True, "successor_scenes_generated": 0, "historical_cohorts_accessed": False,
        "final_holdout_accessed": False, "scientific_thresholds_changed": False},
        "authorization": {"study_execution_authorized": False, "next_action": "REVIEW_PILOT_FEASIBILITY_RESULT"}}


def _write_outputs(cfg: dict[str, Any], gen: list[dict[str, Any]], boss: list[dict[str, Any]], sem: list[dict[str, Any]]) -> dict[str, Any]:
    audit = _summarize(cfg, gen, boss, sem)
    payloads = {cfg["outputs"]["generator_metrics"]: b"".join(_line(r) for r in gen),
                cfg["outputs"]["boss_metrics"]: b"".join(_line(r) for r in boss),
                cfg["outputs"]["semantic_metrics"]: b"".join(_line(r) for r in sem),
                cfg["outputs"]["execution_audit"]: _line(audit)}
    report = (f"# P1-v3 runtime/cost pilot execution\n\nVerdict: **{audit['status']}**.\n\n"
              f"- Generator: {audit['counts']['generator_scenes']}/9 scenes; replay {sum(r['replay_hash_match'] for r in gen)}/9.\n"
              f"- BOSS: {audit['counts']['boss_successful_fits']}/{audit['counts']['boss_measured_fits']} measured fits; projected single-worker runtime with reserve {audit['runtime']['projected_bootstrap_single_worker_hours_with_reserve']:.2f} hours.\n"
              f"- Semantic: {audit['counts']['semantic_logical_calls']}/108 logical calls, {audit['counts']['semantic_api_attempts']} attempts; cost ${audit['cost']['pilot_actual_usd']:.4f}.\n"
              f"- Full 15,120-call API projection with 1.25 reserve: ${audit['cost']['projected_15120_calls_with_1_25_reserve_usd']:.2f}.\n\n"
              "This is an engineering feasibility measurement only. It does not certify semantic reliability, select scientific thresholds, authorize the 840-scene study, or open final holdout data.\n").encode("utf-8")
    payloads[cfg["outputs"]["report"]] = report
    for rel, body in payloads.items():
        path=ROOT/rel; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(body)
    return audit


def main() -> int:
    parser=argparse.ArgumentParser(); parser.add_argument("--execute", action="store_true"); parser.add_argument("--check", action="store_true"); args=parser.parse_args()
    cfg=yaml.safe_load(CONFIG.read_text(encoding="utf-8")); _validate_config(cfg); built=_blueprints(cfg)
    if args.check:
        for key in ("generator_metrics","boss_metrics","semantic_metrics","execution_audit","report"):
            if not (ROOT/cfg["outputs"][key]).is_file(): raise SystemExit(f"missing output: {key}")
        audit=json.loads((ROOT/cfg["outputs"]["execution_audit"]).read_text(encoding="utf-8"))
        if audit["counts"]["boss_measured_fits"] != 270 or audit["counts"]["semantic_logical_calls"] != 108: raise SystemExit("count check failed")
        print(json.dumps({"mode":"check","status":audit["status"],"counts":audit["counts"]}, indent=2)); return 0
    if not args.execute: print(json.dumps({"mode":"preflight","pilot_ids":len(built),"boss_fits":270,"semantic_calls":108,"api_calls":0}, indent=2)); return 0
    raw_root = ROOT / cfg["runtime"]["raw_root"]
    generator_cache = raw_root / "generator_metrics.jsonl"
    boss_cache = raw_root / "boss_metrics.jsonl"
    if generator_cache.exists():
        gen = _jsonl(generator_cache)
        values = {plan.synthetic_id: np.load(raw_root / "scenes" / plan.synthetic_id / "observations.npy", allow_pickle=False)
                  for plan, _ in built}
        story_cfg = yaml.safe_load((ROOT / cfg["runtime"]["story_config"]).read_text(encoding="utf-8"))
        bundles = {plan.synthetic_id: build_story_bundle(scene_scm_record(blueprint), story_cfg) for plan, blueprint in built}
    else:
        gen, values, bundles = _materialize(cfg, built); _write_jsonl(generator_cache, gen)
    if boss_cache.exists():
        boss = _jsonl(boss_cache)
    else:
        boss = _boss(cfg, built, values); _write_jsonl(boss_cache, boss)
    sem=_semantic(cfg,bundles); audit=_write_outputs(cfg,gen,boss,sem)
    print(json.dumps(audit, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
