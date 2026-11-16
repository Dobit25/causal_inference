import copy
import csv
import importlib.util
import io
import json
import sys
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from fourgraph.semantic_stress_tooling import *
import build_p1_v4_semantic_stress_dev_tooling as builder
from semantic_stress_annotation_tools import load_corpus

def fixtures():
    out,_=builder.build()
    tasks=index_unique([json.loads(x) for x in out['tests/fixtures/p1_v4_semantic_stress_dev_tasks.jsonl'].splitlines()],'input_id')
    labels=[json.loads(x) for x in out['tests/fixtures/p1_v4_semantic_stress_dev_expectations.jsonl'].splitlines()]
    schema=json.loads((ROOT/'schemas/p1_v4_semantic_stress_annotation.schema.json').read_text())
    return tasks,labels,schema

def export(rows):
    stream=io.StringIO(newline='');w=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader()
    for row in rows:
        row=copy.deepcopy(row)
        for k in ('evidence_sentence_ids','evidence_spans'):row[k]=json.dumps(row[k])
        row['blind_attestation']='true' if row['blind_attestation'] else ''
        w.writerow(row)
    return stream.getvalue()

def test_development_only_deterministic():
    out,a=builder.build();assert out==builder.build()[0]
    assert a['evaluation_inputs_read']==0 and a['development_scenarios']==12
    assert not a['fixture_expectations_are_independent_gold']

def test_csv_roundtrip():
    tasks,labels,s=fixtures();result=import_csv(export(labels),tasks,s,development=True)
    assert len(result['rows'])==12 and len(result['raw_export_sha256'])==64

@pytest.mark.parametrize('kind',['duplicate','missing','blank','hash','bad_span','unknown_sentence','false_blind','author','unknown_field'])
def test_bad_imports_fail_closed(kind):
    tasks,labels,s=fixtures();labels=copy.deepcopy(labels)
    if kind=='duplicate':labels.append(copy.deepcopy(labels[0]))
    elif kind=='missing':labels.pop()
    elif kind=='blank':labels[0]['direction']=''
    elif kind=='hash':labels[0]['text_sha256']='0'*64
    elif kind=='bad_span':labels[0]['evidence_spans'][0]['end']=999
    elif kind=='unknown_sentence':labels[0]['evidence_sentence_ids']=['S999']
    elif kind=='false_blind':labels[0]['blind_attestation']=False
    elif kind=='author':tasks[labels[0]['input_id']]['author_ids']=[labels[0]['annotator_id']]
    elif kind=='unknown_field':labels[0]['hidden_label']='gold'
    with pytest.raises(Exception):import_csv(export(labels),tasks,s,development=True)

def test_direction_kappa_and_adjudication():
    tasks,left,s=fixtures();left=copy.deepcopy(left);right=copy.deepcopy(left)
    for r in left:r['annotator_id']='person_A'
    for r in right:r['annotator_id']='person_B'
    right[0]['direction']='A_TO_B'
    review=agreement(left,right)
    assert review['direction_agreement']==11/12 and len(review['disagreements'])==1
    assert review['cohen_kappa'] is not None
    with pytest.raises(ValueError):adjudicate(left,right,[],tasks,s,development=True)
    final={**left[0],'annotator_id':'person_C'}
    decisions=[{'input_id':left[0]['input_id'],'adjudicator_id':'person_C','rationale':'human fixture decision','final_annotation':final}]
    result=adjudicate(left,right,decisions,tasks,s,development=True)
    assert len(result['gold'])==12 and len(result['audit_trail'])==1
    assert left[0]['annotator_id']=='person_A'
    decisions[0]['adjudicator_id']='person_A'
    with pytest.raises(ValueError):adjudicate(left,right,decisions,tasks,s,development=True)

def test_kappa_undefined_and_same_person_rejected():
    _,a,_=fixtures();x=[copy.deepcopy(a[0])];y=copy.deepcopy(x);y[0]['annotator_id']='person_B'
    assert agreement(x,y)['cohen_kappa'] is None
    y[0]['annotator_id']=x[0]['annotator_id']
    with pytest.raises(ValueError):agreement(x,y)

