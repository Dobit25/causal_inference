"""Pure annotation QA and fixture-only evaluation primitives; no provider or I/O."""
from __future__ import annotations
import csv
import hashlib
import io
import json
import re
from collections import Counter
from copy import deepcopy

def schema_check(value,schema):
    """Strict subset needed by the frozen annotation schema, not a general engine."""
    allowed={'$schema','title','type','additionalProperties','required','properties','pattern','enum','minLength','minimum','items','uniqueItems','const'}
    if set(schema)-allowed:raise ValueError('unsupported schema constraint')
    typ=schema.get('type')
    types={'object':dict,'array':list,'string':str,'integer':int}
    if typ is not None and (typ not in types or type(value) is not types[typ]):raise ValueError('schema type')
    if 'enum' in schema and value not in schema['enum']:raise ValueError('schema enum')
    if 'const' in schema and (type(value) is not type(schema['const']) or value!=schema['const']):raise ValueError('schema const')
    if 'minLength' in schema and len(value)<schema['minLength']:raise ValueError('schema length')
    if 'minimum' in schema and value<schema['minimum']:raise ValueError('schema minimum')
    if 'pattern' in schema and re.search(schema['pattern'],value) is None:raise ValueError('schema pattern')
    if typ=='object':
        if not set(schema.get('required',[])).issubset(value):raise ValueError('schema missing field')
        props=schema.get('properties',{})
        if schema.get('additionalProperties') is False and set(value)-set(props):raise ValueError('schema extra field')
        for k in set(value)&set(props):schema_check(value[k],props[k])
    if typ=='array':
        if schema.get('uniqueItems') and len({json.dumps(x,sort_keys=True) for x in value})!=len(value):raise ValueError('schema duplicate array item')
        for item in value:schema_check(item,schema.get('items',{}))

LABELS={'A_TO_B','B_TO_A','NO_SUPPORTED_DIRECT_DIRECTION','CONFLICT','UNRESOLVED_ANNOTATION'}

