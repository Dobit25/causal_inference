#!/usr/bin/env python3
"""Materialize graph-blind inputs, freeze plan, run and audit 48 predictions."""
import argparse,hashlib,json,os,subprocess,sys,time
from pathlib import Path
import numpy as np,yaml
ROOT=Path(__file__).resolve().parents[1];CFG=ROOT/"configs/p1_v4_causalarena_tranche12_matched_baseline_predictions.yaml"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def canonical(v):return(json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def write_once(p,b):
 p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists()and p.read_bytes()!=b:raise RuntimeError(f"artifact drift: {p}")
 if not p.exists():p.write_bytes(b)
def prepare(cfg):
 refs=[json.loads(x)for x in (ROOT/cfg["inputs"]["identities"]).read_text().splitlines()if x.strip()];jobs=[]
 for ref in refs:
  with np.load(ROOT/ref["container_path"],allow_pickle=False)as z:x=np.asarray(z["x"])[...,0];nodes=np.asarray(z["node_ids"])
  inp=ROOT/cfg["inputs"]["input_only_root"]/f"{ref['source_identity']}.npz";inp.parent.mkdir(parents=True,exist_ok=True)
  if not inp.exists():np.savez_compressed(inp,x=x,node_ids=nodes)
  for method in cfg["methods"]:jobs.append({"source_identity":ref["source_identity"],"method":method,"input_path":str(inp.relative_to(ROOT)).replace("\\","/"),"input_sha256":sha(inp)})
 plan={"schema_version":"fourgraph.p1_v4_causalarena_tranche12_matched_baseline_plan.v1","status":"FROZEN_48_INPUT_ONLY_PREDICTIONS","jobs":jobs,"config_sha256":sha(CFG),"worker_sha256":sha(ROOT/"scripts/p1_v4_causalarena_tranche12_baseline_worker.py"),"reference_graph_access":0};write_once(ROOT/cfg["outputs"]["plan"],canonical(plan));return plan
def audit(cfg,plan):
 root=ROOT/cfg["inputs"]["predictions_root"];files=list(root.glob("*/*.json"));records=[json.loads(p.read_text())for p in files];checks={"predictions_48":len(records)==48,"identities_12":len({r["source_identity"]for r in records})==12,"methods_4":len({r["method"]for r in records})==4,"input_hashes_match":all(next(j for j in plan["jobs"]if j["source_identity"]==r["source_identity"]and j["method"]==r["method"])["input_sha256"]==r["input_sha256"]for r in records),"reference_zero":all(r["reference_graph_access"]==0 for r in records)}
 if not all(checks.values()):raise RuntimeError(checks)
 out={"schema_version":"fourgraph.p1_v4_causalarena_tranche12_matched_baseline_prediction_audit.v1","status":"PASS_48_OF_48_PREDICTIONS_FROZEN","checks":checks,"plan_sha256":sha(ROOT/cfg["outputs"]["plan"]),"prediction_hashes":{str(p.relative_to(ROOT)).replace("\\","/"):sha(p)for p in sorted(files)},"reference_graph_reads":0,"semantic_api_calls":0,"oracle_holdout_access":0};write_once(ROOT/cfg["outputs"]["final_audit"],canonical(out));return out
def main():
 ap=argparse.ArgumentParser();ap.add_argument("mode",choices=("dry-run","execute","audit"));a=ap.parse_args();cfg=yaml.safe_load(CFG.read_text());plan=prepare(cfg)
 if a.mode=="dry-run":
  ready={"schema_version":"fourgraph.p1_v4_causalarena_tranche12_matched_baseline_readiness.v1","status":"PASS_READY_48_JOBS","jobs":len(plan["jobs"]),"reference_graph_reads":0};write_once(ROOT/cfg["outputs"]["readiness"],canonical(ready));print(json.dumps(ready));return
 if a.mode=="execute":
  envs={m:v["environment"]for m,v in cfg["methods"].items()}
  for method,env in envs.items():
   conda_exe=os.environ.get("CONDA_EXE") or str(Path(sys.prefix).parents[1]/"Scripts/conda.exe")
   cmd=[conda_exe,"run","-n",env,"python",str(ROOT/"scripts/p1_v4_causalarena_tranche12_baseline_worker.py"),"--method",method,"--plan",str(ROOT/cfg["outputs"]["plan"]),"--output-root",str(ROOT/cfg["inputs"]["predictions_root"])]
   subprocess.run(cmd,cwd=ROOT,check=True,timeout=cfg["execution"]["per_method_timeout_seconds"])
 out=audit(cfg,plan);print(json.dumps({"status":out["status"]}))
if __name__=="__main__":main()
