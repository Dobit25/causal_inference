"""Freeze input identities and executable kernels without replaying study predictions."""
import hashlib
import json
from pathlib import Path
import yaml

ROOT=Path(__file__).resolve().parents[1]
CFG='configs/p1_v4_decisive_ablation_execution_freeze.yaml'
def sha(p): return hashlib.sha256((ROOT/p).read_bytes()).hexdigest().upper()
def canonical(x): return (json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()

def build():
    cfg=yaml.safe_load((ROOT/CFG).read_text())
    audit=json.loads((ROOT/cfg['cache_audit']).read_text())
    assert audit['status']=='PASS_AUDIT_WITH_CONDITION_SPECIFIC_GATES'
    pins={**audit['source_hashes'],**audit['output_hashes']}
    for p,h in pins.items():
        if sha(p)!=h: raise RuntimeError(f'input drift: {p}')
    for p in (CFG,cfg['cache_audit'],'src/fourgraph/decisive_ablation.py',
              'scripts/freeze_p1_v4_decisive_ablation_execution.py','scripts/run_p1_v4_decisive_ablation.py',
              'tests/test_p1_v4_decisive_ablation_execution_freeze.py',
              'src/fourgraph/partial_graph.py','src/fourgraph/evidence_annotated_partial.py',
              'scripts/score_p1_v4_validation_look160_oracle.py',
              'scripts/score_p1_v4_independent_calibration_look120_oracle.py'):
        pins[p]=sha(p)
    # Hash, do not reconstruct/read the actual Oracle commitments or SCMs here.
    old=yaml.safe_load((ROOT/'configs/p1_v4_validation_look160_oracle_scoring_execution_v4.yaml').read_text())
    for spec in old['implementation_dependencies'].values():
        if sha(spec['path'])!=spec['sha256']: raise RuntimeError('historical dependency drift')
        pins[spec['path']]=spec['sha256']
    sem=json.loads((ROOT/cfg['semantic_plan']).read_text())
    stat=json.loads((ROOT/cfg['statistical_plan']).read_text())
    jobs={(r['scene_id'],r['algorithm']):r for r in stat['jobs'] if r['algorithm'] in cfg['parent_conditions']}
    all_inputs={}
    for call in sem['logical_calls']:
        if call['prompt_id']=='P1':all_inputs[(call['study_id'],call['variant'])]=call
    scenes=sorted(sem['pair_pools'])
    assert len(scenes)==160 and len(jobs)==320 and len(all_inputs)==440
    plan=[]
    for (scene,variant),call in sorted(all_inputs.items()):
        for parent in cfg['parent_conditions']:
            graph=f"results/raw/p1_v4_independent_validation/look160/statistical/normalized/{jobs[(scene,parent)]['execution_id']}.json"
            assert graph in pins
            for policy in cfg['policies']:
                identity={'scene_id':scene,'variant':variant,'parent_condition':parent,'policy':policy}
                plan.append({**identity,'replay_id':hashlib.sha256(canonical(identity)).hexdigest().upper(),
                    'parent_path':graph,'story_path':call['story_artifact_path'],'P1_logical_id':call['logical_id']})
    assert len(plan)==4400 and len({j['replay_id'] for j in plan})==4400
    payload={'status':'FROZEN_NOT_AUTHORIZED','exact_scene_ids':scenes,'jobs':plan,'source_hashes':dict(sorted(pins.items()))}
    body=canonical(payload)
    out={cfg['outputs']['plan']:body}
    result={'checkpoint':cfg['checkpoint'],'status':'PASS_OFFLINE_EXECUTION_SCORING_FREEZE',
        'config_sha256':sha(CFG),'plan_sha256':hashlib.sha256(body).hexdigest().upper(),
        'planned_replay_units':len(plan),'expected_edge_records':29990,
        'source_hashes':dict(sorted(pins.items())),
        'implementation':'pure kernels and authorization-gated runner; real study replay not performed',
        'required_tests':'tests/test_p1_v4_decisive_ablation_execution_freeze.py',
        'conformance':{'fixture_tests_passed':15,'cache_tests_passed':4,'study_replay_in_tests':False},
        'replay_authorized':False,'oracle_scoring_authorized':False,
        'blocked':['Single-BOSS_full_parent','Bootstrap-BOSS_full_parent','intersection_without_separate_protocol'],
        'boundaries':{'study_replay_units_executed':0,'oracle_decodes':0,'study_metrics':0,'api_calls':0,'fits':0,'holdout':0}}
    out[cfg['outputs']['freeze_audit']]=canonical(result)
    out[cfg['outputs']['report']]=('''# Decisive ablation replay/scoring execution freeze

Status: PASS offline freeze, awaiting separate replay and Oracle-scoring authorization.

Exactly 160 validation scenes; 320 Full/Partial inputs plus the unchanged 120 Ambiguous inputs; 320 constrained parents; five policies on both parents = 4,400 planned scene–variant–parent–policy units and 29,990 planned edge records. This is a dry-run inventory, NOT a new result.

Policies: six-prompt reference; parser-only; P1-only with frozen validator acceptance; naive P1 with schema/mapping but no evidence/agreement acceptance; confirmation-off with all parent compelled arrows retained. No closure. Parent graphs remain immutable. Semantic global conflicts suppress the whole semantic step, matching the historical reference, rather than selecting favorable directions.

Precision = correct/published; coverage = published/eligible parent adjacencies; abstention = 1-coverage; reference-direction recall = correct/all reference adjacencies, including edges absent from the parent. Report micro, equal-weight scene-macro, undefined denominators and component breakdown. Ratios with no publication are NA.

10,000 paired scene-bootstrap replicates, seed 2026111501. Full/Partial contrasts on Constrained-BOSS reserve the original family of 12 comparisons: eight are estimable, four remain blocked. Do not reallocate alpha. FGES is descriptive robustness. Zero observed errors and degenerate bootstrap intervals are not population-risk certification. No change to historical gates or claim status.

Single-BOSS and Bootstrap-BOSS full-parent comparisons remain BLOCKED. No new calls or intersection study is authorized. Any intersection plan must freeze its common-pair universe and explicitly exclude full-parent performance claims before replay.

Next: separate authorization for offline replay of the 4,400 units, freeze replay outputs and compare reference outputs against the historical overlay; only then separate authorization to score against exactly the old 160 validation Oracles. No look200, full250, new scenes, discovery, API, or holdout.
''').encode()
    return out,result

if __name__=='__main__':
    out,result=build()
    assert out==build()[0]
    for p,b in out.items():
        path=ROOT/p
        if path.exists() and path.read_bytes()!=b:raise RuntimeError(f'write-once conflict {p}')
        path.write_bytes(b)
    print(json.dumps({k:v for k,v in result.items() if k!='source_hashes'},indent=2))
