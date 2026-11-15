"""Offline design freeze and non-Oracle cache inventory; no experiment execution."""
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest().upper()

def build():
    protocol = 'reports/paper/p1_v4_decisive_ablation_protocol.md'
    groups = 'data/manifests/p1_v4_validation_look160_six_vote_groups.jsonl'
    rows = [json.loads(x) for x in (ROOT / groups).read_text().splitlines() if x]
    keys = [(r['scene_id'], r['variant'], r['node_a_canonical'], r['node_b_canonical']) for r in rows]
    assert len(rows) == 3042 and len(set(keys)) == len(keys)
    assert len({r['scene_id'] for r in rows}) == 160
    assert all(set(r['prompt_ids']) == {f'P{i}' for i in range(1,7)} for r in rows)
    paths = [protocol, groups, 'data/manifests/p1_v4_validation_look160_response_freeze.json', 'data/manifests/p1_v4_paper_evidence_snapshot.json', 'src/fourgraph/semantic_sentence_id_contract.py', 'src/fourgraph/p1_stories.py', 'scripts/freeze_p1_v4_decisive_ablation_protocol.py']
    return {'checkpoint':'P1_V4_PAPER_CONTRIBUTION_GAP_AND_DECISIVE_ABLATION_PROTOCOL_FREEZE', 'status':'PASS_DESIGN_FREEZE_ONLY', 'hashes':{p:digest(p) for p in paths}, 'cache_inventory':{'groups':len(rows),'scenes':160,'by_variant':dict(sorted(Counter(r['variant'] for r in rows).items())), 'duplicate_groups':0,'all_groups_have_six_prompt_ids':True,'parent_required_pair_set_comparison':'PENDING_SEPARATE_ADMISSIBILITY_AUDIT','raw_cache_integrity':'NOT_RECHECKED_BY_GROUP_INVENTORY'}, 'execution_gate':'BLOCKED_UNTIL_PARENT_PAIR_COVERAGE_AND_RAW_CACHE_AUDIT', 'boundaries':{'api_calls':0,'fits':0,'new_scenes':0,'oracle_reference_decodes':0,'metrics_computed':0,'holdout_access':0}}

if __name__ == '__main__':
    out=ROOT/'data/manifests/p1_v4_decisive_ablation_protocol_freeze_audit.json'
    body=(json.dumps(build(),sort_keys=True,indent=2)+'\n').encode()
    out.write_bytes(body)
    assert body == (json.dumps(build(),sort_keys=True,indent=2)+'\n').encode()
    print(body.decode())
