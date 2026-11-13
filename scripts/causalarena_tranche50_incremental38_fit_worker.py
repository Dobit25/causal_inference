from __future__ import annotations
import argparse,json,sys
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'src')]
import run_p1_v4_causalarena_tranche12 as base
from causalarena_tranche12_fit_worker import run_one
CFG=ROOT/'configs/p1_v4_causalarena_tranche50_incremental38_runner.yaml'
def main():
 p=argparse.ArgumentParser();p.add_argument('--run-id',required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--allowed-mask',type=Path);p.add_argument('--authorization',type=Path);a=p.parse_args()
 cfg=yaml.safe_load(CFG.read_text());planp=ROOT/cfg['execution_plan']['path'];authp=a.authorization or ROOT/cfg['outputs']['authorization']
 if base.file_sha(planp)!=cfg['execution_plan']['sha256']:raise ValueError('Frozen plan drift')
 plan=json.loads(planp.read_text());grant=json.loads(authp.read_text())
 if grant.get('status') not in {'AUTHORIZED_INCREMENTAL38_STATISTICAL_EXECUTION','AUTHORIZED_INCREMENTAL38_SLEEP_INCIDENT_RESUME','AUTHORIZED_INCREMENTAL38_LOW_RAM_INCIDENT_RESUME','AUTHORIZED_INCREMENTAL38_SECOND_LOW_RAM_INCIDENT_RESUME'} or grant.get('plan_sha256')!=base.file_sha(planp) or a.run_id not in grant.get('authorized_execution_identities',[]):raise ValueError('Authorization mismatch')
 jobs=[j for j in plan['jobs'] if j['run_id']==a.run_id]
 if len(jobs)!=1:raise ValueError('Unknown or duplicate run ID')
 job=jobs[0];allowed=None
 if job['algorithm'].startswith('Constrained-'):
  if not a.allowed_mask:raise ValueError('Constrained fit requires mask')
  mask=json.loads(a.allowed_mask.read_text());
  if mask['source_identity']!=job['source_identity'] or not mask['status'].startswith('VALID_'):raise ValueError('Invalid ensemble mask')
  allowed={tuple(x) for x in mask['allowed_edges']}
 elif a.allowed_mask:raise ValueError('Unexpected mask')
 manifest=yaml.safe_load((ROOT/cfg['algorithm_manifest']['path']).read_text());result=run_one(job,cfg,manifest,allowed)
 a.output.parent.mkdir(parents=True,exist_ok=True)
 if a.output.exists():raise ValueError('Worker output already exists')
 a.output.write_bytes(base.canonical(result))
if __name__=='__main__':main()

