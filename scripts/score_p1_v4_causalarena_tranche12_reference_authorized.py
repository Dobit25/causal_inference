#!/usr/bin/env python3
"""Authorized offline reference scorer for the frozen CausalArena tranche-12."""
from __future__ import annotations
import argparse,hashlib,json,math
from pathlib import Path
import numpy as np,yaml

ROOT=Path(__file__).resolve().parents[1];CFG=ROOT/"configs/p1_v4_causalarena_tranche12_reference_scoring_execution.yaml"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def canon(v):return(json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def write_once(p,b):
 p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists()and p.read_bytes()!=b:raise RuntimeError(f"artifact drift: {p}")
 if not p.exists():p.write_bytes(b)
def edges(graph):
 d={tuple(x)for x in graph.get("directed",[])};u={frozenset(x)for x in graph.get("undirected",[])}
 return d,u
def acyclic(nodes,directed):
 out={n:[]for n in nodes};ind={n:0 for n in nodes}
 for a,b in directed:out[a].append(b);ind[b]+=1
 q=sorted(n for n in nodes if ind[n]==0);seen=0
 while q:
  n=q.pop(0);seen+=1
  for b in out[n]:
   ind[b]-=1
   if ind[b]==0:q.append(b);q.sort()
 return seen==len(nodes)
def extension(nodes,directed,undirected,seed,skeleton=False):
 if skeleton:
  order=sorted(nodes,key=lambda n:hashlib.sha256(f"{seed}|{n}".encode()).hexdigest())
  rank={n:i for i,n in enumerate(order)}
  return directed|{(min(e,key=lambda n:rank[n]),max(e,key=lambda n:rank[n])) for e in undirected}
 rem=set(nodes);d=set(directed);u=set(undirected);result=set(directed)
 while rem:
  candidates=[]
  for x in rem:
   if any(a==x and b in rem for a,b in d):continue
   neigh={next(iter(e-{x})) for e in u if x in e and len(e-{x})==1 and next(iter(e-{x})) in rem}
   parents={a for a,b in d if b==x and a in rem};clique=neigh|parents
   adj={frozenset((a,b)) for a,b in d if a in rem and b in rem}|{e for e in u if e<=rem}
   # Dor--Tarsi: undirected neighbours must form a clique, and each such
   # neighbour must be adjacent to every parent. Parents need not be adjacent
   # to one another; requiring that incorrectly rejects valid CPDAGs.
   neighbours_clique=all(frozenset((a,b)) in adj for a in neigh for b in neigh if a<b)
   neighbours_touch_parents=all(frozenset((a,b)) in adj for a in neigh for b in parents if a!=b)
   if neighbours_clique and neighbours_touch_parents:candidates.append(x)
  if not candidates:return None
  x=min(candidates,key=lambda n:hashlib.sha256(f"{seed}|{n}".encode()).hexdigest())
  for e in list(u):
   if x in e:
    y=next(iter(e-{x}));result.add((y,x));u.remove(e)
  rem.remove(x);d={(a,b)for a,b in d if a!=x and b!=x}
 return result if acyclic(nodes,result) else None
def ratio(a,b):return None if b==0 else a/b
def counts(pred,true):
 return len(pred&true),len(pred-true),len(true-pred)
def metric(tp,fp,fn):
 p=ratio(tp,tp+fp);r=ratio(tp,tp+fn);f=None if p is None or r is None or p+r==0 else 2*p*r/(p+r)
 if tp==0 and (fp>0 or fn>0):f=0.0
 return p,r,f
def shd(pred,true,nodes):
 score=0
 for i,a in enumerate(nodes):
  for b in nodes[i+1:]:
   pe=(a,b)if(a,b)in pred else((b,a)if(b,a)in pred else None);te=(a,b)if(a,b)in true else((b,a)if(b,a)in true else None)
   if pe!=te:score+=1
 return score
def runtime_for(root,run_id):
 p=root/"resources"/f"{run_id}.json"
 if not p.exists():p=root/"replacement_resources"/f"{run_id}.json"
 if not p.exists():return None
 r=json.loads(p.read_text());return r.get("wall_seconds")or r.get("runtime_seconds")
def internal_graphs(cfg,identity):
 plan=json.loads((ROOT/cfg["parents"]["execution_plan"]).read_text());jobs=[j for j in plan["jobs"]if j["source_identity"]==identity]
 root=ROOT/cfg["parents"]["runtime_root"];by={}
 for alg in("Single-BOSS","PC","MMPC","FGES","Constrained-BOSS","Constrained-FGES"):
  j=next(x for x in jobs if x["algorithm"]==alg and x["repetition"]==0);row=json.loads((root/"normalized"/f"{j['run_id']}.json").read_text());by[alg]=(row["graph"],runtime_for(root,j["run_id"]))
 agg=json.loads((root/"aggregates"/f"{identity}.json").read_text());nodes=by["Single-BOSS"][0]["nodes"]
 stable=[x["edge"]for x in agg["bootstrap_adjacency_counts"]if x["count"]>=160]
 by["Bootstrap-BOSS"]=({"nodes":nodes,"directed":[],"undirected":stable,"graph_type":"skeleton"},sum(runtime_for(root,j["run_id"])or 0 for j in jobs if j["algorithm"]=="Bootstrap-BOSS"))
 by["Ensemble-3-of-5"]=({"nodes":nodes,"directed":[],"undirected":agg["allowed_edges"],"graph_type":"skeleton"},None)
 return by
def baseline_graph(cfg,method,identity,d):
 root=ROOT/cfg["parents"]["tabcausal_overlay_root"] if method=="TabCausal" else ROOT/cfg["parents"]["baseline_original_root"]/method
 p=root/f"{identity}.json";row=json.loads(p.read_text())
 if row.get("status"):return None,row.get("runtime_seconds"),row["status"]
 a=np.asarray(row["adjacency"],int);nodes=[f"X{i:03d}"for i in range(d)];directed=set();undirected=set()
 for i in range(d):
  for j in range(i+1,d):
   if a[i,j]and a[j,i]:undirected.add(frozenset((nodes[i],nodes[j])))
   elif a[i,j]:directed.add((nodes[i],nodes[j]))
   elif a[j,i]:directed.add((nodes[j],nodes[i]))
 return {"nodes":nodes,"directed":[list(e)for e in directed],"undirected":[list(e)for e in undirected],"graph_type":"cpdag"if method.startswith("External-PC")else"dag"},row.get("runtime_seconds"),"VALID"
def score_row(identity,condition,graph,runtime,true_d):
 nodes=[f"X{i:03d}"for i in range(len({x for e in true_d for x in e}))];true_s={frozenset(e)for e in true_d}
 if graph is None:
  st=(0,0,len(true_s));dt=(0,0,len(true_d));sp,sr,sf=metric(*st);dp,dr,df=metric(*dt)
  return {"source_identity":identity,"condition":condition,"status":"FAILED_RETAINED_IN_DENOMINATOR","graph_valid":False,"skeleton_tp":0,"skeleton_fp":0,"skeleton_fn":len(true_s),"skeleton_precision":sp,"skeleton_recall":sr,"skeleton_f1":sf,"directed_tp":0,"directed_fp":0,"directed_fn":len(true_d),"directed_precision":dp,"directed_recall":dr,"directed_f1":df,"shd":None,"edge_count":0,"runtime_seconds":runtime}
 d,u=edges(graph);nodes=graph["nodes"];s={frozenset(e)for e in d}|u;valid=acyclic(nodes,d) and not({frozenset(e)for e in d}&u)
 ext=extension(nodes,d,u,f"P1V4_CAUSALARENA_TRANCHE12_SHD_V1|{identity}|{condition}",graph.get("graph_type")=="skeleton") if valid else None
 valid=valid and ext is not None;st=counts(s,true_s);dt=counts(d,true_d);sp,sr,sf=metric(*st);dp,dr,df=metric(*dt)
 return {"source_identity":identity,"condition":condition,"status":"VALID"if valid else"INVALID_GRAPH","graph_valid":valid,"skeleton_tp":st[0],"skeleton_fp":st[1],"skeleton_fn":st[2],"skeleton_precision":sp,"skeleton_recall":sr,"skeleton_f1":sf,"directed_tp":dt[0],"directed_fp":dt[1],"directed_fn":dt[2],"directed_precision":dp,"directed_recall":dr,"directed_f1":df,"shd":shd(ext,true_d,nodes)if valid else None,"edge_count":len(s),"runtime_seconds":runtime}
def aggregate(rows):
 out={}
 for prefix in("skeleton","directed"):
  tp=sum(r[f"{prefix}_tp"]for r in rows);fp=sum(r[f"{prefix}_fp"]for r in rows);fn=sum(r[f"{prefix}_fn"]for r in rows);p,rc,f=metric(tp,fp,fn)
  out[prefix]={"tp":tp,"fp":fp,"fn":fn,"precision":p,"recall":rc,"f1":f,"macro_precision":float(np.mean([r[f"{prefix}_precision"]for r in rows if r[f"{prefix}_precision"]is not None]))if any(r[f"{prefix}_precision"]is not None for r in rows)else None,"macro_recall":float(np.mean([r[f"{prefix}_recall"]for r in rows])),"macro_f1":float(np.mean([r[f"{prefix}_f1"]for r in rows])),"undefined_precision_files":sum(r[f"{prefix}_precision"]is None for r in rows)}
 out["graph_validity"]=sum(r["graph_valid"]for r in rows)/len(rows);out["mean_edge_count"]=float(np.mean([r["edge_count"]for r in rows]));out["mean_shd"]=float(np.mean([r["shd"]for r in rows if r["shd"]is not None]))if any(r["shd"]is not None for r in rows)else None;out["failures"]=sum(r["status"]!="VALID"for r in rows);return out
def confidence_intervals(rows,conditions,reps,seed):
 ids=sorted({r["source_identity"]for r in rows});lookup={(r["condition"],r["source_identity"]):r for r in rows};rng=np.random.default_rng(seed);draws={c:{k:[]for k in("skeleton_precision","skeleton_recall","skeleton_f1","skeleton_macro_precision","skeleton_macro_recall","skeleton_macro_f1","directed_precision","directed_recall","directed_f1","directed_macro_precision","directed_macro_recall","directed_macro_f1","graph_validity")}for c in conditions}
 for _ in range(reps):
  sample=rng.choice(ids,size=len(ids),replace=True)
  for c in conditions:
   a=aggregate([lookup[(c,i)]for i in sample])
   for p in("skeleton","directed"):
    for m in("precision","recall","f1"):
     v=a[p][m];
     if v is not None:draws[c][f"{p}_{m}"].append(v)
     mv=a[p][f"macro_{m}"];
     if mv is not None:draws[c][f"{p}_macro_{m}"].append(mv)
   draws[c]["graph_validity"].append(a["graph_validity"])
 return {c:{k:([float(np.percentile(v,2.5)),float(np.percentile(v,97.5))]if v else None)for k,v in d.items()}for c,d in draws.items()}
def main():
 ap=argparse.ArgumentParser();ap.add_argument("mode",choices=("dry-run","execute"));args=ap.parse_args();cfg=yaml.safe_load(CFG.read_text());auth=ROOT/cfg["outputs"]["authorization"]
 refs=[json.loads(x)for x in(ROOT/cfg["parents"]["reference_identities"]).read_text().splitlines()if x.strip()]
 if args.mode=="dry-run":print(json.dumps({"status":"PASS_DRY_RUN_REFERENCE_NOT_DECODED","references":len(refs),"conditions":len(cfg["rules"]["conditions"]),"reference_decodes":0}));return
 a=json.loads(auth.read_text());
 if a.get("status")!="PASS_EXPLICIT_REFERENCE_SCORING_REPLAY_AUTHORIZED"or a["scorer_sha256"]!=sha(Path(__file__)):raise RuntimeError("authorization mismatch")
 rows=[]
 for ref in refs:
  with np.load(ROOT/ref["container_path"],allow_pickle=False)as z:g=np.asarray(z["g"],int)
  d=g.shape[0];nodes=[f"X{i:03d}"for i in range(d)];true={(nodes[i],nodes[j])for i in range(d)for j in range(d)if i!=j and g[i,j]!=0}
  graphs=internal_graphs(cfg,ref["source_identity"])
  for c in cfg["rules"]["conditions"]:
   if c in graphs:graph,rt=graphs[c];rows.append(score_row(ref["source_identity"],c,graph,rt,true))
   else:graph,rt,_=baseline_graph(cfg,c,ref["source_identity"],d);rows.append(score_row(ref["source_identity"],c,graph,rt,true))
 out_rows=ROOT/cfg["outputs"]["metric_dataset"];write_once(out_rows,b"".join(canon(r)for r in rows));conds=cfg["rules"]["conditions"];results={"schema_version":"fourgraph.p1_v4_causalarena_tranche12_reference_metric_results.v1","status":"PASS_DESCRIPTIVE_TRANCHE12_SCORED","files":12,"conditions":{c:aggregate([r for r in rows if r["condition"]==c])for c in conds},"confidence_intervals_95":confidence_intervals(rows,conds,cfg["rules"]["bootstrap_ci_replicates"],cfg["rules"]["bootstrap_ci_seed"]),"confidence_interval_method":"paired_scene_cluster_bootstrap_percentile","reference_graph_decodes":12,"claim_scope":"descriptive_external_tranche_not_full_250"};write_once(ROOT/cfg["outputs"]["metric_results"],canon(results));audit={"schema_version":"fourgraph.p1_v4_causalarena_tranche12_reference_scoring_execution_audit.v1","status":"PASS_144_ROWS_REFERENCE_SCORED","metric_rows":len(rows),"reference_graph_decodes":12,"dataset_sha256":sha(out_rows),"results_sha256":sha(ROOT/cfg["outputs"]["metric_results"]),"ci_replicates":cfg["rules"]["bootstrap_ci_replicates"],"statistical_fits":0,"baseline_fits":0,"semantic_api_calls":0,"p1v4_oracle_holdout_access":0};write_once(ROOT/cfg["outputs"]["execution_audit"],canon(audit));lines=["# CausalArena tranche-12 reference scoring results","",f"Status: **{results['status']}**","","This is a descriptive 12-file external tranche, not the full 250-file benchmark.","","| Condition | Skeleton P / R / F1 | Directed P / R / F1 | Valid |","|---|---:|---:|---:|"]
 for c in conds:
  z=results["conditions"][c];fmt=lambda v:"NA"if v is None else f"{100*v:.2f}%";lines.append(f"| {c} | {fmt(z['skeleton']['precision'])} / {fmt(z['skeleton']['recall'])} / {fmt(z['skeleton']['f1'])} | {fmt(z['directed']['precision'])} / {fmt(z['directed']['recall'])} / {fmt(z['directed']['f1'])} | {z['graph_validity']*12:.0f}/12 |")
 lines += ["","Reference graph decodes: 12. New fits/API/P1V4 holdout access: 0.",""];write_once(ROOT/cfg["outputs"]["report"],("\n".join(lines)).encode());print(json.dumps(audit))
if __name__=="__main__":main()
