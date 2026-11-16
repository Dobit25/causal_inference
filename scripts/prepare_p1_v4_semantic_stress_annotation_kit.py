"""Controlled drafting scaffolds and human handoff, NOT independent gold."""
import csv
import hashlib
import io
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PREFIX='reports/annotation/semantic_stress_v1/'
TEMPLATES={
'paraphrase_passive':[
 ['{B} is driven by {A}, without an intervening stage.','The display for {C} is logged separately.'],
 ['The immediate response of {B} originates in {A}.','No intermediate variable is part of this specified link.'],
 ['On this fictional device, {A} is the direct upstream driver of {B}.','The operator also records {C}.'],
 ['An adjustment to {A} acts on {B} itself rather than through another stage.','A separate inspection concerns {C}.'],
 ['The mechanism assigns {A} a direct causal role in setting {B}.','This statement is about the stipulated device, not a general law.'],
 ['{B} receives its direct causal input from {A}.','Nothing is stated about the direction of the separate signal {C}.']],
'multi_sentence':[
 ['The input under discussion is {A}.','That input directly sets {B}.','{C} is recorded by a separate instrument.'],
 ['An operator changes {A}.','This adjustment acts immediately on {B} itself.','No intermediate process is specified.'],
 ['The report identifies {A} as the upstream control.','Its immediate downstream response is {B}.','The link is explicitly described as causal.'],
 ['{B} is the response measured in this passage.','The direct cause of that response is {A}.','{C} is a separate reading.'],
 ['Two readings are listed: {A} and {B}.','The former is stipulated to directly cause the latter.','The third reading is {C}.'],
 ['{A} supplies the causal input.','The receiver of this input is {B}.','The report rules out an intervening stage on this particular link.']],
'negation_hypothesis':[
 ['The report does not establish that {A} causes {B}.','{C} was measured, but no causal conclusion followed.'],
 ['It remains an untested hypothesis that {A} directly changes {B}.','The notebook records no confirming evidence.'],
 ['An early conjecture linked {A} to {B}.','The final report withdrew that claim rather than confirming it.'],
 ['The proposed direct effect of {A} on {B} was explicitly ruled out.','No reverse causal claim is supplied.'],
 ['If {A} controlled {B}, the proposed design would work.','This is a design assumption, not an established relationship.'],
 ['Whether {B} responds directly to {A} is still unknown.','The author asks for a future test rather than reporting a finding.']],
'association_indirect':[
 ['{A} and {B} rise together in the logs.','The passage makes no causal assertion about their relationship.'],
 ['{A} directly changes {C}.','{C} then changes {B}.','This is the only stated route, and there is no direct link from {A} to {B}.'],
 ['{C} independently drives both {A} and {B}.','Their association is not described as a direct causal link.'],
 ['A correlation between {A} and {B} was recorded.','The report leaves both causal direction and directness undetermined.'],
 ['{B} changes after {A} in the event log.','The author explicitly warns that temporal order alone does not establish a causal connection.'],
 ['The effect starting at {A} reaches {B} only after passing through {C}.','A direct connection between the requested pair is excluded.']],
'conflicting_sources':[
 ['Source one asserts a direct effect of {A} on {B}.','Source two asserts the reverse direct effect.','The sources have equal standing and no resolution is provided.'],
 ['The first account names {A} as the direct cause of {B}.','An equally credible account names {B} as the direct cause of {A}.','The dossier does not choose between them.'],
 ['One team says {B} is driven directly by {A}.','Another team says {A} is driven directly by {B}.','Neither account has priority in this record.'],
 ['Report one supports {A} directly causing {B}.','Report two explicitly rejects that relationship.','No adjudication is available.'],
 ['The manual says the direct causal arrow runs from {A} to {B}.','A correction disputes that arrow and supports the opposite direction.','The record does not establish which version is authoritative.'],
 ['Two unresolved descriptions concern {A} and {B}.','One assigns {A} the direct causal role.','The other assigns that role to {B} instead.']],
'missing_evidence':[
 ['The instrument lists {A}, {B}, and {C} as readings.','No relationship between them is described.'],
 ['{A} is displayed on one panel.','{B} is displayed on another panel.','The passage gives no causal link between the panels.'],
 ['A technician inspected {A}.','A different inspection recorded {B}.','No causal conclusion is documented.'],
 ['The report contains a value for {A} and a value for {B}.','It does not discuss how either quantity is produced.'],
 ['{A} was measured before lunch.','{B} was measured later.','The text does not connect either measurement to a causal mechanism.'],
 ['The terms {A} and {B} occur in the equipment inventory.','The inventory specifies neither causal direction nor a direct connection.']]
}
NAMES={'simple_engineering':['drive signal','actuator response','sensor offset'],
       'production_process':['feed setting','output reading','intermediate stage'],
       'elementary_physics':['input setting','measured response','intermediate signal']}
