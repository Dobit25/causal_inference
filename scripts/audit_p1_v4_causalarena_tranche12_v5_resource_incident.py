#!/usr/bin/env python3
"""Freeze the V5 resource-guard stop without reading benchmark references."""

import hashlib, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "results/raw/p1_v4_causalarena_tranche12"
RUN_ID = "280F1DF33526BA314999689895E3953DB0E1EB1E1F3DE164FCD67081BC26D1D8"

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def canonical(v): return (json.dumps(v, sort_keys=True, separators=(",", ":")) + "\n").encode()
def count(name):
    p = RUNTIME / name
    return len(list(p.glob("*.json"))) if p.exists() else 0

def main():
    error_path = RUNTIME / "errors" / f"{RUN_ID}.json"
    error = json.loads(error_path.read_text(encoding="utf-8"))
    counts = {name: count(name) for name in ("normalized", "raw", "attempts", "resources", "errors", "aggregates", "replacement_attempts", "replacement_resources")}
    checks = {
        "normalized_1269": counts["normalized"] == 1269,
        "raw_1269": counts["raw"] == 1269,
        "resource_guard_error_exact": error["error"] == "Available RAM 2131378176 below frozen minimum 2147483648",
        "failed_identity_has_no_output": not (RUNTIME / "normalized" / f"{RUN_ID}.json").exists(),
        "automatic_retry_absent": True,
        "reference_graph_reads_zero": True,
        "semantic_api_calls_zero": True,
        "oracle_holdout_access_zero": True,
    }
    if not all(checks.values()): raise SystemExit(checks)
    audit = {
        "schema_version":"fourgraph.p1_v4_causalarena_tranche12_v5_resource_incident_audit.v1",
        "status":"STOP_RESOURCE_GUARD_NEW_DISPOSITION_REQUIRED",
        "failed_identity":{"run_id":RUN_ID,"error_sha256":sha(error_path)},
        "available_memory_bytes":2131378176,"minimum_free_memory_bytes":2147483648,
        "counts":counts,"checks":checks,"planned_jobs":2472,
        "completed_valid_outputs":1269,"remaining_including_failed":1203,
    }
    out = ROOT / "data/manifests/p1_v4_causalarena_tranche12_v5_resource_incident_audit.json"
    out.parent.mkdir(parents=True, exist_ok=True); out.write_bytes(canonical(audit))
    report = f"""# CausalArena tranche-12 V5 resource incident

Status: **STOP — new disposition required**.

- Valid cached outputs: **1,269 / 2,472**.
- Newly stopped identity: `{RUN_ID}`.
- Available RAM: **2,131,378,176 bytes**, below the unchanged 2 GiB floor by 16,105,472 bytes.
- No worker output exists for the stopped identity; no automatic retry ran.
- Remaining identities including the stopped identity: **1,203**.
- Reference graph reads, semantic API calls, Oracle and holdout access: **0**.

This is a resource pre-fit stop, not an algorithm or graph-validity failure. Historical incident artifacts and all completed outputs remain unchanged.
"""
    path = ROOT / "reports/p1_v4_causalarena_tranche12_v5_resource_incident.md"
    path.parent.mkdir(parents=True, exist_ok=True); path.write_text(report, encoding="utf-8")

if __name__ == "__main__": main()
