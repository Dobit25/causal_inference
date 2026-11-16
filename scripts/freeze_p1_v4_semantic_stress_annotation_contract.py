"""Reserve identities and BLANK human forms; never invent gold labels."""
import csv
import hashlib
import io
import json
from pathlib import Path
import yaml
ROOT=Path(__file__).resolve().parents[1]
CONFIG='configs/p1_v4_semantic_stress_protocol.yaml'

def canon(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
def build():
    cfg=yaml.safe_load((ROOT/CONFIG).read_text())
    rows=[]; forms=[]
    for i in range(120):
        sid=f'P1V4ST{i:03d}'
        seed=int.from_bytes(hashlib.sha256((cfg['cohort']['seed_namespace']+'|'+sid).encode()).digest()[:8],'big')
        rows.append({'scenario_id':sid,'seed':seed,'design_stratum':cfg['cohort']['strata'][i//20],
            'domain':cfg['cohort']['domains'][i%3],'status':'RESERVED_NO_TEXT_NO_GOLD',
            'input_ids':[sid+'/'+x for x in cfg['cohort']['renderings']]})
        for rendering in cfg['cohort']['renderings']:
            forms.append({'input_id':sid+'/'+rendering,'text_sha256':'','annotator_id':'','direction':'',
                'directness':'','epistemic_status':'','evidence_sentence_ids':'','evidence_spans':'','rationale':'','blind_attestation':''})
    out={'data/manifests/p1_v4_semantic_stress_reserved_identities.jsonl':b''.join(canon(r) for r in rows)}
    for name in ('annotator_A','annotator_B','adjudication'):
        stream=io.StringIO(newline=''); writer=csv.DictWriter(stream,fieldnames=list(forms[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(forms)
        out[f'reports/annotation/p1_v4_semantic_stress_{name}_BLANK.csv']=stream.getvalue().encode()
    paths=[CONFIG,'schemas/p1_v4_semantic_stress_annotation.schema.json','reports/paper/p1_v4_semantic_stress_annotation_protocol.md',
           'scripts/freeze_p1_v4_semantic_stress_annotation_contract.py','tests/test_p1_v4_semantic_stress_annotation_contract.py']
    audit={'checkpoint':cfg['checkpoint'],'status':'PASS_DESIGN_SCHEMA_FREEZE_GOLD_BLOCKED',
        'identity_reservations':120,'input_reservations':240,'blank_forms_per_export':240,
        'materialized_texts':0,'independent_annotations':0,'adjudicated_gold_labels':0,'gold_freeze_pass':False,
        'blockers':['corpus_not_authored_or_acquired','independent_human_annotations_not_supplied','baseline_and_verifier_implementations_not_frozen'],
        'API_authorization_eligible':False,'maximum_future_study_calls':1440,
        'source_hashes':{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest().upper() for p in paths},
        'output_hashes':{p:hashlib.sha256(b).hexdigest().upper() for p,b in out.items()},
        'boundaries':{'API_calls':0,'discovery_fits':0,'new_study_scenes_materialized':0,'Oracle_access':0,'holdout_access':0}}
    out['data/manifests/p1_v4_semantic_stress_annotation_contract_audit.json']=canon(audit)
    return out,audit

if __name__=='__main__':
    out,audit=build();assert out==build()[0]
    for p,b in out.items():
        target=ROOT/p;target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists() and target.read_bytes()!=b:raise RuntimeError('write-once conflict '+p)
        target.write_bytes(b)
    print(json.dumps({k:v for k,v in audit.items() if not k.endswith('hashes')},indent=2))