def canon(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
def digest(b):return hashlib.sha256(b).hexdigest().upper()
def csv_body(rows):
    s=io.StringIO(newline='');w=csv.DictWriter(s,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows);return s.getvalue().encode()
def build():
    ids=[json.loads(x) for x in (ROOT/'data/manifests/p1_v4_semantic_stress_reserved_identities.jsonl').read_text().splitlines()]
    public=[];private=[]
    for i,r in enumerate(ids):
        local=i%20;st=r['design_stratum'];names=NAMES[r['domain']]
        # Balanced presentation; no gold label inferred from this assignment.
        reverse=bool(r['seed']%2)
        for rendering in ('neutral_aliases','meaningful_names'):
            aliases=['Quantity K','Quantity M','Quantity R'] if rendering=='neutral_aliases' else names
            A,B=(aliases[1],aliases[0]) if reverse else (aliases[0],aliases[1])
            mapping={'A':A,'B':B,'C':aliases[2]}
            sentences=['This fictional case describes a stipulated process, not an empirical scientific finding.']+[s.format(**mapping) for s in TEMPLATES[st][local%6]]
            text=' '.join(sentences);start=0;numbered=[]
            for j,s in enumerate(sentences):
                numbered.append({'sentence_id':f'S{j+1:03d}','start':start,'end':start+len(s),'text':s});start+=len(s)+1
            record={'input_id':r['scenario_id']+'/'+rendering,'requested_pair':{'pair_id':'pair_001','A':aliases[0],'B':aliases[1]},
                'text':text,'text_sha256':digest(text.encode()),'sentences':numbered,
                'status':'AUTHORING_DRAFT_REQUIRES_HUMAN_REWRITE_AND_QA','provenance':'locally authored controlled drafting scaffold; no external document, SCM truth, API or human gold'}
            public.append(record)
            private.append({'input_id':record['input_id'],'design_stratum':st,'scaffold_index':local%6,'domain':r['domain'],
                'seed':r['seed'],'no_gold_label':True,'intended_design_is_not_annotation':True})
    out={PREFIX+'public_tasks_DRAFT.jsonl':b''.join(map(canon,public)),
         'data/manifests/p1_v4_semantic_stress_authoring_private_inventory.jsonl':b''.join(map(canon,private))}
    for annotator in ('A','B'):
        ordered=sorted(public,key=lambda r:digest((annotator+'|'+r['input_id']).encode()))
        rows=[{'input_id':r['input_id'],'text_sha256':r['text_sha256'],'pair_A':r['requested_pair']['A'],'pair_B':r['requested_pair']['B'],
            'numbered_text':'\n'.join('['+s['sentence_id']+'] '+s['text'] for s in r['sentences']),
            'annotator_id':'','direction':'','directness':'','epistemic_status':'','evidence_sentence_ids':'','evidence_spans':'','rationale':'','blind_attestation':''} for r in ordered]
        out[PREFIX+f'annotator_{annotator}_DRAFT.csv']=csv_body(rows)
    audit={'status':'PASS_AUTHORING_HANDOFF_DRAFT_NOT_CORPUS_OR_GOLD_FREEZE','scenarios':120,'renderings':240,
        'semantic_scaffolds':36,'independent_natural_documents':0,'materialized_SCMs':0,'gold_labels':0,
        'known_limitations':['36 reusable scaffolds; lexical variation is not sufficient evidence of linguistic independence',
            'human author must rewrite and review before final corpus freeze','cross-renderings must be separately annotated','no current evidence of end-to-end graph utility'],
        'gate':'BLOCKED_HUMAN_CORPUS_QA_BASELINE_IMPLEMENTATION_AND_GOLD_ANNOTATION',
        'source_hashes':{p:digest((ROOT/p).read_bytes()) for p in ['scripts/prepare_p1_v4_semantic_stress_annotation_kit.py','reports/annotation/semantic_stress_v1/HANDOFF.md','tests/test_p1_v4_semantic_stress_annotation_kit.py','data/manifests/p1_v4_semantic_stress_reserved_identities.jsonl']},
        'output_hashes':{p:digest(b) for p,b in out.items()},'API_calls':0,'discovery_fits':0,'Oracle_access':0,'holdout_access':0}
    out['data/manifests/p1_v4_semantic_stress_annotation_kit_audit.json']=canon(audit)
    return out,audit
if __name__=='__main__':
    out,audit=build();assert out==build()[0]
    for p,b in out.items():
        path=ROOT/p;path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists() and path.read_bytes()!=b:raise RuntimeError('write-once conflict '+p)
        path.write_bytes(b)
    print(json.dumps({k:v for k,v in audit.items() if not k.endswith('hashes')},indent=2))
