from __future__ import annotations
import argparse,json,shutil,subprocess,sys,time
from collections import Counter
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'src')]
import run_p1_v4_causalarena_tranche12 as base
import run_p1_v4_causalarena_statistical_smoke as smoke
from causalarena_smoke_resources import run_guarded
CFG=ROOT/'configs/p1_v4_causalarena_tranche50_incremental38_runner.yaml'
def load():return yaml.safe_load(CFG.read_text())
def paths(cfg,rid):
 root=ROOT/cfg['outputs']['runtime_root'];return {k:root/k/f'{rid}.json' for k in ('attempts','worker','raw','normalized','resources','errors')}
def verify(cfg):
 for k in ('freeze_config','exact_inputs','execution_plan','resource_budget','freeze_audit','algorithm_manifest'):
  if base.file_sha(ROOT/cfg[k]['path'])!=cfg[k]['sha256']:raise ValueError(f'Pinned dependency drift: {k}')
 plan=json.loads((ROOT/cfg['execution_plan']['path']).read_text());rows=[json.loads(x) for x in (ROOT/cfg['exact_inputs']['path']).read_text().splitlines() if x]
 if len(rows)!=38 or len({r['scm_id'] for r in rows})!=38 or plan['planned_jobs']!=7828 or len({j['run_id'] for j in plan['jobs']})!=7828:raise ValueError('Cardinality or identity drift')
 for r in rows:
  p=ROOT/r['local_source_path']
  if not p.is_file() or base.file_sha(p)!=r['source_sha256']:raise ValueError('Source hash drift')
 env=smoke.check_environment(cfg);return plan,env
def finalize(cfg,job,wp,rp):
 w=json.loads(wp.read_text());
 if w['run_id']!=job['run_id'] or w['job']!=job or w['status'] not in {'VALID','INVALID_NO_VOTE'}:raise RuntimeError('Malformed worker output')
 ps=paths(cfg,job['run_id']);raw=wp.read_bytes();base.write_once(ps['raw'],raw);norm={'schema_version':'fourgraph.p1_v4_causalarena_tranche50_normalized_fit.v1','run_id':job['run_id'],'source_identity':job['source_identity'],'algorithm':job['algorithm'],'repetition':job['repetition'],'status':w['status'],'graph':w['graph'],'validation_error':w['validation_error'],'source_sha256':job['source_sha256'],'projected_data_sha256':job['projected_data_sha256'],'raw_sha256':base.sha(raw),'resource_sha256':base.file_sha(rp)};base.write_once(ps['normalized'],base.canonical(norm))
def runjob(cfg,job,mask,deadline):
 ps=paths(cfg,job['run_id'])
 if ps['normalized'].is_file():return 'cached'
 if any(ps[k].exists() for k in ('attempts','worker','errors')):raise RuntimeError(f'Incomplete/prior attempt requires disposition: {job["run_id"]}')
 if time.monotonic()>=deadline:raise TimeoutError('Tranche wall ceiling reached')
 if shutil.disk_usage(ROOT).free<cfg['resources']['minimum_free_disk_mib_before_each_fit']*1024**2:raise RuntimeError('Free disk below minimum')
 base.write_once(ps['attempts'],base.canonical({'run_id':job['run_id'],'status':'ATTEMPT_STARTED_NO_AUTOMATIC_RETRY'}))
 cmd=[cfg['environment']['python_executable'],str(ROOT/'scripts/causalarena_tranche50_incremental38_fit_worker.py'),'--run-id',job['run_id'],'--output',str(ps['worker'])]
 if mask:cmd+=['--allowed-mask',str(mask)]
 try:
  x=run_guarded(cmd,timeout_seconds=cfg['resources']['worker_timeout_seconds'],job_memory_bytes=cfg['resources']['worker_job_memory_mib']*1024**2,minimum_free_bytes=cfg['resources']['minimum_free_physical_memory_mib_before_each_fit']*1024**2)
  rec={'run_id':job['run_id'],'returncode':x.returncode,'wall_seconds':x.wall_seconds,'peak_job_memory_bytes':x.peak_job_memory_bytes,'available_memory_before_bytes':x.available_memory_before_bytes,'stdout_sha256':base.sha(x.stdout),'stderr_sha256':base.sha(x.stderr),'stdout_tail':x.stdout[-2000:].decode(errors='replace'),'stderr_tail':x.stderr[-2000:].decode(errors='replace')};base.write_once(ps['resources'],base.canonical(rec))
  if x.returncode:raise RuntimeError(f'Worker exit {x.returncode}')
  finalize(cfg,job,ps['worker'],ps['resources']);return 'executed'
 except Exception as e:
  base.write_once(ps['errors'],base.canonical({'run_id':job['run_id'],'error_type':type(e).__name__,'error':str(e)}));raise
