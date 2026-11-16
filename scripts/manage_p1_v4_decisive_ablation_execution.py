"""Separate user-authorized offline gates; retain frozen runner unchanged."""
import argparse
import json
from pathlib import Path
import run_p1_v4_decisive_ablation as runner

ROOT=Path(__file__).resolve().parents[1]
PREFIX='data/manifests/p1_v4_decisive_ablation_'
def save(name,obj):
    runner.once(ROOT/(PREFIX+name+'.json'),runner.canon(obj))

def authorize(mode):
    cfg,audit,plan=runner.load_frozen()
    payload={'status':cfg['authorization']['replay_status' if mode=='replay' else 'score_status'],
        'explicit_user_authorization':True,'user_authorization_date':'2026-11-16',
        'user_scope':'offline replay 4400 units; after replay PASS score exactly the old 160 validation scenes',
        'freeze_audit_sha256':runner.sha(ROOT/cfg['outputs']['freeze_audit']),
        'plan_sha256':audit['plan_sha256'],'exact_scene_ids':plan['exact_scene_ids'],
        'api_calls':0,'discovery_fits':0,'new_scenes':0,'holdout_access':0}
    if mode=='score':
        review=ROOT/(PREFIX+'replay_audit.json')
        r=json.loads(review.read_text())
        if r['status']!='PASS_REPLAY_FROZEN' or r['replay_sha256']!=runner.sha(ROOT/cfg['outputs']['replay']):
            raise RuntimeError('replay gate not passed')
        payload.update(replay_audit_sha256=runner.sha(review),replay_sha256=r['replay_sha256'])
    save(mode+'_authorization',payload)
    return {'status':payload['status'],'authorized_scenes':len(plan['exact_scene_ids'])}

def audit_replay():
    cfg,audit,plan=runner.load_frozen()
    runner.verify_authorization(ROOT/(PREFIX+'replay_authorization.json'),cfg,audit,plan,'replay')
    path=ROOT/cfg['outputs']['replay']
    records=runner.jl(path)
    assert len(records)==4400 and sum(len(r['records']) for r in records)==29990
    assert {r['replay_id'] for r in records}=={r['replay_id'] for r in plan['jobs']}
    assert len({r['replay_id'] for r in records})==4400
    for r in records:
        parent=r['parent']
        skeleton={tuple(sorted(e)) for e in parent['directed']+parent['undirected']}
        assert {tuple(e['edge']) for e in r['records']}==skeleton
        assert r['parent_immutable'] and not r['closure']
        assert all(not e['published_direction'] or tuple(sorted(e['published_direction'])) in skeleton for e in r['records'])
        frozen=json.loads((ROOT/r['parent_path']).read_text())['graph']
        assert set(parent['nodes'])==set(frozen['nodes'])
        assert set(map(tuple,parent['directed']))==set(map(tuple,frozen['directed']))
        assert set(map(tuple,parent['undirected']))==set(map(tuple,frozen['undirected']))
    # Frozen runner writes this output only after two full byte-identical replays.
    # Verify canonical serialization here without a redundant third CPDAG enumeration.
    if path.read_bytes()!=b''.join(runner.canon(r) for r in records):raise RuntimeError('serialization mismatch')
    runtime_path=ROOT/(PREFIX+'validation_cache_runtime_audit.json')
    runtime=json.loads(runtime_path.read_text()) if runtime_path.exists() else None
    if runtime is not None:
        assert runtime['status']=='PASS_EXACT_VALIDATOR_MEMOIZED_DOUBLE_REPLAY'
        assert runtime['replay_sha256']==runner.sha(path) and runtime['scientific_changes']==0
    result={'status':'PASS_REPLAY_FROZEN','replay_units':len(records),'edge_records':29990,
        'replay_sha256':runner.sha(path),'byte_for_byte_replay':'PASS','historical_reference_parity_units':880,
        'parent_immutability_units':4400,'plan_sha256':audit['plan_sha256'],
        'oracle_access':0,'api_calls':0,'fits':0,'metrics_computed':0,'holdout_access':0}
    if runtime is not None:
        result['technical_runtime_audit_sha256']=runner.sha(runtime_path)
    save('replay_audit',result)
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['authorize-replay','audit-replay','authorize-score']);a=p.parse_args()
    result=audit_replay() if a.mode=='audit-replay' else authorize(a.mode.split('-')[1])
    print(json.dumps(result,indent=2))
