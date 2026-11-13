import json,sys
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts')]
import run_p1_v4_causalarena_tranche12 as base
CFG=ROOT/'configs/p1_v4_causalarena_tranche50_incremental38_sleep_incident_resume.yaml';RUNCFG=ROOT/'configs/p1_v4_causalarena_tranche50_incremental38_runner.yaml'
def main():
 c=yaml.safe_load(CFG.read_text());r=yaml.safe_load(RUNCFG.read_text());planp=ROOT/r['execution_plan']['path'];plan=json.loads(planp.read_text());rid=c['failed_run_id'];root=ROOT/r['outputs']['runtime_root']
 if base.file_sha(planp)!=c['plan_sha256']:raise RuntimeError('Plan hash drift')
 for k,h in c['incident_hashes'].items():
  if base.file_sha(root/k/f'{rid}.json')!=h:raise RuntimeError('Incident evidence drift')
 completed=len(list((root/'normalized').glob('*.json'))); assert completed==5100
 missing=[j['run_id'] for j in plan['jobs'] if not (root/'normalized'/f"{j['run_id']}.json").exists()];assert len(missing)==2728 and rid in missing
 disposition={'schema_version':'fourgraph.p1_v4_causalarena_tranche50_incremental38_sleep_incident_disposition.v1','status':'PASS_EXTERNAL_SLEEP_INCIDENT_DISPOSITIONED','failed_run_id':rid,'classification':c['classification'],'incident_hashes':c['incident_hashes'],'completed_cache':completed,'missing_identities':len(missing),'replacement_attempts_authorized':1,'old_worker_output_not_accepted':True,'reference_graph_reads':0,'semantic_api_calls':0}
 dp=ROOT/c['outputs']['disposition'];base.write_once(dp,base.canonical(disposition))
 auth={'schema_version':'fourgraph.p1_v4_causalarena_tranche50_incremental38_sleep_resume_authorization.v1','status':'AUTHORIZED_INCREMENTAL38_SLEEP_INCIDENT_RESUME','explicit_user_authorization':True,'plan_sha256':base.file_sha(planp),'disposition_sha256':base.file_sha(dp),'worker_sha256':base.file_sha(ROOT/'scripts/causalarena_tranche50_incremental38_fit_worker.py'),'failed_run_id':rid,'replacement_attempts':1,'cached_completed':5100,'authorized_execution_identities':missing,'no_automatic_retry':True,'stop_on_next_error':True}
 base.write_once(ROOT/c['outputs']['authorization'],base.canonical(auth));print(json.dumps({'status':disposition['status'],'cached':5100,'authorized_missing':2728,'authorization_sha256':base.file_sha(ROOT/c['outputs']['authorization'])},indent=2))
if __name__=='__main__':main()
