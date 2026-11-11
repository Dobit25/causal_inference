#!/usr/bin/env python3
"""Freeze V6: one manual RAM-stop replacement plus 1,202 untouched jobs."""

import ctypes, hashlib, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / "data/manifests/p1_v4_causalarena_tranche12_execution_plan_v5.json"
INCIDENT = ROOT / "data/manifests/p1_v4_causalarena_tranche12_v5_resource_incident_audit.json"
RUNTIME = ROOT / "results/raw/p1_v4_causalarena_tranche12"
FAILED = "280F1DF33526BA314999689895E3953DB0E1EB1E1F3DE164FCD67081BC26D1D8"

def canonical(v): return (json.dumps(v, sort_keys=True, separators=(",", ":")) + "\n").encode()
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def write_once(p, b):
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists() and p.read_bytes() != b: raise RuntimeError(f"artifact drift: {p}")
    if not p.exists(): p.write_bytes(b)
def available_memory():
    class S(ctypes.Structure):
        _fields_=[("length",ctypes.c_ulong),("load",ctypes.c_ulong),("total",ctypes.c_ulonglong),("available",ctypes.c_ulonglong),("tpf",ctypes.c_ulonglong),("apf",ctypes.c_ulonglong),("tv",ctypes.c_ulonglong),("av",ctypes.c_ulonglong),("aev",ctypes.c_ulonglong)]
    s=S(); s.length=ctypes.sizeof(S)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s)): raise OSError("GlobalMemoryStatusEx failed")
    return int(s.available)

def main():
    completed=len(list((RUNTIME/"normalized").glob("*.json"))); free=available_memory()
    incident=json.loads(INCIDENT.read_text(encoding="utf-8"))
    checks={
        "cached_completed_1269":completed==1269,
        "incident_status":incident["status"]=="STOP_RESOURCE_GUARD_NEW_DISPOSITION_REQUIRED",
        "failed_id":incident["failed_identity"]["run_id"]==FAILED,
        "attempt_retained":(RUNTIME/"attempts"/f"{FAILED}.json").is_file(),
        "error_retained":(RUNTIME/"errors"/f"{FAILED}.json").is_file(),
        "no_output":not (RUNTIME/"normalized"/f"{FAILED}.json").exists(),
        "fresh_ram_pass":free>=2048*1024**2,
    }
    if not all(checks.values()): raise SystemExit(checks)
    plan=json.loads(PARENT.read_text(encoding="utf-8")); plan["schema_version"]="fourgraph.p1_v4_causalarena_tranche12_execution_plan.v6"; plan["status"]="FROZEN_SECOND_RESOURCE_RESUME"; plan["parent_plan_sha256"]=sha(PARENT); plan["resource_incident_sha256"]=sha(INCIDENT); plan["replacement_run_id"]=FAILED; plan["replacement_attempts_authorized"]=1; plan["cached_completed"]=1269; plan["untouched_identities"]=1202
    for item in ("scripts/causalarena_tranche12_fit_worker.py","scripts/run_p1_v4_causalarena_tranche12_successor.py","scripts/run_p1_v4_causalarena_tranche12_resource_resume_v6.py"): plan["dependency_hashes"][item]=sha(ROOT/item)
    pb=canonical(plan); ph=hashlib.sha256(pb).hexdigest().upper()
    ready={"schema_version":"fourgraph.p1_v4_causalarena_tranche12_resource_resume_v6_readiness.v1","status":"PASS_READY_FOR_SUCCESSOR_EXECUTION","checks":checks,"plan_sha256":ph,"replacement_run_id":FAILED,"cached_completed":1269,"untouched":1202,"minimum_free_memory_mib":2048,"available_memory_bytes_at_freeze":free,"execution_boundary":{"new_fits":0,"reference_graph_reads":0,"semantic_api_calls":0,"oracle_holdout_access":0}}
    rb=canonical(ready)
    auth={"schema_version":"fourgraph.p1_v4_causalarena_tranche12_live_authorization.v6","status":"AUTHORIZED_P1V4_CAUSALARENA_TRANCHE12_RESOURCE_RESUME_EXECUTION","explicit_user_authorization":True,"plan_sha256":ph,"readiness_audit_sha256":hashlib.sha256(rb).hexdigest().upper(),"replacement_run_id":FAILED,"replacement_attempts":1,"cached_completed":1269,"untouched_identities":1202,"maximum_planned_identities":2472,"authorized_execution_identities":[j["run_id"] for j in plan["jobs"]],"minimum_free_memory_mib":2048,"automatic_retry":False,"execution_started":False}
    write_once(ROOT/"data/manifests/p1_v4_causalarena_tranche12_execution_plan_v6.json",pb); write_once(ROOT/"data/manifests/p1_v4_causalarena_tranche12_resource_resume_v6_readiness_audit.json",rb); write_once(ROOT/"data/manifests/p1_v4_causalarena_tranche12_live_authorization_v6.json",canonical(auth))

if __name__=="__main__": main()
