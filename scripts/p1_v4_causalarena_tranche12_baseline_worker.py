#!/usr/bin/env python3
"""Run one frozen external baseline over all 12 graph-blind inputs."""
import argparse,hashlib,json,sys,time
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def load(p):
 with np.load(p,allow_pickle=False) as z:
  if set(z.files)!={"x","node_ids"}:raise ValueError(f"input-only schema violated: {z.files}")
  return np.asarray(z["x"],dtype=float),[str(v)for v in z["node_ids"].tolist()]
def std(x):
 s=x.std(0,keepdims=True);s[s<1e-8]=1;return np.clip((x-x.mean(0,keepdims=True))/s,-10,10)
def write(path,method,identity,node_ids,adj,raw,seconds,input_sha):
 adj=np.asarray(adj,dtype=int);np.fill_diagonal(adj,0)
 payload={"schema_version":"fourgraph.p1_v4_causalarena_matched_baseline_prediction.v1","method":method,"source_identity":identity,"node_ids":node_ids,"input_sha256":input_sha,"adjacency":adj.tolist(),"raw_matrix":np.asarray(raw,dtype=float).tolist(),"edge_count":int(adj.sum()),"runtime_seconds":seconds,"reference_graph_access":0}
 path.parent.mkdir(parents=True,exist_ok=True);data=(json.dumps(payload,sort_keys=True,separators=(",",":"))+"\n").encode()
 if path.exists()and path.read_bytes()!=data:raise RuntimeError("prediction drift")
 if not path.exists():path.write_bytes(data)
def fail(path,method,identity,seconds,input_sha,exc):
 payload={"schema_version":"fourgraph.p1_v4_causalarena_matched_baseline_failure.v1","status":"FAILED_RETAINED_IN_DENOMINATOR","method":method,"source_identity":identity,"input_sha256":input_sha,"runtime_seconds":seconds,"error_type":type(exc).__name__,"error":str(exc),"reference_graph_access":0}
 path.parent.mkdir(parents=True,exist_ok=True);data=(json.dumps(payload,sort_keys=True,separators=(",",":"))+"\n").encode()
 if path.exists()and path.read_bytes()!=data:raise RuntimeError("failure artifact drift")
 if not path.exists():path.write_bytes(data)
def predict_one(method,x,nodes,predictor):
 if method=="External-PC-alpha-0.05":
  from causallearn.search.ConstraintBased.PC import pc;from causallearn.utils.cit import fisherz
  cg=pc(std(x),alpha=.05,indep_test=fisherz,stable=True,show_progress=False);raw=np.asarray(cg.G.graph);d=len(nodes);adj=np.zeros((d,d),int)
  for i in range(d):
   for j in range(i+1,d):
    if raw[i,j]==raw[j,i]==0:continue
    if raw[j,i]==1 and raw[i,j]==-1:adj[i,j]=1
    elif raw[i,j]==1 and raw[j,i]==-1:adj[j,i]=1
    else:adj[i,j]=adj[j,i]=1
  return raw,adj
 if method=="DAGMA":
  from dagma.linear import DagmaLinear
  raw=np.asarray(DagmaLinear(loss_type="l2",verbose=False,dtype=np.float64).fit(x.copy(),lambda1=.03,w_threshold=0.,T=5,mu_init=1.,mu_factor=.1,s=[1.,.9,.8,.7,.6],warm_iter=30000,max_iter=60000,lr=.0003,checkpoint=1000));np.fill_diagonal(raw,0);return raw,(np.abs(raw)>=.3).astype(int)
 if method=="FoundCause":
  from foundcause import predict
  model,torch=predictor;result=predict(model,x,torch.device("cpu"),n_runs=10,max_samples=5000,threshold=.5,min_agreement=.5);return result["probabilities"],result["adjacency"]
 if method=="TabCausal":
  raw=predictor.predict_proba(x)[0];return raw,(raw>=.5).astype(int)
 raise ValueError(method)
def main():
 ap=argparse.ArgumentParser();ap.add_argument("--method",required=True);ap.add_argument("--plan",type=Path,required=True);ap.add_argument("--output-root",type=Path,required=True);a=ap.parse_args();plan=json.loads(a.plan.read_text());jobs=[j for j in plan["jobs"]if j["method"]==a.method]
 predictor=None
 if a.method=="FoundCause":
  src=ROOT/"data/raw/benchmark_portfolio/causalarena/baselines/source/foundcause";sys.path.insert(0,str(src));from predict import load_model;import torch;predictor=(load_model(str(ROOT/"data/raw/benchmark_portfolio/causalarena/baselines/checkpoints/foundcause/checkpoint.pt"),torch.device("cpu")),torch)
 if a.method=="TabCausal":
  src=ROOT/"data/raw/benchmark_portfolio/causalarena/baselines/source/tabcausal";sys.path.insert(0,str(src));from tabcausal.inference import TabCausalPredictor;predictor=TabCausalPredictor(src/"checkpoints/tabcausal-base.pt",device="cpu")
 for job in jobs:
  p=ROOT/job["input_path"];x,nodes=load(p);start=time.perf_counter()
  out=a.output_root/a.method/f"{job['source_identity']}.json"
  if out.exists():continue
  try:
   raw,adj=predict_one(a.method,x,nodes,predictor);write(out,a.method,job["source_identity"],nodes,adj,raw,time.perf_counter()-start,sha(p))
  except Exception as exc:
   fail(out,a.method,job["source_identity"],time.perf_counter()-start,sha(p),exc)
if __name__=="__main__":main()
