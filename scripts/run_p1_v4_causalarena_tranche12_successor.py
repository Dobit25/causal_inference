#!/usr/bin/env python3
"""Successor runner for the one disposed tranche-12 serialization incident."""

from __future__ import annotations

import argparse
import json
import shutil
import time
from pathlib import Path

import run_p1_v4_causalarena_tranche12 as base
from causalarena_smoke_resources import run_guarded


ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "data/manifests/p1_v4_causalarena_tranche12_execution_plan_v2.json"
READINESS = ROOT / "data/manifests/p1_v4_causalarena_tranche12_successor_readiness_audit.json"
AUTHORIZATION = ROOT / "data/manifests/p1_v4_causalarena_tranche12_live_authorization_v2.json"
INCIDENT = ROOT / "data/manifests/p1_v4_causalarena_tranche12_execution_incident_audit.json"
REPLACEMENT_RUN_ID = "83871A0F5781906E28BEFF152DE95BB05DBBDD094FA1475EEEAE72DF48C4732A"


def successor_paths(cfg: dict, run_id: str) -> dict[str, Path]:
    root = ROOT / cfg["outputs"]["runtime_root"]
    return {name: root / f"replacement_{name}" / f"{run_id}.json"
            for name in ("attempts", "worker", "resources", "errors")}


def authorization(plan: dict, readiness: dict) -> dict:
    grant = json.loads(AUTHORIZATION.read_text(encoding="utf-8"))
    allowed_statuses = {
        "AUTHORIZED_P1V4_CAUSALARENA_TRANCHE12_SUCCESSOR_EXECUTION",
        "AUTHORIZED_P1V4_CAUSALARENA_TRANCHE12_RESOURCE_RESUME_EXECUTION",
        "AUTHORIZED_P1V4_CAUSALARENA_TRANCHE12_INTERRUPTION_RESUME_EXECUTION",
    }
    expected = {
        "explicit_user_authorization": True,
        "plan_sha256": base.file_sha(PLAN),
        "readiness_audit_sha256": base.file_sha(READINESS),
        "replacement_run_id": REPLACEMENT_RUN_ID,
        "maximum_planned_identities": 2472,
        "automatic_retry": False,
    }
    if grant.get("status") not in allowed_statuses or any(grant.get(key) != value for key, value in expected.items()):
        raise RuntimeError("Successor live authorization fields/hash do not match")
    ids = grant.get("authorized_execution_identities", [])
    if ids != [job["run_id"] for job in plan["jobs"]] or len(ids) != 2472:
        raise RuntimeError("Successor authorization identity sequence drift")
    if readiness.get("status") != "PASS_READY_FOR_SUCCESSOR_EXECUTION":
        raise RuntimeError("Successor readiness is not PASS")
    return grant


def finalize(job: dict, cfg: dict, worker_path: Path, resource_path: Path) -> None:
    worker_bytes = worker_path.read_bytes()
    worker = json.loads(worker_bytes)
    if worker["run_id"] != job["run_id"] or worker["job"] != job or worker["status"] not in {"VALID", "INVALID_NO_VOTE"}:
        raise RuntimeError("Malformed successor worker output")
    normal = base.runtime_paths(cfg, job["run_id"])
    base.write_once(normal["raw"], worker_bytes)
    normalized = {
        "schema_version": "fourgraph.p1_v4_causalarena_tranche12_normalized_fit.v1",
        "run_id": job["run_id"], "source_identity": job["source_identity"],
        "algorithm": job["algorithm"], "repetition": job["repetition"],
        "status": worker["status"], "graph": worker["graph"],
        "validation_error": worker["validation_error"], "source_sha256": job["source_sha256"],
        "projected_data_sha256": job["projected_data_sha256"],
        "raw_sha256": base.sha(worker_bytes), "resource_sha256": base.file_sha(resource_path),
    }
    base.write_once(normal["normalized"], base.canonical(normalized))


