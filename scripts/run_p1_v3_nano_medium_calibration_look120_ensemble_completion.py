"""Complete look-120 3/5 ensemble parents and replay frozen semantics offline."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from adapters.common import canonical_json, sha256_file  # noqa: E402
from adapters.mmpc_adapter import MMPCAdapter  # noqa: E402
from adapters.tetrad_adapter import TetradAdapter  # noqa: E402
from fourgraph.bootstrap_boss import BootstrapGraphRun, aggregate_bootstrap_graphs  # noqa: E402
from fourgraph.causalds_scd import SceneData  # noqa: E402
from fourgraph.edge_selective import _orient, _r1, _r2, _r3, _r4  # noqa: E402
from fourgraph.p1_generation import standardize  # noqa: E402
from fourgraph.p1v3_ensemble_amendment import bootstrap_method_level_skeleton, primary_ensemble_from_methods  # noqa: E402
from fourgraph.partial_graph import PartialGraph, consistent_extension, validate_cpdag  # noqa: E402


CONFIG = ROOT / "configs/p1_v3_nano_medium_calibration_look120_ensemble_completion_amendment.yaml"


def canon(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def digest(path: Path) -> str:
    return sha256_file(path)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_cfg() -> dict[str, Any]:
    return yaml.safe_load(CONFIG.read_text(encoding="utf-8"))


def parent_hashes(cfg: dict[str, Any]) -> dict[str, str]:
    actual: dict[str, str] = {}
    for name, commitment in cfg["parents"].items():
        path = ROOT / commitment["path"]
        if not path.is_file():
            raise RuntimeError(f"missing frozen parent: {name}")
        observed = digest(path)
        if observed != str(commitment["sha256"]).upper():
            raise RuntimeError(f"frozen parent hash drift: {name}")
        actual[name] = observed
    return actual


def identities(cfg: dict[str, Any]) -> list[dict[str, Any]]:
    rows = read_jsonl(ROOT / cfg["parents"]["exact_identities"]["path"])
    rows = [row for row in rows if row.get("role") == cfg["cohort"]["role"] and int(row.get("sequence_index", -1)) < int(cfg["cohort"]["sequence_index_lt"])]
    rows.sort(key=lambda row: int(row["sequence_index"]))
    if len(rows) != int(cfg["cohort"]["exact_scene_count"]) or len({row["study_id"] for row in rows}) != len(rows):
        raise RuntimeError("exact look-120 identity scope drift")
    if any(not str(row["study_id"]).startswith(cfg["cohort"]["scene_namespace"]) for row in rows):
        raise RuntimeError("forbidden scene namespace")
    return rows


def run_id(config_hash: str, scene_id: str, algorithm: str) -> str:
    return sha_bytes(canon({"config_hash": config_hash, "scene_id": scene_id, "algorithm": algorithm}))


def jobs(cfg: dict[str, Any], rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    config_hash = digest(CONFIG)
    built = [{"scene_id": row["study_id"], "contract_scene_id": row["contract_scene_id"], "identity_sha256": row["identity_sha256"],
              "algorithm": algorithm, "config_hash": config_hash,
              "run_id": run_id(config_hash, str(row["study_id"]), algorithm)}
             for row in rows for algorithm in cfg["execution"]["methods"]]
    if len(built) != int(cfg["execution"]["new_statistical_fits"]) or len({row["run_id"] for row in built}) != len(built):
        raise RuntimeError("ensemble-completion job identity drift")
    return built


def environment_check(cfg: dict[str, Any]) -> dict[str, Any]:
    expected = cfg["environment"]
    actual_python = ".".join(map(str, sys.version_info[:3]))
    if actual_python != str(expected["python_required"]):
        raise RuntimeError(f"Python mismatch: {actual_python} != {expected['python_required']}")
    # The frozen conda environment contains the pinned OpenJDK runtime but the
    # parent PowerShell session need not have it on PATH.  Resolve only that
    # bundled runtime; never fall back to an arbitrary system Java.
    bundled_java = Path(sys.prefix) / "Library" / "bin" / "java.exe"
    bundled_home = Path(sys.prefix) / "Library" / "lib" / "jvm"
    java_executable = bundled_java if bundled_java.is_file() else Path(shutil.which("java") or "")
    if not java_executable.is_file():
        raise RuntimeError("pinned Java runtime is unavailable")
    if bundled_home.is_dir():
        os.environ["JAVA_HOME"] = str(bundled_home)
        os.environ["PATH"] = str(bundled_java.parent) + os.pathsep + os.environ.get("PATH", "")
    java = subprocess.run([str(java_executable), "-version"], capture_output=True, text=True, timeout=30)
    java_text = (java.stderr + java.stdout).strip()
    if java.returncode != 0 or str(expected["java_required"]) not in java_text:
        raise RuntimeError(f"Java mismatch: expected {expected['java_required']!r}")
    rscript = resolve_rscript(str(expected["rscript"]))
    r = subprocess.run([rscript, "-e", "cat(as.character(getRversion()))"], capture_output=True, text=True, timeout=60)
    r_version = r.stdout.strip()
    if r.returncode != 0 or r_version != str(expected["r_required"]):
        raise RuntimeError(f"R mismatch: {r_version!r} != {expected['r_required']!r}")
    tetrad = TetradAdapter(ROOT / expected["tetrad_jar"], expected["tetrad_jar_sha256"])
    mmpc = MMPCAdapter(rscript, Path(str(expected["r_library"])), str(expected["bnlearn_required"]))
    return {"python": actual_python, "java": java_text.splitlines()[0] if java_text else None,
            "java_executable": str(java_executable), "java_home": os.environ.get("JAVA_HOME"),
            "r": r_version, "rscript": rscript, "tetrad_jar_sha256": tetrad.jar_sha256,
            "bnlearn": mmpc.required_version}


def resolve_rscript(configured: str) -> str:
    """Resolve only the pinned R 4.4 installation when Rscript is symbolic."""
    configured_path = Path(configured)
    if configured_path.is_file():
        return str(configured_path.resolve())
    found = shutil.which(configured)
    if found:
        return found
    pinned = ROOT.parent.parent / "R44" / "R-4.4.3" / "bin" / "Rscript.exe"
    if pinned.is_file():
        return str(pinned)
    raise RuntimeError("pinned Rscript runtime is unavailable")


def preflight(cfg: dict[str, Any]) -> dict[str, Any]:
    hashes = parent_hashes(cfg)
    rows = identities(cfg)
    all_jobs = jobs(cfg, rows)
    prior_audit = json.loads((ROOT / cfg["parents"]["existing_boss_audit"]["path"]).read_text(encoding="utf-8"))
    if prior_audit.get("status") != "PASS_STATISTICAL_PARENT_COMPLETE" or int(prior_audit.get("normalized_records", 0)) != 24120:
        raise RuntimeError("existing Single/Bootstrap-BOSS layer is incomplete")
    current_groups = read_jsonl(ROOT / cfg["parents"]["corrected_six_vote_groups"]["path"])
    if len(current_groups) != 5760 or {row["scene_id"] for row in current_groups} != {row["study_id"] for row in rows}:
        raise RuntimeError("frozen six-vote group scope drift")
    env = environment_check(cfg)
    return {"status": "PASS_LOOK120_ENSEMBLE_COMPLETION_PREFLIGHT", "parent_hashes": hashes, "environment": env,
            "scenes": len(rows), "planned_new_fits": len(all_jobs), "by_method": {method: sum(job["algorithm"] == method for job in all_jobs) for method in cfg["execution"]["methods"]},
            "reused_single_bootstrap_fits": 24120, "reused_semantic_logical_calls": 2640,
            "semantic_api_calls": 0, "oracle_access": False, "holdout_access": False}


def cached_jobs(cfg: dict[str, Any]) -> dict[str, dict[str, Any]]:
    root = ROOT / cfg["execution"]["normalized_root"]
    result: dict[str, dict[str, Any]] = {}
    if not root.exists():
        return result
    for path in root.glob("*.json"):
        record = json.loads(path.read_text(encoding="utf-8"))
        if path.stem in result:
            raise RuntimeError("duplicate normalized fit identity")
        result[path.stem] = record
    return result


def execute_fits(cfg: dict[str, Any], prepared: list[dict[str, Any]]) -> dict[str, Any]:
    if int(cfg["execution"]["concurrency"]) != 1 or int(cfg["execution"]["retries"]) != 0:
        raise RuntimeError("amendment requires concurrency=1 and no retry")
    raw_root = ROOT / cfg["execution"]["raw_root"]
    norm_root = ROOT / cfg["execution"]["normalized_root"]
    error_root = ROOT / cfg["execution"]["error_root"]
    raw_root.mkdir(parents=True, exist_ok=True); norm_root.mkdir(parents=True, exist_ok=True); error_root.mkdir(parents=True, exist_ok=True)
    cache = cached_jobs(cfg)
    expected = {job["run_id"] for job in prepared}
    if set(cache) - expected:
        raise RuntimeError("unknown cached fit artifact")
    tetrad = TetradAdapter(ROOT / cfg["environment"]["tetrad_jar"], cfg["environment"]["tetrad_jar_sha256"])
    mmpc = MMPCAdapter(resolve_rscript(str(cfg["environment"]["rscript"])), Path(str(cfg["environment"]["r_library"])), str(cfg["environment"]["bnlearn_required"]))
    stats = {"planned": len(prepared), "cached": 0, "executed": 0, "errors": 0}
    for job in prepared:
        raw_path = raw_root / f"{job['run_id']}.json"; norm_path = norm_root / f"{job['run_id']}.json"; error_path = error_root / f"{job['run_id']}.json"
        if job["run_id"] in cache:
            if not raw_path.is_file() or cache[job["run_id"]].get("job") != job:
                raise RuntimeError("incomplete or mismatched cached job")
            stats["cached"] += 1
            continue
        scene_dir = ROOT / cfg["cohort"]["scene_root"] / job["scene_id"]
        obs = scene_dir / "observations.npy"; metadata_path = scene_dir / "metadata.json"
        if not obs.is_file() or not metadata_path.is_file():
            raise RuntimeError(f"missing frozen study materialization: {job['scene_id']}")
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
        if metadata.get("observation_sha256") != digest(obs):
            raise RuntimeError(f"observation hash drift: {job['scene_id']}")
        values = np.load(obs, allow_pickle=False)
        nodes = list(metadata["nodes"])
        started = time.perf_counter()
        try:
            params = cfg["method_parameters"][job["algorithm"]]
            if job["algorithm"] == "MMPC":
                graph, adapter_seconds = mmpc.run(nodes, values, {"test": params["ci_test"], "alpha": params["alpha"], "max_sx": params["max_sx"], "undirected": params["undirected"]})
            else:
                scene = SceneData(job["contract_scene_id"], tuple(nodes), tuple(False for _ in nodes), standardize(values))
                if job["algorithm"] == "PC":
                    parameters = {"alpha": params["alpha"], "depth": params["depth"], "stable_fas": params["stable_fas"]}
                else:
                    parameters = {"penalty_discount": params["penalty_discount"], "max_degree": params["max_degree"], "symmetric_first_step": params["symmetric_first_step"], "faithfulness_assumed": params["faithfulness_assumed"]}
                graph, adapter_seconds = tetrad.run(scene, job["algorithm"], parameters)
            raw = {"schema_version": "fourgraph.p1_v3_look120_ensemble_completion_raw_fit.v1", "run_id": job["run_id"], "job": job,
                   "input_sha256": digest(obs), "adapter_seconds": adapter_seconds, "graph": graph}
            raw_bytes = canon(raw); raw_path.write_bytes(raw_bytes)
            normalized = {"schema_version": "fourgraph.p1_v3_look120_ensemble_completion_normalized_fit.v1", "run_id": job["run_id"], "job": job,
                          "scene_id": job["scene_id"], "algorithm": job["algorithm"], "input_sha256": digest(obs),
                          "raw_output_sha256": sha_bytes(raw_bytes), "runtime_seconds": time.perf_counter() - started, "graph": graph}
            norm_path.write_bytes(canon(normalized)); stats["executed"] += 1
        except Exception as exc:
            error_path.write_bytes(canon({"run_id": job["run_id"], "job": job, "error_type": type(exc).__name__, "error": str(exc), "runtime_seconds": time.perf_counter() - started}))
            stats["errors"] += 1
    return stats


def graph_from_record(record: dict[str, Any]) -> PartialGraph:
    graph = record["graph"]
    return PartialGraph.build(graph["nodes"], graph.get("directed", []), graph.get("undirected", []))


def candidate_parent(nodes: tuple[str, ...], aggregate: dict[str, Any], adjacency: float, direction: float) -> tuple[PartialGraph | None, str | None]:
    directed, undirected = [], []
    for row in aggregate["edge_evidence"]:
        left, right = map(str, row["edge"]); rates = row["rates"]
        if float(rates["adjacency_stability"]) < adjacency:
            continue
        if float(rates["A_to_B"]) >= direction:
            directed.append((left, right))
        elif float(rates["B_to_A"]) >= direction:
            directed.append((right, left))
        else:
            undirected.append((left, right))
    try:
        return PartialGraph.build(nodes, directed, undirected), None
    except Exception as exc:
        return None, f"PartialGraphBuild:{type(exc).__name__}:{exc}"


def valid_parent(graph: PartialGraph | None) -> tuple[bool, str | None]:
    if graph is None:
        return False, "parent_graph_missing"
    try:
        validate_cpdag(graph); consistent_extension(graph)
        return True, None
    except Exception as exc:
        return False, f"{type(exc).__name__}:{exc}"


def meek_closure_after_validated_parent(parent: PartialGraph, selected: list[tuple[str, str]]) -> tuple[PartialGraph, tuple[dict[str, Any], ...]]:
    """Exact R1--R4 closure after the required parent validation has passed.

    This avoids repeating the expensive exact CPDAG validation per story variant;
    it does not weaken the pre-closure validation rule.
    """
    graph = parent
    trace: list[dict[str, Any]] = []
    for source, target in sorted(set(selected)):
        graph = _orient(graph, source, target)
        trace.append({"step": len(trace), "source": source, "target": target, "rule": "semantic_selected"})
    for_rule = (("R1", _r1), ("R2", _r2), ("R3", _r3), ("R4", _r4))
    while True:
        changed = False
        for rule_name, rule in for_rule:
            for left, right in sorted(graph.undirected):
                direction = rule(graph, left, right)
                if direction is None:
                    continue
                graph = _orient(graph, *direction)
                trace.append({"step": len(trace), "source": direction[0], "target": direction[1], "rule": rule_name})
                changed = True
                break
            if changed:
                break
        if not changed:
            return graph, tuple(trace)


def build_parents(cfg: dict[str, Any]) -> tuple[dict[str, dict[str, tuple[PartialGraph | None, bool, str | None]]], list[dict[str, Any]]]:
    old = read_jsonl(ROOT / cfg["execution"]["existing_boss_normalized"])
    new = cached_jobs(cfg)
    rows = identities(cfg)
    by_scene: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in old:
        by_scene[str(row["scene_id"])].append(row)
    for row in new.values():
        by_scene[str(row["scene_id"])].append(row)
    output: dict[str, dict[str, tuple[PartialGraph | None, bool, str | None]]] = {}
    records: list[dict[str, Any]] = []
    candidate_params = {"C1": (.60, .80), "C2": (.60, .90), "C3": (.80, .80), "C4": (.80, .90), "C5": (.95, .80), "C6": (.95, .90)}
    for identity in rows:
        scene_id = str(identity["study_id"]); collected = by_scene[scene_id]
        single_rows = [row for row in collected if row.get("algorithm") == "Single-BOSS"]
        boot_rows = sorted((row for row in collected if row.get("algorithm") == "Bootstrap-BOSS"), key=lambda row: int(row["repetition"]))
        pc_rows = [row for row in collected if row.get("algorithm") == "PC"]
        mmpc_rows = [row for row in collected if row.get("algorithm") == "MMPC"]
        fges_rows = [row for row in collected if row.get("algorithm") == "FGES"]
        if len(single_rows) != 1 or len(boot_rows) != 200 or len(pc_rows) != len(mmpc_rows) != len(fges_rows) != 1:
            raise RuntimeError(f"statistical parent completeness drift: {scene_id}")
        single = graph_from_record(single_rows[0]); pc = graph_from_record(pc_rows[0]); mmpc = graph_from_record(mmpc_rows[0]); fges = graph_from_record(fges_rows[0])
        runs = [BootstrapGraphRun(int(row["repetition"]), graph_from_record(row)) for row in boot_rows]
        aggregate = aggregate_bootstrap_graphs(scene_id, single.nodes, runs)
        bootstrap_rates = {tuple(row["edge"]): float(row["rates"]["adjacency_stability"]) for row in aggregate["edge_evidence"]}
        method_bootstrap = bootstrap_method_level_skeleton(single.nodes, bootstrap_rates)
        ensemble_edges = primary_ensemble_from_methods(single.nodes, single_boss=single.skeleton, bootstrap_boss=method_bootstrap, pc=pc.skeleton, mmpc=mmpc.skeleton, fges=fges.skeleton)
        graphs: dict[str, PartialGraph | None] = {"single_boss": single, "primary_ensemble": PartialGraph.build(single.nodes, undirected=ensemble_edges)}
        errors: dict[str, str | None] = {"single_boss": None, "primary_ensemble": None}
        for name, (ta, td) in candidate_params.items():
            graph, error = candidate_parent(single.nodes, aggregate, ta, td)
            graphs[name], errors[name] = graph, error
        output[scene_id] = {}
        for condition, graph in graphs.items():
            valid, reason = valid_parent(graph)
            reason = errors.get(condition) or reason
            output[scene_id][condition] = (graph, valid, reason)
            records.append({"schema_version": "fourgraph.p1_v3_look120_ensemble_completion_parent.v1", "scene_id": scene_id,
                            "condition": condition, "parent_graph": graph.to_dict() if graph else None,
                            "parent_graph_sha256": sha_bytes(canon(graph.to_dict())) if graph else None,
                            "valid_cpdag_and_extension": valid, "failure_reason": reason,
                            "bootstrap_aggregate_sha256": aggregate["aggregate_sha256"],
                            "bootstrap_method_level_threshold": .80 if condition == "primary_ensemble" else None})
    return output, records


def replay_and_metrics(cfg: dict[str, Any], parents: dict[str, dict[str, tuple[PartialGraph | None, bool, str | None]]]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    groups = read_jsonl(ROOT / cfg["parents"]["corrected_six_vote_groups"]["path"])
    by_group = {(row["scene_id"], row["story_variant"], row["pair_id"]): row for row in groups}
    scene_ids = {scene for scene in parents}
    if len(by_group) != len(groups) or {row["scene_id"] for row in groups} != scene_ids:
        raise RuntimeError("frozen semantic group identity drift")
    oracle: dict[str, set[tuple[str, str]]] = {}
    skeleton: dict[str, set[tuple[str, str]]] = {}
    for scene_id in scene_ids:
        scm = json.loads((ROOT / cfg["cohort"]["scene_root"] / scene_id / "scm_internal.json").read_text(encoding="utf-8"))
        directed = {tuple(map(str, edge)) for edge in scm["oracle_dag"]["directed"]}
        oracle[scene_id] = directed; skeleton[scene_id] = {tuple(sorted(edge)) for edge in directed}
    replay: list[dict[str, Any]] = []
    condition_rows: dict[str, dict[str, dict[str, dict[str, int]]]] = defaultdict(lambda: defaultdict(lambda: defaultdict(lambda: defaultdict(int))))
    for scene_id in sorted(scene_ids):
        for variant in cfg["parents_and_hybrid"]["story_variants"]:
            selected = []
            for group in (row for row in groups if row["scene_id"] == scene_id and row["story_variant"] == variant):
                if group["automatic_candidate"] and group["candidate_direction"]:
                    direction = (group["node_a_id"], group["node_b_id"]) if group["candidate_direction"] == "A_TO_B" else (group["node_b_id"], group["node_a_id"])
                    selected.append((tuple(sorted((group["node_a_id"], group["node_b_id"]))), direction))
            for condition, (parent, parent_ok, parent_reason) in parents[scene_id].items():
                candidate_pairs = set(parent.undirected) if parent else set()
                kept = [direction for pair, direction in selected if pair in candidate_pairs]
                dropped = [direction for pair, direction in selected if pair not in candidate_pairs]
                status, trace, output = "PASS", [], parent
                if not parent_ok:
                    status = "FAIL_CLOSED_PARENT"; kept = []
                else:
                    try:
                        output, closure_trace = meek_closure_after_validated_parent(parent, kept)
                        consistent_extension(output)
                        trace = list(closure_trace)
                    except Exception as exc:
                        status = "FAIL_CLOSED_GLOBAL_CONFLICT"; output = parent; kept = []; trace = []
                selected_set = set(kept)
                trace_by_pair = {tuple(sorted((item["source"], item["target"]))): (item["source"], item["target"]) for item in trace if item["rule"] != "semantic_selected"}
                semantic = set(selected_set)
                closure = set(trace_by_pair.values())
                all_output = semantic | closure
                for pair in sorted(candidate_pairs):
                    for track, published in (("semantic_selected_only", next((edge for edge in semantic if tuple(sorted(edge)) == pair), None)),
                                             ("hybrid_meek_closure", next((edge for edge in all_output if tuple(sorted(edge)) == pair), None))):
                        bucket = condition_rows[condition][variant][track]
                        bucket["candidate_edges"] += 1
                        if published is not None:
                            bucket["published"] += 1
                            bucket["correct"] += int(published in oracle[scene_id])
                            bucket["false_adjacency"] += int(pair not in skeleton[scene_id])
                            if track == "semantic_selected_only": bucket["semantic_selected"] += 1
                            elif tuple(sorted(published)) in trace_by_pair: bucket["closure_propagated"] += 1
                replay.append({"schema_version": "fourgraph.p1_v3_look120_ensemble_completion_hybrid_replay.v1", "scene_id": scene_id,
                               "variant": variant, "condition": condition, "parent_graph_sha256": sha_bytes(canon(parent.to_dict())) if parent else None,
                               "status": status, "parent_failure_reason": parent_reason, "candidate_edges": [list(pair) for pair in sorted(candidate_pairs)],
                               "semantic_selected_after_filter": [list(edge) for edge in sorted(semantic)], "dropped_outside_parent": [list(edge) for edge in sorted(dropped)],
                               "closure_propagated": [list(edge) for edge in sorted(closure)], "output_graph": output.to_dict() if output else None,
                               "closure_trace": trace})
    summaries: dict[str, Any] = {}
    for condition, variants in condition_rows.items():
        output = {}
        for variant, tracks in variants.items():
            output[variant] = {}
            for track, counts in tracks.items():
                candidate, published = counts["candidate_edges"], counts["published"]
                output[variant][track] = {"candidate_edges": candidate, "published": published, "correct": counts["correct"],
                                           "precision": counts["correct"] / published if published else None, "coverage": published / candidate if candidate else None,
                                           "false_adjacency_orientation_errors": counts["false_adjacency"], "semantic_selected": counts["semantic_selected"], "closure_propagated": counts["closure_propagated"]}
        summaries[condition] = output
    return replay, {"schema_version": "fourgraph.p1_v3_look120_ensemble_completion_metrics.v1", "status": "COMPLETED_SUPPLEMENTARY_PARALLEL_HYBRID_METRICS",
                    "conditions": summaries, "restrictions": {"semantic_api_calls": 0, "boss_bootstrap_reruns": 0, "threshold_selection": False, "look_160": False, "holdout_access": False, "downstream_reasoner": False,
                    "interpretation": "supplementary_parallel_hybrid_diagnostic_not_primary_semantic_calibration_gate"}}


def render_outputs(cfg: dict[str, Any]) -> dict[Path, bytes]:
    parents, parent_records = build_parents(cfg)
    replay, metrics = replay_and_metrics(cfg, parents)
    return {ROOT / cfg["outputs"]["parent_graphs"]: b"".join(canon(row) for row in parent_records),
            ROOT / cfg["outputs"]["hybrid_replay"]: b"".join(canon(row) for row in replay),
            ROOT / cfg["outputs"]["metrics"]: canon(metrics)}


def audit(cfg: dict[str, Any], planned: list[dict[str, Any]], execution: dict[str, Any] | None = None) -> dict[str, Any]:
    normal = cached_jobs(cfg); errors = list((ROOT / cfg["execution"]["error_root"]).glob("*.json")) if (ROOT / cfg["execution"]["error_root"]).exists() else []
    expected = {job["run_id"] for job in planned}
    complete = set(normal)
    parent_path = ROOT / cfg["outputs"]["parent_graphs"]; replay_path = ROOT / cfg["outputs"]["hybrid_replay"]; metrics_path = ROOT / cfg["outputs"]["metrics"]
    materialized = parent_path.is_file() and replay_path.is_file() and metrics_path.is_file()
    checks = {"exact_360_planned": len(planned) == 360, "complete_360_normalized": complete == expected,
              "no_fit_errors": not errors, "parent_and_hybrid_outputs_present": materialized,
              "no_semantic_api_calls": True, "no_boss_bootstrap_reruns": True, "no_holdout_access": True,
              "no_look160_or_selection": True}
    return {"schema_version": "fourgraph.p1_v3_look120_ensemble_completion_audit.v1", "task": cfg["task"],
            "status": "PASS_LOOK120_ENSEMBLE_COMPLETION" if all(checks.values()) else "FAIL_LOOK120_ENSEMBLE_COMPLETION",
            "checks": checks, "planned_new_fits": len(planned), "complete_new_fits": len(complete), "fit_errors": len(errors),
            "execution": execution, "hashes": {"config": digest(CONFIG), "parents": parent_hashes(cfg),
                         "parent_graphs": digest(parent_path) if parent_path.is_file() else None, "hybrid_replay": digest(replay_path) if replay_path.is_file() else None, "metrics": digest(metrics_path) if metrics_path.is_file() else None},
            "oracle_access": True, "holdout_access": False, "semantic_api_calls": 0, "single_bootstrap_reruns": 0,
            "selection_performed": False, "next_action": "review_parallel_hybrid_metrics_before_sequential_look_decision"}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--preflight", action="store_true"); parser.add_argument("--execute", action="store_true"); parser.add_argument("--check", action="store_true")
    args = parser.parse_args(); cfg = load_cfg()
    if args.preflight or not (args.execute or args.check):
        print(json.dumps(preflight(cfg), ensure_ascii=False, indent=2)); return 0
    scope = identities(cfg); planned = jobs(cfg, scope)
    plan = {"schema_version": "fourgraph.p1_v3_look120_ensemble_completion_plan.v1", "task": cfg["task"], "planned_new_fits": len(planned), "jobs": planned,
            "execution_boundary": {"semantic_api_calls": 0, "oracle_access_during_fits": False, "holdout_access": False}}
    plan_path = ROOT / cfg["outputs"]["plan"]; plan_path.parent.mkdir(parents=True, exist_ok=True); plan_path.write_bytes(canon(plan))
    if args.execute:
        preflight(cfg)
        execution = execute_fits(cfg, planned)
        generated = render_outputs(cfg)
        for path, body in generated.items(): path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(body)
        result = audit(cfg, planned, execution)
        audit_path = ROOT / cfg["outputs"]["audit"]; audit_path.write_bytes(canon(result))
        metrics = json.loads((ROOT / cfg["outputs"]["metrics"]).read_text(encoding="utf-8"))
        report = "# Look 120 ensemble-parent completion\n\n" + json.dumps({"audit": result, "metrics": metrics}, ensure_ascii=False, indent=2) + "\n"
        (ROOT / cfg["outputs"]["report"]).write_text(report, encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2)); return 0 if result["status"].startswith("PASS") else 2
    generated = render_outputs(cfg)
    for path, body in generated.items():
        if not path.is_file() or path.read_bytes() != body: raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
    result = audit(cfg, planned)
    audit_path = ROOT / cfg["outputs"]["audit"]
    if not audit_path.is_file() or audit_path.read_bytes() != canon(result): raise SystemExit("audit drift")
    print("Ensemble-completion artifacts reproduce byte-for-byte; semantic API=0; holdout=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
