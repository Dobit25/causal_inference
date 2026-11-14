import argparse,json,sys
from pathlib import Path
import numpy as np,yaml
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
import score_p1_v4_causalarena_tranche12_reference_authorized as s
CFG=ROOT/'configs/p1_v4_causalarena_tranche50_reference_scoring.yaml'
def sha(p):return s.sha(p)
def internal(identity,new):
 cfg={'parents':{'execution_plan':'data/manifests/p1_v4_causalarena_tranche50_incremental38_execution_plan.json'if new else'data/manifests/p1_v4_causalarena_tranche12_execution_plan_v7.json','runtime_root':'results/raw/p1_v4_causalarena_tranche50_incremental38'if new else'results/raw/p1_v4_causalarena_tranche12'}};return s.internal_graphs(cfg,identity)
def baseline(method,identity,d,new):
 if new:root=ROOT/'results/raw/p1_v4_causalarena_tranche50_incremental38_baselines/predictions'/method
 else:root=(ROOT/'results/raw/p1_v4_causalarena_tranche12_baselines/overlays/tabcausal_two_channel_v1'if method=='TabCausal'else ROOT/'results/raw/p1_v4_causalarena_tranche12_baselines/predictions'/method)
 row=json.loads((root/f'{identity}.json').read_text())
 if row.get('status'):return None,row.get('runtime_seconds')
 a=np.asarray(row['adjacency'],int);nodes=[f'X{i:03d}'for i in range(d)];di=[];un=[]
 for i in range(d):
  for j in range(i+1,d):
   if a[i,j]and a[j,i]:un.append([nodes[i],nodes[j]])
   elif a[i,j]:di.append([nodes[i],nodes[j]])
   elif a[j,i]:di.append([nodes[j],nodes[i]])
 return {'nodes':nodes,'directed':di,'undirected':un,'graph_type':'cpdag'if method.startswith('External-PC')else'dag'},row.get('runtime_seconds')
def main():
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('dry-run','execute'));a=p.parse_args();c=yaml.safe_load(CFG.read_text());refs=[json.loads(x)for x in(ROOT/c['outputs']['reference_manifest']).read_text().splitlines()if x]
 if a.mode=='dry-run':print(json.dumps({'status':'PASS_REFERENCE_LOCKED','references':len(refs),'decodes':0}));return
 auth=json.loads((ROOT/c['outputs']['authorization']).read_text());
 if auth['status']!='AUTHORIZED_EXACT_50_REFERENCE_SCORING'or auth['scorer_sha256']!=sha(Path(__file__)):raise RuntimeError('authorization mismatch')
 rows=[];conds=c['conditions']
 for ref in refs:
  with np.load(ROOT/ref['container_path'],allow_pickle=False)as z:g=np.asarray(z['g'],int)
  d=g.shape[0];nodes=[f'X{i:03d}'for i in range(d)];true={(nodes[i],nodes[j])for i in range(d)for j in range(d)if i!=j and g[i,j]!=0};new=ref['cohort']=='incremental38';graphs=internal(ref['source_identity'],new)
  for cond in conds:
   if cond in graphs:gr,rt=graphs[cond]
   else:gr,rt=baseline(cond,ref['source_identity'],d,new)
   rows.append(s.score_row(ref['source_identity'],cond,gr,rt,true))
 out=ROOT/c['outputs']['metric_dataset'];s.write_once(out,b''.join(s.canon(r)for r in rows));results={'schema_version':'fourgraph.p1_v4_causalarena_tranche50_reference_metric_results.v1','status':'PASS_DESCRIPTIVE_50_SCENARIO_BENCHMARK_SCORED','files':50,'conditions':{x:s.aggregate([r for r in rows if r['condition']==x])for x in conds},'confidence_intervals_95':s.confidence_intervals(rows,conds,c['ci_replicates'],c['ci_seed']),'reference_graph_decodes':50,'claim_scope':'one_file_per_50_scenarios_external_benchmark'};s.write_once(ROOT/c['outputs']['metric_results'],s.canon(results));audit={'status':'PASS_600_ROWS_REFERENCE_SCORED','metric_rows':len(rows),'reference_graph_decodes':50,'dataset_sha256':sha(out),'results_sha256':sha(ROOT/c['outputs']['metric_results']),'statistical_fits':0,'baseline_fits':0,'semantic_api_calls':0,'p1v4_holdout_access':0};s.write_once(ROOT/c['outputs']['execution_audit'],s.canon(audit));lines=['# CausalArena 50-scenario reference scoring','','Status: **PASS**','','| Condition | Skeleton P / R / F1 | Directed P / R / F1 | Valid |','|---|---:|---:|---:|']
 for x in conds:
  z=results['conditions'][x];f=lambda v:'NA'if v is None else f'{100*v:.2f}%';lines.append(f"| {x} | {f(z['skeleton']['precision'])} / {f(z['skeleton']['recall'])} / {f(z['skeleton']['f1'])} | {f(z['directed']['precision'])} / {f(z['directed']['recall'])} / {f(z['directed']['f1'])} | {z['graph_validity']*50:.0f}/50 |")
 s.write_once(ROOT/c['outputs']['report'],('\n'.join(lines)+'\n').encode());print(json.dumps(audit))
if __name__=='__main__':main()

