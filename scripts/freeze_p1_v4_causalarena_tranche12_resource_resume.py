#!/usr/bin/env python3
from __future__ import annotations

import copy
import hashlib
import json
import ctypes
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "configs/p1_v4_causalarena_tranche12_resource_resume_disposition.yaml"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def write_once(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() != data:
        raise RuntimeError(f"artifact drift: {path}")
    if not path.exists():
        path.write_bytes(data)


def available_memory() -> int:
    class MemoryStatus(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("memory_load", ctypes.c_ulong),
                    ("total_physical", ctypes.c_ulonglong), ("available_physical", ctypes.c_ulonglong),
                    ("total_page_file", ctypes.c_ulonglong), ("available_page_file", ctypes.c_ulonglong),
                    ("total_virtual", ctypes.c_ulonglong), ("available_virtual", ctypes.c_ulonglong),
                    ("available_extended_virtual", ctypes.c_ulonglong)]
    status = MemoryStatus()
    status.length = ctypes.sizeof(MemoryStatus)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise OSError("GlobalMemoryStatusEx failed")
    return int(status.available_physical)


def main() -> None:
    cfg = yaml.safe_load(CFG.read_text(encoding="utf-8"))
    parent_path = ROOT / cfg["parent_plan"]["path"]
    incident_path = ROOT / cfg["incident"]["path"]
    if sha(parent_path) != cfg["parent_plan"]["sha256"]:
        raise SystemExit("parent plan drift")
    incident = json.loads(incident_path.read_text(encoding="utf-8"))
    failed = cfg["incident"]["run_id"]
    runtime = ROOT / "results/raw/p1_v4_causalarena_tranche12"
    completed = list((runtime / "normalized").glob("*.json"))
    available_memory_bytes = available_memory()
    checks = {
        "resource_incident": incident["status"] == "STOP_RESOURCE_GUARD_DISPOSITION_REQUIRED",
        "failed_id": incident["failed_identity"]["run_id"] == failed,
        "completed_26": len(completed) == 26,
        "failed_has_no_output": not (runtime / "normalized" / f"{failed}.json").exists(),
        "failed_attempt_retained": (runtime / "attempts" / f"{failed}.json").is_file(),
        "failed_error_retained": (runtime / "errors" / f"{failed}.json").is_file(),
        "fresh_ram_preflight_pass": available_memory_bytes >= 2048 * 1024**2,
    }
    if not all(checks.values()):
        raise SystemExit(f"checks failed: {checks}")
    plan = copy.deepcopy(json.loads(parent_path.read_text(encoding="utf-8")))
    plan["schema_version"] = "fourgraph.p1_v4_causalarena_tranche12_execution_plan.v3"
    plan["status"] = "FROZEN_RESOURCE_RESUME_REPLACEMENT_PLUS_CACHE"
    plan["parent_plan_sha256"] = cfg["parent_plan"]["sha256"]
    plan["resource_incident_sha256"] = sha(incident_path)
    plan["replacement_run_id"] = failed
    plan["replacement_attempts_authorized"] = 1
    plan["cached_completed"] = 26
    plan["untouched_identities"] = 2445
    for path in (
        "scripts/causalarena_tranche12_fit_worker.py",
        "scripts/run_p1_v4_causalarena_tranche12_successor.py",
        "scripts/run_p1_v4_causalarena_tranche12_resource_resume.py",
    ):
        plan["dependency_hashes"][path] = sha(ROOT / path)
    plan_bytes = canonical(plan)
    readiness = {
        "schema_version": "fourgraph.p1_v4_causalarena_tranche12_resource_resume_readiness.v1",
        "status": "PASS_READY_FOR_SUCCESSOR_EXECUTION", "checks": checks,
        "plan_sha256": hashlib.sha256(plan_bytes).hexdigest().upper(),
        "replacement_run_id": failed, "cached_completed": 26, "untouched": 2445,
        "minimum_free_memory_mib": 2048, "available_memory_bytes_at_freeze": available_memory_bytes,
        "execution_boundary": {"new_fits": 0, "reference_graph_reads": 0,
                               "semantic_api_calls": 0, "oracle_holdout_access": 0},
    }
    readiness_bytes = canonical(readiness)
    ids = [job["run_id"] for job in plan["jobs"]]
    auth = {
        "schema_version": "fourgraph.p1_v4_causalarena_tranche12_live_authorization.v3",
        "status": "AUTHORIZED_P1V4_CAUSALARENA_TRANCHE12_RESOURCE_RESUME_EXECUTION",
        "explicit_user_authorization": True,
        "plan_sha256": hashlib.sha256(plan_bytes).hexdigest().upper(),
        "readiness_audit_sha256": hashlib.sha256(readiness_bytes).hexdigest().upper(),
        "replacement_run_id": failed, "replacement_attempts": 1,
        "cached_completed": 26, "untouched_identities": 2445,
        "maximum_planned_identities": 2472, "authorized_execution_identities": ids,
        "minimum_free_memory_mib": 2048, "automatic_retry": False,
        "execution_started": False,
    }
    auth_bytes = canonical(auth)
    audit = {"schema_version": "fourgraph.p1_v4_causalarena_tranche12_live_authorization_v3_audit.v1",
             "status": "PASS", "checks": checks, "plan_sha256": hashlib.sha256(plan_bytes).hexdigest().upper(),
             "readiness_sha256": hashlib.sha256(readiness_bytes).hexdigest().upper(),
             "authorization_sha256": hashlib.sha256(auth_bytes).hexdigest().upper(),
             "replacement": 1, "cached": 26, "untouched": 2445, "new_fits_during_freeze": 0}
    report = b"# CausalArena tranche-12 resource resume disposition\n\nStatus: **PASS**. The 2 GiB RAM floor is unchanged. Exactly one replacement attempt plus 2,445 untouched identities are authorized; 26 completed outputs are reused from cache. Automatic retry, reference access, scoring, API, Oracle/holdout and 250-file expansion remain forbidden. No fit ran during this freeze.\n"
    out = cfg["outputs"]
    write_once(ROOT / out["plan"], plan_bytes)
    write_once(ROOT / out["readiness"], readiness_bytes)
    write_once(ROOT / out["authorization"], auth_bytes)
    write_once(ROOT / out["authorization_audit"], canonical(audit))
    write_once(ROOT / out["report"], report)


if __name__ == "__main__":
    main()