def run_job(job: dict, cfg: dict, plan: dict, mask: Path | None, deadline: float) -> None:
    normal = base.runtime_paths(cfg, job["run_id"])
    if normal["normalized"].is_file():
        return
    replacement = job["run_id"] == REPLACEMENT_RUN_ID
    if replacement:
        incident = json.loads(INCIDENT.read_text(encoding="utf-8"))
        interruption = incident["status"] == "STOP_EXTERNAL_PROCESS_INTERRUPTION_DISPOSITIONED"
        if (incident["status"] not in {
                    "STOP_FAIL_CLOSED_IMPLEMENTATION_AMENDMENT_REQUIRED",
                    "STOP_RESOURCE_GUARD_DISPOSITION_REQUIRED",
                    "STOP_RESOURCE_GUARD_NEW_DISPOSITION_REQUIRED",
                    "STOP_EXTERNAL_PROCESS_INTERRUPTION_DISPOSITIONED",
                }
                or not normal["attempts"].is_file()
                or (not interruption and not normal["errors"].is_file())
                or (interruption and normal["errors"].exists())
                or normal["raw"].exists() or normal["normalized"].exists()):
            raise RuntimeError("Replacement incident evidence/state mismatch")
        paths = successor_paths(cfg, job["run_id"])
    else:
        if normal["attempts"].exists() or normal["errors"].exists():
            raise RuntimeError("Unexpected prior attempt on an untouched identity")
        paths = {name: normal[name] for name in ("attempts", "worker", "resources", "errors")}
    if paths["attempts"].exists() or paths["errors"].exists() or paths["worker"].exists():
        raise RuntimeError("Successor attempt already exists; separate disposition required")
    if time.monotonic() >= deadline:
        raise TimeoutError("Registered tranche wall ceiling reached before next fit")
    free_disk = shutil.disk_usage(ROOT).free
    if free_disk < cfg["resources"]["minimum_free_disk_mib_before_each_fit"] * 1024**2:
        raise RuntimeError("Free disk below frozen tranche minimum")
    marker = {"run_id": job["run_id"], "plan_sha256": base.file_sha(PLAN),
              "status": "REPLACEMENT_ATTEMPT_STARTED" if replacement else "ATTEMPT_STARTED_NO_AUTOMATIC_RETRY"}
    base.write_once(paths["attempts"], base.canonical(marker))
    command = [cfg["environment"]["python_executable"],
               str(ROOT / "scripts/causalarena_tranche12_fit_worker.py"),
               "--config", str(base.CONFIG), "--plan", str(PLAN),
               "--authorization", str(AUTHORIZATION), "--run-id", job["run_id"],
               "--output", str(paths["worker"])]
    if mask:
        command.extend(("--allowed-mask", str(mask)))
    try:
        result = run_guarded(
            command,
            timeout_seconds=min(cfg["resources"]["worker_timeout_seconds"], max(1, int(deadline - time.monotonic()))),
            job_memory_bytes=cfg["resources"]["worker_job_memory_mib"] * 1024**2,
            minimum_free_bytes=cfg["resources"]["minimum_free_physical_memory_mib_before_each_fit"] * 1024**2,
        )
        record = {"run_id": job["run_id"], "returncode": result.returncode,
                  "wall_seconds": result.wall_seconds, "peak_job_memory_bytes": result.peak_job_memory_bytes,
                  "available_memory_before_bytes": result.available_memory_before_bytes,
                  "free_disk_before_bytes": free_disk, "stdout_sha256": base.sha(result.stdout),
                  "stderr_sha256": base.sha(result.stderr),
                  "stdout_tail": result.stdout[-4000:].decode("utf-8", "replace"),
                  "stderr_tail": result.stderr[-4000:].decode("utf-8", "replace")}
        base.write_once(paths["resources"], base.canonical(record))
        if result.returncode:
            raise RuntimeError(f"Successor tranche worker failed with exit code {result.returncode}")
        finalize(job, cfg, paths["worker"], paths["resources"])
    except Exception as exc:
        base.write_once(paths["errors"], base.canonical(
            {"run_id": job["run_id"], "error_type": type(exc).__name__, "error": str(exc)}))
        raise


def execute(cfg: dict, plan: dict, readiness: dict) -> None:
    authorization(plan, readiness)
    deadline = time.monotonic() + cfg["resources"]["total_tranche_wall_seconds"]
    groups: dict[str, list[dict]] = {}
    for job in plan["jobs"]:
        groups.setdefault(job["source_identity"], []).append(job)
    for identity, jobs in groups.items():
        for job in jobs:
            if not job["algorithm"].startswith("Constrained-"):
                run_job(job, cfg, plan, None, deadline)
        aggregate = base.aggregate_scene(cfg, jobs)
        mask = ROOT / cfg["outputs"]["runtime_root"] / "aggregates" / f"{identity}.json"
        base.write_once(mask, base.canonical(aggregate))
        if not aggregate["status"].startswith("VALID_"):
            raise RuntimeError(f"Scene ensemble failed closed: {identity}: {aggregate['status']}")
        for job in jobs:
            if job["algorithm"].startswith("Constrained-"):
                run_job(job, cfg, plan, mask, deadline)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    if args.check == args.execute:
        raise SystemExit("Choose exactly one of --check or --execute")
    cfg = base.load_config()
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    readiness = json.loads(READINESS.read_text(encoding="utf-8"))
    authorization(plan, readiness)
    if args.execute:
        execute(cfg, plan, readiness)
    print(json.dumps({"status": "PASS_SUCCESSOR_CHECK" if args.check else "EXECUTION_RETURNED",
                      "planned_jobs": len(plan["jobs"]), "replacement": 1,
                      "untouched": readiness.get("untouched", 2471),
                      "cached_completed": readiness.get("cached_completed", 0),
                      "reference_graph_reads": 0,
                      "semantic_api_calls": 0}, sort_keys=True))


if __name__ == "__main__":
    main()
