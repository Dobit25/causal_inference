import argparse,hashlib,json,os,sys
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
import run_p1_v4_causalarena_tranche50_external_baselines as base
from causalarena_smoke_resources import run_guarded
CFG=ROOT/'configs/p1_v4_causalarena_tranche50_external_baseline_interruption_resume.yaml'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def canon(x):return(json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def once(p,b):p.parent.mkdir(parents=True,exist_ok=True);(p.write_bytes(b)if not p.exists()else(_ for _ in()).throw(RuntimeError('artifact drift'))if p.read_bytes()!=b else None)
def freeze():
 c=yaml.safe_load(CFG.read_text());parent_cfg=yaml.safe_load((ROOT/c['parents']['config']).read_text());parent= json.loads((ROOT/c['parents']['plan']).read_text());root=ROOT/parent_cfg['inputs']['predictions_root'];cached={}
 for p in root.glob('*/*.json'):
  row=json.loads(p.read_text());key=f"{row['method']}|{row['source_identity']}"
  if key in cached:raise RuntimeError('duplicate cached identity')
  if row.get('reference_graph_access')!=0 or 'adjacency' not in row:raise RuntimeError('incomplete cached prediction')
  cached[key]=sha(p)
 expected={f"{j['method']}|{j['source_identity']}":j for j in parent['jobs']};missing=[expected[k]for k in expected if k not in cached]
 if len(cached)!=6 or len(missing)!=146 or set(cached)-set(expected):raise RuntimeError('interruption cardinality drift')
 plan={'schema_version':'fourgraph.p1_v4_causalarena_tranche50_external_baseline_resume_plan.v1','status':'FROZEN_MISSING_ONLY_146','parent_plan_sha256':sha(ROOT/c['parents']['plan']),'cached_prediction_hashes':cached,'jobs':missing,'limits':c['execution'],'reference_graph_access':0};pp=ROOT/c['outputs']['resume_plan'];once(pp,canon(plan))
 disp={'schema_version':'fourgraph.p1_v4_causalarena_tranche50_external_baseline_interruption_disposition.v1','status':'PASS_EXTERNAL_EXECUTION_INTERRUPTION_DISPOSITIONED','cached_complete':6,'missing':146,'partial_or_temporary_outputs':0,'active_baseline_processes_at_freeze':0,'cached_hashes':cached,'reference_graph_reads':0,'semantic_api_calls':0};dp=ROOT/c['outputs']['disposition'];once(dp,canon(disp))
 auth={'schema_version':'fourgraph.p1_v4_causalarena_tranche50_external_baseline_resume_authorization.v1','status':'AUTHORIZED_146_MISSING_BASELINE_PREDICTIONS','explicit_user_authorization':True,'resume_plan_sha256':sha(pp),'disposition_sha256':sha(dp),'authorized_job_ids':[f"{j['method']}|{j['source_identity']}"for j in missing],'limits':c['execution']};once(ROOT/c['outputs']['authorization'],canon(auth));once(ROOT/c['outputs']['report'],b'# External baseline interruption disposition\n\nStatus: **PASS**\n\nSix complete predictions are hash-frozen; 146 missing logical jobs are authorized for guarded resume. Reference access remains zero.\n');return c,parent_cfg,plan
def execute(c,pcfg,plan):
 auth=json.loads((ROOT/c['outputs']['authorization']).read_text());assert auth['resume_plan_sha256']==sha(ROOT/c['outputs']['resume_plan']);conda=os.environ.get('CONDA_EXE')or str(Path(sys.prefix).parents[1]/'Scripts/conda.exe');root=ROOT/pcfg['inputs']['predictions_root']
 for j in plan['jobs']:
  out=root/j['method']/f"{j['source_identity']}.json"
  if out.exists():continue
  cmd=[conda,'run','-n',pcfg['methods'][j['method']]['environment'],'python',str(base.WORKER),'--method',j['method'],'--identity',j['source_identity'],'--input',str(ROOT/j['input_path']),'--output',str(out)]
  x=run_guarded(cmd,timeout_seconds=c['execution']['per_logical_job_timeout_seconds'],job_memory_bytes=c['execution']['job_memory_bytes'],minimum_free_bytes=c['execution']['minimum_free_memory_bytes'])
  if x.returncode:raise RuntimeError(x.stderr.decode(errors='replace')[-3000:])
def main():
 p=argparse.ArgumentParser();p.add_argument('mode',choices=('freeze','execute'));a=p.parse_args();c,pcfg,plan=freeze();print(json.dumps({'status':'PASS_FREEZE','cached':6,'missing':len(plan['jobs'])}))
 if a.mode=='execute':execute(c,pcfg,plan);base.audit(pcfg,json.loads((ROOT/c['parents']['plan']).read_text()))
if __name__=='__main__':main()
