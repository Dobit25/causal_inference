import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts')]
import resume_p1_v4_causalarena_tranche50_incremental38_after_sleep as prior
import run_p1_v4_causalarena_tranche50_incremental38 as runner
AUTH=ROOT/'data/manifests/p1_v4_causalarena_tranche50_incremental38_second_low_ram_resume_authorization.json';FAILED='050A46018C244268DB6894C8116E62CD028A111F9EBFE5ECF0FEF4A24E0F9E02'
def main():
 prior.AUTH=AUTH;prior.FAILED=FAILED
 cfg=runner.load();plan,_=runner.verify(cfg);auth=json.loads(AUTH.read_text());missing=[j['run_id'] for j in plan['jobs'] if not runner.paths(cfg,j['run_id'])['normalized'].exists()]
 if auth['authorized_execution_identities']!=missing or len(missing)!=668:raise RuntimeError('Authorization/cache mismatch')
 groups={}
 for j in plan['jobs']:groups.setdefault(j['source_identity'],[]).append(j)
 for identity,jobs in groups.items():
  for j in jobs:
   if not j['algorithm'].startswith('Constrained-'):prior.run(cfg,j,None,j['run_id']==FAILED)
  mask=ROOT/cfg['outputs']['runtime_root']/'aggregates'/f'{identity}.json'
  if not mask.exists():prior.base.write_once(mask,prior.base.canonical(prior.base.aggregate_scene(cfg,jobs)))
  if not json.loads(mask.read_text())['status'].startswith('VALID_'):raise RuntimeError('Ensemble fail closed')
  for j in jobs:
   if j['algorithm'].startswith('Constrained-'):prior.run(cfg,j,mask,j['run_id']==FAILED)
 print('{"status":"SECOND_LOW_RAM_RESUME_RETURNED"}')
if __name__=='__main__':main()
