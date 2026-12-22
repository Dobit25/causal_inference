"""Frozen DEV calibration and synthetic end-to-end conformance, no live I/O."""
import hashlib
import json
import re
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from fourgraph import semantic_stress_pair_v2 as p
from fourgraph import semantic_stress_dev_contract as v1
from fourgraph.semantic_stress_tooling import digest,tier1

# Purpose-built fictional examples, separate from v1 TRAIN and old fixtures.
CAL=(
 ('A triggers changes in B.','A_TO_B'),('A causes a shift in B.','A_TO_B'),
 ('A is driven directly by B.','B_TO_A'),('B determines the value of A.','B_TO_A'),
 ('A directly controls B during a trial.','A_TO_B'),('A was set by B during testing.','B_TO_A'),
 ('A and B were observed but the report does not link them.',None),
 ('A might trigger B.',None),('A and B are correlated.',None),
 ('A appears before B in the log.',None),('A drives C through which B changes.',None),
 ('Reports disagree about A and B. A causes B.',None),
)
CHECK=(
 ('B directly causes a change in A.','B_TO_A'),('B is driven by A during the trial.','A_TO_B'),
 ('A directly determines the cycle length B.','A_TO_B'),('A is controlled directly by B.','B_TO_A'),
 ('A produces a change in B during the test.','A_TO_B'),('B is the direct cause of the fluctuation in A.','B_TO_A'),
 ('A could control B in theory.',None),('B does not cause A.',None),
 ('A changes a mediator through which B changes.',None),('B and A rise together on Tuesdays.',None),
 ('A and B are recorded on different pages.',None),('Sources disagree. One says B determines A.',None),
)
SCHEMA='schemas/p1_v4_semantic_stress_dev_response.schema.json'
OUT='data/manifests/p1_v4_semantic_stress_pair_v2_readiness.json'
FIX='tests/fixtures/p1_v4_semantic_stress_pair_v2_DEV.json'

def fixtures(cases,split):
    tasks=[];labels=[]
    for i,(text,direction) in enumerate(cases):
        for variant,a,b in [('meaningful_names','dial','lamp'),('neutral_aliases','unit k','unit m')]:
            rendered=re.sub(r'\b[AB]\b',lambda m:a if m[0]=='A' else b,text)
            key=f'P1V4STDEV2{split}{i:02}/{variant}'
            spans=[];start=0
            for j,s in enumerate(re.split(r'(?<=\.) ',rendered),1):
                spans.append(dict(sentence_id=f'S{j:03}',text=s,start=start,end=start+len(s)))
                start+=len(s)+1
            h=digest(rendered)
            tasks.append(dict(input_id=key,text=rendered,text_sha256=h,sentences=spans,requested_pair={'pair_id':'pair_001','A':a,'B':b}))
            labels.append(dict(input_id=key,text_sha256=h,direction=direction or 'NO_SUPPORTED_DIRECT_DIRECTION'))
    return dict(tasks=tasks,labels=labels)

def diagnostic(dataset,threshold):
    gold={r['input_id']:r['direction'] for r in dataset['labels']}
    counts=dict(positive=0,negative=0,correct=0,wrong=0,negative_abstained=0)
    for task in dataset['tasks']:
        t=gold[task['input_id']]
        v=tier1(p.small(task,threshold),task)
        if not v['pass']:raise ValueError('small extractor emitted malformed output')
        d=v.get('direction')
        counts['positive']+=t in ('A_TO_B','B_TO_A')
        counts['negative']+=t=='NO_SUPPORTED_DIRECT_DIRECTION'
        counts['correct']+=d is not None and d==t
        counts['wrong']+=d is not None and d!=t
        counts['negative_abstained']+=d is None and t=='NO_SUPPORTED_DIRECT_DIRECTION'
    return counts

def build():
    dev={k:fixtures(cases,k) for k,cases in [('calibration',CAL),('check',CHECK)]}
    assert {x[0] for x in CAL}.isdisjoint(x[0] for x in CHECK)
    trials=[(threshold,diagnostic(dev['calibration'],threshold)) for threshold in p.GRID]
    viable=[(t,d) for t,d in trials if d['wrong']==0 and d['correct']>0]
    if not viable:raise ValueError('BLOCKED no nondegenerate calibration operating point')
    selected=max(viable,key=lambda r:(r[1]['correct'],r[0]))[0]
    check=diagnostic(dev['check'],selected)
    # DEV conformance gate, never claim population precision from these fixtures.
    passes=check['correct']>=4 and check['negative_abstained']>=10 and check['wrong']<=2
    tasks=dev['check']['tasks'];schema=json.loads((ROOT/SCHEMA).read_bytes())
    plan=p.planned_requests(tasks,schema)
    task_by={x['input_id']:x for x in tasks}
    # Smoke cache is a fixed rule stub, not a Mini prediction or a metric result.
    cache=[{**{k:r[k] for k in ('logical_id','request_hash')},'status':'completed',
            'response':v1.rule_baseline(task_by[r['input_id']])} for r in plan]
    predictions=p.replay(tasks,schema,cache,selected)
    smoke=p.score(predictions,dev['check']['labels'])
    assert len(plan)==144 and len(predictions)==120 and smoke['paired_clusters']==12
    paths=['configs/p1_v4_semantic_stress_dev_readiness.yaml',SCHEMA,
           'scripts/check_p1_v4_semantic_stress_pair_v2.py','src/fourgraph/semantic_stress_pair_v2.py',
           'src/fourgraph/semantic_stress_dev_contract.py','src/fourgraph/semantic_stress_tooling.py',
           'src/fourgraph/p1_stories.py','tests/test_p1_v4_semantic_stress_pair_v2.py']
    fixture_bytes=encode(dev)
    audit={'status':'PASS_DEV_PAIR_READINESS' if passes else 'BLOCKED_DEV_SMALL_EXTRACTOR_GATE',
           'fixture_hash':hashlib.sha256(fixture_bytes).hexdigest(),'calibration_grid':trials,
           'selected_threshold':selected,'separate_check':check,'requests_rendered':len(plan),
           'replay_rows':len(predictions),'paired_clusters':smoke['paired_clusters'],
           'score_smoke_digest':p.digest(smoke),'score_smoke_not_model_performance':True,
           'dependencies_sha256':{path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest() for path in paths},
           'evaluation_inputs_read':0,'evaluation_gold_read':0,'provider_preflight_run':False,'api_calls':0,'live_authorized':False}
    return fixture_bytes,audit

def encode(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
if __name__=='__main__':
    f,a=build()
    if (f,a)!=build():raise ValueError('rebuild drift')
    for path,body in ((FIX,f),(OUT,encode(a))):
        target=ROOT/path
        if target.exists():
            if target.read_bytes()!=body:raise ValueError('write-once conflict')
        else:
            with target.open('xb') as out:out.write(body)
    print(encode({k:v for k,v in a.items() if k!='dependencies_sha256'}).decode())
