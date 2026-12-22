import json
import sys
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from fourgraph import semantic_stress_dev_contract as c
from fourgraph.semantic_stress_tooling import tier1
from check_p1_v4_semantic_stress_dev_readiness import build

def task(*sentences):
    from fourgraph.semantic_stress_tooling import digest
    text=' '.join(sentences);start=0;rs=[]
    for i,s in enumerate(sentences,1):
        rs.append(dict(sentence_id=f'S{i:03d}',start=start,end=start+len(s),text=s))
        start+=len(s)+1
    return dict(text=text,text_sha256=digest(text),requested_pair={'A':'lever','B':'lamp','pair_id':'p'},sentences=rs)

@pytest.mark.parametrize('line', ['The lever causes the lamp.', 'The lamp was directly activated by the lever.',
    'The lever is the direct cause of the lamp.'])
def test_rule_and_cited_support(line):
    t=task(line,'An unrelated note references the lamp.')
    r=c.rule_baseline(t)
    assert tier1(r,t)['direction']=='A_TO_B'
    assert c.verify_tier2(t,r)=='ACCEPT_CITED_SUPPORT'
    assert c.verify_tier2(t,{**r,'evidence_sentence_ids':['S002']})=='REJECT_SUPPORT_NOT_RECOGNIZED'

@pytest.mark.parametrize('line',['The lever might cause the lamp.','The lever does not cause the lamp.',
    'The lever precedes the lamp.','The lever and lamp move together.'])
def test_veto(line):
    t=task(line)
    r=c.response(t,'DIRECTED','A_TO_B',['S001'])
    assert tier1(r,t)['pass'] and c.verify_tier2(t,r)=='REJECT_SUPPORT_NOT_RECOGNIZED'

def test_multi_sentence_and_conflict():
    t=task('The lever is the input.','That input drives the lamp.')
    r=c.rule_baseline(t)
    assert r['evidence_sentence_ids']==['S001','S002']
    assert c.verify_tier2(t,r)=='ACCEPT_CITED_SUPPORT'
    other=task('The lever drives the lamp.','Reports disagree about the relationship.')
    assert c.verify_tier2(other,c.response(other,'DIRECTED','A_TO_B',['S001']))=='REJECT_CONFLICT'

def test_vote_conflict_and_missing_are_distinct():
    t=task('The lever drives the lamp.')
    yes=c.response(t,'DIRECTED','A_TO_B',['S001'])
    votes=dict.fromkeys(c.PROMPT_IDS,yes)
    assert c.aggregate(t,votes)['agreement']=='VERY_HIGH'
    votes['P6']=c.response(t)
    assert c.aggregate(t,votes)['agreement']=='HIGH'
    votes['P6']=c.response(t,'DIRECTED','B_TO_A',['S001'])
    assert c.aggregate(t,votes)['agreement']=='CONFLICT'
    del votes['P6']
    with pytest.raises(ValueError,match='BLOCKED'):c.aggregate(t,votes)

def test_prompt_allowlist_and_schema_wiring():
    t=task('The lever drives the lamp.');t.update(gold='NEVER_SHOW',design_stratum='NEVER_SHOW',input_id='NEVER_SHOW')
    assert len({c.render(t,p) for p in c.PROMPT_IDS})==6
    assert all('NEVER_SHOW' not in c.render(t,p) for p in c.PROMPT_IDS)
    schema=json.loads((ROOT/'schemas/p1_v4_semantic_stress_dev_response.schema.json').read_bytes())
    assert set(schema['required'])==set(c.response(t))

def test_small_training_and_deterministic_run():
    assert len(c.TRAIN)==20 and all(c.fit_small().values())
    a=build();assert a==build()
    assert a['offline_rendered_prompts']==72 and a['evaluation_gold_read']==a['api_calls']==0
    for row in a['fixture_diagnostics_not_benchmark'].values():
        assert row['before_tier2']['tier1_invalid']==0
