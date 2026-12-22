"""Deterministic DEV evaluation of plumbing; never read FINAL or gold."""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from fourgraph import semantic_stress_dev_contract as c
from fourgraph.semantic_stress_tooling import run_fixture_predictor, score_fixture_predictions

FIX='tests/fixtures/p1_v4_semantic_stress_dev_'
OUT=ROOT/'data/manifests/p1_v4_semantic_stress_dev_readiness_audit.json'
def sha(b):return hashlib.sha256(b).hexdigest().upper()

def build():
    parent=json.loads((ROOT/'data/manifests/p1_v4_semantic_stress_dev_tooling_audit.json').read_bytes())
    fixtures={}
    for k in ('tasks','expectations'):
        p=FIX+k+'.jsonl'
        body=(ROOT/p).read_bytes()
        if sha(body)!=parent['output_byte_hashes'][p]:raise ValueError('DEV fixture hash drift')
        fixtures[k]=[json.loads(line) for line in body.splitlines()]
    tasks={r['input_id']:r for r in fixtures['tasks']}
    if len(tasks)!=12 or any(not k.startswith('P1V4STDEV') for k in tasks):
        raise ValueError('unexpected DEV scope')
    checks={}
    for name,predictor in [('historical_template',c.template_baseline),('general_rule',c.rule_baseline),('small_nb',c.small_baseline)]:
        predictions=run_fixture_predictor(tasks,predictor)
        gates={r['input_id']:c.verify_tier2(tasks[r['input_id']],r['response']) for r in predictions}
        checks[name]={'before_tier2':score_fixture_predictions(predictions,fixtures['expectations'],tasks),
            'after_tier2':score_fixture_predictions(predictions,fixtures['expectations'],tasks,
                semantic_acceptance={k:v=='ACCEPT_CITED_SUPPORT' for k,v in gates.items()}),
            'gate_reasons':dict(Counter(gates.values()))}
    rendered=[c.render(t,p) for t in tasks.values() for p in c.PROMPT_IDS]
    paths=[FIX+k+'.jsonl' for k in fixtures]+[
        'configs/p1_v4_semantic_stress_protocol.yaml','configs/p1_v4_semantic_stress_dev_readiness.yaml',
        'schemas/p1_v4_semantic_stress_dev_response.schema.json','src/fourgraph/semantic_stress_dev_contract.py',
        'src/fourgraph/semantic_stress_tooling.py','src/fourgraph/p1_stories.py',
        'scripts/check_p1_v4_semantic_stress_dev_readiness.py','tests/test_p1_v4_semantic_stress_dev_readiness.py']
    return {'checkpoint':'P1_V4_SEMANTIC_STRESS_BASELINES_TIER2_AND_CONTRACT_DEV_FREEZE',
        'status':'PASS_DEV_CONFORMANCE_NOT_LIVE_READINESS','dev_fixtures':12,'offline_rendered_prompts':len(rendered),
        'rendered_prompts_sha256':sha(json.dumps(rendered,ensure_ascii=False).encode()),
        'max_fixture_prompt_utf8_bytes':max(len(s.encode()) for s in rendered),
        'fixture_diagnostics_not_benchmark':checks,'source_hashes':{p:sha((ROOT/p).read_bytes()) for p in paths},
        'evaluation_inputs_read':0,'evaluation_gold_read':0,'api_calls':0,'api_authorized':False}

if __name__=='__main__':
    def encode(obj):return (json.dumps(obj,sort_keys=True,indent=2)+'\n').encode()
    obj=build();body=encode(obj)
    if body!=encode(build()):raise ValueError('DEV nondeterminism')
    if OUT.exists():
        if OUT.read_bytes()!=body:raise ValueError('write-once conflict')
    else:
        with OUT.open('xb') as f:f.write(body)
    print(body.decode())
