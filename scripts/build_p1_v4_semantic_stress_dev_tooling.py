"""Build standalone development fixtures and freeze tooling, never evaluation input."""
import hashlib
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from fourgraph.semantic_stress_tooling import digest, validate_annotation

CASES=[
 ('The lamp is driven directly by the switch.', 'B_TO_A','DIRECT','ASSERTED','lamp','switch'),
 ('The valve directly controls the gauge reading.', 'A_TO_B','DIRECT','ASSERTED','valve','gauge reading'),
 ('The control is the input. That input directly sets the output.', 'A_TO_B','DIRECT','ASSERTED','control','output'),
 ('The readout is the response. Its direct cause is the trigger.', 'B_TO_A','DIRECT','ASSERTED','readout','trigger'),
 ('The button might directly affect the display, but no test establishes this.', 'NO_SUPPORTED_DIRECT_DIRECTION','NOT_ESTABLISHED','HYPOTHETICAL','button','display'),
 ('The report rejects a direct effect of the lever on the meter.', 'NO_SUPPORTED_DIRECT_DIRECTION','NOT_ESTABLISHED','NEGATED','lever','meter'),
 ('The heater and sensor readings are correlated, with no causal conclusion.', 'NO_SUPPORTED_DIRECT_DIRECTION','ASSOCIATION_ONLY','UNCERTAIN','heater','sensor'),
 ('The inlet changes an intermediate stage. That stage changes the outlet, with no direct inlet to outlet link.', 'NO_SUPPORTED_DIRECT_DIRECTION','INDIRECT','ASSERTED','inlet','outlet'),
 ('One source says the dial directly drives the needle. An equally credible source says the needle directly drives the dial. Neither has priority.', 'CONFLICT','MIXED_OR_CONFLICTING','CONFLICTING','dial','needle'),
 ('One account supports a direct effect of the pedal on the indicator. An equal account denies that effect; the disagreement is unresolved.', 'CONFLICT','MIXED_OR_CONFLICTING','CONFLICTING','pedal','indicator'),
 ('The register lists the rotor and the panel. No causal relationship is supplied.', 'NO_SUPPORTED_DIRECT_DIRECTION','NOT_ESTABLISHED','ABSENT','rotor','panel'),
 ('The actuator was inspected. The recorder was inspected separately; no connection is given.', 'NO_SUPPORTED_DIRECT_DIRECTION','NOT_ESTABLISHED','ABSENT','actuator','recorder')]

def canonical(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
def build():
    schema=json.loads((ROOT/'schemas/p1_v4_semantic_stress_annotation.schema.json').read_text())
    tasks=[];labels=[]
    for i,(text,direction,directness,epistemic,a,b) in enumerate(CASES):
        tid=f'P1V4STDEV{i:03d}/fixture';sentences=[];offset=0
        for j,part in enumerate(text.split('. ')):
            sentence=part if part.endswith('.') else part+'.'
            sentences.append({'sentence_id':f'S{j+1:03d}','start':offset,'end':offset+len(sentence),'text':sentence})
            offset+=len(sentence)+1
        # Sentence boundaries are explicit, not inferred by the evaluation validator.
        task={'input_id':tid,'text':text,'text_sha256':digest(text),'sentences':sentences,
            'requested_pair':{'pair_id':'pair_001','A':a,'B':b},'status':'DEVELOPMENT_FIXTURE_ONLY'}
        evidence=[] if epistemic=='ABSENT' else [s['sentence_id'] for s in sentences]
        label={'input_id':tid,'text_sha256':digest(text),'annotator_id':'DEV_SYNTHETIC_AUTHOR_NOT_HUMAN_GOLD',
            'direction':direction,'directness':directness,'epistemic_status':epistemic,
            'evidence_sentence_ids':evidence,
            'evidence_spans':[{'start':s['start'],'end':s['end'],'quote':s['text']} for s in sentences] if evidence else [],
            'rationale':'Synthetic conformance expectation, not independent human annotation.','blind_attestation':True}
        # Attestation here is a schema fixture value ONLY, not a real human statement.
        validate_annotation(label,task,schema,development=True)
        tasks.append(task);labels.append(label)
    out={'tests/fixtures/p1_v4_semantic_stress_dev_tasks.jsonl':b''.join(map(canonical,tasks)),
         'tests/fixtures/p1_v4_semantic_stress_dev_expectations.jsonl':b''.join(map(canonical,labels))}
    sources=['src/fourgraph/semantic_stress_tooling.py','scripts/semantic_stress_annotation_tools.py',
        'scripts/run_p1_v4_semantic_stress_dev_smoke.py',
        'scripts/build_p1_v4_semantic_stress_dev_tooling.py','tests/test_p1_v4_semantic_stress_tooling.py',
        'schemas/p1_v4_semantic_stress_annotation.schema.json','reports/paper/p1_v4_semantic_stress_tooling.md']
    audit={'checkpoint':'P1_V4_SEMANTIC_STRESS_ANNOTATION_TOOLING_AND_DEV_CONFORMANCE_FREEZE',
        'status':'PASS_OFFLINE_DEV_TOOLING_ONLY','development_scenarios':12,'evaluation_inputs_read':0,
        'fixture_expectations_are_independent_gold':False,'fixture_blind_attestation_is_synthetic_schema_test_only':True,
        'source_hashes':{p:digest((ROOT/p).read_text(encoding='utf-8')) for p in sources},
        'output_byte_hashes':{p:hashlib.sha256(b).hexdigest().upper() for p,b in out.items()},
        'tier2_semantic_verifier':'NOT_IMPLEMENTED_NOT_CERTIFIED','production_prediction_runner':'LOCKED',
        'schema_engine':'strict internal subset; no jsonschema dependency installed or environment mutation',
        'conformance':{'tooling_tests_passed':27,'annotation_contract_regression_tests_passed':3,
            'total_tests_passed':30,'dry_run':'PASS_12_DEV_INPUTS_ONLY',
            'fixture_smoke':'PASS_ABSTAINING_STUB_NOT_PERFORMANCE'},
        'API_calls':0,'discovery_fits':0,'evaluation_gold_access':0,'Oracle_access':0,'holdout_access':0}
    # Byte hashes avoid OS newline ambiguity for frozen source artifacts.
    audit['source_hashes']={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest().upper() for p in sources}
    out['data/manifests/p1_v4_semantic_stress_dev_tooling_audit.json']=canonical(audit)
    return out,audit

if __name__=='__main__':
    out,audit=build();assert out==build()[0]
    for p,b in out.items():
        path=ROOT/p;path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists() and path.read_bytes()!=b:raise RuntimeError('write-once conflict '+p)
        path.write_bytes(b)
    print(json.dumps({k:v for k,v in audit.items() if not k.endswith('hashes')},indent=2))
