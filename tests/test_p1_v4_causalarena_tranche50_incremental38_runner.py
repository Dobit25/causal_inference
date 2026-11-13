import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def test_plan_and_authorization():
 p=json.loads((ROOT/'data/manifests/p1_v4_causalarena_tranche50_incremental38_execution_plan.json').read_text())
 a=json.loads((ROOT/'data/manifests/p1_v4_causalarena_tranche50_incremental38_live_authorization.json').read_text())
 assert len(p['jobs'])==7828 and len({x['run_id'] for x in p['jobs']})==7828
 assert a['authorized_execution_identities']==[x['run_id'] for x in p['jobs']]
def test_fail_closed_policy():
 a=json.loads((ROOT/'data/manifests/p1_v4_causalarena_tranche50_incremental38_runner_readiness_audit.json').read_text())
 assert a['status'].startswith('PASS_') and a['concurrency']==1 and a['actual_fits']==0
 assert a['resource_limits']['no_automatic_retry'] is True and a['full250_authorized'] is False
