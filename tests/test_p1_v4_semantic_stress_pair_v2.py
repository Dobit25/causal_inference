import sys
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from fourgraph import semantic_stress_pair_v2 as p
from check_p1_v4_semantic_stress_pair_v2 import CHECK,fixtures,build

def test_runner_blocks_missing_and_changed_requests():
    tasks=fixtures(CHECK[:1],'TEST')['tasks']
    plan=p.planned_requests(tasks,{})
    assert len(plan)==12
    with pytest.raises(ValueError,match='missing'):p.replay(tasks,{},[],(.45,.05))
    cache=[{**r,'status':'completed','response':None} for r in plan]
    cache[0]['request_hash']='drift'
    with pytest.raises(ValueError,match='drift'):p.replay(tasks,{},cache,(.45,.05))

def test_score_checks_joint_identity_and_text_hash():
    d=fixtures(CHECK[:1],'TEST')
    rows=[{'input_id':l['input_id'],'method':m,'text_sha256':l['text_sha256'],
           'direction_pre':None,'direction_post':None} for l in d['labels'] for m in p.METHODS]
    r=p.score(rows,d['labels'],repetitions=8)
    assert r['paired_clusters']==1 and r['metrics']['mini_p1/pre']['precision'] is None
    assert r['metrics']['mini_p1/pre']['supported']==2
    with pytest.raises(ValueError,match='missing'):p.score(rows[:-1],d['labels'],repetitions=8)
    rows[0]['text_sha256']='drift'
    with pytest.raises(ValueError,match='drift'):p.score(rows,d['labels'],repetitions=8)

def test_smoke_and_disjoint_dev_scope():
    _,audit=build()
    assert audit['requests_rendered']==144 and audit['paired_clusters']==12
    assert audit['api_calls']==audit['evaluation_gold_read']==audit['evaluation_inputs_read']==0
