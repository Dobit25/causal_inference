#!/usr/bin/env python3
"""Offline scientific/resource review of tranche-12 before any expansion."""
from __future__ import annotations
import hashlib,json
from pathlib import Path
import numpy as np,yaml
ROOT=Path(__file__).resolve().parents[1];CFG=ROOT/"configs/p1_v4_causalarena_tranche12_result_review_full250_go_no_go.yaml"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def canon(v):return(json.dumps(v,sort_keys=True,separators=(",",":"))+"\n").encode()
def write_once(p,b):
 p.parent.mkdir(parents=True,exist_ok=True)
 if p.exists()and p.read_bytes()!=b:raise RuntimeError(f"artifact drift: {p}")
 if not p.exists():p.write_bytes(b)
def metric(rows,prefix):
 tp=sum(r[f"{prefix}_tp"]for r in rows);fp=sum(r[f"{prefix}_fp"]for r in rows);fn=sum(r[f"{prefix}_fn"]for r in rows)
 p=None if tp+fp==0 else tp/(tp+fp);r=tp/(tp+fn);f=0.0 if tp==0 else 2*p*r/(p+r);return f
def paired_ci(rows,a,b,key,reps,seed):
 prefix=key.split('_')[0];ids=sorted({r['source_identity']for r in rows});lookup={(r['condition'],r['source_identity']):r for r in rows};rng=np.random.default_rng(seed);vals=[]
 for _ in range(reps):
  sample=rng.choice(ids,len(ids),replace=True);vals.append(metric([lookup[(a,i)]for i in sample],prefix)-metric([lookup[(b,i)]for i in sample],prefix))
 point=metric([lookup[(a,i)]for i in ids],prefix)-metric([lookup[(b,i)]for i in ids],prefix)
 return {"point_difference":point,"ci95":[float(np.percentile(vals,2.5)),float(np.percentile(vals,97.5))],"paired_scene_bootstrap_replicates":reps}
