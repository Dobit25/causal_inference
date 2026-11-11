#!/usr/bin/env python3
"""Freeze corrected V5 resume without modifying the failed V4 checkpoint."""

import hashlib, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / "data/manifests/p1_v4_causalarena_tranche12_execution_plan_v3.json"
RUNTIME = ROOT / "results/raw/p1_v4_causalarena_tranche12"
FAILED = "C6D86259E5783C3BD6CA02B692EA6940F91CD58391CF5B486A20C3033F0C370C"

def canonical(v): return (json.dumps(v, sort_keys=True, separators=(",", ":")) + "\n").encode()
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def write_once(p, b):
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists() and p.read_bytes() != b: raise RuntimeError(f"artifact drift: {p}")
    if not p.exists(): p.write_bytes(b)

def main():
    completed = len(list((RUNTIME / "normalized").glob("*.json")))
    checks = {
        "cached_completed_1119": completed == 1119,
        "interrupted_attempt_retained": (RUNTIME / "attempts" / f"{FAILED}.json").is_file(),
        "interrupted_error_absent": not (RUNTIME / "errors" / f"{FAILED}.json").exists(),
        "interrupted_output_absent": not (RUNTIME / "normalized" / f"{FAILED}.json").exists(),
        "v4_failed_before_new_fit": completed == 1119,
    }
    if not all(checks.values()): raise SystemExit(checks)
    plan = json.loads(PARENT.read_text(encoding="utf-8"))
    plan["schema_version"] = "fourgraph.p1_v4_causalarena_tranche12_execution_plan.v5"
    plan["status"] = "FROZEN_CORRECTED_INTERRUPTION_RESUME"
    plan["parent_plan_sha256"] = sha(PARENT)
    plan["replacement_run_id"] = FAILED; plan["replacement_attempts_authorized"] = 1
    plan["cached_completed"] = 1119; plan["untouched_identities"] = 1352
    for item in ("scripts/causalarena_tranche12_fit_worker.py", "scripts/run_p1_v4_causalarena_tranche12_successor.py", "scripts/run_p1_v4_causalarena_tranche12_interruption_resume_v5.py"):
        plan["dependency_hashes"][item] = sha(ROOT / item)
    pb = canonical(plan); ph = hashlib.sha256(pb).hexdigest().upper()
    ready = {"schema_version":"fourgraph.p1_v4_causalarena_tranche12_interruption_resume_v5_readiness.v1", "status":"PASS_READY_FOR_SUCCESSOR_EXECUTION", "checks":checks, "plan_sha256":ph, "replacement_run_id":FAILED, "cached_completed":1119, "untouched":1352, "execution_boundary":{"new_fits":0,"reference_graph_reads":0,"semantic_api_calls":0,"oracle_holdout_access":0}}
    rb = canonical(ready)
    auth = {"schema_version":"fourgraph.p1_v4_causalarena_tranche12_live_authorization.v5", "status":"AUTHORIZED_P1V4_CAUSALARENA_TRANCHE12_INTERRUPTION_RESUME_EXECUTION", "explicit_user_authorization":True, "plan_sha256":ph, "readiness_audit_sha256":hashlib.sha256(rb).hexdigest().upper(), "replacement_run_id":FAILED, "replacement_attempts":1, "cached_completed":1119, "untouched_identities":1352, "maximum_planned_identities":2472, "authorized_execution_identities":[j["run_id"] for j in plan["jobs"]], "minimum_free_memory_mib":2048, "automatic_retry":False, "execution_started":False}
    write_once(ROOT / "data/manifests/p1_v4_causalarena_tranche12_execution_plan_v5.json", pb)
    write_once(ROOT / "data/manifests/p1_v4_causalarena_tranche12_interruption_resume_v5_readiness_audit.json", rb)
    write_once(ROOT / "data/manifests/p1_v4_causalarena_tranche12_live_authorization_v5.json", canonical(auth))

if __name__ == "__main__": main()
