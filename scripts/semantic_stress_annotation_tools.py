"""Annotation CLI; accepts only a separately frozen FINAL corpus, never drafts."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from fourgraph.semantic_stress_tooling import import_csv, agreement, adjudicate, index_unique, validate_task

def load_corpus(manifest):
    m=json.loads(manifest.read_text(encoding='utf-8'))
    if m.get('status')!='FROZEN_CORPUS_FOR_ANNOTATION':raise ValueError('final corpus manifest required; DRAFT blocked')
    path=(manifest.parent/m['tasks_path']).resolve()
    body=path.read_bytes()
    if hashlib.sha256(body).hexdigest().upper()!=m['tasks_sha256']:raise ValueError('corpus byte hash drift')
    tasks=index_unique([json.loads(x) for x in body.decode('utf-8').splitlines() if x],'input_id')
    if sorted(tasks)!=m['exact_input_ids']:raise ValueError('corpus identity mismatch')
    if any(t.get('status')!='FROZEN_FOR_ANNOTATION' for t in tasks.values()):raise ValueError('draft task blocked')
    for t in tasks.values():validate_task(t)
    return tasks

def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['qa','agreement','adjudicate'])
    p.add_argument('--corpus-manifest',type=Path,required=True);p.add_argument('--A',type=Path,required=True)
    p.add_argument('--B',type=Path);p.add_argument('--decisions',type=Path);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();tasks=load_corpus(a.corpus_manifest)
    schema=json.loads((ROOT/'schemas/p1_v4_semantic_stress_annotation.schema.json').read_text())
    raw_a=a.A.read_bytes();left=import_csv(raw_a.decode('utf-8-sig'),tasks,schema)
    result={'mode':a.mode,'raw_export_A_byte_sha256':hashlib.sha256(raw_a).hexdigest().upper(),'A':left}
    sources=[a.corpus_manifest.resolve(),a.A.resolve()]
    if a.mode!='qa':
        if a.B is None:raise ValueError('B export required')
        raw_b=a.B.read_bytes();right=import_csv(raw_b.decode('utf-8-sig'),tasks,schema)
        result.update(raw_export_B_byte_sha256=hashlib.sha256(raw_b).hexdigest().upper(),B=right,
            agreement=agreement(left['rows'],right['rows']));sources.append(a.B.resolve())
        if a.mode=='adjudicate':
            if a.decisions is None:raise ValueError('human adjudication decisions required')
            decision_bytes=a.decisions.read_bytes()
            result['decisions_byte_sha256']=hashlib.sha256(decision_bytes).hexdigest().upper()
            result['adjudication']=adjudicate(left['rows'],right['rows'],json.loads(decision_bytes),tasks,schema)
            result['status']='ADJUDICATION_EXPORT_NOT_SIGNED_GOLD_FREEZE'
            sources.append(a.decisions.resolve())
    target=a.out.resolve()
    if target in sources:raise ValueError('cannot overwrite source export')
    body=(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
    if target.exists() and target.read_bytes()!=body:raise ValueError('write-once output conflict')
    target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(body)
    print(json.dumps({'status':'PASS_ANNOTATION_QA_ONLY','mode':a.mode,'rows':len(tasks)}))

if __name__=='__main__':main()
