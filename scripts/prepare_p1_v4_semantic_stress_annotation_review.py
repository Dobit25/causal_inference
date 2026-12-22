"""Preserve submitted human exports; prepare a BLANK adjudication queue."""
import csv
import hashlib
import io
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'reports/annotation/semantic_stress_final_v1'
OUT=BASE/'coordinator_only/annotation_review_v1'
def sha(body):return hashlib.sha256(body).hexdigest().upper()
def canon(obj):return (json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
def once(path,body):
    if path.exists() and path.read_bytes()!=body:raise ValueError('write-once conflict '+str(path))
    path.write_bytes(body)

def main():
    review=json.loads((OUT/'agreement.json').read_text(encoding='utf-8'))
    raw_a=(BASE/'annotator_A_FINAL.csv').read_bytes();raw_b=(BASE/'annotator_B_FINAL.csv').read_bytes()
    assert sha(raw_a)==review['raw_export_A_byte_sha256'] and sha(raw_b)==review['raw_export_B_byte_sha256']
    assert {r['annotator_id'] for r in review['A']['rows']}=={'anno_a'}
    assert {r['annotator_id'] for r in review['B']['rows']}=={'anno_b'}
    tasks={r['input_id']:r for r in map(json.loads,(BASE/'public_tasks_FINAL.jsonl').read_text().splitlines())}
    queue=review['agreement']['disagreements'];rows=[];decisions=[]
    for d in queue:
        key=d['input_id'];t=tasks[key]
        rows.append({'input_id':key,'different_fields':','.join(d['fields']),
            'pair_A':t['requested_pair']['A'],'pair_B':t['requested_pair']['B'],
            'numbered_text':'\n'.join('['+s['sentence_id']+'] '+s['text'] for s in t['sentences']),
            'annotation_A_json':json.dumps(d['A'],ensure_ascii=False),
            'annotation_B_json':json.dumps(d['B'],ensure_ascii=False),
            'adjudicator_id':'','decision_rationale':''})
        decisions.append({'input_id':key,'adjudicator_id':'','rationale':'',
            'final_annotation':{'input_id':key,'text_sha256':t['text_sha256'],'annotator_id':'',
                'direction':'','directness':'','epistemic_status':'','evidence_sentence_ids':[],
                'evidence_spans':[],'rationale':'','blind_attestation':False}})
    stream=io.StringIO(newline='');w=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
    outputs={OUT/'annotator_A_SUBMITTED_snapshot.csv':raw_a,OUT/'annotator_B_SUBMITTED_snapshot.csv':raw_b,
        OUT/'adjudication_queue.csv':stream.getvalue().encode('utf-8-sig'),
        OUT/'human_decisions_TEMPLATE_NOT_COMPLETED.json':canon(decisions)}
    for path,body in outputs.items():once(path,body)
    a=review['agreement']
    audit={'status':'PASS_IMPORT_AND_AGREEMENT_AWAITING_HUMAN_ADJUDICATION',
        'rows_A':240,'rows_B':240,'direction_matches':240,'direction_agreement':a['direction_agreement'],
        'cohen_kappa':a['cohen_kappa'],'exact_field_matches':240-len(queue),'exact_field_agreement':a['exact_field_agreement'],
        'disagreement_inputs':len(queue),'disagreement_scenarios':len({r['input_id'].split('/')[0] for r in queue}),
        'human_independence_basis':'user statement and CSV attestations; not independently verified by software',
        'script_sha256':sha(Path(__file__).read_bytes()),
        'source_hashes':{'annotator_A_FINAL.csv':sha(raw_a),'annotator_B_FINAL.csv':sha(raw_b),
            'corpus_manifest_FINAL.json':sha((BASE/'corpus_manifest_FINAL.json').read_bytes()),
            'agreement.json':sha((OUT/'agreement.json').read_bytes())},
        'output_hashes':{p.name:sha(b) for p,b in outputs.items()},
        'original_exports_modified':False,'adjudication_decisions_created':0,'gold_frozen':False,
        'API_calls':0,'discovery_fits':0,'Oracle_access':0,'holdout_access':0,
        'evaluation_labels_used_for_baseline_development':False}
    once(OUT/'review_audit.json',canon(audit))
    print(json.dumps({k:v for k,v in audit.items() if not k.endswith('hashes')},indent=2))

if __name__=='__main__':main()
