"""Offline request planning, response replay and paired text-support scoring."""
from collections import Counter
import hashlib
import json
import math
import random
from . import semantic_stress_dev_contract as v1
from .semantic_stress_tooling import index_unique, tier1, validate_task

GRID=((.45,.05),(.55,.10),(.65,.15),(.80,.20))
METHODS=('historical_template','general_rule','small_nb','mini_p1','mini_six')
CONTRASTS=(('mini_p1','general_rule'),('mini_p1','small_nb'),('mini_six','mini_p1'))
BOOTSTRAP_SEED=2026111601

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

def small(task, threshold):
    counts=v1.fit_small()
    vocab=set().union(*counts.values())
    denom={k:sum(c.values())+len(vocab) for k,c in counts.items()}
    proposed=[]
    for s in task['sentences']:
        masked=v1.mask(s['text'],task['requested_pair'])
        # Local safeguards apply to the small comparator itself, not Tier-2.
        if v1.VETO.search(masked):
            continue
        tokens=v1.features(masked)
        if not {'A','B'}.issubset(tokens):
            continue
        ll={k:sum(math.log((c[t]+1)/denom[k]) for t in tokens if t in vocab) for k,c in counts.items()}
        weights={k:math.exp(v-max(ll.values())) for k,v in ll.items()}
        first,second,*_=sorted(weights,key=lambda k:(-weights[k],k))
        norm=sum(weights.values())
        if first!='NONE' and weights[first]/norm>=threshold[0] and (weights[first]-weights[second])/norm>=threshold[1]:
            proposed.append((first,s['sentence_id']))
    if v1.disputed(task) or len({d for d,_ in proposed})>1:
        return v1.response(task,'PROCESSING_UNCERTAIN',ids=[s['sentence_id'] for s in task['sentences'][:3]])
    if proposed:
        return v1.response(task,'DIRECTED',proposed[0][0],[proposed[0][1]])
    return v1.response(task)

def planned_requests(tasks, schema):
    out=[]
    for key,t in sorted(index_unique(tasks,'input_id').items()):
        validate_task(t)
        for p in v1.PROMPT_IDS:
            request={'model':'gpt-5.4-mini-2026-03-17','reasoning_effort':'medium',
                     'prompt':v1.render(t,p),'schema':schema}
            out.append({'logical_id':key+'/'+p,'input_id':key,'prompt_id':p,
                        'request_hash':digest(request),'request':request})
    return out

def replay(tasks, schema, cache, threshold):
    plan=planned_requests(tasks,schema)
    stored=index_unique(cache,'logical_id')
    if set(stored)!={r['logical_id'] for r in plan}:
        raise ValueError('BLOCKED missing/unexpected requests; no imputed abstentions')
    votes={}
    for r in plan:
        got=stored[r['logical_id']]
        if got.get('request_hash')!=r['request_hash'] or 'response' not in got or got.get('status')!='completed':
            raise ValueError('BLOCKED request drift or transport failure')
        votes.setdefault(r['input_id'],{})[r['prompt_id']]=got['response']
    rows=[]
    for t in sorted(tasks,key=lambda r:r['input_id']):
        key=t['input_id'];p=votes[key];agg=v1.aggregate(t,p)
        candidates=(v1.template_baseline(t),v1.rule_baseline(t),small(t,threshold),p['P1'],agg['candidate'])
        for name,r in zip(METHODS,candidates):
            checked=tier1(r,t) if r is not None else (
                {'pass':False,'reason':'SCHEMA'} if name=='mini_p1' else {'pass':True})
            gate=v1.verify_tier2(t,r) if r is not None else 'NOT_APPLICABLE'
            rows.append({'input_id':key,'text_sha256':t['text_sha256'],'method':name,'raw_response':r,
                         'agreement':agg['agreement'] if name=='mini_six' else None,
                         'prompt_tier1_invalid_count':sum(not tier1(v,t)['pass'] for v in p.values()) if name=='mini_six' else None,
                         'tier1_valid':checked['pass'],'direction_pre':checked.get('direction'),
                         'tier2_reason':gate,'direction_post':checked.get('direction') if gate=='ACCEPT_CITED_SUPPORT' else None})
    return rows

