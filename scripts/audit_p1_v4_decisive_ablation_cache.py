"""Input-only cache admissibility: no provider SDK, discovery or truth reads."""
from __future__ import annotations
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from fourgraph.semantic_pair_contract_v2 import StablePair
from fourgraph.semantic_sentence_id_contract import render_sentence_id_prompt

PREFIX = 'data/manifests/p1_v4_decisive_ablation_cache'

def canonical(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'))+'\n').encode()

def pair(a, b):
    if a == b:
        raise ValueError('self edge')
    return tuple(sorted((a, b)))

def coverage(required, available):
    missing = sorted(set(required) - set(available))
    return {'required': len(required), 'cached': len(set(required) & set(available)),
            'missing': len(missing), 'missing_pairs': missing,
            'status': 'BLOCKED' if missing else 'CACHE_ADMISSIBLE'}

def unique(rows, key):
    result = {key(r): r for r in rows}
    if len(result) != len(rows):
        raise ValueError('duplicate identity')
    return result

def build():
    hashes = {}
    def read(path, expected=None):
        path = Path(path).as_posix()
        # Only explicit input artifacts; never materialization/SCM/reference files.
        if any(x in path.lower() for x in ('/holdout/', '/oracle/', '/scm', '/reference/')):
            raise ValueError('forbidden source')
        body = (ROOT/path).read_bytes()
        digest = hashlib.sha256(body).hexdigest().upper()
        if expected is not None and digest != expected:
            raise ValueError(f'hash drift: {path}')
        hashes[path] = digest
        return body
    def js(path, expected=None):
        return json.loads(read(path, expected))
    def jl(path, expected=None):
        return [json.loads(x) for x in read(path, expected).decode().splitlines() if x]

    cfg = yaml.safe_load(read('configs/p1_v4_validation_look160_response_freeze_rescore.yaml'))
    # Read the old configuration only for already frozen input hashes; never execute it.
    anchor = yaml.safe_load(read('configs/p1_v4_validation_look160_oracle_scoring_execution_v4.yaml'))
    def pinned(name):
        spec = anchor['inputs'][name]
        return spec['path'], spec['sha256']
    for name in ('response_freeze_audit', 'response_freeze', 'exact_identity_plan'):
        js(*pinned(name))
    read('reports/paper/p1_v4_decisive_ablation_protocol.md')
    design = js('data/manifests/p1_v4_decisive_ablation_protocol_freeze_audit.json')
    assert hashes['reports/paper/p1_v4_decisive_ablation_protocol.md'] == design['hashes']['reports/paper/p1_v4_decisive_ablation_protocol.md']
    for spec in cfg['parents'].values():
        read(spec['path'], spec['sha256'])
    raw_spec = cfg['parents']['raw_responses']
    raw = jl(raw_spec['path'], raw_spec['sha256'])
    raw_by = unique(raw, lambda r:r['logical_id'])
    errors = {k for k,v in raw_by.items() if v.get('status') == 'provider_error'}
    overlays = {}
    for spec in cfg['overlays']:
        read(spec['token_ledger'], spec['token_ledger_sha256'])
        for r in jl(spec['path'], spec['sha256']):
            lid = r['logical_id']
            assert lid in errors and lid not in overlays and r.get('status') != 'provider_error'
            overlays[lid] = (r, spec['name'])
    assert set(overlays) == errors and len(errors) == 28
    effective = jl(*pinned('effective_responses'))
    effective_by = unique(effective, lambda r:r['logical_id'])
    rebuilt = [{**overlays.get(r['logical_id'], (r,'primary_raw'))[0],
                'effective_source': overlays.get(r['logical_id'], (r,'primary_raw'))[1],
                'replaces_raw_provider_error': r['logical_id'] in overlays} for r in raw]
    assert b''.join(map(canonical, rebuilt)) == read(*pinned('effective_responses'))
    plan = js(*pinned('semantic_plan'))
    calls = unique(plan['logical_calls'], lambda r:r['logical_id'])
    assert set(calls) == set(effective_by) and len(calls) == 2640
    votes = jl(*pinned('pair_records'))
    groups = jl(*pinned('six_vote_groups'))
    vote_by = unique(votes, lambda r:(r['scene_id'],r['variant'],pair(r['node_a_canonical'],r['node_b_canonical']),r['prompt_id']))
    group_by = unique(groups, lambda r:(r['scene_id'],r['variant'],pair(r['node_a_canonical'],r['node_b_canonical'])))
    assert len(votes) == 18252 and len(groups) == 3042
    metadata = unique(jl(cfg['parents']['request_metadata']['path']), lambda r:r['logical_id'])
    availability, source_rows = {}, []
    for lid, job in calls.items():
        r = effective_by[lid]
        assert r['request_id'] and hashlib.sha256(r['raw_text'].encode()).hexdigest().upper() == r['response_sha256']
        assert (r['scene_id'],r['variant'],r['prompt_id']) == (job['study_id'],job['variant'],job['prompt_id'])
        assert r['model'] == job['model'] and r['reasoning_effort'] == job['reasoning_effort']
        pool = plan['pair_pools'][job['study_id']]
        pairs = [StablePair(p['pair_id'],p['node_a_alias'],p['node_b_alias'],p['node_a_canonical'],p['node_b_canonical']) for p in pool['pairs']]
        assert job['pair_ids'] == [p.pair_id for p in pairs] and job['pair_count'] == len(pairs)
        assert job['pair_pool_sha256'] == pool['pair_pool_sha256']
        story = js(job['story_artifact_path'],job['story_artifact_sha256'])['builder_input']['story']
        assert hashlib.sha256(story.encode()).hexdigest().upper() == job['story_content_sha256']
        render = render_sentence_id_prompt(prompt_id=job['prompt_id'],story=story,pairs=pairs)
        assert hashlib.sha256(render.encode()).hexdigest().upper() == r['prompt_render_sha256']
        for field in ('pair_pool_sha256','story_content_sha256'):
            assert r[field] == job[field]
        assert (metadata[lid]['scene_id'],metadata[lid]['variant'],metadata[lid]['prompt_id']) == (job['study_id'],job['variant'],job['prompt_id'])
        if lid not in overlays:
            assert metadata[lid]['request_id'] == r['request_id']
        for p in pairs:
            key = (job['study_id'],job['variant'],pair(p.node_a_id,p.node_b_id),job['prompt_id'])
            v = vote_by[key]
            assert v['logical_id'] == lid and v['pair_id'] == p.pair_id and v['response_sha256'] == r['response_sha256']
            assert (v['node_a_alias'],v['node_b_alias']) == (p.node_a_alias,p.node_b_alias)
            availability[key] = v
        source_rows.append({'logical_id':lid,'response_sha256':r['response_sha256'],'request_id':r['request_id'],'source':r['effective_source']})
    assert set(availability) == set(vote_by)
    for (scene,variant,edge), g in group_by.items():
        vs = [availability[(scene,variant,edge,f'P{i}')] for i in range(1,7)]
        assert g['valid_votes'] == sum(v['pair_valid'] for v in vs)
        assert set(g['prompt_ids']) == {f'P{i}' for i in range(1,7)}

    stat = js(*pinned('statistical_plan'))
    js(*pinned('statistical_audit'))
    jobs = unique(stat['jobs'],lambda j:(j['scene_id'],j['algorithm'],j['repetition']))
    base = 'results/raw/p1_v4_independent_validation/look160/statistical'
    scenes = sorted(plan['pair_pools'])
    assert len(scenes) == 160
    records = []
    for scene in scenes:
        parents = {}
        for alg in ('Single-BOSS','Constrained-BOSS','Constrained-FGES'):
            j = jobs[(scene,alg,0)]
            norm = js(f"{base}/normalized/{j['execution_id']}.json")
            assert norm['job'] == j and norm['status'] == 'VALID'
            read(f"{base}/raw/{j['execution_id']}.json",norm['raw_sha256'])
            g = norm['graph']
            parents[alg] = {pair(a,b) for a,b in g['directed']+g['undirected']}
        agg = js(f'{base}/aggregates/{scene}.json')
        assert agg['scene_id'] == scene and agg['bootstrap']['bootstrap_runs'] == 200
        parents['Bootstrap-BOSS'] = {pair(*e['edge']) for e in agg['bootstrap']['edge_evidence'] if sum(e['counts'][k] for k in ('A_to_B','B_to_A','undirected')) >= 160}
        # Assert that the original union is exactly the requested semantic pool.
        pool_edges = {pair(p['node_a_canonical'],p['node_b_canonical']) for p in plan['pair_pools'][scene]['pairs']}
        assert pool_edges == parents['Constrained-BOSS'] | parents['Constrained-FGES']
        variants = sorted({v for s,v,e in group_by if s==scene})
        for variant in variants:
            available = {e for s,v,e in group_by if (s,v)==(scene,variant)}
            for alg, required in parents.items():
                cov = coverage(required, available)
                present = set(required) & available
                observed_invalid = sum(not availability[(scene,variant,e,f'P{i}')]['pair_valid'] for e in present for i in range(1,7))
                records.append({'scene_id':scene,'variant':variant,'parent_condition':alg,**cov,
                    'required_pair_votes':6*len(required),'cached_pair_votes':6*len(present),
                    'missing_pair_votes':6*cov['missing'],'observed_invalid_votes_not_missing':observed_invalid,
                    'extra_cached_pairs_outside_parent':len(available-set(required))})
    summary = []
    for alg in sorted(parents):
        for variant in ('full','partial','ambiguous'):
            rr = [r for r in records if r['parent_condition']==alg and r['variant']==variant]
            sums = {k:sum(r[k] for r in rr) for k in ('required','cached','missing','required_pair_votes','cached_pair_votes','missing_pair_votes','observed_invalid_votes_not_missing')}
            summary.append({'parent_condition':alg,'variant':variant,'scenes':len(rr),**sums,
                'blocked_scenes':sum(r['status']=='BLOCKED' for r in rr),
                'status':'BLOCKED_FULL_SCOPE' if sums['missing'] else 'CACHE_ADMISSIBLE'})
    ablations = []
    for name, parent, prompts in (
        ('P1V4 reference','Constrained-BOSS',6),
        ('Parser-only matched parent','Constrained-BOSS',0),
        ('Single-BOSS hybrid','Single-BOSS',6),
        ('Bootstrap hybrid','Bootstrap-BOSS',6),
        ('One-prompt hybrid','Constrained-BOSS',1),
        ('Naive hybrid','Constrained-BOSS',1),
        ('Confirmation-off','Constrained-BOSS',6),
        ('FGES robustness','Constrained-FGES',6),
    ):
        for item in summary:
            if item['parent_condition'] == parent:
                ablations.append({'ablation':name,'parent':parent,'variant':item['variant'],
                    'required_pairs':item['required'],'missing_pairs':item['missing'] if prompts else 0,
                    'required_prompt_votes':prompts*item['required'],
                    'missing_prompt_votes':prompts*item['missing'],
                    'cache_gate':item['status'] if prompts else 'INPUTS_ADMISSIBLE_NO_LLM_CACHE_NEEDED',
                    'execution_authorized':False})
    # Pin this audit implementation too; existing artifacts remain untouched.
    read('scripts/audit_p1_v4_decisive_ablation_cache.py')
    read('tests/test_p1_v4_decisive_ablation_cache.py')
    outputs = {PREFIX+'_records.jsonl':b''.join(canonical(r) for r in records),
               PREFIX+'_response_provenance.jsonl':b''.join(canonical(r) for r in sorted(source_rows,key=lambda r:r['logical_id']))}
    audit = {'checkpoint':'P1_V4_DECISIVE_ABLATION_CACHE_ADMISSIBILITY_AUDIT',
        'status':'PASS_AUDIT_WITH_CONDITION_SPECIFIC_GATES','summary':summary,'ablation_gates':ablations,
        'checks':{'effective_responses':len(effective),'exact_overlay_replacements':len(overlays),'pair_votes_linked_to_raw':len(votes),'groups':len(groups),'reconstructed_effective_bytes_match':True,'duplicate_ids':0,'story_prompt_mapping_hashes_match':True,'parent_union_equals_requested_pool':True},
        'interpretation':{'invalid_response':'observed invalid outcome, not missing cache','missing_pair':'BLOCKED; never abstain','prompt_context':'cached shared-pool context only; not a new parent-specific prompt experiment','parser_only':'requires public story and parent, not cached LLM votes','new_call_permission':False},
        'source_hashes':dict(sorted(hashes.items())),
        'output_hashes':{p:hashlib.sha256(b).hexdigest().upper() for p,b in outputs.items()},
        'boundaries':{'api_calls':0,'discovery_fits':0,'oracle_reference_decodes':0,'new_metrics':0,'holdout_access':0}}
    outputs[PREFIX+'_audit.json'] = canonical(audit)
    lines = ['# Decisive ablation cache admissibility audit','','Status: PASS audit; condition-specific BLOCKED gates are not overridden.','',
        '| Parent | Variant | Required pairs | Cached | Missing | Blocked scenes | Gate |',
        '|---|---|---:|---:|---:|---:|---|']
    for r in summary:
        lines.append(f"| {r['parent_condition']} | {r['variant']} | {r['required']} | {r['cached']} | {r['missing']} | {r['blocked_scenes']}/{r['scenes']} | {r['status']} |")
    lines += ['','Counts are scene–variant–unordered pairs; six requested judgments per pair. Missing pairs are enumerated in records, not replaced by abstentions.',
        'All 2,640 effective responses were reconstructed byte-for-byte from raw plus 28 authorized overlays. Raw response content hashes, public stories, rendered prompts, identity mapping and 18,252 frozen vote links were checked without Oracle.',
        'Cached invalid model judgments remain observed outcomes, not missing API calls. This audit does not recompute semantic validity, agreement or scientific metrics.',
        'Reuse preserves the original shared-pool prompt context. No claim about predictions under a different parent-specific prompt is authorized.',
        'Single-BOSS/Bootstrap full-parent replay is blocked where pairs were never requested. An intersection analysis needs its own explicitly restricted denominator; new calls require separate authorization.',
        'Parser-only and ablations retaining the original constrained parent have input coverage, but execution/scoring still needs a separate checkpoint. Parent-free parser evaluation requires a separately fixed complete-pair universe.',
        'No API, discovery, new Oracle/reference access or holdout access. Source hashes are recorded in the audit.']
    outputs['reports/p1_v4_decisive_ablation_cache_admissibility.md'] = ('\n'.join(lines)+'\n').encode()
    return outputs, audit

if __name__ == '__main__':
    outputs,audit = build()
    assert outputs == build()[0], 'byte-for-byte replay failed'
    for path,body in outputs.items():
        target = ROOT/path
        if target.exists() and target.read_bytes()!=body:
            raise RuntimeError(f'append-only artifact conflict: {path}')
        target.write_bytes(body)
    print(json.dumps({'status':audit['status'],'summary':audit['summary']},indent=2))
