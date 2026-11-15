import json
import sys
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from fourgraph.partial_graph import PartialGraph
from fourgraph.decisive_ablation import replay, parser_candidates, naive_candidates, score_counts, metrics, paired_intervals

def inputs():
    parent=PartialGraph.build(('A','B'),(),(('A','B'),))
    return dict(parent=parent,pairs={'p':('A','B')},aliases={'p':('Alpha','Beta')},
        groups={'p':{'automatic_candidate':True,'agreement':'HIGH','candidate_direction':'A_TO_B'}},
        p1_votes={'p':{'pair_valid':True,'validator_status':'VALID','model_status':'DIRECTED','direction':'A_TO_B'}},
        story='Within this process, changes in Alpha directly influence Beta.',
        raw_p1=json.dumps({'schema_version':'fourgraph.semantic_sentence_id_response.v1','judgments':[{'pair_id':'p','status':'DIRECTED','cause':'Alpha','effect':'Beta','evidence_sentence_ids':[]}]}))

@pytest.mark.parametrize('policy',['six_prompt_reference','parser_only','one_prompt_P1','naive_P1','confirmation_off'])
def test_valid_direction_and_immutable_parent(policy):
    kw=inputs(); before=kw['parent'].to_dict()
    out=replay(**kw,policy=policy)
    assert out['records'][0]['published_direction']==['A','B']
    assert out['parent']==before==kw['parent'].to_dict() and not out['closure']

def test_missing_is_blocked():
    kw=inputs();kw['pairs']={}
    with pytest.raises(ValueError,match='BLOCKED'):replay(**kw,policy='one_prompt_P1')

def test_observed_invalid_abstains_but_naive_ignores_evidence_failure():
    kw=inputs();kw['p1_votes']['p']['pair_valid']=False
    assert replay(**kw,policy='one_prompt_P1')['records'][0]['published_direction'] is None
    assert replay(**kw,policy='naive_P1')['records'][0]['published_direction']==['A','B']

def test_parser_conflict_abstains_and_naive_duplicate_rejected():
    story=inputs()['story']+' Within this process, changes in Beta directly influence Alpha.'
    assert parser_candidates(story,{'p':('Alpha','Beta')})=={'p':None}
    r=json.loads(inputs()['raw_p1']);r['judgments']*=2
    assert naive_candidates(json.dumps(r),{'p':('Alpha','Beta')})=={'p':None}

def test_compelled_confirmation_toggle():
    kw=inputs();kw['parent']=PartialGraph.build(('A','B','C'),(('A','C'),('B','C')),())
    kw['pairs']={'p':('A','C'),'q':('B','C')};kw['aliases']={'p':('Alpha','Gamma'),'q':('Beta','Gamma')}
    kw['groups']={p:{'agreement':'UNCERTAIN'} for p in ('p','q')};kw['p1_votes']={p:{} for p in ('p','q')}
    assert all(r['published_direction'] is None for r in replay(**kw,policy='six_prompt_reference')['records'])
    assert all(r['published_direction'] for r in replay(**kw,policy='confirmation_off')['records'])

def test_global_conflict_suppresses_semantic_step():
    kw=inputs();kw['parent']=PartialGraph.build(('A','B','C'),(),(('A','B'),('B','C'),('A','C')))
    kw['pairs']={'p':('A','B'),'q':('B','C'),'r':('A','C')}
    kw['aliases']={p:edge for p,edge in kw['pairs'].items()};kw['p1_votes']={p:{} for p in kw['pairs']}
    kw['groups']={p:{'automatic_candidate':True,'agreement':'VERY_HIGH','candidate_direction':'B_TO_A' if p=='r' else 'A_TO_B'} for p in kw['pairs']}
    out=replay(**kw,policy='six_prompt_reference')
    assert out['semantic_conflict'] and all(r['published_direction'] is None for r in out['records'])

def test_gold_denominator_includes_absent_parent_edge_and_fp():
    out=replay(**inputs(),policy='six_prompt_reference')
    r=score_counts(out,{('A','B'),('B','C')})
    assert metrics([r])['micro']['coverage']==1
    assert metrics([r])['micro']['reference_recall']==.5
    assert score_counts(out,{('B','C')})['oriented_false_adjacency']==1
    out['records'][0]['published_direction']=None
    assert metrics([score_counts(out,{('A','B')})])['micro']['precision'] is None

def test_bootstrap_determinism():
    row={'eligible':1,'published':1,'correct':1,'gold_edges':2}
    assert paired_intervals([row],[row],20)==paired_intervals([row],[row],20)

def test_historical_publication_parity_on_fixture():
    sys.path.insert(0,str(ROOT/'scripts'))
    from replay_p1_v4_independent_calibration_look120_overlay_oracle import scene_output
    kw=inputs();kw['groups']['p']['completeness']='COMPLETE'
    old,_=scene_output(kw['parent'],kw['pairs'],kw['groups'],set(),scene_id='FIXTURE',condition='Constrained-BOSS',variant='full',automatic={'VERY_HIGH','HIGH'})
    new=replay(**kw,policy='six_prompt_reference')
    assert [r['published_direction'] for r in old]==[r['published_direction'] for r in new['records']]

def test_separate_authorization_missing_and_old_status_rejected(tmp_path):
    sys.path.insert(0,str(ROOT/'scripts'))
    from run_p1_v4_decisive_ablation import verify_authorization
    with pytest.raises(RuntimeError,match='missing'):
        verify_authorization(None,{}, {}, {}, 'replay')
    p=tmp_path/'old.json';p.write_text(json.dumps({'status':'AUTHORIZED_VALIDATION_LOOK160_ORACLE_SCORING','explicit_user_authorization':True}))
    cfg={'authorization':{'replay_status':'AUTHORIZED_DECISIVE_ABLATION_REPLAY_ONLY'}}
    with pytest.raises(RuntimeError,match='separate stage'):
        verify_authorization(p,cfg,{}, {},'replay')

def test_invalid_parent_is_not_published():
    kw=inputs();kw['parent']=PartialGraph.build(('A','B'),(('A','B'),),())
    with pytest.raises(ValueError): replay(**kw,policy='confirmation_off')