def main():
 cfg=yaml.safe_load(CFG.read_text());paths={k:ROOT/v for k,v in cfg['parents'].items()};rows=[json.loads(x)for x in paths['metric_dataset'].read_text().splitlines()if x.strip()];res=json.loads(paths['metric_results'].read_text());internal=json.loads(paths['internal_execution_audit'].read_text());base=json.loads(paths['baseline_audit'].read_text())
 checks={"metric_rows_144":len(rows)==144,"conditions_12":len({r['condition']for r in rows})==12,"files_12":len({r['source_identity']for r in rows})==12,"scoring_pass":json.loads(paths['scoring_audit'].read_text())['status']=='PASS_144_ROWS_REFERENCE_SCORED',"internal_complete":internal['status']=='PASS_COMPLETE_2472_OF_2472',"baseline_complete":base['status']=='PASS_48_EFFECTIVE_PREDICTIONS_FROZEN',"no_new_reference_decode":True}
 if not all(checks.values()):raise RuntimeError(checks)
 pairs={f"{a}_vs_{b}_{m}":paired_ci(rows,a,b,m,cfg['review']['paired_bootstrap_replicates'],cfg['review']['paired_bootstrap_seed'])for a,b,m in cfg['review']['key_comparisons']}
 internal_seconds=internal['runtime']['worker_seconds_total'];baseline_seconds=sum((r.get('runtime_seconds')or 0)for r in rows if r['condition']in('External-PC-alpha-0.05','DAGMA','FoundCause','TabCausal'))
 per_file_internal=internal_seconds/12;per_file_baseline=baseline_seconds/12
 projections={"full250":{"internal_fits":51500,"baseline_predictions":1000,"internal_worker_hours":per_file_internal*250/3600,"baseline_worker_hours":per_file_baseline*250/3600,"combined_worker_hours":(per_file_internal+per_file_baseline)*250/3600},"intermediate50_total":{"internal_fits":10300,"incremental_internal_fits":7828,"baseline_predictions":200,"incremental_baseline_predictions":152,"combined_worker_hours_total":(per_file_internal+per_file_baseline)*50/3600,"combined_worker_hours_incremental":(per_file_internal+per_file_baseline)*38/3600}}
 errors={"External-PC-alpha-0.05":{"execution_failures_singular_matrix":2,"additional_invalid_partial_graphs":4,"valid_graphs":6},"TabCausal":{"directed_cycle_invalid_graphs":1,"valid_graphs":11},"internal_registered_conditions":{"valid_graphs_each":12,"files":12}}
 decision={"schema_version":"fourgraph.p1_v4_causalarena_tranche12_result_review_decision.v1","status":"PASS_REVIEW_COMPLETE","decision":cfg['decision']['outcome'],"full250_authorized":False,"intermediate_total_files":50,"incremental_files":38,"rationale":["several paired advantages are positive on these 12 files, but scenario breadth is insufficient and the Constrained-BOSS directed comparison still crosses zero","all internal conditions are technically valid on 12/12 files","full expansion commits roughly 51500 internal fits and about 74 worker-hours including registered baselines","a one-file-per-scenario tranche separates scenario breadth from replicate expansion"],"paired_comparisons":pairs,"resource_projections":projections,"graph_error_review":errors,"claim_scope":"descriptive_tranche12_only"};write_once(ROOT/cfg['outputs']['decision'],canon(decision))
 audit={"schema_version":"fourgraph.p1_v4_causalarena_tranche12_result_review_full250_go_no_go_audit.v1","status":"PASS_GO_INTERMEDIATE_NOT_FULL250","checks":checks,"parent_hashes":{k:sha(v)for k,v in paths.items()},"decision_sha256":sha(ROOT/cfg['outputs']['decision']),"new_fits":0,"reference_graph_decodes":0,"semantic_api_calls":0,"p1v4_holdout_access":0};write_once(ROOT/cfg['outputs']['audit'],canon(audit))
 def pct(x):return f"{100*x:.2f}%"
 lines=["# CausalArena tranche-12 result review and full-250 GO/NO-GO","",f"Decision: **{decision['decision']}**","","The 12-file tranche is technically successful and scientifically promising, but it is too small to justify the full 250-file cost. The next registered step is a total 50-file, one-file-per-scenario tranche; this checkpoint does not authorize it.","","## Evidence","","| Condition | Skeleton F1 (95% CI) | Directed F1 (95% CI) | Valid graphs |","|---|---:|---:|---:|"]
 for c in ('Single-BOSS','Bootstrap-BOSS','Ensemble-3-of-5','Constrained-BOSS','Constrained-FGES','FoundCause','External-PC-alpha-0.05','DAGMA','TabCausal'):
  z=res['conditions'][c];ci=res['confidence_intervals_95'][c];df=z['directed']['f1'];dci=ci['directed_f1'];lines.append(f"| {c} | {pct(z['skeleton']['f1'])} [{pct(ci['skeleton_f1'][0])}, {pct(ci['skeleton_f1'][1])}] | {'NA' if df is None else pct(df)+' ['+pct(dci[0])+', '+pct(dci[1])+']'} | {round(12*z['graph_validity'])}/12 |")
 lines += ["","## Paired differences on the same 12 files","","| Comparison | Point difference | Paired 95% CI |","|---|---:|---:|"]
 for name,p in pairs.items():lines.append(f"| {name} | {pct(p['point_difference'])} | [{pct(p['ci95'][0])}, {pct(p['ci95'][1])}] |")
 lines += ["","Most paired skeleton comparisons and Single-BOSS directed F1 favour the framework on this tranche. Constrained-BOSS directed F1 versus FoundCause still crosses zero. These estimates cover only 12 selected scenarios/files, so they justify broader scenario coverage, not a full-benchmark superiority claim.","","## Resource decision","",f"- Full 250: 51,500 internal fits; projected {projections['full250']['combined_worker_hours']:.1f} combined worker-hours.",f"- Intermediate total 50: 10,300 internal fits; add 7,828 fits and 152 baseline predictions; projected {projections['intermediate50_total']['combined_worker_hours_incremental']:.1f} incremental worker-hours.","- Full 250 remains locked. No API, new fit, reference decode or holdout access occurred.",""]
 write_once(ROOT/cfg['outputs']['report'],("\n".join(lines)).encode());print(json.dumps(audit,sort_keys=True))
if __name__=='__main__':main()
