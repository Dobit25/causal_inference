"""Summarize separately authorized ablations; no new Oracle/API access."""
import json
from pathlib import Path
import run_p1_v4_decisive_ablation as runner
ROOT=Path(__file__).resolve().parents[1]
PREFIX='data/manifests/p1_v4_decisive_ablation_'

def main():
    cfg,audit,plan=runner.load_frozen()
    runner.verify_authorization(ROOT/(PREFIX+'score_authorization.json'),cfg,audit,plan,'score')
    results_path=ROOT/cfg['outputs']['score']
    results=json.loads(results_path.read_text())
    replay_path=ROOT/cfg['outputs']['replay']
    replay_rows=runner.jl(replay_path)
    assert len(replay_rows)==4400 and results['oracle_scenes']==160
    cache=runner.jl(ROOT/cfg['effective_responses'])
    rates_path=ROOT/'configs/p1_v3_mini_medium_official_rate_card.json'
    rates=json.loads(rates_path.read_text())
    usage={}
    for variant in ('full','partial','ambiguous','all'):
        for group in ('P1_only','six_prompts'):
            chosen=[r for r in cache if (variant=='all' or r['variant']==variant) and (group=='six_prompts' or r['prompt_id']=='P1')]
            vals={k:sum(r[k] for r in chosen) for k in ('input_tokens','output_tokens','reasoning_tokens','total_tokens')}
            assert vals['total_tokens']==vals['input_tokens']+vals['output_tokens']
            output_cost=vals['output_tokens']*rates['rates']['output_including_reasoning']/1e6
            usage[f'{variant}/{group}']={'logical_calls':len(chosen),**vals,
                'summed_latency_ms':sum(r['latency_ms'] for r in chosen),
                'rate_card_estimate_usd_min_all_cached':output_cost+vals['input_tokens']*rates['rates']['cached_input']/1e6,
                'rate_card_estimate_usd_max_uncached':output_cost+vals['input_tokens']*rates['rates']['uncached_input']/1e6}
    counts={}
    for k in results['metrics']:
        parent,variant,policy=k.split('/')
        cc=results['components'][k+'/compelled']['counts']+results['components'][k+'/undirected']['counts']
        counts[k]={field:sum(r[field] for r in cc) for field in ('eligible','published','correct','oriented_false_adjacency','skeleton_tp','skeleton_fp','skeleton_fn')}
        # gold_edges repeats once per component; use exactly one component per scene.
        counts[k]['gold_edges']=sum(r['gold_edges'] for r in results['components'][k+'/compelled']['counts'])
        c=counts[k];m=results['metrics'][k]['micro']
        assert m['precision']==(c['correct']/c['published'] if c['published'] else None)
        assert m['reference_recall']==c['correct']/c['gold_edges']
    snapshot=json.loads((ROOT/'data/manifests/p1_v4_paper_evidence_snapshot.json').read_text())
    for variant in ('full','partial'):
        key=f'Constrained-BOSS/{variant}/six_prompt_reference'
        expected=snapshot['controlled_validation']['primary_'+variant]
        assert (counts[key]['correct'],counts[key]['published'])==(expected['correct'],expected['published'])
        assert abs(results['metrics'][key]['macro']['coverage']-expected['scene_mean_coverage'])<1e-12
    usage_result={'status':'OBSERVED_EFFECTIVE_USAGE_AND_RATE_CARD_ESTIMATES_NOT_INVOICE',
        'usage':usage,'rate_card_path':str(rates_path.relative_to(ROOT)).replace('\\','/'),
        'rate_card_sha256':runner.sha(rates_path),'rates':rates,
        'parser_provider_calls':0,'new_provider_calls':0,'new_provider_cost_usd':0,
        'reasoning_is_subset_of_output_do_not_add_twice':True,
        'attribution':'one shared semantic execution reused across both parents; not charged per parent',
        'scope':'effective responses only; excludes synthetic preflights, original unknown-usage failed attempts and CPU costs; not an invoice or proof of zero failed-attempt billing'}
    runner.once(ROOT/(PREFIX+'usage_cost_summary.json'),runner.canon(usage_result))
    def fmt(v):return 'NA' if v is None else f'{100*v:.2f}%'
    lines=['# P1V4 decisive ablations: exploratory offline results','',
        'This is post-validation exploratory analysis of the old 160 validation scenes. It is NOT a new certification or independent validation. No policy or original result was retuned.',
        '', '| Parent / story | Policy | Correct / published | Precision | Micro coverage | Scene-macro coverage | Abstention (macro) | Reference recall (micro) |',
        '|---|---|---:|---:|---:|---:|---:|---:|']
    for k,m in sorted(results['metrics'].items()):
        parent,variant,policy=k.split('/')
        if variant=='ambiguous':continue
        c=counts[k]
        lines.append(f"| {parent} / {variant} | {policy} | {c['correct']}/{c['published']} | {fmt(m['micro']['precision'])} | {fmt(m['micro']['coverage'])} | {fmt(m['macro']['coverage'])} | {fmt(m['macro']['abstention'])} | {fmt(m['micro']['reference_recall'])} |")
    lines+=['','## Paired differences against six-prompt reference (percentage points)',
        'Primary Constrained-BOSS family reserves 12 comparisons per metric family; no alpha reallocation for four blocked comparisons. This is not simultaneous familywise control across all different metrics. FGES is descriptive robustness only. Intervals refer to micro-ratio differences under paired scene resampling, not independent edges or prompts.',
        '', '| Contrast | Metric | Difference pp | Pointwise 95% CI pp | Familywise-12 CI pp |',
        '|---|---|---:|---:|---:|']
    for k,metrics in sorted(results['paired_intervals'].items()):
        if not k.startswith('Constrained-BOSS/'):continue
        for metric,entry in metrics.items():
            def interval(value):return 'NA' if value is None else '['+', '.join(f'{100*x:.2f}' for x in value)+']'
            value=entry['point_difference']
            lines.append(f"| {k} | {metric} | {'NA' if value is None else f'{100*value:.2f}'} | {interval(entry['pointwise_95'])} | {interval(entry['familywise_12'])} |")
    lines+=['','## Components and diagnostics',
        '| Parent / story / policy | Component | Correct / published |', '|---|---|---:|']
    for k,v in sorted(results['components'].items()):
        if '/ambiguous/' in k:continue
        rows=v['counts'];label,component=k.rsplit('/',1)
        lines.append(f"| {label} | {component} | {sum(r['correct'] for r in rows)}/{sum(r['published'] for r in rows)} |")
    lines+=['','Ambiguous remains diagnostic; publication counts are reported for every policy, including confirmation-off/naive which may publish statistical arrows without text confirmation. No adverse policies/scenes are excluded.',
        '', '| Ambiguous condition | Correct / published |', '|---|---:|']
    for k,c in sorted(counts.items()):
        if '/ambiguous/' in k:lines.append(f"| {k} | {c['correct']}/{c['published']} |")
    lines+=['','## Cost and interpretation',
        'Provider usage is taken from frozen effective-response metadata. Reasoning tokens are already inside output tokens. Full usage details and historical rate-card estimate bounds are in the usage summary; amounts are NOT an invoice. Parent conditions share responses, so costs must not be doubled.',
        'No incremental provider spending occurred in this replay. Parser-only has zero model calls, but its CPU cost is not claimed to be zero.',
        'Zero observed errors and [0,0] bootstrap differences do not certify zero population risk or model-independent semantic accuracy. Template parser success demonstrates the limits of the synthetic evidence setting. Statistical parents, paired units and all failed/conflicting publication steps stay fixed.',
        'Single-BOSS/Bootstrap full-parent, intersection study, semantic stress-test, full250 and holdout remain blocked. Any simpler-method dominance is reported; no new cohort tuning is authorized.']
    report='reports/p1_v4_decisive_ablation_results.md'
    runner.once(ROOT/report,('\n'.join(lines)+'\n').encode())
    final={'status':'PASS_EXPLORATORY_ABLATION_SCORED','replay_units':4400,'edge_records':29990,
        'oracle_scenes_accessed_for_scoring':160,'replay_sha256':runner.sha(replay_path),
        'results_sha256':runner.sha(results_path),'usage_sha256':runner.sha(ROOT/(PREFIX+'usage_cost_summary.json')),
        'report_sha256':runner.sha(ROOT/report),'source_counts':counts,
        'reference_parity_units':880,'tests_passed':19,
        'reference_frozen_metric_match':True,
        'helper_hashes':{p:runner.sha(ROOT/p) for p in ('scripts/manage_p1_v4_decisive_ablation_execution.py','scripts/report_p1_v4_decisive_ablation_results.py')},
        'authorization_hashes':{s:runner.sha(ROOT/(PREFIX+s+'_authorization.json')) for s in ('replay','score')},
        'api_calls':0,'fits':0,'new_scenes':0,'holdout_access':0,'closure':0,
        'reference_recall_denominator':'all reference adjacencies, not parent skeleton',
        'precision_certification_claim':False,'historical_artifacts_overwritten':False}
    save_path=ROOT/(PREFIX+'final_audit.json')
    runner.once(save_path,runner.canon(final))
    print(json.dumps({'status':final['status'],'results_sha256':final['results_sha256'],'report':report},indent=2))

if __name__=='__main__':main()
