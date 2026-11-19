"""Freeze user-QA-attested authored text; no labels, inference or gold creation."""
import hashlib
import json
import re
import sys
from pathlib import Path
from xml.etree import ElementTree as E
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from fourgraph.semantic_stress_tooling import validate_task

SOURCE='reports/annotation/semantic_stress_v1/corpus_working_v2_authored_v2_qa.xlsx'
OUT='reports/annotation/semantic_stress_final_v1/'
NS={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def sha(b):return hashlib.sha256(b).hexdigest().upper()
def canon(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()

def workbook_rows(body):
    import io
    with ZipFile(io.BytesIO(body)) as z:
        wb=E.fromstring(z.read('xl/workbook.xml'))
        sheet=next(x for x in wb.findall('s:sheets/s:sheet',NS) if x.get('name')=='Bien_tap')
        rid=sheet.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')
        rels=E.fromstring(z.read('xl/_rels/workbook.xml.rels'))
        target=next(x.get('Target') for x in rels if x.get('Id')==rid)
        path=target.lstrip('/') if target.startswith('/') else 'xl/'+target
        strings=[''.join(si.itertext()) for si in E.fromstring(z.read('xl/sharedStrings.xml')).findall('s:si',NS)] if 'xl/sharedStrings.xml' in z.namelist() else []
        rows=[]
        for row in E.fromstring(z.read(path)).findall('s:sheetData/s:row',NS):
            result={}
            for c in row.findall('s:c',NS):
                if c.find('s:f',NS) is not None:raise ValueError('formulas not accepted as source text')
                ref=re.sub(r'\d+$','',c.get('r'));v=c.find('s:v',NS);inline=c.find('s:is',NS)
                result[ref]=strings[int(v.text)] if c.get('t')=='s' and v is not None else ''.join(inline.itertext()) if inline is not None else v.text if v is not None else ''
            rows.append(result)
    expected=['input_id','scenario_id','rendering','pair_A','pair_B','original_text','edited_text','author_id','qa_id','qa_status','qa_notes']
    if [rows[0].get(chr(65+i)) for i in range(11)]!=expected:raise ValueError('header drift')
    return [{name:r.get(chr(65+i),'') for i,name in enumerate(expected)} for r in rows[1:]]

def segment(text):
    # Explicit frozen rule; preserve original text including whitespace.
    result=[];start=0
    boundaries=[m.start() for m in re.finditer(r'(?<=[.!?])\s+',text)]+[len(text)]
    for end in boundaries:
        a=start
        while a<end and text[a].isspace():a+=1
        b=end
        while b>a and text[b-1].isspace():b-=1
        if b>a:result.append({'sentence_id':f'S{len(result)+1:03d}','start':a,'end':b,'text':text[a:b]})
        start=end
    return result

def validate_rows(rows,originals):
    if len(rows)!=240 or len({r['input_id'] for r in rows})!=240 or {r['input_id'] for r in rows}!=set(originals):raise ValueError('exact 240 input identity mismatch')
    for r in rows:
        old=originals[r['input_id']]
        if r['input_id']!=r['scenario_id']+'/'+r['rendering']:raise ValueError('scenario/rendering mapping drift')
        if (r['pair_A'],r['pair_B'],r['original_text'])!=(old['requested_pair']['A'],old['requested_pair']['B'],old['text']):raise ValueError('original identity/pair/text drift')
        if not r['edited_text'].strip():raise ValueError('blank edited text')
        if r['qa_id']!='qa_1' or r['qa_status']!='PASS':raise ValueError('required user QA attestation missing')
    by={r['input_id']:r for r in rows}
    for r in rows:
        if r['rendering']!='meaningful_names':continue
        third={'drive signal':'sensor offset','feed setting':'intermediate stage','input setting':'intermediate signal'}[r['pair_A']]
        normalized=r['edited_text'].replace(r['pair_A'],'Quantity K').replace(r['pair_B'],'Quantity M').replace(third,'Quantity R')
        if normalized!=by[r['scenario_id']+'/neutral_aliases']['edited_text']:raise ValueError('mechanical rendering mismatch')

def build():
    body=(ROOT/SOURCE).read_bytes();rows=workbook_rows(body)
    draft_path='reports/annotation/semantic_stress_v1/public_tasks_DRAFT.jsonl'
    original={r['input_id']:r for r in map(json.loads,(ROOT/draft_path).read_text().splitlines())}
    validate_rows(rows,original)
    public=[];provenance=[]
    for r in sorted(rows,key=lambda x:x['input_id']):
        text=r['edited_text']
        task={'input_id':r['input_id'],'requested_pair':{'pair_id':'pair_001','A':r['pair_A'],'B':r['pair_B']},
            'text':text,'text_sha256':sha(text.encode()),'sentences':segment(text),'status':'FROZEN_FOR_ANNOTATION'}
        validate_task(task)
        assert re.sub(r'\s+','', ''.join(s['text'] for s in task['sentences']))==re.sub(r'\s+','',text)
        public.append(task)
        provenance.append({'input_id':r['input_id'],'source_workbook_sha256':sha(body),'author_id_as_recorded':r['author_id'],
            'qa_id':r['qa_id'],'qa_status':r['qa_status'],'qa_notes':r['qa_notes'],
            'QA_basis':'user-declared human QA; values entered by assistant at user request; not independent AI sign-off',
            'source_text_kind':'controlled authored text; natural-source generalization not established'})
    tasks_body=b''.join(map(canon,public))
    manifest={'status':'FROZEN_CORPUS_FOR_ANNOTATION','version':'P1V4_SEMANTIC_STRESS_FINAL_V1',
        'tasks_path':'public_tasks_FINAL.jsonl','tasks_sha256':sha(tasks_body),'exact_input_ids':[r['input_id'] for r in public],
        'scenarios':120,'inputs':240,'source_workbook_sha256':sha(body),
        'sentence_rule':'[.!?] followed by whitespace; original text preserved; Unicode code-point offsets; end-exclusive',
        'gold_labels_frozen':False,'API_authorized':False}
    outputs={OUT+'public_tasks_FINAL.jsonl':tasks_body,OUT+'corpus_manifest_FINAL.json':canon(manifest),
        OUT+'coordinator_only/source_workbook_QA_snapshot.xlsx':body,
        OUT+'coordinator_only/provenance.jsonl':b''.join(map(canon,provenance))}
    audit={'checkpoint':'P1_V4_SEMANTIC_STRESS_CORPUS_FREEZE','status':'PASS_CORPUS_FROZEN_NOT_GOLD',
        'exact_scenarios':120,'exact_inputs':240,'QA_PASS_rows':240,'mechanically_matching_rendering_pairs':120,
        'source_workbook_path':SOURCE,'source_workbook_sha256':sha(body),'source_workbook_unchanged':True,
        'edited_text_preserved_exactly':True,'duplicate_inputs':0,'sentence_count':sum(len(r['sentences']) for r in public),
        'human_QA_basis':'user attestation qa_1/PASS; no invented signature or independent human audit by assistant',
        'original_author_id_values':sorted({r['author_id'] for r in rows}),
        'limitations':['controlled text, not natural-source documents','repeated lexical cues may permit rule shortcuts','mechanical rendering match is not a proof of semantic equivalence'],
        'output_hashes':{p:sha(b) for p,b in outputs.items()},
        'source_hashes':{p:sha((ROOT/p).read_bytes()) for p in (SOURCE,draft_path,'scripts/freeze_p1_v4_semantic_stress_final_corpus.py','tests/test_p1_v4_semantic_stress_final_corpus.py')},
        'API_calls':0,'discovery_fits':0,'gold_labels_created':0,'Oracle_access':0,'holdout_access':0}
    outputs['data/manifests/p1_v4_semantic_stress_final_corpus_audit.json']=canon(audit)
    return outputs,audit

if __name__=='__main__':
    outputs,audit=build();assert outputs==build()[0]
    for p,b in outputs.items():
        target=ROOT/p;target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists() and target.read_bytes()!=b:raise ValueError('write-once conflict '+p)
        target.write_bytes(b)
    assert sha((ROOT/SOURCE).read_bytes())==audit['source_workbook_sha256']
    print(json.dumps({k:v for k,v in audit.items() if not k.endswith('hashes')},indent=2))
