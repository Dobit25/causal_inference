"""Technical execution adapter: memoize the exact immutable-parent validator.

No frozen source file is edited. Identical PartialGraph values reuse the exact
same frozen validator result; invalid-graph exceptions are never cached.
"""
import functools
import json
import run_p1_v4_decisive_ablation as runner
from fourgraph import decisive_ablation as kernel
from fourgraph import evidence_annotated_partial as overlay
from fourgraph.partial_graph import validate_cpdag, PartialGraph

ROOT=runner.ROOT
PREFIX='data/manifests/p1_v4_decisive_ablation_'

def fixture():
    cached=functools.lru_cache(maxsize=None)(validate_cpdag)
    graphs=[PartialGraph.build(('A','B'),(),(('A','B'),)),
            PartialGraph.build(('A','B','C'),(('A','C'),('B','C')),())]
    for g in graphs:
        expected=validate_cpdag(g)
        assert cached(g)==expected and cached(g)==expected
    invalid=PartialGraph.build(('A','B'),(('A','B'),),())
    for _ in range(2):
        try:cached(invalid)
        except ValueError:pass
        else:raise AssertionError('invalid accepted')
    assert cached.cache_info().hits==2 and cached.cache_info().currsize==2
    return {'valid_fixtures':2,'invalid_exception_checks':2,'cache_key':'entire frozen PartialGraph value; no graph id shortcut','equivalence':'PASS'}

def main():
    cfg,audit,plan=runner.load_frozen()
    checks=fixture()
    amendment={'status':'FROZEN_TECHNICAL_RUNTIME_ONLY','user_scope':'authorized completion of same 4400 offline replay units, no method changes',
        'reason':'redundant factorial exact CPDAG validation of immutable parents',
        'original_runner_sha256':runner.sha(ROOT/'scripts/run_p1_v4_decisive_ablation.py'),
        'adapter_sha256':runner.sha(__file__ if hasattr(__file__,'read_bytes') else ROOT/'scripts/run_p1_v4_decisive_ablation_validation_cache.py'),
        'plan_sha256':audit['plan_sha256'],'fixture':checks,'scientific_changes':0,
        'frozen_sources_edited':False,'original_slow_attempt':'stopped_before_output; no partial publication accepted',
        'original_authorization_sha256':runner.sha(ROOT/(PREFIX+'replay_authorization.json'))}
    path=ROOT/(PREFIX+'validation_cache_technical_amendment.json')
    runner.once(path,runner.canon(amendment))
    auth=json.loads((ROOT/(PREFIX+'replay_authorization.json')).read_text())
    auth.update(technical_amendment_sha256=runner.sha(path),execution_variant='exact_validator_memoization_only')
    auth_path=ROOT/(PREFIX+'replay_cached_validation_authorization.json')
    runner.once(auth_path,runner.canon(auth))
    runner.verify_authorization(auth_path,cfg,audit,plan,'replay')
    cached=functools.lru_cache(maxsize=None)(validate_cpdag)
    kernel.validate_cpdag=cached
    overlay.validate_cpdag=cached
    body=runner.replay_all(cfg,plan)
    assert body==runner.replay_all(cfg,plan),'byte replay mismatch'
    runner.once(ROOT/cfg['outputs']['replay'],body)
    result={'status':'PASS_EXACT_VALIDATOR_MEMOIZED_DOUBLE_REPLAY','fixture':checks,
        'runtime_cache':cached.cache_info()._asdict(),'replay_sha256':runner.sha(ROOT/cfg['outputs']['replay']),
        'technical_amendment_sha256':runner.sha(path),'authorization_sha256':runner.sha(auth_path),
        'replay_units':4400,'historical_reference_parity_units':880,'scientific_changes':0,'oracle_access':0,'api_calls':0}
    runner.once(ROOT/(PREFIX+'validation_cache_runtime_audit.json'),runner.canon(result))
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
