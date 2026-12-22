"""User-authorized gold freeze; integrity replay only, no prediction or baseline."""
import hashlib
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from semantic_stress_annotation_tools import load_corpus
from fourgraph.semantic_stress_tooling import import_csv, agreement, adjudicate, validate_annotation

BASE='reports/annotation/semantic_stress_final_v1/'
REVIEW=BASE+'coordinator_only/annotation_review_v1/'
DEST=BASE+'coordinator_only/gold_freeze_v1/'
def sha(body):return hashlib.sha256(body).hexdigest().upper()
def canon(obj):return (json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
def check_pin(body,expected):
    if sha(body)!=expected:raise ValueError('source hash drift')

def build():
    source_hashes={}
    def read(p):
        body=(ROOT/p).read_bytes();source_hashes[p]=sha(body);return body
    def js(p):return json.loads(read(p).decode('utf-8-sig'))
    manifest=js(BASE+'corpus_manifest_FINAL.json')
    corpus_audit=js('data/manifests/p1_v4_semantic_stress_final_corpus_audit.json')
    assert corpus_audit['status']=='PASS_CORPUS_FROZEN_NOT_GOLD'
    check_pin(read(BASE+'corpus_manifest_FINAL.json'),corpus_audit['output_hashes'][BASE+'corpus_manifest_FINAL.json'])
    check_pin(read(BASE+'public_tasks_FINAL.jsonl'),manifest['tasks_sha256'])
    tasks=load_corpus(ROOT/(BASE+'corpus_manifest_FINAL.json'))
    assert len(tasks)==240 and len({k.split('/')[0] for k in tasks})==120
    review_audit=js(REVIEW+'review_audit.json')
    schema=js('schemas/p1_v4_semantic_stress_annotation.schema.json')
    a_bytes=read(BASE+'annotator_A_FINAL.csv');b_bytes=read(BASE+'annotator_B_FINAL.csv')
    check_pin(a_bytes,review_audit['source_hashes']['annotator_A_FINAL.csv'])
    check_pin(b_bytes,review_audit['source_hashes']['annotator_B_FINAL.csv'])
    assert read(REVIEW+'annotator_A_SUBMITTED_snapshot.csv')==a_bytes
    assert read(REVIEW+'annotator_B_SUBMITTED_snapshot.csv')==b_bytes
    a=import_csv(a_bytes.decode('utf-8-sig'),tasks,schema)
    b=import_csv(b_bytes.decode('utf-8-sig'),tasks,schema)
    assert {r['annotator_id'] for r in a['rows']}=={'anno_a'}
    assert {r['annotator_id'] for r in b['rows']}=={'anno_b'}
    before=agreement(a['rows'],b['rows'])
    stored=js(REVIEW+'agreement.json')
    assert before==stored['agreement'] and a==stored['A'] and b==stored['B']
    for role,parsed,body in [('A',a,a_bytes),('B',b,b_bytes)]:
        qa=js(REVIEW+f'qa_{role}.json')
        assert qa['mode']=='qa' and qa['A']==parsed and qa['raw_export_A_byte_sha256']==sha(body)
    decisions=js(REVIEW+'human_decisions_COMPLETED.json')
    assert len(decisions)==18 and {d['adjudicator_id'] for d in decisions}=={'adjudicator_1'}
    final=adjudicate(a['rows'],b['rows'],decisions,tasks,schema)
    checked=js(REVIEW+'adjudication_checked_v1.json')
    assert checked['status']=='ADJUDICATION_EXPORT_NOT_SIGNED_GOLD_FREEZE'
    assert checked['decisions_byte_sha256']==source_hashes[REVIEW+'human_decisions_COMPLETED.json']
    assert final==checked['adjudication']
    assert checked['raw_export_A_byte_sha256']==sha(a_bytes) and checked['raw_export_B_byte_sha256']==sha(b_bytes)
    assert checked['A']==a and checked['B']==b and checked['agreement']==before
    assert len(final['gold'])==240 and len(final['audit_trail'])==18
    assert not final['quarantined_input_ids']
    for r in final['gold']:
        clean={k:v for k,v in r.items() if k!='gold_origin'}
        validate_annotation(clean,tasks[r['input_id']],schema)
    # Record exactly what was confirmed; do not fabricate signatures or an external audit.
    attestation={'status':'USER_ATTESTED_PROVENANCE_AND_EXPLICIT_FREEZE_AUTHORIZATION',
        'recorded_date_local':'2026-11-20','timezone':'Asia/Ho_Chi_Minh',
        'user_confirmation_verbatim':'người thật đã đọc và quyết định 18 inputs',
        'adjudicator_id':'adjudicator_1','scope':'18 previously disputed inputs',
        'annotation_independence_basis':'user reports independent anno_a/anno_b submissions; blind_attestation fields in CSV',
        'authorization_basis':'user explicitly requested P1_V4_SEMANTIC_STRESS_GOLD_FREEZE after clarification',
        'not_a_digital_human_signature':True,'independence_externally_verified_by_software':False,
        'AI_generated_adjudication_claimed':False,'API_authorized':False}
    outputs={DEST+'gold_annotations_FINAL.jsonl':b''.join(canon(r) for r in final['gold']),
        DEST+'adjudication_audit_trail_FINAL.jsonl':b''.join(canon(r) for r in final['audit_trail']),
        DEST+'agreement_PRE_ADJUDICATION.json':canon(before),
        DEST+'provenance_user_attestation.json':canon(attestation),
        DEST+'source_snapshots/annotator_A_SUBMITTED.csv':a_bytes,
        DEST+'source_snapshots/annotator_B_SUBMITTED.csv':b_bytes,
        DEST+'source_snapshots/human_decisions_COMPLETED.json':read(REVIEW+'human_decisions_COMPLETED.json')}
    for p in ('scripts/freeze_p1_v4_semantic_stress_gold.py','tests/test_p1_v4_semantic_stress_gold_freeze.py',
              'src/fourgraph/semantic_stress_tooling.py','scripts/semantic_stress_annotation_tools.py'):
        read(p)
    freeze={'checkpoint':'P1_V4_SEMANTIC_STRESS_GOLD_FREEZE','status':'PASS_GOLD_FROZEN',
        'version':'P1V4_SEMANTIC_STRESS_GOLD_V1','scenarios':120,'inputs':240,
        'agreement_origin_inputs':222,'human_adjudication_origin_inputs':18,'quarantined_inputs':0,
        'pre_adjudication_direction_agreement':before['direction_agreement'],
        'pre_adjudication_direction_cohen_kappa':before['cohen_kappa'],
        'pre_adjudication_exact_field_agreement':before['exact_field_agreement'],
        'source_hashes':dict(sorted(source_hashes.items())),
        'output_hashes':{p:sha(body) for p,body in outputs.items()},
        'gold_field_meaning':'human-annotated textual support, not proof of physical causal truth',
        'release_restriction':'coordinator/scorer only; never expose gold, annotations or decisions to predictor/verifier or use for evaluation-set tuning',
        'provenance_basis':'explicit user attestation, not an assistant-created human signature',
        'historical_artifacts_overwritten':False,'replay_byte_for_byte':'PASS',
        'API_authorized':False,'baseline_verifier_readiness_pass':False,
        'API_calls':0,'model_predictions':0,'baseline_training':0,'discovery_fits':0,'Oracle_access':0,'holdout_access':0}
    outputs[DEST+'gold_manifest_FINAL.json']=canon(freeze)
    summary={k:v for k,v in freeze.items() if k not in ('source_hashes','output_hashes')}
    summary['private_gold_manifest_path']=DEST+'gold_manifest_FINAL.json'
    summary['private_gold_manifest_sha256']=sha(outputs[DEST+'gold_manifest_FINAL.json'])
    outputs['data/manifests/p1_v4_semantic_stress_gold_freeze_audit.json']=canon(summary)
    return outputs,summary

if __name__=='__main__':
    out,audit=build();assert out==build()[0], 'gold replay mismatch'
    for p,body in out.items():
        target=ROOT/p;target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists() and target.read_bytes()!=body:raise ValueError('write-once conflict '+p)
        target.write_bytes(body)
    for p,h in json.loads(out[DEST+'gold_manifest_FINAL.json'])['source_hashes'].items():
        check_pin((ROOT/p).read_bytes(),h)
    print(json.dumps(audit,indent=2))
