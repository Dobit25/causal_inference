from __future__ import annotations
import json,shutil,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts')]
import run_p1_v4_causalarena_tranche12 as base
import run_p1_v4_causalarena_tranche50_incremental38 as runner
from causalarena_smoke_resources import run_guarded
AUTH=ROOT/'data/manifests/p1_v4_causalarena_tranche50_incremental38_sleep_resume_authorization.json';FAILED='20AB639500B8B812987998A9E11E510A7600165CF17151EC3F2B72EE6CD08247'
def replacement_paths(cfg,rid):
 root=ROOT/cfg['outputs']['runtime_root'];return {k:root/f'replacement_{k}'/f'{rid}.json' for k in ('attempts','worker','resources','errors')}
def run(cfg,job,mask,replacement=False):
 normal=runner.paths(cfg,job['run_id'])
 if normal['normalized'].exists():return
 ps=replacement_paths(cfg,job['run_id']) if replacement else normal
 if any(ps[k].exists() for k in ('attempts','worker','errors')):raise RuntimeError('Prior successor attempt exists')
 base.write_once(ps['attempts'],base.canonical({'run_id':job['run_id'],'status':'AUTHORIZED_REPLACEMENT' if replacement else 'AUTHORIZED_RESUME_ATTEMPT'}))
 cmd=[cfg['environment']['python_executable'],str(ROOT/'scripts/causalarena_tranche50_incremental38_fit_worker.py'),'--authorization',str(AUTH),'--run-id',job['run_id'],'--output',str(ps['worker'])]
 if mask:cmd+=['--allowed-mask',str(mask)]
 try:
  x=run_guarded(cmd,timeout_seconds=cfg['resources']['worker_timeout_seconds'],job_memory_bytes=cfg['resources']['worker_job_memory_mib']*1024**2,minimum_free_bytes=cfg['resources']['minimum_free_physical_memory_mib_before_each_fit']*1024**2)
  rec={'run_id':job['run_id'],'returncode':x.returncode,'wall_seconds':x.wall_seconds,'peak_job_memory_bytes':x.peak_job_memory_bytes,'available_memory_before_bytes':x.available_memory_before_bytes,'stdout_sha256':base.sha(x.stdout),'stderr_sha256':base.sha(x.stderr),'stdout_tail':x.stdout[-2000:].decode(errors='replace'),'stderr_tail':x.stderr[-2000:].decode(errors='replace')};base.write_once(ps['resources'],base.canonical(rec))
  if x.returncode:raise RuntimeError(f'Worker exit {x.returncode}')
  runner.finalize(cfg,job,ps['worker'],ps['resources'])
 except Exception as e:base.write_once(ps['errors'],base.canonical({'run_id':job['run_id'],'error_type':type(e).__name__,'error':str(e)}));raise
def main():
 cfg=runner.load();plan,_=runner.verify(cfg);auth=json.loads(AUTH.read_text());missing=[j['run_id'] for j in plan['jobs'] if not runner.paths(cfg,j['run_id'])['normalized'].exists()]
 if auth['authorized_execution_identities']!=missing or auth['failed_run_id']!=FAILED:raise RuntimeError('Resume authorization/current cache mismatch')
 groups={}
 for j in plan['jobs']:groups.setdefault(j['source_identity'],[]).append(j)
 for identity,jobs in groups.items():
  for j in jobs:
   if not j['algorithm'].startswith('Constrained-'):run(cfg,j,None,j['run_id']==FAILED)
  mask=ROOT/cfg['outputs']['runtime_root']/'aggregates'/f'{identity}.json'
  if not mask.exists():base.write_once(mask,base.canonical(base.aggregate_scene(cfg,jobs)))
  agg=json.loads(mask.read_text());
  if not agg['status'].startswith('VALID_'):raise RuntimeError('Ensemble fail closed')
  for j in jobs:
   if j['algorithm'].startswith('Constrained-'):run(cfg,j,mask,False)
 print('{"status":"RESUME_RETURNED"}')
if __name__=='__main__':main()