def counts_metric(counts):
    n,p,c,s=counts
    return {'precision':c/p if p else None,'coverage':p/n if n else None,
            'abstention':1-p/n if n else None,'supported_recall':c/s if s else None,
            'unsupported_direction_rate':(p-c)/n if n else None}

def score(predictions, labels, repetitions=10000):
    """Separate scorer. Cluster both renderings by scenario; primary contrasts pre-Tier-2."""
    if repetitions<1:raise ValueError('positive bootstrap repetitions required')
    truth=index_unique(labels,'input_id')
    pred={(r['input_id'],r['method']):r for r in predictions}
    if not truth or len(pred)!=len(predictions) or set(pred)!={(i,m) for i in truth for m in METHODS}:
        raise ValueError('BLOCKED missing/extra prediction-method rows')
    clusters=sorted({i.rsplit('/',1)[0] for i in truth})
    if any({i.rsplit('/',1)[1] for i in truth if i.rsplit('/',1)[0]==cluster} != {'neutral_aliases','meaningful_names'} for cluster in clusters):
        raise ValueError('BLOCKED missing matched rendering')
    counts={(m,stage):{g:[0,0,0,0] for g in clusters} for m in METHODS for stage in ('pre','post')}
    for (i,m),r in pred.items():
        label=truth[i]; gold=label['direction']
        if r['text_sha256']!=label['text_sha256'] or gold not in (
                'A_TO_B','B_TO_A','NO_SUPPORTED_DIRECT_DIRECTION','CONFLICT','UNRESOLVED_ANNOTATION'):
            raise ValueError('gold identity/hash drift')
        if gold=='UNRESOLVED_ANNOTATION':continue
        for stage in ('pre','post'):
            d=r['direction_'+stage]
            if d not in (None,'A_TO_B','B_TO_A'):raise ValueError('invalid published direction')
            v=counts[m,stage][i.rsplit('/',1)[0]]
            for j,x in enumerate((1,d is not None,d==gold,gold in ('A_TO_B','B_TO_A'))):v[j]+=x
    def pooled(per,weights):
        return [sum(weights[g]*per[g][j] for g in weights) for j in range(4)]
    full=dict.fromkeys(clusters,1)
    overall={k:pooled(v,full) for k,v in counts.items()}
    metrics={m+'/'+s:{'eligible':v[0],'published':v[1],'correct':v[2],'supported':v[3],**counts_metric(v)}
             for (m,s),v in overall.items()}
    rng=random.Random(BOOTSTRAP_SEED)
    draws={a+'-'+b:{metric:[] for metric in counts_metric((1,1,1,1))} for a,b in CONTRASTS}
    for _ in range(repetitions):
        weights=Counter(rng.choices(clusters,k=len(clusters)))
        values={m:counts_metric(pooled(counts[m,'pre'],weights)) for m in METHODS}
        for a,b in CONTRASTS:
            for metric,vals in draws[a+'-'+b].items():
                x,y=values[a][metric],values[b][metric]
                if x is not None and y is not None:vals.append(x-y)
    def q(xs,p):
        index=(len(xs)-1)*p
        a=math.floor(index);b=math.ceil(index)
        return xs[a]+(index-a)*(xs[b]-xs[a])
    intervals={}
    for contrast,fields in draws.items():
        a,b=contrast.split('-');intervals[contrast]={}
        for name,x in fields.items():
            x.sort();l=metrics[a+'/pre'][name];r=metrics[b+'/pre'][name]
            intervals[contrast][name]={'point_difference':l-r if l is not None and r is not None else None,
                'defined':len(x),'pointwise_95':[q(x,.025),q(x,.975)] if x else None,
                'bonferroni_3':[q(x,.05/6),q(x,1-.05/6)] if x else None}
    return {'metrics':metrics,'primary_pre_tier2_contrasts':intervals,'paired_clusters':len(clusters),
            'quarantined':sum(r['direction']=='UNRESOLVED_ANNOTATION' for r in labels),
            'bootstrap_repetitions':repetitions,'bootstrap_seed':BOOTSTRAP_SEED}