def digest(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest().upper()

def index_unique(rows,key):
    out={r[key]:r for r in rows}
    if len(out)!=len(rows):raise ValueError('duplicate '+key)
    return out

def validate_task(task):
    if digest(task['text'])!=task['text_sha256']:raise ValueError('text hash mismatch')
    index_unique(task['sentences'],'sentence_id')
    previous=-1
    for s in task['sentences']:
        a,b=s['start'],s['end']
        if type(a) is not int or type(b) is not int or not 0<=a<b<=len(task['text']) or a<previous:
            raise ValueError('invalid sentence offsets')
        if task['text'][a:b]!=s['text']:raise ValueError('sentence quote mismatch')
        previous=b
    p=task['requested_pair']
    if p['A']==p['B'] or not all(p[n] in task['text'] for n in ('A','B')):raise ValueError('invalid pair aliases')

def validate_annotation(row,task,schema,*,development=False):
    validate_task(task)
    schema=deepcopy(schema)
    if development:
        schema['properties']['input_id']['pattern']='^P1V4STDEV[0-9]{3}/fixture$'
    schema_check(row,schema)
    if row['input_id']!=task['input_id'] or row['text_sha256']!=task['text_sha256']:
        raise ValueError('annotation identity/hash mismatch')
    if row['annotator_id'] in task.get('author_ids',[]):raise ValueError('annotator is text author')
    sentences={s['sentence_id']:s for s in task['sentences']}
    ids=row['evidence_sentence_ids']
    if any(i not in sentences for i in ids):raise ValueError('unknown evidence sentence ID')
    if row['direction'] in ('A_TO_B','B_TO_A'):
        if row['directness']!='DIRECT' or row['epistemic_status']!='ASSERTED' or not ids or not row['evidence_spans']:
            raise ValueError('positive label lacks direct asserted evidence')
    for span in row['evidence_spans']:
        a,b=span['start'],span['end']
        if not 0<=a<b<=len(task['text']) or task['text'][a:b]!=span['quote']:
            raise ValueError('invalid evidence span/quote')
        if not any(sentences[i]['start']<=a<b<=sentences[i]['end'] for i in ids):
            raise ValueError('span outside cited sentences')
    if ids and not row['evidence_spans']:raise ValueError('cited evidence needs spans')
    if not row['rationale'].strip() or not row['annotator_id'].strip():raise ValueError('empty annotation metadata')
    return row

def import_csv(text,tasks,schema,*,development=False):
    """Return canonical annotation rows AND raw export SHA; never fill blanks."""
    parsed=list(csv.DictReader(io.StringIO(text)))
    if not parsed:raise ValueError('empty export')
    fields=set(schema['properties'])
    helper={'pair_A','pair_B','numbered_text'}
    rows=[]
    for r in parsed:
        if None in r or set(r)-fields-helper:raise ValueError('unknown CSV columns')
        if not fields.issubset(r) or any(r[k] is None for k in fields):raise ValueError('missing CSV columns')
        annotation={k:r[k] for k in fields}
        for k in ('evidence_sentence_ids','evidence_spans'):
            try:annotation[k]=json.loads(annotation[k])
            except (ValueError,TypeError) as e:raise ValueError('evidence field must be JSON array') from e
        if annotation['blind_attestation'].strip().lower()!='true':raise ValueError('blind attestation missing')
        annotation['blind_attestation']=True
        tid=annotation['input_id']
        if tid not in tasks:raise ValueError('unknown input ID')
        task=tasks[tid]
        for k,expected in (('pair_A',task['requested_pair']['A']),('pair_B',task['requested_pair']['B']),
                ('numbered_text','\n'.join('['+s['sentence_id']+'] '+s['text'] for s in task['sentences']))):
            if k in r and r[k]!=expected:raise ValueError('CSV helper text/pair drift')
        rows.append(validate_annotation(annotation,task,schema,development=development))
    indexed=index_unique(rows,'input_id')
    if set(indexed)!=set(tasks):raise ValueError('incomplete annotation export')
    if len({r['annotator_id'] for r in rows})!=1:raise ValueError('one annotator per export required')
    return {'raw_export_sha256':digest(text),'rows':sorted(rows,key=lambda r:r['input_id'])}

def agreement(left,right):
    a=index_unique(left,'input_id');b=index_unique(right,'input_id')
    if not a or set(a)!=set(b):raise ValueError('paired annotation scope mismatch')
    disagreements=[];n=len(a);exact=0;matches=0
    ca=Counter();cb=Counter();confusion=Counter()
    for key in sorted(a):
        x,y=a[key],b[key]
        if x['text_sha256']!=y['text_sha256']:raise ValueError('different text versions')
        if x['annotator_id']==y['annotator_id']:raise ValueError('annotators not independent identities')
        ca[x['direction']]+=1;cb[y['direction']]+=1;confusion[(x['direction'],y['direction'])]+=1
        matches+=x['direction']==y['direction']
        fields=('direction','directness','epistemic_status','evidence_sentence_ids','evidence_spans')
        unequal=[k for k in fields if x[k]!=y[k]]
        exact+=not unequal
        if unequal:disagreements.append({'input_id':key,'fields':unequal,'A':x,'B':y})
    po=matches/n;pe=sum(ca[k]*cb[k] for k in LABELS)/(n*n)
    return {'n':n,'direction_agreement':po,'exact_field_agreement':exact/n,
        'cohen_kappa':None if pe==1 else (po-pe)/(1-pe),'expected_agreement':pe,
        'kappa_undefined_reason':'constant_identical_marginals' if pe==1 else None,
        'confusion':{x+'|'+y:v for (x,y),v in sorted(confusion.items())},'disagreements':disagreements}

def adjudicate(left,right,decisions,tasks,schema,*,development=False):
    review=agreement(left,right);a=index_unique(left,'input_id');b=index_unique(right,'input_id')
    needed={r['input_id'] for r in review['disagreements']}
    ds=index_unique(decisions,'input_id')
    if set(ds)!=needed:raise ValueError('missing or extraneous adjudication decisions')
    final=[];trail=[]
    for key in sorted(a):
        if key not in ds:
            final.append({**a[key],'gold_origin':'two_human_agreement'});continue
        d=ds[key]
        if d['adjudicator_id'] in (a[key]['annotator_id'],b[key]['annotator_id']) or not d['rationale'].strip():
            raise ValueError('independent adjudicator/rationale required')
        chosen=d['final_annotation']
        if chosen['annotator_id']!=d['adjudicator_id']:raise ValueError('adjudicator identity mismatch')
        validate_annotation(chosen,tasks[key],schema,development=development)
        if chosen['input_id']!=key:raise ValueError('adjudicated input mismatch')
        final.append({**chosen,'gold_origin':'human_adjudication'})
        trail.append({'input_id':key,'A':a[key],'B':b[key],'decision':d})
    return {'gold':final,'audit_trail':trail,'pre_adjudication_agreement':review,
            'quarantined_input_ids':[r['input_id'] for r in final if r['direction']=='UNRESOLVED_ANNOTATION']}

def tier1(response,task):
    """Mechanical only. PASS is NOT evidence that a causal assertion is true."""
    validate_task(task)
    if not isinstance(response,dict) or set(response)!={'pair_id','status','cause','effect','evidence_sentence_ids'}:
        return {'pass':False,'reason':'SCHEMA'}
    p=task['requested_pair'];status=response['status'];ids=response['evidence_sentence_ids']
    if response['pair_id']!=p['pair_id'] or status not in ('DIRECTED','NO_DIRECT_DIRECTION_EVIDENCE','PROCESSING_UNCERTAIN'):
        return {'pass':False,'reason':'MAPPING_OR_STATUS'}
    if not isinstance(ids,list) or len(ids)>3 or any(not isinstance(i,str) for i in ids) or len(ids)!=len(set(ids)):
        return {'pass':False,'reason':'EVIDENCE_IDS'}
    index={s['sentence_id']:i for i,s in enumerate(task['sentences'])}
    if any(i not in index for i in ids) or ids!=sorted(ids,key=index.get):return {'pass':False,'reason':'EVIDENCE_IDS'}
    if status=='DIRECTED':
        a,b=response['cause'],response['effect']
        if not isinstance(a,str) or not isinstance(b,str) or a==b or {a,b}!={p['A'],p['B']} or not ids:
            return {'pass':False,'reason':'DIRECTION_MAPPING_OR_EVIDENCE'}
        direction='A_TO_B' if a==p['A'] else 'B_TO_A'
    else:
        if response['cause'] is not None or response['effect'] is not None or (not ids if status=='PROCESSING_UNCERTAIN' else bool(ids)):
            return {'pass':False,'reason':'ABSTENTION_FIELDS'}
        direction=None
    return {'pass':True,'direction':direction,'semantic_verified':False,'reason':None}

def score_fixture_predictions(predictions,gold,tasks,*,semantic_acceptance=None):
    """Evaluation skeleton; no evidence/gold available to the predictor."""
    pred=index_unique(predictions,'input_id');truth=index_unique(gold,'input_id')
    if set(pred)!=set(truth) or set(pred)!=set(tasks):raise ValueError('missing prediction is BLOCKED, not abstain')
    counts={'total':len(tasks),'eligible':0,'quarantined':0,'published':0,'correct':0,'gold_supported':0,'tier1_invalid':0}
    for key in sorted(tasks):
        t=truth[key]
        if t['direction']=='UNRESOLVED_ANNOTATION':counts['quarantined']+=1;continue
        counts['eligible']+=1;counts['gold_supported']+=t['direction'] in ('A_TO_B','B_TO_A')
        checked=tier1(pred[key]['response'],tasks[key])
        counts['tier1_invalid']+=not checked['pass']
        if semantic_acceptance is not None and key not in semantic_acceptance:raise ValueError('Tier2 outcome missing')
        if checked['pass'] and checked.get('direction') and (semantic_acceptance is None or semantic_acceptance[key] is True):
            counts['published']+=1;counts['correct']+=checked['direction']==t['direction']
    ratio=lambda a,b:a/b if b else None
    coverage=ratio(counts['published'],counts['eligible'])
    return {**counts,'precision':ratio(counts['correct'],counts['published']),'coverage':coverage,
        'abstention':None if coverage is None else 1-coverage,'supported_recall':ratio(counts['correct'],counts['gold_supported']),
        'unsupported_direction_rate':ratio(counts['published']-counts['correct'],counts['eligible']),
        'stage':'tier1_only_not_framework_semantic_certification' if semantic_acceptance is None else 'tier2_outcomes_supplied'}

def run_fixture_predictor(tasks,predictor):
    if any(not key.startswith('P1V4STDEV') for key in tasks):raise ValueError('evaluation execution locked')
    # Deliberately no gold/stratum argument. Baseline implementation is not supplied here.
    public_fields=('input_id','text','text_sha256','sentences','requested_pair')
    return [{'input_id':key,'response':predictor(deepcopy({k:tasks[key][k] for k in public_fields}))} for key in sorted(tasks)]
