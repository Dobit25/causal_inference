"""Whitelist-only release hashes for completed exploratory ablations."""
import json
from pathlib import Path
import run_p1_v4_decisive_ablation as runner
ROOT=Path(__file__).resolve().parents[1]

FILES=[
 'scripts/manage_p1_v4_decisive_ablation_execution.py',
 'scripts/report_p1_v4_decisive_ablation_results.py',
 'scripts/run_p1_v4_decisive_ablation_validation_cache.py',
 'scripts/freeze_p1_v4_decisive_ablation_result_package.py',
 'data/manifests/p1_v4_decisive_ablation_replay_authorization.json',
 'data/manifests/p1_v4_decisive_ablation_replay_cached_validation_authorization.json',
 'data/manifests/p1_v4_decisive_ablation_validation_cache_technical_amendment.json',
 'data/manifests/p1_v4_decisive_ablation_validation_cache_runtime_audit.json',
 'data/manifests/p1_v4_decisive_ablation_slow_replay_disposition.json',
 'data/manifests/p1_v4_decisive_ablation_replay_audit.json',
 'data/manifests/p1_v4_decisive_ablation_replayed_outputs.jsonl',
 'data/manifests/p1_v4_decisive_ablation_score_authorization.json',
 'data/manifests/p1_v4_decisive_ablation_metric_results.json',
 'data/manifests/p1_v4_decisive_ablation_usage_cost_summary.json',
 'data/manifests/p1_v4_decisive_ablation_final_audit.json',
 'reports/p1_v4_decisive_ablation_results.md',
 'reports/paper/p1_v4_decisive_ablation_review.md',
]

if __name__=='__main__':
    cfg,audit,plan=runner.load_frozen()
    final=json.loads((ROOT/'data/manifests/p1_v4_decisive_ablation_final_audit.json').read_text())
    assert final['status']=='PASS_EXPLORATORY_ABLATION_SCORED'
    assert final['replay_sha256']==runner.sha(ROOT/cfg['outputs']['replay'])
    assert final['results_sha256']==runner.sha(ROOT/cfg['outputs']['score'])
    for p,h in final['helper_hashes'].items():assert runner.sha(ROOT/p)==h
    result={'status':'PASS_EXPLORATORY_RESULT_PACKAGE','files':{p:runner.sha(ROOT/p) for p in FILES},
        'parent_freeze_audit_sha256':runner.sha(ROOT/cfg['outputs']['freeze_audit']),
        'oracle_scope':'exactly the old 160 validation scenes','new_api_calls':0,'new_fits':0,
        'new_scenes':0,'holdout_access':0,'certification_claim':False,
        'historical_manuscript_unchanged':True,'bulk_git_add_forbidden':True}
    runner.once(ROOT/'data/manifests/p1_v4_decisive_ablation_result_package.json',runner.canon(result))
    print(json.dumps({'status':result['status'],'whitelisted_files':len(FILES)},indent=2))
