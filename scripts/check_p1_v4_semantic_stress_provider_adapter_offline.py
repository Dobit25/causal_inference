"""Verify frozen bodies, mock the provider and retain a non-executable gate audit."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'src')]
import freeze_p1_v4_semantic_stress_request_budget as freeze
from semantic_stress_annotation_tools import load_corpus
from fourgraph import semantic_stress_dispatch as d
from fourgraph.semantic_stress_provider_adapter import ProviderAdapter

MAN='data/manifests/'
PREFIX=MAN+'p1_v4_semantic_stress_study_'
OUT=PREFIX+'provider_adapter_offline_audit.json'

def read(path):
    return (ROOT/path).read_bytes()

def sha(path):
    return hashlib.sha256(read(path)).hexdigest()

def build():
    frozen=read(PREFIX+'exact_requests.jsonl')
    budget=json.loads(read(PREFIX+'budget_freeze_audit.json'))
    prior=json.loads(read(PREFIX+'dispatch_offline_audit.json'))
    if prior['status']!='PASS_OFFLINE_DISPATCH_CONFORMANCE_LIVE_LOCKED':
        raise ValueError('prior conformance not passed')
    for dep,expected in prior['source_hashes'].items():
        if sha(dep)!=expected:raise ValueError('prior dispatch artifact drift: '+dep)
    regenerated,audit=freeze.build()
    if frozen!=regenerated or read(PREFIX+'budget_freeze_audit.json')!=audit:
        raise ValueError('frozen request or budget replay drift')
    tasks=load_corpus(ROOT/(freeze.BASE+'corpus_manifest_FINAL.json'))
    schema=json.loads(read('schemas/p1_v4_semantic_stress_dev_response.schema.json'))
    bodies={x['logical_id']:freeze.body(x['request'],budget['policy']['request_policy'])
            for x in freeze.planned_requests(list(tasks.values()),schema)}
    rows=[json.loads(x) for x in frozen.splitlines()]
    if len(bodies)!=len(rows) or any(freeze.digest(bodies[x['logical_id']])!=x['provider_body_hash'] for x in rows):
        raise ValueError('request body drift')
    # Adapter smoke uses synthetic bodies only; exact study bodies are checked above but never dispatched.
    _,synth,_=freeze.synthetic_plan()
    synthetic=freeze.body(synth['request'],budget['policy']['request_policy'])
    plan=[{'logical_id':f'OFFLINE_SYNTHETIC/{i}','request_hash':synth['request_hash'],
           'provider_body_hash':freeze.digest(synthetic)} for i in range(2)]
    ids=[r['logical_id'] for r in plan]
    sent=[]
    def stub(**kwargs):
        assert kwargs==synthetic
        sent.append(kwargs['model'])
        return NS(_request_id=f'mock-{len(sent)}',status='completed',model=kwargs['model'],
                  output_text='malformed response' if len(sent)==1 else '{}',
                  usage=NS(input_tokens=298,output_tokens=90,total_tokens=388,
                           output_tokens_details=NS(reasoning_tokens=40)))
    inception=datetime(2026,11,20,1,tzinfo=timezone.utc)
    day=d.window(inception)
    adapter=ProviderAdapter(NS(max_retries=0,responses=NS(create=stub)),dict.fromkeys(ids,synthetic))
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/'ledger.sqlite'
        ledger=d.Ledger(path,'synthetic')
        d.dispatch_slice(ledger,plan,ids[:1],day,lambda:inception,adapter)
        ledger.close()
        ledger=d.Ledger(path,'synthetic')
        receipts=d.dispatch_slice(ledger,plan,ids,day,lambda:inception,adapter)
        assert ledger.totals(day)==(776,1_257_000)
        ledger.close()
    assert len(sent)==2 and receipts[0]['response'] is None
    assert receipts[0]['raw_text']=='malformed response'
    files=[PREFIX+'exact_requests.jsonl',PREFIX+'budget_freeze_audit.json',
           PREFIX+'dispatch_offline_audit.json','src/fourgraph/semantic_stress_provider_adapter.py',
           'scripts/check_p1_v4_semantic_stress_provider_adapter_offline.py']
    return {'status':'PASS_PROVIDER_ADAPTER_OFFLINE_LIVE_LOCKED','exact_provider_bodies_verified':len(bodies),
            'mock_attempts':len(sent),'resume_cache_hits':1,'malformed_completed_response_preserved':True,
            'source_hashes':{p:sha(p) for p in files},'user_consent_for_separate_authorization_received':True,
            'live_authorization_created':False,'real_provider_client_created':False,'study_calls':0,'gold_read':0,
            'remaining_gates':['fresh available project balance and no conflicting concurrent spend',
                               'freeze live entry point with exact authorized slice/window and durable ledger path']}

if __name__=='__main__':
    audit=build()
    if audit!=build():raise ValueError('offline audit drift')
    data=(json.dumps(audit,indent=2,sort_keys=True)+'\n').encode()
    target=ROOT/OUT
    if target.exists():
        if target.read_bytes()!=data:raise ValueError('write-once drift')
    else:
        with target.open('xb') as out:out.write(data)
    print(data.decode())
