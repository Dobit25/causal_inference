"""Offline, read-only replay of the authorized CausalArena 3-file smoke artifacts."""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]

import run_p1_v4_causalarena_statistical_smoke as smoke  # noqa: E402
from fourgraph.partial_graph import PartialGraph  # noqa: E402


OUTPUT = ROOT / "data/manifests/p1_v4_causalarena_statistical_smoke_dispatch_final_audit.json"


def distribution(values: list[float]) -> dict:
    ordered = sorted(values)
    if not ordered:
        raise ValueError("Empty resource distribution")
    def nearest(p: float) -> float:
        return ordered[min(len(ordered) - 1, max(0, round((len(ordered) - 1) * p)))]
    return {"count": len(ordered), "min": ordered[0], "median": statistics.median(ordered),
            "p95": nearest(.95), "max": ordered[-1], "sum": sum(ordered)}


def audit() -> dict:
    cfg = smoke.load_config(smoke.CONFIG)
    plan, readiness = smoke.build_plan(cfg)
    smoke._authorized(cfg, plan, readiness)
    plan_path = ROOT / cfg["outputs"]["plan"]
    readiness_path = ROOT / cfg["outputs"]["readiness_audit"]
    if plan_path.read_bytes() != smoke.canonical(plan) or readiness_path.read_bytes() != smoke.canonical(readiness):
        raise ValueError("Frozen successor plan/readiness byte replay failed")
    root = ROOT / cfg["outputs"]["runtime_root"]
    planned = {job["run_id"]: job for job in plan["jobs"]}
    if len(planned) != 618:
        raise ValueError("Plan cardinality drift")
    for kind in ("attempts", "worker", "raw", "normalized", "resources"):
        observed = {path.stem for path in (root / kind).glob("*.json")}
        if observed != set(planned):
            raise ValueError(f"{kind} artifact identity set differs from exact 618-job plan")
    if (root / "errors").exists() and any((root / "errors").glob("*.json")):
        raise ValueError("Execution error artifacts present")
    algorithm_counts = Counter()
    statuses = Counter()
    by_algorithm: dict[str, dict[str, list[float]]] = defaultdict(lambda: {"wall": [], "peak_mib": []})
    by_scene: dict[str, dict[str, list[float]]] = defaultdict(lambda: {"wall": [], "peak_mib": []})
    raw_hashes: dict[str, str] = {}
    normalized_hashes: dict[str, str] = {}
    resource_hashes: dict[str, str] = {}
    cap = cfg["resources"]["worker_job_memory_mib"]
    max_seconds = cfg["resources"]["worker_timeout_seconds"]
    for run_id, job in planned.items():
        paths = smoke._runtime_paths(cfg, run_id)
        attempt = json.loads(paths["attempts"].read_text(encoding="utf-8"))
        worker_bytes = paths["worker"].read_bytes()
        raw_bytes = paths["raw"].read_bytes()
        normalized_bytes = paths["normalized"].read_bytes()
        resource_bytes = paths["resources"].read_bytes()
        worker = json.loads(worker_bytes)
        normalized = json.loads(normalized_bytes)
        resource = json.loads(resource_bytes)
        if (attempt != {"run_id": run_id, "plan_sha256": readiness["plan_sha256"],
                        "status": "ATTEMPT_STARTED_NO_AUTOMATIC_RETRY"}
                or worker_bytes != raw_bytes or worker["run_id"] != run_id or worker["job"] != job
                or normalized["run_id"] != run_id or normalized["raw_sha256"] != smoke.sha(raw_bytes)
                or normalized["resource_sha256"] != smoke.sha(resource_bytes)
                or normalized["source_sha256"] != job["source_sha256"]
                or normalized["projected_data_sha256"] != job["projected_data_sha256"]
                or normalized["algorithm"] != job["algorithm"]
                or normalized["repetition"] != job["repetition"]
                or normalized["source_identity"] != job["source_identity"]
                or normalized["graph"] != worker["graph"]
                or resource["run_id"] != run_id or resource["returncode"] != 0
                or resource["wall_seconds"] <= 0 or resource["wall_seconds"] > max_seconds
                or resource["peak_job_memory_bytes"] <= 0
                or resource["peak_job_memory_bytes"] > cap * 1024 * 1024):
            raise ValueError(f"Artifact/hash/resource mismatch for {run_id}")
        graph = normalized["graph"]
        if graph["nodes"] != job["canonical_nodes"]:
            raise ValueError(f"Canonical node universe changed in {run_id}")
        partial = PartialGraph.build(graph["nodes"], graph["directed"], graph["undirected"])
        if job["algorithm"] == "MMPC":
            if graph["graph_type"] != "skeleton" or partial.directed:
                raise ValueError(f"Invalid MMPC skeleton in {run_id}")
        elif graph["graph_type"] != "cpdag":
            raise ValueError(f"Non-CPDAG result for {run_id}")
        if worker["status"] != normalized["status"] or worker["status"] not in {"VALID", "INVALID_NO_VOTE"}:
            raise ValueError(f"Worker/normalized graph status mismatch for {run_id}")
        statuses[normalized["status"]] += 1
        algorithm_counts[job["algorithm"]] += 1
        wall = float(resource["wall_seconds"])
        peak = resource["peak_job_memory_bytes"] / 1024**2
        by_algorithm[job["algorithm"]]["wall"].append(wall)
        by_algorithm[job["algorithm"]]["peak_mib"].append(peak)
        by_scene[job["source_identity"]]["wall"].append(wall)
        by_scene[job["source_identity"]]["peak_mib"].append(peak)
        raw_hashes[run_id] = smoke.sha(raw_bytes)
        normalized_hashes[run_id] = smoke.sha(normalized_bytes)
        resource_hashes[run_id] = smoke.sha(resource_bytes)
    if algorithm_counts != Counter(plan["jobs_by_algorithm"]) or sum(statuses.values()) != 618:
        raise ValueError("Method or graph-status counts do not match plan")
    aggregate_summaries = []
    aggregate_paths = list((root / "aggregates").glob("*.json"))
    if len(aggregate_paths) != 3:
        raise ValueError("Expected exactly three ensemble masks")
    for scene_id in sorted(by_scene):
        path = root / "aggregates" / f"{scene_id}.json"
        source_jobs = [job for job in plan["jobs"] if job["source_identity"] == scene_id]
        expected = smoke._aggregate_scene(cfg, source_jobs)
        if path.read_bytes() != smoke.canonical(expected):
            raise ValueError(f"Ensemble mask replay failed for {scene_id}")
        aggregate_summaries.append({"source_identity": scene_id, "status": expected["status"],
                                    "allowed_edge_count": len(expected["allowed_edges"]),
                                    "invalid_methods": expected["invalid_methods"],
                                    "mask_sha256": smoke.file_sha(path)})
    def digest_mapping(mapping: dict[str, str]) -> str:
        return hashlib.sha256(smoke.canonical(mapping)).hexdigest().upper()
    return {"schema_version": "fourgraph.p1_v4_causalarena_statistical_smoke_final_audit.v1",
            "status": "PASS_STATISTICAL_ONLY_SMOKE",
            "plan_sha256": smoke.file_sha(plan_path),
            "readiness_audit_sha256": smoke.file_sha(readiness_path),
            "live_authorization_sha256": smoke.file_sha(ROOT / cfg["outputs"]["live_authorization"]),
            "planned_jobs": 618, "recorded_attempts": 618, "completed_raw": 618,
            "completed_normalized": 618, "completed_resource_logs": 618,
            "retry_count": 0, "execution_error_count": 0,
            "graph_status_counts": dict(sorted(statuses.items())),
            "algorithm_counts": dict(sorted(algorithm_counts.items())),
            "by_algorithm": {name: {"wall_seconds": distribution(rows["wall"]),
                                    "peak_memory_mib": distribution(rows["peak_mib"])}
                             for name, rows in sorted(by_algorithm.items())},
            "by_scene": {name: {"wall_seconds": distribution(rows["wall"]),
                                "peak_memory_mib": distribution(rows["peak_mib"])}
                         for name, rows in sorted(by_scene.items())},
            "ensemble_masks": aggregate_summaries,
            "raw_hash_map_sha256": digest_mapping(raw_hashes),
            "normalized_hash_map_sha256": digest_mapping(normalized_hashes),
            "resource_hash_map_sha256": digest_mapping(resource_hashes),
            "predecessor_failed_attempt_retained": smoke.verify_predecessor(cfg)["old_attempts"] == 1,
            "reference_graph_reads": 0, "semantic_api_calls": 0,
            "p1v4_validation_oracle_access": 0, "p1v4_holdout_access": 0,
            "benchmark_accuracy_scored": False,
            "full_250_file_execution_authorized": False}


def main() -> None:
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = smoke.canonical(audit())
    if args.write:
        if OUTPUT.exists():
            raise SystemExit("Final audit already exists; use --check")
        OUTPUT.write_bytes(result)
    elif OUTPUT.read_bytes() != result:
        raise SystemExit("Final audit byte-for-byte replay failed")
    print(json.dumps({"status": "PASS", "audit_sha256": smoke.file_sha(OUTPUT), "jobs": 618}))


if __name__ == "__main__":
    main()
