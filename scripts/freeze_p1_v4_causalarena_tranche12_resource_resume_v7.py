#!/usr/bin/env python3
"""Freeze corrected V7 resource resume; V6 remains failed wiring evidence."""
import ctypes,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; PARENT=ROOT/"data/manifests/p1_v4_causalarena_tranche12_execution_plan_v5.json"; INCIDENT=ROOT/"data/manifests/p1_v4_causalarena_tranche12_v5_resource_incident_audit.json"; RUNTIME=ROOT/"results/raw/p1_v4_causalarena_tranche12"; FAILED="280F1DF33526BA314999689895E3953DB0E1EB1E1F3DE164FCD67081BC26D1D8"
def canonical(v):return(json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def write_once(p,b):
 p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists()and p.read_bytes()!=b:raise RuntimeError(f"artifact drift: {p}")
 if not p.exists():p.write_bytes(b)
def memory():
 class S(ctypes.Structure):_fields_=[("l",ctypes.c_ulong),("x",ctypes.c_ulong),("t",ctypes.c_ulonglong),("a",ctypes.c_ulonglong),("x1",ctypes.c_ulonglong),("x2",ctypes.c_ulonglong),("x3",ctypes.c_ulonglong),("x4",ctypes.c_ulonglong),("x5",ctypes.c_ulonglong)]
 s=S();s.l=ctypes.sizeof(S);ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s));return int(s.a)
def main():
 completed=len(list((RUNTIME/"normalized").glob("*.json")));free=memory();incident=json.loads(INCIDENT.read_text())
 checks={"cached_1269":completed==1269,"incident_status":incident["status"]=="STOP_RESOURCE_GUARD_NEW_DISPOSITION_REQUIRED","id":incident["failed_identity"]["run_id"]==FAILED,"attempt":(RUNTIME/"attempts"/f"{FAILED}.json").is_file(),"error":(RUNTIME/"errors"/f"{FAILED}.json").is_file(),"no_output":not(RUNTIME/"normalized"/f"{FAILED}.json").exists(),"ram_pass":free>=2048*1024**2,"v6_no_fit":completed==1269}
 if not all(checks.values()):raise SystemExit(checks)
 plan=json.loads(PARENT.read_text());plan.update(schema_version="fourgraph.p1_v4_causalarena_tranche12_execution_plan.v7",status="FROZEN_CORRECTED_SECOND_RESOURCE_RESUME",parent_plan_sha256=sha(PARENT),resource_incident_sha256=sha(INCIDENT),replacement_run_id=FAILED,replacement_attempts_authorized=1,cached_completed=1269,untouched_identities=1202)
 for item in("scripts/causalarena_tranche12_fit_worker.py","scripts/run_p1_v4_causalarena_tranche12_successor.py","scripts/run_p1_v4_causalarena_tranche12_resource_resume_v7.py"):plan["dependency_hashes"][item]=sha(ROOT/item)
 pb=canonical(plan);ph=hashlib.sha256(pb).hexdigest().upper();ready={"schema_version":"fourgraph.p1_v4_causalarena_tranche12_resource_resume_v7_readiness.v1","status":"PASS_READY_FOR_SUCCESSOR_EXECUTION","checks":checks,"plan_sha256":ph,"replacement_run_id":FAILED,"cached_completed":1269,"untouched":1202,"minimum_free_memory_mib":2048,"available_memory_bytes_at_freeze":free,"execution_boundary":{"new_fits":0,"reference_graph_reads":0,"semantic_api_calls":0,"oracle_holdout_access":0}};rb=canonical(ready)
 auth={"schema_version":"fourgraph.p1_v4_causalarena_tranche12_live_authorization.v7","status":"AUTHORIZED_P1V4_CAUSALARENA_TRANCHE12_RESOURCE_RESUME_EXECUTION","explicit_user_authorization":True,"plan_sha256":ph,"readiness_audit_sha256":hashlib.sha256(rb).hexdigest().upper(),"replacement_run_id":FAILED,"replacement_attempts":1,"cached_completed":1269,"untouched_identities":1202,"maximum_planned_identities":2472,"authorized_execution_identities":[j["run_id"]for j in plan["jobs"]],"minimum_free_memory_mib":2048,"automatic_retry":False,"execution_started":False}
 write_once(ROOT/"data/manifests/p1_v4_causalarena_tranche12_execution_plan_v7.json",pb);write_once(ROOT/"data/manifests/p1_v4_causalarena_tranche12_resource_resume_v7_readiness_audit.json",rb);write_once(ROOT/"data/manifests/p1_v4_causalarena_tranche12_live_authorization_v7.json",canonical(auth))
if __name__=="__main__":main()
