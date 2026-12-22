"""Hash-pinned live entry point. Default verifies only; no provider on preflight."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'src')]
import freeze_p1_v4_semantic_stress_request_budget as freeze
from check_p1_v4_semantic_stress_provider_adapter_offline import build as check_adapter
from run_p1_v4_semantic_stress_provider_preflight import key
from semantic_stress_annotation_tools import load_corpus
from fourgraph import semantic_stress_dispatch as d
from fourgraph.semantic_stress_provider_adapter import ProviderAdapter

PREFIX='data/manifests/p1_v4_semantic_stress_study_'
AUTH=ROOT/(PREFIX+'live_authorization.json')
WINDOW='2026-11-20'
LEDGER='results/raw/p1_v4_semantic_stress_study/dispatch.sqlite3'

def read(path):
    return (ROOT/path).read_bytes()

def load_scope():
    adapter_path=PREFIX+'provider_adapter_offline_audit.json'
    prior=json.loads(read(adapter_path))
    if check_adapter()!=prior or prior['status']!='PASS_PROVIDER_ADAPTER_OFFLINE_LIVE_LOCKED':
        raise ValueError('offline adapter checkpoint drift')
    p=PREFIX+'exact_requests.jsonl'
    rows=[json.loads(s) for s in read(p).splitlines()]
    cfg=json.loads(read(freeze.CFG))
    schema_path='schemas/p1_v4_semantic_stress_dev_response.schema.json'
    tasks=load_corpus(ROOT/(freeze.BASE+'corpus_manifest_FINAL.json'))
    requests=freeze.planned_requests(list(tasks.values()),json.loads(read(schema_path)))
    bodies={r['logical_id']:freeze.body(r['request'],cfg['request_policy']) for r in requests}
    if len(rows)!=len(bodies) or any(freeze.digest(bodies[r['logical_id']])!=r['provider_body_hash'] for r in rows):
        raise ValueError('provider body hash drift')
    pins={path:freeze.sha(read(path)) for path in (
        adapter_path,p,PREFIX+'budget_freeze_audit.json','scripts/run_p1_v4_semantic_stress_study.py',
        'data/manifests/p1_v4_semantic_stress_provider_preflight_audit.json')}
    return rows,bodies,pins

def authorization(rows,pins):
    return {'status':'AUTHORIZED_EXACT_STUDY_SCOPE_NOT_DISPATCHED',
            'consent_basis':'User granted separate live authorization, then confirmed Project Limits safe',
            'budget_attestation':'User reconfirmation; numerical last report USD 0.00 / 18.00 enforced; not queried again',
            'exact_logical_ids':[r['logical_id'] for r in rows],'pinned_sha256':pins,
            'permitted_window':WINDOW,'timezone':'Asia/Ho_Chi_Minh','ledger_path':LEDGER,
            'daily_total_tokens':d.DAILY,'cumulative_budget_nano_usd':d.CEILING_NANOUSD,
            'concurrency':1,'automatic_retries':0,'execution_requires_separate_command':True,
            'preflight_usage_counted_conservatively_in_this_window':True,
            'new_api_calls_during_checkpoint':0,'gold_read':0}

def require_auth(expected,now):
    if not AUTH.is_file() or json.loads(AUTH.read_bytes())!=expected:
        raise d.Blocked('authorization missing or scope drift')
    if d.window(now)!=expected['permitted_window']:
        raise d.Blocked('live authorization window expired or not yet open')

def charge_preflight(ledger):
    """Import the prior provider usage into the same caps, conservatively."""
    old=json.loads(read('data/manifests/p1_v4_semantic_stress_provider_preflight_audit.json'))
    if old['status']!='PASS_PROVIDER_PREFLIGHT':
        raise d.Blocked('historical preflight not passed')
    row={'logical_id':'SYNTHETIC_PREFLIGHT_ONLY/P1','request_hash':old['request_hash']}
    day_start=datetime.fromisoformat(WINDOW+'T00:00:00+00:00')
    if ledger.reserve(row,day_start,WINDOW) is None:
        ledger.settle(row, {'request_id':old['request_id'],'status':'completed','response':None,
            'usage':{k:old[k] for k in ('input_tokens','output_tokens','total_tokens','reasoning_tokens')}})

def execute(rows,bodies,auth,clock):
    require_auth(auth,clock())
    import openai, jiter
    if (Path(sys.executable).resolve()!=Path(r'D:\Coding\Anaconda\envs\cau\python.exe').resolve()
        or sys.version.split()[0]!='3.10.21' or openai.__version__!='3.6.0' or jiter.__version__!='0.16.0'):
        raise d.Blocked('canonical cau runtime drift')
    path=ROOT/LEDGER
    path.parent.mkdir(parents=True,exist_ok=True)
    ledger=d.Ledger(path,auth['pinned_sha256'][PREFIX+'exact_requests.jsonl'],auth['cumulative_budget_nano_usd'])
    try:
        charge_preflight(ledger)
        client=openai.OpenAI(api_key=key(),base_url='https://api.openai.com/v1',max_retries=0,timeout=60)
        adapter=ProviderAdapter(client,bodies)
        return d.dispatch_slice(ledger,rows,auth['exact_logical_ids'],WINDOW,clock,adapter)
    finally:
        ledger.close()

def main():
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--freeze-authorization',action='store_true')
    group.add_argument('--execute',action='store_true')
    args=parser.parse_args()
    rows,bodies,pins=load_scope()
    now=lambda:datetime.now(timezone.utc)
    auth=authorization(rows,pins)
    if args.freeze_authorization:
        if d.window(now())!=WINDOW:
            raise d.Blocked('authorization window is not current')
        body=(json.dumps(auth,sort_keys=True,indent=2)+'\n').encode()
        if AUTH.exists():
            if AUTH.read_bytes()!=body:
                raise d.Blocked('write-once authorization drift')
        else:
            with AUTH.open('xb') as out:out.write(body)
    if args.execute:
        result=execute(rows,bodies,auth,now)
        print(json.dumps({'completed_or_reused':len(result)}))
    else:
        if AUTH.exists():
            require_auth(auth,now())
        print(json.dumps({'planned_ids':len(rows),'window':WINDOW,'authorization_present':AUTH.exists(),
                          'api_calls':0,'ledger_created_by_this_command':False},indent=2))

if __name__=='__main__':
    main()
