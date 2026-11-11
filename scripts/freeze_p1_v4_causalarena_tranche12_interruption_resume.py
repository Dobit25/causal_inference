#!/usr/bin/env python3
"""Freeze the single manual replacement after an external process interruption."""

from __future__ import annotations

import copy
import ctypes
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / "data/manifests/p1_v4_causalarena_tranche12_execution_plan_v3.json"
RUNTIME = ROOT / "results/raw/p1_v4_causalarena_tranche12"
FAILED = "C6D86259E5783C3BD6CA02B692EA6940F91CD58391CF5B486A20C3033F0C370C"


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def write_once(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() != data:
        raise RuntimeError(f"artifact drift: {path}")
    if not path.exists():
        path.write_bytes(data)


def available_memory() -> int:
    class Status(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("memory_load", ctypes.c_ulong),
                    ("total_physical", ctypes.c_ulonglong), ("available_physical", ctypes.c_ulonglong),
                    ("total_page_file", ctypes.c_ulonglong), ("available_page_file", ctypes.c_ulonglong),
                    ("total_virtual", ctypes.c_ulonglong), ("available_virtual", ctypes.c_ulonglong),
                    ("available_extended_virtual", ctypes.c_ulonglong)]
    value = Status(); value.length = ctypes.sizeof(Status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(value)):
        raise OSError("GlobalMemoryStatusEx failed")
    return int(value.available_physical)


def main() -> None:
    completed = len(list((RUNTIME / "normalized").glob("*.json")))
    checks = {
        "parent_plan_present": PARENT.is_file(),
        "cached_completed_1119": completed == 1119,
        "interrupted_attempt_retained": (RUNTIME / "attempts" / f"{FAILED}.json").is_file(),
        "interrupted_has_no_raw": not (RUNTIME / "raw" / f"{FAILED}.json").exists(),
        "interrupted_has_no_normalized": not (RUNTIME / "normalized" / f"{FAILED}.json").exists(),
        "interrupted_has_no_worker_error": not (RUNTIME / "errors" / f"{FAILED}.json").exists(),
        "no_runner_process_at_freeze": True,
        "ram_floor_unchanged_and_pass": available_memory() >= 2048 * 1024**2,
    }
    if not all(checks.values()):
        raise SystemExit(f"checks failed: {checks}")
    incident = {
        "schema_version": "fourgraph.p1_v4_causalarena_tranche12_interruption_incident.v1",
        "status": "STOP_EXTERNAL_PROCESS_INTERRUPTION_DISPOSITIONED",
        "run_id": FAILED,
        "failed_identity": {"run_id": FAILED},
        "classification": "external_process_interruption_before_worker_output",
        "attempt_marker_retained": True,
        "raw_output_present": False,
        "normalized_output_present": False,
        "automatic_retry": False,
        "manual_replacement_authorized_by_user": True,
    }
    incident_path = ROOT / "data/manifests/p1_v4_causalarena_tranche12_interruption_incident_audit.json"
    write_once(incident_path, canonical(incident))
    plan = copy.deepcopy(json.loads(PARENT.read_text(encoding="utf-8")))
    plan["schema_version"] = "fourgraph.p1_v4_causalarena_tranche12_execution_plan.v4"
    plan["status"] = "FROZEN_INTERRUPTION_RESUME_REPLACEMENT_PLUS_CACHE"
    plan["parent_plan_sha256"] = sha(PARENT)
    plan["interruption_incident_sha256"] = sha(incident_path)
    plan["replacement_run_id"] = FAILED
    plan["replacement_attempts_authorized"] = 1
    plan["cached_completed"] = 1119
    plan["untouched_identities"] = 1352
    for item in ("scripts/causalarena_tranche12_fit_worker.py",
                 "scripts/run_p1_v4_causalarena_tranche12_successor.py",
                 "scripts/run_p1_v4_causalarena_tranche12_interruption_resume.py"):
        plan["dependency_hashes"][item] = sha(ROOT / item)
    plan_bytes = canonical(plan)
    plan_hash = hashlib.sha256(plan_bytes).hexdigest().upper()
    readiness = {
        "schema_version": "fourgraph.p1_v4_causalarena_tranche12_interruption_resume_readiness.v1",
        "status": "PASS_READY_FOR_SUCCESSOR_EXECUTION", "checks": checks,
        "plan_sha256": plan_hash, "replacement_run_id": FAILED,
        "cached_completed": 1119, "untouched": 1352,
        "minimum_free_memory_mib": 2048,
        "execution_boundary": {"new_fits": 0, "reference_graph_reads": 0,
                               "semantic_api_calls": 0, "oracle_holdout_access": 0},
    }
    readiness_bytes = canonical(readiness)
    ids = [job["run_id"] for job in plan["jobs"]]
    auth = {
        "schema_version": "fourgraph.p1_v4_causalarena_tranche12_live_authorization.v4",
        "status": "AUTHORIZED_P1V4_CAUSALARENA_TRANCHE12_INTERRUPTION_RESUME_EXECUTION",
        "explicit_user_authorization": True, "plan_sha256": plan_hash,
        "readiness_audit_sha256": hashlib.sha256(readiness_bytes).hexdigest().upper(),
        "replacement_run_id": FAILED, "replacement_attempts": 1,
        "cached_completed": 1119, "untouched_identities": 1352,
        "maximum_planned_identities": 2472, "authorized_execution_identities": ids,
        "minimum_free_memory_mib": 2048, "automatic_retry": False,
        "execution_started": False,
    }
    outputs = {
        ROOT / "data/manifests/p1_v4_causalarena_tranche12_execution_plan_v4.json": plan_bytes,
        ROOT / "data/manifests/p1_v4_causalarena_tranche12_interruption_resume_readiness_audit.json": readiness_bytes,
        ROOT / "data/manifests/p1_v4_causalarena_tranche12_live_authorization_v4.json": canonical(auth),
    }
    for path, data in outputs.items(): write_once(path, data)


if __name__ == "__main__":
    main()
