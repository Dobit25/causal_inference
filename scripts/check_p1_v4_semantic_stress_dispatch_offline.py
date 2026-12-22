"""Rehearse exact request identities with a disposable ledger and fake transport."""
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from fourgraph import semantic_stress_dispatch as d

CFG='configs/p1_v4_semantic_stress_study_budget.json'
PREFIX='data/manifests/p1_v4_semantic_stress_study_'
PLAN=PREFIX+'exact_requests.jsonl'
BUDGET=PREFIX+'budget_freeze_audit.json'
OUT=PREFIX+'dispatch_offline_audit.json'

def sha(body):
    return hashlib.sha256(body).hexdigest()

def build():
    plan_body=(ROOT/PLAN).read_bytes()
    budget=json.loads((ROOT/BUDGET).read_bytes())
    cfg=json.loads((ROOT/CFG).read_bytes())
    if budget['status']!='PASS_OFFLINE_REQUEST_AND_BUDGET_FREEZE_LIVE_LOCKED' or cfg!=budget['policy']:
        raise ValueError('budget policy drift')
    if sha(plan_body)!=budget['request_plan_sha256'] or cfg['live_authorized']:
        raise ValueError('request plan drift or wrong checkpoint')
    if (cfg['daily_total_tokens']!=d.DAILY or cfg['user_attestation']['project_limit_usd']*10**9!=d.CEILING_NANOUSD
        or cfg['provider_context_window_tokens']+cfg['request_policy']['max_output_tokens']!=d.RESERVED_TOKENS
        or cfg['reset_local']!='07:00' or cfg['timezone']!='Asia/Ho_Chi_Minh'
        or cfg['request_policy']['concurrency']!=1 or cfg['request_policy']['automatic_retries']!=0):
        raise ValueError('ledger constants drift from frozen budget')
    rows=[json.loads(x) for x in plan_body.splitlines()]
    ids=[r['logical_id'] for r in rows]
    if len(ids)!=1440 or len(set(ids))!=1440:
        raise ValueError('exact identity count drift')
    now=datetime(2026,11,20,1,tzinfo=timezone.utc)
    day=d.window(now)
    sent=[]
    def fake(row):
        sent.append(row['logical_id'])
        return {'request_id':'offline:'+row['logical_id'],'status':'completed','response':None,
                'usage':{'input_tokens':298,'output_tokens':90,'total_tokens':388,'reasoning_tokens':40}}
    with TemporaryDirectory() as tmp:
        file=Path(tmp)/'fixture_dispatch.sqlite3'
        ledger=d.Ledger(file,sha(plan_body))
        d.dispatch_slice(ledger,rows,ids[:720],day,lambda:now,fake)
        ledger.close()
        ledger=d.Ledger(file,sha(plan_body))
        all_results=d.dispatch_slice(ledger,rows,ids,day,lambda:now,fake)
        totals=ledger.totals(day)
        ledger.close()
    if sent!=ids or len(all_results)!=1440 or totals!=(1440*388,1440*628500):
        raise ValueError('resume or reconciliation failed')
    sources=[PLAN,BUDGET,CFG,'scripts/check_p1_v4_semantic_stress_dispatch_offline.py',
             'src/fourgraph/semantic_stress_dispatch.py','tests/test_p1_v4_semantic_stress_dispatch.py']
    return {'status':'PASS_OFFLINE_DISPATCH_CONFORMANCE_LIVE_LOCKED',
            'planned_requests':1440,'simulated_dispatches':len(sent),'cache_hits_after_restart':720,
            'duplicated_dispatches':0,'simulated_tokens':totals[0],'simulated_nano_usd':totals[1],
            'source_hashes':{p:sha((ROOT/p).read_bytes()) for p in sources},
            'provider_adapter_wired':False,'live_authorization_created':False,
            'new_api_calls':0,'study_predictions':0,'gold_read':0}

if __name__=='__main__':
    audit=build()
    if audit!=build():
        raise ValueError('offline replay drift')
    body=(json.dumps(audit,sort_keys=True,indent=2)+'\n').encode()
    target=ROOT/OUT
    if target.exists():
        if target.read_bytes()!=body:
            raise ValueError('write-once drift')
    else:
        with target.open('xb') as f:
            f.write(body)
    print(body.decode())
