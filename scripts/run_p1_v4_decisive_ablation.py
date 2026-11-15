"""Separate preflight, replay and scoring; never calls API or discovery."""
import argparse
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from fourgraph.decisive_ablation import replay, score_counts, metrics, paired_intervals
from fourgraph.partial_graph import PartialGraph

CONFIG=ROOT/'configs/p1_v4_decisive_ablation_execution_freeze.yaml'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest().upper()
def canon(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
def jl(path):return [json.loads(x) for x in path.read_text().splitlines() if x]
def once(path,body):
    if path.exists() and path.read_bytes()!=body:raise RuntimeError('immutable output conflict')
    path.write_bytes(body)

def load_frozen():
    cfg=yaml.safe_load(CONFIG.read_text())
    audit_path=ROOT/cfg['outputs']['freeze_audit']
    audit=json.loads(audit_path.read_text())
    if audit['config_sha256']!=sha(CONFIG):raise RuntimeError('config drift')
    for p,h in audit['source_hashes'].items():
        if sha(ROOT/p)!=h:raise RuntimeError(f'source drift: {p}')
    path=ROOT/cfg['outputs']['plan']
    if sha(path)!=audit['plan_sha256']:raise RuntimeError('plan drift')
    plan=json.loads(path.read_text())
    return cfg,audit,plan

def verify_authorization(path,cfg,audit,plan,mode):
    if path is None or not path.is_file():raise RuntimeError('separate authorization missing')
    auth=json.loads(path.read_text())
    required=cfg['authorization']['replay_status' if mode=='replay' else 'score_status']
    if auth.get('status')!=required or auth.get('explicit_user_authorization') is not True:
        raise RuntimeError('separate stage authorization required')
    if auth.get('freeze_audit_sha256')!=sha(ROOT/cfg['outputs']['freeze_audit']) or auth.get('plan_sha256')!=audit['plan_sha256'] or auth.get('exact_scene_ids')!=plan['exact_scene_ids']:
        raise RuntimeError('authorization pins/scope mismatch')
    if mode=='score' and auth.get('replay_sha256')!=sha(ROOT/cfg['outputs']['replay']):
        raise RuntimeError('replay not frozen by scoring authorization')
    return auth

def replay_all(cfg,plan):
    sem=json.loads((ROOT/cfg['semantic_plan']).read_text())
    groups={(r['scene_id'],r['variant'],r['pair_id']):r for r in jl(ROOT/cfg['frozen_groups'])}
    votes={(r['scene_id'],r['variant'],r['pair_id']):r for r in jl(ROOT/cfg['frozen_votes']) if r['prompt_id']=='P1'}
    raw={r['logical_id']:r for r in jl(ROOT/cfg['effective_responses'])}
    out=[]
    for job in plan['jobs']:
        scene,variant=job['scene_id'],job['variant']
        graph=json.loads((ROOT/job['parent_path']).read_text())['graph']
        parent=PartialGraph.build(graph['nodes'],map(tuple,graph['directed']),map(tuple,graph['undirected']))
        rr=sem['pair_pools'][scene]['pairs']
        pairs={r['pair_id']:(r['node_a_canonical'],r['node_b_canonical']) for r in rr}
        aliases={r['pair_id']:(r['node_a_alias'],r['node_b_alias']) for r in rr}
        story=json.loads((ROOT/job['story_path']).read_text())['builder_input']['story']
        result=replay(parent,pairs,aliases,{p:groups[(scene,variant,p)] for p in pairs},
            {p:votes[(scene,variant,p)] for p in pairs},story,raw[job['P1_logical_id']]['raw_text'],job['policy'])
        if job['policy']=='six_prompt_reference':
            # Same historical implementation, empty synthetic truth: compare publication only.
            from replay_p1_v4_independent_calibration_look120_overlay_oracle import scene_output
            old,_=scene_output(parent,pairs,{p:groups[(scene,variant,p)] for p in pairs},set(),
                scene_id=scene,condition=job['parent_condition'],variant=variant,automatic={'VERY_HIGH','HIGH'})
            assert {tuple(r['published_direction']) for r in old if r['published']}=={tuple(r['published_direction']) for r in result['records'] if r['published_direction']}
        out.append({**job,**result})
    assert len(out)==4400 and sum(len(r['records']) for r in out)==29990
    return b''.join(canon(r) for r in out)

def score_all(cfg,plan):
    # Called ONLY after the new scoring authorization has passed.
    import score_p1_v4_validation_look160_oracle as old
    historical=yaml.safe_load((ROOT/'configs/p1_v4_validation_look160_oracle_scoring_execution_v4.yaml').read_text())
    old.verify_inputs(historical)
    truth,commitments=old.reconstruct_oracles(historical,plan['exact_scene_ids'])
    rows=jl(ROOT/cfg['outputs']['replay'])
    grouped=defaultdict(list)
    components=defaultdict(list)
    for r in rows:
        key=(r['parent_condition'],r['variant'],r['policy'])
        grouped[key].append((r['scene_id'],score_counts(r,truth[r['scene_id']])))
        for state in ('compelled','undirected'):
            part={**r,'records':[e for e in r['records'] if e['parent_state']==state]}
            components[key+(state,)].append(score_counts(part,truth[r['scene_id']]))
    summaries={'/'.join(k):metrics([v for s,v in rr]) for k,rr in sorted(grouped.items())}
    contrasts={}
    for parent in cfg['parent_conditions']:
        for variant in ('full','partial'):
            reference=sorted(grouped[(parent,variant,'six_prompt_reference')])
            for policy in cfg['policies'][1:]:
                current=sorted(grouped[(parent,variant,policy)])
                assert [s for s,v in reference]==[s for s,v in current]
                contrasts[f'{parent}/{variant}/{policy}-reference']=paired_intervals(
                    [v for s,v in current],[v for s,v in reference],
                    cfg['uncertainty']['repetitions'],cfg['uncertainty']['seed'])
    return canon({'status':'EXPLORATORY_ABLATION_NOT_CERTIFICATION','metrics':summaries,
        'components':{'/'.join(k):{'counts':rr,'metrics':metrics(rr)} for k,rr in sorted(components.items())},
        'paired_intervals':contrasts,'robustness_familywise_claims_forbidden':True,
        'oracle_scenes':len(truth),'commitments':commitments,'closure':False,'api_calls':0,
        'zero_observed_errors_not_zero_population_risk':True})

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['preflight','replay','score']);p.add_argument('--authorization',type=Path);a=p.parse_args()
    cfg,audit,plan=load_frozen()
    if a.mode=='preflight':
        print(json.dumps({'status':'PASS_DRY_RUN_ONLY','planned_units':len(plan['jobs']),'study_replay':0,'oracle_access':0,'api_calls':0}))
    else:
        verify_authorization(a.authorization,cfg,audit,plan,a.mode)
        if a.mode=='replay':
            body=replay_all(cfg,plan)
            if body!=replay_all(cfg,plan):raise RuntimeError('replay nondeterminism')
            once(ROOT/cfg['outputs']['replay'],body)
        else:
            once(ROOT/cfg['outputs']['score'],score_all(cfg,plan))
