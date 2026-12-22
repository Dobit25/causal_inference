"""Build input-only exact request plan and conservative budget; no network or gold."""
import hashlib
import json
import math
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from fourgraph.semantic_stress_pair_v2 import planned_requests, digest
from run_p1_v4_semantic_stress_provider_preflight import plan as synthetic_plan
from semantic_stress_annotation_tools import load_corpus

BASE='reports/annotation/semantic_stress_final_v1/'
MAN='data/manifests/'
CFG='configs/p1_v4_semantic_stress_study_budget.json'
PREFIX=MAN+'p1_v4_semantic_stress_study_'

def sha(b):return hashlib.sha256(b).hexdigest()
def enc(obj):return (json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()

def body(request,policy):
    return dict(model=request['model'],input=request['prompt'],reasoning={'effort':request['reasoning_effort']},
        max_output_tokens=policy['max_output_tokens'],truncation=policy['truncation'],
        service_tier=policy['service_tier'],store=policy['store'],
        text={'format':{'type':'json_schema','name':'p1_v4_semantic_stress_response','strict':True,'schema':request['schema']}})

def envelope_size(payload):
    # Canonical serialized bytes are a size measurement, NOT provider tokens.
    return len(enc(payload))

def build():
    sources={}
    def read(path):
        b=(ROOT/path).read_bytes();sources[path]=sha(b);return b
    cfg=json.loads(read(CFG));policy=cfg['request_policy']
    pre=json.loads(read(MAN+'p1_v4_semantic_stress_provider_preflight_audit.json'))
    auth=json.loads(read(MAN+'p1_v4_semantic_stress_provider_preflight_authorization.json'))
    _,synth,reconstructed=synthetic_plan()
    if pre['status']!='PASS_PROVIDER_PREFLIGHT' or pre['attempts']!=1 or pre['request_hash']!=synth['request_hash'] or auth!=reconstructed:
        raise ValueError('synthetic preflight drift')
    if any(policy[k]!=auth[k] for k in ('max_output_tokens','truncation','service_tier','store','automatic_retries')):
        raise ValueError('provider setting differs from preflight')
    if pre['input_tokens']+pre['output_tokens']!=pre['total_tokens']:
        raise ValueError('preflight usage mismatch')
    schema=json.loads(read('schemas/p1_v4_semantic_stress_dev_response.schema.json'))
    manifest=BASE+'corpus_manifest_FINAL.json'
    corpus=json.loads(read(manifest))
    read(BASE+'public_tasks_FINAL.jsonl')
    if sources[BASE+'public_tasks_FINAL.jsonl'].upper()!=corpus['tasks_sha256']:
        raise ValueError('public corpus hash drift')
    tasks=load_corpus(ROOT/manifest)
    if len(tasks)!=240 or len({i.rsplit('/',1)[0] for i in tasks})!=120:
        raise ValueError('scope drift')
    reference_bytes=envelope_size(body(synth['request'],policy))
    rows=[]
    for r in planned_requests(list(tasks.values()),schema):
        payload=body(r['request'],policy)
        size=envelope_size(payload)
        rows.append({k:r[k] for k in ('logical_id','input_id','prompt_id','request_hash')} | {
            'provider_body_hash':digest(payload),'input_text_sha256':tasks[r['input_id']]['text_sha256'],
            'prompt_utf8_bytes':len(payload['input'].encode()),'canonical_provider_body_utf8_bytes':size,
            'estimated_input_tokens':math.ceil(size*pre['input_tokens']/reference_bytes)})
    if len(rows)!=1440 or len({r['logical_id'] for r in rows})!=1440:
        raise ValueError('expected 1440 unique requests')
    read('scripts/freeze_p1_v4_semantic_stress_request_budget.py')
    read('scripts/run_p1_v4_semantic_stress_provider_preflight.py')
    read(MAN+'p1_v4_semantic_stress_pair_v2_readiness.json')
    for path,h in json.loads((ROOT/(MAN+'p1_v4_semantic_stress_pair_v2_readiness.json')).read_bytes())['dependencies_sha256'].items():
        if sha(read(path))!=h:raise ValueError('DEV dependency hash drift')
    def stats(values):
        v=sorted(values);n=len(v)
        return dict(min=v[0],p50=v[math.ceil(.50*n)-1],p95=v[math.ceil(.95*n)-1],max=v[-1],total=sum(v))
    inputs=stats([r['estimated_input_tokens'] for r in rows]);n=len(rows)
    rates=cfg['standard_rates_usd_per_million']
    def cost(i,o):
        return round((rates['uncached_input']*i+rates['output_including_reasoning']*o)/1e6,6)
    scenarios=[]
    for o in (pre['output_tokens'],512,1024,policy['max_output_tokens']):
        scenarios.append({'assumed_mean_output_tokens':o,'input_estimate':inputs['total'],
            'total_tokens_estimate':inputs['total']+n*o,'usd_estimate':cost(inputs['total'],n*o)})
    plan=b''.join(map(enc,rows))
    result={'status':'PASS_OFFLINE_REQUEST_AND_BUDGET_FREEZE_LIVE_LOCKED','logical_calls':n,
        'request_plan_sha256':sha(plan),'source_sha256':sources,'policy':cfg,
        'prompt_utf8_bytes':stats([r['prompt_utf8_bytes'] for r in rows]),
        'provider_body_utf8_bytes':stats([r['canonical_provider_body_utf8_bytes'] for r in rows]),
        'reference_body_bytes':reference_bytes,'preflight_usage':{k:pre[k] for k in ('input_tokens','output_tokens','total_tokens')},
        'estimate_method':'scale full serialized request bytes including schema against synthetic input usage; heuristic, not tokenizer or upper bound',
        'estimated_input_tokens':inputs,'cost_scenarios':scenarios,
        'preflight_nominal_cost_usd':cost(pre['input_tokens'],pre['output_tokens']),
        'full_run_guaranteed_under_budget':False,'gold_read':0,'new_api_calls':0}
    return plan,enc(result)

if __name__=='__main__':
    plan,audit=build()
    if (plan,audit)!=build():raise ValueError('nondeterministic artifact')
    for path,data in [(PREFIX+'exact_requests.jsonl',plan),(PREFIX+'budget_freeze_audit.json',audit)]:
        dest=ROOT/path
        if dest.exists():
            if dest.read_bytes()!=data:raise ValueError('write-once drift '+path)
        else:
            with dest.open('xb') as out:out.write(data)
    a=json.loads(audit)
    print(json.dumps({k:v for k,v in a.items() if k not in ('source_sha256','policy')},indent=2))
