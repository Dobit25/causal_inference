"""Export NEW blank FINAL human forms, never reuse DRAFT annotation exports."""
import csv
import hashlib
import io
import json
from pathlib import Path
from semantic_stress_annotation_tools import load_corpus
ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'reports/annotation/semantic_stress_final_v1'
def sha(b):return hashlib.sha256(b).hexdigest().upper()
def canon(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()

def build():
    manifest=BASE/'corpus_manifest_FINAL.json'
    tasks=load_corpus(manifest)
    assert len(tasks)==240 and len({k.split('/')[0] for k in tasks})==120
    outputs={};orders=[]
    blank_fields=('annotator_id','direction','directness','epistemic_status','evidence_sentence_ids','evidence_spans','rationale','blind_attestation')
    for role in ('A','B'):
        ids=sorted(tasks,key=lambda k:sha(('P1V4_FINAL_FORMS_V1|'+role+'|'+k).encode()))
        orders.append(ids);rows=[]
        for key in ids:
            t=tasks[key]
            rows.append({'input_id':key,'text_sha256':t['text_sha256'],'pair_A':t['requested_pair']['A'],'pair_B':t['requested_pair']['B'],
                'numbered_text':'\n'.join('['+s['sentence_id']+'] '+s['text'] for s in t['sentences']),
                **{f:'' for f in blank_fields}})
        stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
        body=stream.getvalue().encode('utf-8-sig')
        reread=list(csv.DictReader(io.StringIO(body.decode('utf-8-sig'))))
        assert len(reread)==240 and {r['input_id'] for r in reread}==set(tasks)
        for r in reread:
            t=tasks[r['input_id']]
            assert r['text_sha256']==t['text_sha256'] and all(not r[f] for f in blank_fields)
            assert r['pair_A']==t['requested_pair']['A'] and r['pair_B']==t['requested_pair']['B']
            assert r['numbered_text']=='\n'.join('['+s['sentence_id']+'] '+s['text'] for s in t['sentences'])
            assert not ({'design_stratum','qa_id','seed','gold','author_id'} & set(r))
        outputs[BASE/f'annotator_{role}_FINAL.csv']=body
    assert orders[0]!=orders[1]
    prompt=BASE/'ANNOTATOR_HANDOFF_PROMPT.md'
    audit={'status':'PASS_FINAL_BLANK_FORMS_EXPORTED_NOT_ANNOTATED','rows_per_annotator':240,'scenarios':120,
        'different_row_orders':True,'label_and_attestation_fields_blank':True,'draft_forms_read':False,
        'source_manifest_sha256':sha(manifest.read_bytes()),'source_tasks_sha256':sha((BASE/'public_tasks_FINAL.jsonl').read_bytes()),
        'script_sha256':sha(Path(__file__).read_bytes()),'handoff_prompt_sha256':sha(prompt.read_bytes()),
        'form_sha256':{p.name:sha(b) for p,b in outputs.items()},'human_recipients_contacted':0,
        'independent_human_annotations':0,'gold_frozen':False,'API_calls':0}
    outputs[ROOT/'data/manifests/p1_v4_semantic_stress_final_annotation_forms_audit.json']=canon(audit)
    return outputs,audit

if __name__=='__main__':
    out,audit=build();assert out==build()[0]
    for path,body in out.items():
        if path.exists() and path.read_bytes()!=body:raise ValueError('write-once conflict '+str(path))
        path.write_bytes(body)
    print(json.dumps(audit,indent=2))
