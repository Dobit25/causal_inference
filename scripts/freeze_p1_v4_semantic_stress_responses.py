"""Freeze completed SQLite cache and replay without reading evaluation labels."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'src')]
import freeze_p1_v4_semantic_stress_request_budget as freeze
from semantic_stress_annotation_tools import load_corpus
from fourgraph import semantic_stress_dev_contract as c, semantic_stress_pair_v2 as v2
from fourgraph.semantic_stress_tooling import tier1

PREFIX='data/manifests/p1_v4_semantic_stress_study_'
def read(p):return (ROOT/p).read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
def pack(rows):return b''.join(freeze.enc(r) for r in rows)

def once(path, body):
    p=ROOT/path
    if p.exists():
        if p.read_bytes()!=body:raise ValueError('write-once drift: '+path)
    else:
        with p.open('xb') as f:f.write(body)

def audit_cache(plan, attempts, preflight):
    from collections import defaultdict
    by_id={r[0]:r for r in attempts}
    if len(by_id)!=len(attempts) or len({r['logical_id'] for r in plan})!=1440:
        raise ValueError('duplicate or wrong plan count')
    synthetic='SYNTHETIC_PREFLIGHT_ONLY/P1'
    if set(by_id)!={r['logical_id'] for r in plan}|{synthetic}:
        raise ValueError('missing or extra ledger identities')
    cache=[];usage=Counter();requests=set();windows=defaultdict(int)
    for identity, expected in [(r['logical_id'],r['request_hash']) for r in plan]+[(synthetic,preflight['request_hash'])]:
        _,hash_,day,stamp,state,tokens,nano,raw_cache=by_id[identity]
        if state!='settled' or hash_!=expected:
            raise ValueError('unsettled or hash drift: '+identity)
        r=json.loads(raw_cache);u=r['usage']
        if (r['logical_id'],r['request_hash'],r['status'])!=(identity,expected,'completed'):
            raise ValueError('receipt identity drift')
        if not r['request_id'] or r['request_id'] in requests:raise ValueError('bad provider request ID')
        requests.add(r['request_id'])
        i,o,t=(u[k] for k in ('input_tokens','output_tokens','total_tokens'))
        rr=u.get('reasoning_tokens')
        if (any(type(x) is not int or x<0 for x in (i,o,t,nano)) or i>400000 or o>8192
            or i+o!=t or tokens!=t or nano!=i*750+o*4500 or r['billed_upper_nano_usd']!=nano
            or (rr is not None and (type(rr) is not int or not 0<=rr<=o))):
            raise ValueError('provider ledger usage drift')
        windows[day]+=t
        if identity==synthetic:
            if r['request_id']!=preflight['request_id'] or any(u[k]!=preflight[k] for k in u):
                raise ValueError('preflight mismatch')
            continue
        if r['model']!='gpt-5.4-mini-2026-03-17':raise ValueError('model drift')
        try:decoded=json.loads(r['raw_text'])
        except ValueError:decoded=None
        if decoded!=r['response']:raise ValueError('stored parse differs from raw')
        cache.append({**r,'raw_text_sha256':sha(r['raw_text'].encode()),
                      'dispatch_window':day,'dispatched_at':stamp})
        usage.update(input_tokens=i,output_tokens=o,total_tokens=t,reasoning_tokens=rr or 0,
                     reasoning_usage_missing=int(rr is None),nominal_nano_usd=nano)
    if any(t>2500000 for t in windows.values()) or usage['nominal_nano_usd']+by_id[synthetic][6]>18*10**9:
        raise ValueError('ledger exceeds frozen budget')
    return cache,dict(usage),dict(windows)

def main():
    budget=json.loads(read(PREFIX+'budget_freeze_audit.json'))
    auth=json.loads(read(PREFIX+'live_authorization.json'))
    ready=json.loads(read(PREFIX.replace('study_','')+'pair_v2_readiness.json'))
    for p,h in auth['pinned_sha256'].items():
        if sha(read(p))!=h:raise ValueError('authorization pin drift: '+p)
    for p,h in ready['dependencies_sha256'].items():
        if sha(read(p))!=h:raise ValueError('replay implementation drift: '+p)
    plan_bytes=read(PREFIX+'exact_requests.jsonl')
    plan=[json.loads(line) for line in plan_bytes.splitlines()]
    if sha(plan_bytes)!=budget['request_plan_sha256'] or [r['logical_id'] for r in plan]!=auth['exact_logical_ids']:
        raise ValueError('plan drift')
    preflight=json.loads(read('data/manifests/p1_v4_semantic_stress_provider_preflight_audit.json'))
    with sqlite3.connect((ROOT/auth['ledger_path']).resolve().as_uri()+'?mode=ro',uri=True) as db:
        policy=db.execute('SELECT plan,budget FROM policy').fetchall()
        if policy!=[(sha(plan_bytes),auth['cumulative_budget_nano_usd'])]:raise ValueError('ledger policy drift')
        attempts=db.execute('SELECT id,request_hash,window,dispatched_at,state,tokens,nano,cache FROM attempts').fetchall()
    cache,usage,windows=audit_cache(plan,attempts,preflight)
    raw_path=PREFIX+'raw_response_freeze.jsonl'
    raw=pack(cache)
    once(raw_path,raw)
    cache=[json.loads(s) for s in read(raw_path).splitlines()]
    tasks=load_corpus(ROOT/(freeze.BASE+'corpus_manifest_FINAL.json'))
    schema=json.loads(read('schemas/p1_v4_semantic_stress_dev_response.schema.json'))
    threshold=ready['selected_threshold']
    votes=[]
    for row,p in zip(cache,plan,strict=True):
        task=tasks[p['input_id']]
        checked=tier1(row['response'],task)
        votes.append({'logical_id':p['logical_id'],'input_id':p['input_id'],'prompt_id':p['prompt_id'],
            'request_hash':row['request_hash'],'raw_text_sha256':row['raw_text_sha256'],
            'model_status':row['response'].get('status') if isinstance(row['response'],dict) else None,
            'tier1':checked,'tier2_reason':c.verify_tier2(task,row['response'])})
    replay=lambda: v2.replay(list(tasks.values()),schema,cache,threshold)
    predictions=replay()
    if pack(predictions)!=pack(replay()):raise ValueError('offline replay changed')
    if len(predictions)!=1200 or len(votes)!=1440:raise ValueError('output cardinality drift')
    six=[r for r in predictions if r['method']=='mini_six']
    p1=[r for r in predictions if r['method']=='mini_p1']
    if len(six)!=240 or len(p1)!=240:raise ValueError('missing group')
    sums={}
    for name,rows in (('mini_p1',p1),('mini_six',six)):
        sums[name]={'inputs':len(rows),'directions_before_tier2':sum(r['direction_pre'] is not None for r in rows),
                    'directions_after_tier2':sum(r['direction_post'] is not None for r in rows),
                    'tier2_reasons':dict(Counter(r['tier2_reason'] for r in rows))}
    files={raw_path:raw,PREFIX+'vote_replay.jsonl':pack(votes),PREFIX+'predictions_replay.jsonl':pack(predictions)}
    for p,b in files.items():once(p,b)
    summary={'status':'PASS_RESPONSE_FREEZE_AND_OFFLINE_REPLAY_GOLD_LOCKED','raw_responses':len(cache),
        'six_vote_groups':len(six),'prediction_rows_including_local_baselines':len(predictions),
        'tier1_valid_votes':sum(v['tier1']['pass'] for v in votes),
        'tier1_invalid_reasons':dict(Counter(v['tier1']['reason'] for v in votes if not v['tier1']['pass'])),
        'vote_tier2_reasons':dict(Counter(v['tier2_reason'] for v in votes)),
        'agreement':dict(Counter(r['agreement'] for r in six)),
        'policy_diagnostics_not_accuracy':sums,'study_usage':usage,'window_tokens_including_preflight':windows,
        'plan_sha256':sha(plan_bytes),'authorization_sha256':sha(read(PREFIX+'live_authorization.json')),
        'script_sha256':sha(Path(__file__).read_bytes()),'output_sha256':{p:sha(b) for p,b in files.items()},
        'api_calls_new':0,'gold_reads':0,'accuracy_computed':False,'byte_replay_pass':True}
    once(PREFIX+'response_freeze_replay_audit.json',freeze.enc(summary))
    print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