def response(task):
    p=task['requested_pair']
    return {'pair_id':p['pair_id'],'status':'DIRECTED','cause':p['A'],'effect':p['B'],'evidence_sentence_ids':['S001']}

def test_tier1_not_semantic_judge():
    tasks,_,_=fixtures();t=tasks['P1V4STDEV004/fixture']
    # Hypothesis remains mechanically well-formed, not semantically certified.
    r=tier1(response(t),t)
    assert r['pass'] and not r['semantic_verified']

@pytest.mark.parametrize('kind',['pair','alias','unknown_id','duplicate_id','too_many_ids'])
def test_tier1_rejects_structural_errors(kind):
    tasks,_,_=fixtures();t=next(iter(tasks.values()));r=response(t)
    if kind=='pair':r['pair_id']='other'
    if kind=='alias':r['cause']='invented'
    if kind=='unknown_id':r['evidence_sentence_ids']=['S999']
    if kind=='duplicate_id':r['evidence_sentence_ids']=['S001','S001']
    if kind=='too_many_ids':r['evidence_sentence_ids']=['S001','S002','S003','S004']
    assert not tier1(r,t)['pass']

def test_scorer_denominators_and_missing_blocked():
    tasks,gold,_=fixtures();pred=run_fixture_predictor(tasks,response)
    result=score_fixture_predictions(pred,gold,tasks)
    assert result['eligible']==12 and result['gold_supported']==4
    assert result['precision']<1 and result['stage'].startswith('tier1_only')
    with pytest.raises(ValueError):score_fixture_predictions(pred[:-1],gold,tasks)
    blocked=score_fixture_predictions(pred,gold,tasks,semantic_acceptance={k:False for k in tasks})
    assert blocked['precision'] is None and blocked['published']==0 and blocked['abstention']==1

def test_runner_rejects_evaluation_namespace():
    with pytest.raises(ValueError):run_fixture_predictor({'P1V4ST000/neutral_aliases':{}},response)

def test_predictor_cannot_receive_hidden_label_or_design_metadata():
    tasks,_,_=fixtures()
    for t in tasks.values():t.update(gold_direction='SECRET',design_stratum='SECRET',author_ids=['person'])
    def predictor(task):
        assert set(task)=={'input_id','text','text_sha256','sentences','requested_pair'}
        return response(task)
    assert len(run_fixture_predictor(tasks,predictor))==12

def test_draft_manifest_rejected_before_tasks_read(tmp_path):
    p=tmp_path/'manifest.json';p.write_text(json.dumps({'status':'DRAFT','tasks_path':'not_present'}))
    with pytest.raises(ValueError,match='DRAFT'):load_corpus(p)

def test_same_direction_different_evidence_requires_adjudication():
    _,a,_=fixtures();x=[copy.deepcopy(a[0])];y=copy.deepcopy(x);y[0]['annotator_id']='person_B';y[0]['evidence_sentence_ids']=[]
    r=agreement(x,y)
    assert r['direction_agreement']==1 and r['exact_field_agreement']==0 and len(r['disagreements'])==1

def test_unresolved_annotation_preserved_and_counted():
    tasks,gold,_=fixtures();gold=copy.deepcopy(gold);gold[0]['direction']='UNRESOLVED_ANNOTATION'
    result=score_fixture_predictions(run_fixture_predictor(tasks,response),gold,tasks)
    assert result['quarantined']==1 and result['eligible']==11 and result['total']==12

def test_schema_engine_rejects_unknown_constraints_and_bool_integer():
    with pytest.raises(ValueError):schema_check('x',{'type':'string','format':'unimplemented'})
    with pytest.raises(ValueError):schema_check(True,{'type':'integer'})

def test_identity_task_drift_rejected():
    tasks,labels,s=fixtures();tasks=copy.deepcopy(tasks);tasks[labels[0]['input_id']]['text']+=' altered'
    with pytest.raises(ValueError):validate_annotation(labels[0],tasks[labels[0]['input_id']],s,development=True)