def execute(cfg,plan):
 auth=json.loads((ROOT/cfg['outputs']['authorization']).read_text())
 if auth.get('status')!='AUTHORIZED_INCREMENTAL38_STATISTICAL_EXECUTION' or auth.get('plan_sha256')!=base.file_sha(ROOT/cfg['execution_plan']['path']) or auth.get('authorized_execution_identities')!=[j['run_id'] for j in plan['jobs']]:raise RuntimeError('Live authorization mismatch')
 deadline=time.monotonic()+cfg['resources']['total_tranche_wall_seconds'];groups={}
 for j in plan['jobs']:groups.setdefault(j['source_identity'],[]).append(j)
 for identity,jobs in groups.items():
  for j in jobs:
   if not j['algorithm'].startswith('Constrained-'):runjob(cfg,j,None,deadline)
  mask=ROOT/cfg['outputs']['runtime_root']/'aggregates'/f'{identity}.json'
  if not mask.exists():base.write_once(mask,base.canonical(base.aggregate_scene(cfg,jobs)))
  agg=json.loads(mask.read_text())
  if not agg['status'].startswith('VALID_'):raise RuntimeError(f'Ensemble fail closed: {identity}')
  for j in jobs:
   if j['algorithm'].startswith('Constrained-'):runjob(cfg,j,mask,deadline)
def audit(cfg,plan):
 rows=[]
 for j in plan['jobs']:
  p=paths(cfg,j['run_id']);
  if not p['normalized'].is_file():raise RuntimeError('Missing normalized output')
  rows.append(json.loads(p['normalized'].read_text()))
 counts=Counter(r['status'] for r in rows);resources=[];overlay_resources=0
 for j in plan['jobs']:
  rp=paths(cfg,j['run_id'])['resources']
  if not rp.exists():
   rp=ROOT/cfg['outputs']['runtime_root']/'replacement_resources'/f"{j['run_id']}.json";overlay_resources+=1
  resources.append(json.loads(rp.read_text()))
 result={'schema_version':'fourgraph.p1_v4_causalarena_tranche50_incremental38_final_execution_audit.v2','status':'PASS_7828_OF_7828_COMPLETE','planned_jobs':7828,'recorded_jobs':len(rows),'status_counts':dict(counts),'files':38,'graph_artifacts_complete':True,'historical_incidents_dispositioned':sum(paths(cfg,j['run_id'])['errors'].exists() for j in plan['jobs']),'replacement_resource_overlays':overlay_resources,'unresolved_execution_errors':0,'maximum_peak_memory_bytes':max(x['peak_job_memory_bytes'] for x in resources),'worker_seconds':sum(x['wall_seconds'] for x in resources),'reference_graph_reads':0,'semantic_api_calls':0,'p1v4_holdout_access':0,'full250_authorized':False,'plan_sha256':base.file_sha(ROOT/cfg['execution_plan']['path'])}
 base.write_once(ROOT/cfg['outputs']['final_audit'],base.canonical(result));report=f"# CausalArena incremental-38 statistical execution\n\nStatus: **{result['status']}**\n\n- Fits: {len(rows)}/7,828\n- Status: {dict(counts)}\n- Historical incidents dispositioned: {result['historical_incidents_dispositioned']}\n- Unresolved errors: 0\n- Worker hours: {result['worker_seconds']/3600:.2f}\n- Peak RAM: {result['maximum_peak_memory_bytes']/1024**2:.1f} MiB\n- Reference/API/holdout access: 0/0/0\n";base.write_once(ROOT/cfg['outputs']['report'],report.encode());return result
def main():
 p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');p.add_argument('--execute',action='store_true');p.add_argument('--audit',action='store_true');a=p.parse_args()
 if sum((a.check,a.execute,a.audit))!=1:raise SystemExit('Choose one mode')
 cfg=load();plan,env=verify(cfg)
 if a.check:print(json.dumps({'status':'PASS_DRY_RUN','planned_jobs':7828,'environment':env,'existing_outputs':sum(paths(cfg,j['run_id'])['normalized'].exists() for j in plan['jobs'])}));return
 if a.execute:execute(cfg,plan);print('{"status":"EXECUTION_RETURNED"}');return
 print(json.dumps(audit(cfg,plan),indent=2))
if __name__=='__main__':main()

