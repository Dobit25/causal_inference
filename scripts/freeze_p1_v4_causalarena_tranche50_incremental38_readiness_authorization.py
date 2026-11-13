import hashlib,json,sys
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'scripts')]
import run_p1_v4_causalarena_tranche12 as base
import run_p1_v4_causalarena_tranche50_incremental38 as runner
CFG=runner.CFG
def main():
 cfg=runner.load();plan,env=runner.verify(cfg);planp=ROOT/cfg['execution_plan']['path']
 if any((ROOT/cfg['outputs']['runtime_root']).glob('**/*.json')):raise RuntimeError('Runtime output exists before readiness freeze')
 deps={p:base.file_sha(ROOT/p) for p in ('scripts/run_p1_v4_causalarena_tranche50_incremental38.py','scripts/causalarena_tranche50_incremental38_fit_worker.py','scripts/causalarena_smoke_resources.py','scripts/causalarena_tranche12_fit_worker.py','scripts/adapters/tetrad_adapter.py','scripts/adapters/mmpc_adapter.py','src/fourgraph/causalarena_cpdag_validator.py','src/fourgraph/p1_v4_adaptive_ensemble.py')}
 audit={'schema_version':'fourgraph.p1_v4_causalarena_tranche50_incremental38_runner_readiness_audit.v1','status':'PASS_DRY_RUN_READY_FOR_AUTHORIZED_EXECUTION','plan_sha256':base.file_sha(planp),'config_sha256':base.file_sha(CFG),'planned_jobs':7828,'planned_files':38,'environment':env,'dependency_hashes':deps,'idempotency_policy':'normalized_output_skips_exact_run_id; partial attempt fails closed','concurrency':1,'resource_limits':cfg['resources'],'actual_fits':0,'reference_graph_reads':0,'semantic_api_calls':0,'full250_authorized':False}
 ap=ROOT/cfg['outputs']['readiness_audit'];base.write_once(ap,base.canonical(audit))
 auth={'schema_version':'fourgraph.p1_v4_causalarena_tranche50_incremental38_live_authorization.v1','status':'AUTHORIZED_INCREMENTAL38_STATISTICAL_EXECUTION','explicit_user_authorization':True,'plan_sha256':base.file_sha(planp),'readiness_audit_sha256':base.file_sha(ap),'maximum_planned_identities':7828,'authorized_execution_identities':[j['run_id'] for j in plan['jobs']],'concurrency':1,'no_automatic_retry':True,'reference_graph_access_authorized':False,'semantic_api_calls_authorized':False,'full250_authorized':False}
 base.write_once(ROOT/cfg['outputs']['authorization'],base.canonical(auth));print(json.dumps({'status':audit['status'],'plan_sha256':auth['plan_sha256'],'authorization_sha256':base.file_sha(ROOT/cfg['outputs']['authorization'])},indent=2))
if __name__=='__main__':main()

