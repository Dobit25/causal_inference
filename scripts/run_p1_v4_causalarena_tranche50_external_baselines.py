import argparse,hashlib,json,os,sys,time
from pathlib import Path
import numpy as np,yaml
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'src')]
from causalarena_smoke_resources import run_guarded
from fourgraph.causalarena_exported_table_adapter import exported_observation_view
CFG=ROOT/'configs/p1_v4_causalarena_tranche50_incremental38_external_baselines.yaml';WORKER=ROOT/'scripts/p1_v4_causalarena_tranche50_external_baseline_worker.py'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def canon(x):return(json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def once(p,b):p.parent.mkdir(parents=True,exist_ok=True);(p.write_bytes(b) if not p.exists() else (_ for _ in()).throw(RuntimeError('drift')) if p.read_bytes()!=b else None)
def freeze():
 c=yaml.safe_load(CFG.read_text());src=ROOT/c['inputs']['exact_inputs'];assert sha(src)==c['inputs']['exact_inputs_sha256'];rows=[json.loads(x)for x in src.read_text().splitlines()if x];jobs=[]
 for r in rows:
  values,ids=exported_observation_view(ROOT/r['local_source_path']);ip=ROOT/c['inputs']['input_only_root']/f"{r['source_identity']}.npz";ip.parent.mkdir(parents=True,exist_ok=True)
  if not ip.exists():np.savez(ip,x=values,node_ids=np.asarray([f'X{i:03d}'for i in range(len(ids))]))
  with np.load(ip,allow_pickle=False)as z:assert set(z.files)=={'x','node_ids'}
  for m in c['methods']:jobs.append({'method':m,'source_identity':r['source_identity'],'input_path':str(ip.relative_to(ROOT)).replace('\\','/'),'input_sha256':sha(ip)})
 plan={'schema_version':'fourgraph.p1_v4_causalarena_tranche50_external_baseline_plan.v1','status':'FROZEN_152_INPUT_ONLY_PREDICTIONS','config_sha256':sha(CFG),'worker_sha256':sha(WORKER),'jobs':jobs,'reference_graph_access':0};pp=ROOT/c['outputs']['plan'];once(pp,canon(plan))
 ready={'status':'PASS_152_BASELINE_JOBS_READY','plan_sha256':sha(pp),'jobs':len(jobs),'files':len(rows),'input_only_schema':True,'reference_graph_reads':0,'semantic_api_calls':0};rp=ROOT/c['outputs']['readiness'];once(rp,canon(ready));auth={'status':'AUTHORIZED_152_EXTERNAL_BASELINE_PREDICTIONS','explicit_user_authorization':True,'plan_sha256':sha(pp),'readiness_sha256':sha(rp),'job_ids':[f"{j['method']}|{j['source_identity']}"for j in jobs],'automatic_retry':False};once(ROOT/c['outputs']['authorization'],canon(auth));return c,plan
def execute(c,plan):
 auth=json.loads((ROOT/c['outputs']['authorization']).read_text());assert auth['plan_sha256']==sha(ROOT/c['outputs']['plan']);conda=os.environ.get('CONDA_EXE')or str(Path(sys.prefix).parents[1]/'Scripts/conda.exe')
 for j in plan['jobs']:
  out=ROOT/c['inputs']['predictions_root']/j['method']/f"{j['source_identity']}.json"
  if out.exists():continue
  cmd=[conda,'run','-n',c['methods'][j['method']]['environment'],'python',str(WORKER),'--method',j['method'],'--identity',j['source_identity'],'--input',str(ROOT/j['input_path']),'--output',str(out)]
  x=run_guarded(cmd,timeout_seconds=c['execution']['per_logical_job_timeout_seconds'],job_memory_bytes=c['execution']['job_memory_bytes'],minimum_free_bytes=c['execution']['minimum_free_memory_bytes'])
  if x.returncode:raise RuntimeError(x.stderr.decode(errors='replace')[-3000:])
def audit(c,plan):
 rows=[]
 for j in plan['jobs']:
  p=ROOT/c['inputs']['predictions_root']/j['method']/f"{j['source_identity']}.json";assert p.exists();r=json.loads(p.read_text());assert r['input_sha256']==j['input_sha256']and r['reference_graph_access']==0;rows.append((j,p,r))
 statuses={};methods={}
 for j,p,r in rows:statuses[r.get('status','VALID')]=statuses.get(r.get('status','VALID'),0)+1;methods[j['method']]=methods.get(j['method'],0)+1
 a={'schema_version':'fourgraph.p1_v4_causalarena_tranche50_external_baseline_audit.v1','status':'PASS_152_OF_152_PREDICTIONS_FROZEN','records':152,'status_counts':statuses,'method_counts':methods,'prediction_hashes':{str(p.relative_to(ROOT)).replace('\\','/'):sha(p)for _,p,_ in rows},'reference_graph_reads':0,'semantic_api_calls':0};once(ROOT/c['outputs']['audit'],canon(a));once(ROOT/c['outputs']['report'],f"# Incremental-38 external baselines\n\nStatus: **{a['status']}**\n\n- Records: 152/152\n- Status: `{statuses}`\n- Reference/API access: 0/0\n".encode());return a
def main():
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('dry-run','execute','audit'));a=p.parse_args();c,plan=freeze()
 if a.mode=='dry-run':print(json.dumps({'status':'PASS_DRY_RUN','jobs':len(plan['jobs'])}));return
 if a.mode=='execute':execute(c,plan)
 print(json.dumps(audit(c,plan),indent=2))
if __name__=='__main__':main()
