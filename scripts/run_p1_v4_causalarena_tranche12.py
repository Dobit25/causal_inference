"""Frozen 12-file CausalArena statistical tranche runner; dry-run/live separated."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]

import run_p1_v4_causalarena_statistical_smoke as smoke  # noqa: E402
from causalarena_smoke_resources import run_guarded  # noqa: E402
from fourgraph.p1_v4_adaptive_ensemble import decide_valid_method_ensemble  # noqa: E402


CONFIG = ROOT / "configs/p1_v4_causalarena_tranche12_runner_readiness.yaml"
METHODS = smoke.METHODS


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def file_sha(path: Path) -> str:
    return sha(path.read_bytes())


def canonical(obj: dict) -> bytes:
    return (json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load_config() -> dict:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    if cfg["schema_version"] != "fourgraph.p1_v4_causalarena_tranche12_runner_readiness.v1":
        raise ValueError("Unknown tranche runner configuration")
    return cfg


def check_dependencies(cfg: dict) -> tuple[list[dict], dict]:
    for name in ("parent_design", "exact_inputs", "parent_audit", "algorithm_manifest"):
        pin = cfg[name]
        if file_sha(ROOT / pin["path"]) != pin["sha256"]:
            raise ValueError(f"Pinned tranche dependency changed: {name}")
    if any(cfg["boundary"].values()):
        raise ValueError("Dry-run config cannot authorize execution or protected access")
    parent = yaml.safe_load((ROOT / cfg["parent_design"]["path"]).read_text(encoding="utf-8"))
    parent_audit = json.loads((ROOT / cfg["parent_audit"]["path"]).read_text(encoding="utf-8"))
    if (parent["status"] != "DESIGN_ONLY_NO_LIVE_AUTHORIZATION"
            or parent_audit["status"] != "PASS_DESIGN_FREEZE_EXECUTION_NOT_AUTHORIZED"
            or parent_audit["actual_statistical_fits"] != 0):
        raise ValueError("Parent tranche design/audit not in frozen pre-execution state")
    baseline = yaml.safe_load((ROOT / cfg["baseline_environment_freeze"]).read_text(encoding="utf-8"))
    if (baseline["same_input_contract"]["exact_manifest_sha256"] != cfg["exact_inputs"]["sha256"]
            or baseline["execution"]["baseline_fits_authorized"]
            or baseline["execution"]["reference_graph_reads_authorized"]):
        raise ValueError("Baseline version/environment freeze input or execution boundary drift")
    rows = [json.loads(line) for line in
            (ROOT / cfg["exact_inputs"]["path"]).read_text(encoding="utf-8").splitlines() if line]
    if (len(rows) != 12 or len({row["source_identity"] for row in rows}) != 12
            or Counter(row["repeat"] for row in rows) != {1: 3, 2: 3, 3: 3, 4: 3}):
        raise ValueError("Exact tranche identity cardinality/replicate distribution changed")
    for row in rows:
        path = ROOT / row["local_source_path"]
        if not path.is_file() or file_sha(path) != row["source_sha256"] or path.stat().st_size != row["source_bytes"]:
            raise ValueError(f"Exact tranche source missing or changed: {row['source_identity']}")
        if "obs_only_repeats_001_004" not in row["local_source_path"]:
            raise ValueError("Tranche runner must use frozen rep001-004 source path")
    return rows, baseline


def build_plan(cfg: dict) -> tuple[dict, dict]:
    rows, baseline = check_dependencies(cfg)
    environment = smoke.check_environment(cfg)
    alg = yaml.safe_load((ROOT / cfg["algorithm_manifest"]["path"]).read_text(encoding="utf-8"))
    contract = cfg["statistical_contract"]
    if (alg["methods"]["bootstrap_boss"]["repetitions"] != contract["bootstrap_boss_repetitions"]
            or alg["methods"]["bootstrap_boss"]["sample_size"] != contract["bootstrap_resample_rows"]
            or contract["method_level_bootstrap_adjacency_stability"] != .8):
        raise ValueError("Tranche statistical settings differ from frozen algorithm manifest")
    dependencies = {path: file_sha(ROOT / path) for path in (
        cfg["baseline_environment_freeze"], "scripts/causalarena_smoke_fit_worker.py",
        "scripts/causalarena_tranche12_fit_worker.py", "scripts/causalarena_smoke_resources.py",
        "scripts/run_p1_v4_causalarena_tranche12.py", "scripts/adapters/tetrad_adapter.py",
        "scripts/adapters/mmpc_adapter.py", "src/fourgraph/causalarena_cpdag_validator.py",
        "src/fourgraph/causalarena_exported_table_adapter.py", "src/fourgraph/p1_v4_adaptive_ensemble.py")}
    config_hash = file_sha(CONFIG)
    jobs = []
    for row in rows:
        for method in METHODS:
            for repetition in range(200 if method == "Bootstrap-BOSS" else 1):
                job = {"source_identity": row["source_identity"], "scm_id": row["scm_id"],
                       "repeat": row["repeat"], "algorithm": method, "repetition": repetition,
                       "source_relative_path": row["source_relative_path"],
                       "local_source_path": row["local_source_path"],
                       "source_sha256": row["source_sha256"],
                       "projected_data_sha256": row["projected_data_sha256"],
                       "node_order_sha256": row["observed_node_order_sha256"],
                       "canonical_nodes": [f"X{i:03d}" for i in range(row["exported_nodes"])],
                       "config_sha256": config_hash}
                job["run_id"] = sha(canonical(job))
                jobs.append(job)
    if len(jobs) != 2472 or len({job["run_id"] for job in jobs}) != 2472:
        raise ValueError("Tranche plan must contain exactly 2,472 unique execution identities")
    plan = {"schema_version": "fourgraph.p1_v4_causalarena_tranche12_execution_plan.v1",
            "status": "FROZEN_DRY_RUN_LIVE_LOCKED", "config_sha256": config_hash,
            "dependency_hashes": dependencies, "files": 12, "planned_jobs": 2472,
            "jobs_by_algorithm": {name: sum(job["algorithm"] == name for job in jobs) for name in METHODS},
            "jobs": jobs}
    resources = cfg["resources"]
    if (resources["concurrency"] != 1 or not resources["no_automatic_retry"]
            or resources["minimum_free_disk_mib_before_each_fit"] < 2048
            or resources["total_tranche_wall_seconds"] != 10800):
        raise ValueError("Tranche resource/stop policy drift")
    audit = {"schema_version": "fourgraph.p1_v4_causalarena_tranche12_runner_readiness_audit.v1",
             "checkpoint": cfg["checkpoint"], "status": "PASS_DRY_RUN_STATISTICAL_RUNNER_LIVE_LOCKED",
             "config_sha256": config_hash, "plan_sha256": sha(canonical(plan)),
             "exact_input_manifest_sha256": cfg["exact_inputs"]["sha256"],
             "baseline_environment_manifest_sha256": dependencies[cfg["baseline_environment_freeze"]],
             "baseline_version_targets_pinned": True,
             "baseline_runtime_and_checkpoint_artifacts_ready": False,
             "environment": environment, "resources": resources, "planned_files": 12,
             "planned_jobs": 2472, "actual_statistical_fits": 0,
             "live_statistical_authorization": False, "baseline_fits": 0,
             "semantic_api_calls": 0, "reference_graph_reads": 0,
             "p1v4_validation_oracle_access": 0, "p1v4_holdout_access": 0,
             "full_250_file_execution_authorized": False,
             "baseline_execution_decision": baseline["decision"]}
    return plan, audit


def runtime_paths(cfg: dict, run_id: str) -> dict[str, Path]:
    base = ROOT / cfg["outputs"]["runtime_root"]
    return {name: base / name / f"{run_id}.json" for name in
            ("attempts", "worker", "raw", "normalized", "resources", "errors")}


def authorized(cfg: dict, plan: dict, audit: dict) -> None:
    path = ROOT / cfg["outputs"]["live_authorization"]
    if not path.is_file():
        raise RuntimeError("Separate tranche-12 live authorization is absent")
    grant = json.loads(path.read_text(encoding="utf-8"))
    expected = {"status": "AUTHORIZED_P1V4_CAUSALARENA_TRANCHE12_STATISTICAL_EXECUTION",
                "explicit_user_authorization": True, "plan_sha256": sha(canonical(plan)),
                "readiness_audit_sha256": sha(canonical(audit)), "maximum_planned_identities": 2472,
                "baseline_fits_authorized": False, "semantic_api_calls_authorized": False,
                "reference_graph_access_authorized": False, "p1v4_holdout_access_authorized": False}
    if any(grant.get(key) != value for key, value in expected.items()):
        raise RuntimeError("Tranche live authorization fields/hash do not match frozen readiness")


def edges(graph: dict) -> set[tuple[str, str]]:
    return {tuple(sorted(edge)) for edge in graph["directed"] + graph["undirected"]}


def aggregate_scene(cfg: dict, jobs: list[dict]) -> dict:
    by_method = {(job["algorithm"], job["repetition"]): job for job in jobs}
    def norm(job: dict) -> dict:
        path = runtime_paths(cfg, job["run_id"])["normalized"]
        if not path.is_file():
            raise RuntimeError("Cannot aggregate missing tranche method artifact")
        return json.loads(path.read_text(encoding="utf-8"))
    bootstrap = [norm(by_method[("Bootstrap-BOSS", rep)]) for rep in range(200)]
    counts: dict[tuple[str, str], int] = {}
    vote = None
    if all(row["status"] == "VALID" for row in bootstrap):
        for row in bootstrap:
            for edge in edges(row["graph"]):
                counts[edge] = counts.get(edge, 0) + 1
        vote = {edge for edge, count in counts.items() if count / 200 >= .8}
    votes = {"Bootstrap-BOSS": vote}
    for method in ("Single-BOSS", "PC", "MMPC", "FGES"):
        row = norm(by_method[(method, 0)])
        votes[method] = edges(row["graph"]) if row["status"] == "VALID" else None
    decision = decide_valid_method_ensemble(votes)
    return {"schema_version": "fourgraph.p1_v4_causalarena_tranche12_ensemble_mask.v1",
            "source_identity": jobs[0]["source_identity"], "status": decision.status,
            "valid_methods": list(decision.valid_methods), "invalid_methods": list(decision.invalid_methods),
            "majority": f"{decision.threshold}/{decision.denominator}" if decision.threshold else None,
            "allowed_edges": [list(edge) for edge in sorted(decision.allowed_edges)],
            "bootstrap_adjacency_counts": [{"edge": list(edge), "count": counts[edge]}
                                           for edge in sorted(counts)]}


def write_once(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        if path.read_bytes() != data:
            raise RuntimeError(f"Frozen tranche artifact drift: {path}")
        return
    path.write_bytes(data)


def finalize(job: dict, cfg: dict) -> None:
    paths = runtime_paths(cfg, job["run_id"])
    worker_bytes = paths["worker"].read_bytes()
    worker = json.loads(worker_bytes)
    if worker["run_id"] != job["run_id"] or worker["job"] != job or worker["status"] not in {"VALID", "INVALID_NO_VOTE"}:
        raise RuntimeError("Malformed tranche worker output")
    write_once(paths["raw"], worker_bytes)
    normalized = {"schema_version": "fourgraph.p1_v4_causalarena_tranche12_normalized_fit.v1",
                  "run_id": job["run_id"], "source_identity": job["source_identity"],
                  "algorithm": job["algorithm"], "repetition": job["repetition"],
                  "status": worker["status"], "graph": worker["graph"],
                  "validation_error": worker["validation_error"], "source_sha256": job["source_sha256"],
                  "projected_data_sha256": job["projected_data_sha256"],
                  "raw_sha256": sha(worker_bytes), "resource_sha256": file_sha(paths["resources"])}
    write_once(paths["normalized"], canonical(normalized))


def run_job(job: dict, cfg: dict, plan: dict, mask: Path | None, deadline: float) -> None:
    paths = runtime_paths(cfg, job["run_id"])
    if paths["normalized"].is_file():
        return
    if paths["errors"].exists() or paths["attempts"].exists():
        raise RuntimeError("Prior tranche attempt requires explicit incident disposition")
    if time.monotonic() >= deadline:
        raise TimeoutError("Registered tranche wall ceiling reached before next fit")
    free_disk = shutil.disk_usage(ROOT).free
    if free_disk < cfg["resources"]["minimum_free_disk_mib_before_each_fit"] * 1024**2:
        raise RuntimeError("Free disk below frozen tranche minimum")
    marker = {"run_id": job["run_id"], "plan_sha256": sha(canonical(plan)),
              "status": "ATTEMPT_STARTED_NO_AUTOMATIC_RETRY"}
    write_once(paths["attempts"], canonical(marker))
    command = [cfg["environment"]["python_executable"],
               str(ROOT / "scripts/causalarena_tranche12_fit_worker.py"),
               "--config", str(CONFIG), "--plan", str(ROOT / cfg["outputs"]["plan"]),
               "--authorization", str(ROOT / cfg["outputs"]["live_authorization"]),
               "--run-id", job["run_id"], "--output", str(paths["worker"])]
    if mask:
        command.extend(("--allowed-mask", str(mask)))
    try:
        result = run_guarded(command,
                             timeout_seconds=min(cfg["resources"]["worker_timeout_seconds"],
                                                 max(1, int(deadline - time.monotonic()))),
                             job_memory_bytes=cfg["resources"]["worker_job_memory_mib"] * 1024**2,
                             minimum_free_bytes=cfg["resources"]["minimum_free_physical_memory_mib_before_each_fit"] * 1024**2)
        record = {"run_id": job["run_id"], "returncode": result.returncode,
                  "wall_seconds": result.wall_seconds, "peak_job_memory_bytes": result.peak_job_memory_bytes,
                  "available_memory_before_bytes": result.available_memory_before_bytes,
                  "free_disk_before_bytes": free_disk, "stdout_sha256": sha(result.stdout),
                  "stderr_sha256": sha(result.stderr),
                  "stdout_tail": result.stdout[-4000:].decode("utf-8", "replace"),
                  "stderr_tail": result.stderr[-4000:].decode("utf-8", "replace")}
        write_once(paths["resources"], canonical(record))
        if result.returncode:
            raise RuntimeError(f"Tranche worker failed with exit code {result.returncode}")
        finalize(job, cfg)
    except Exception as exc:
        write_once(paths["errors"], canonical({"run_id": job["run_id"],
                                                "error_type": type(exc).__name__, "error": str(exc)}))
        raise


def execute(cfg: dict, plan: dict, audit: dict) -> None:
    authorized(cfg, plan, audit)
    deadline = time.monotonic() + cfg["resources"]["total_tranche_wall_seconds"]
    groups: dict[str, list[dict]] = {}
    for job in plan["jobs"]:
        groups.setdefault(job["source_identity"], []).append(job)
    for identity, jobs in groups.items():
        for job in jobs:
            if not job["algorithm"].startswith("Constrained-"):
                run_job(job, cfg, plan, None, deadline)
        aggregate = aggregate_scene(cfg, jobs)
        mask = ROOT / cfg["outputs"]["runtime_root"] / "aggregates" / f"{identity}.json"
        write_once(mask, canonical(aggregate))
        if not aggregate["status"].startswith("VALID_"):
            raise RuntimeError(f"Scene ensemble failed closed: {identity}: {aggregate['status']}")
        for job in jobs:
            if job["algorithm"].startswith("Constrained-"):
                run_job(job, cfg, plan, mask, deadline)


def main() -> None:
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--dry-run", action="store_true")
    modes.add_argument("--check", action="store_true")
    modes.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    cfg = load_config()
    plan, audit = build_plan(cfg)
    plan_path = ROOT / cfg["outputs"]["plan"]
    audit_path = ROOT / cfg["outputs"]["readiness_audit"]
    if args.dry_run:
        if plan_path.exists() or audit_path.exists() or (ROOT / cfg["outputs"]["runtime_root"]).exists():
            raise SystemExit("Tranche readiness/runtime artifact already exists")
        plan_path.write_bytes(canonical(plan))
        audit_path.write_bytes(canonical(audit))
    else:
        if plan_path.read_bytes() != canonical(plan) or audit_path.read_bytes() != canonical(audit):
            raise SystemExit("Tranche plan/readiness byte replay failed")
        if args.check and (ROOT / cfg["outputs"]["runtime_root"]).exists():
            raise SystemExit("Dry-run check cannot claim zero fits after runtime exists")
        if args.execute:
            execute(cfg, plan, audit)
    print(json.dumps({"status": audit["status"] if not args.execute else "EXECUTION_RETURNED",
                      "files": plan["files"], "planned_jobs": plan["planned_jobs"],
                      "jobs_by_algorithm": plan["jobs_by_algorithm"], "plan_sha256": audit["plan_sha256"],
                      "actual_fits_in_dry_run": 0 if not args.execute else None,
                      "live_authorization": False if not args.execute else True,
                      "reference_graph_reads": 0, "semantic_api_calls": 0}, sort_keys=True))


if __name__ == "__main__":
    main()
