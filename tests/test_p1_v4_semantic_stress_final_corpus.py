import copy
import importlib.util
import json
import sys
from pathlib import Path
import pytest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
spec=importlib.util.spec_from_file_location('freeze_corpus',ROOT/'scripts/freeze_p1_v4_semantic_stress_final_corpus.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def test_source_scope_replay_and_public_separation():
    out,a=m.build();assert out==m.build()[0]
    tasks=[json.loads(x) for x in out[m.OUT+'public_tasks_FINAL.jsonl'].splitlines()]
    assert len(tasks)==240 and len({t['input_id'].split('/')[0] for t in tasks})==120
    assert all(set(t)=={'input_id','requested_pair','text','text_sha256','sentences','status'} for t in tasks)
    assert a['gold_labels_created']==a['API_calls']==0

def test_final_manifest_loader_compatible(tmp_path):
    from semantic_stress_annotation_tools import load_corpus
    out,_=m.build()
    for name in ('public_tasks_FINAL.jsonl','corpus_manifest_FINAL.json'):(tmp_path/name).write_bytes(out[m.OUT+name])
    assert len(load_corpus(tmp_path/'corpus_manifest_FINAL.json'))==240

@pytest.mark.parametrize('field,value',[('qa_status','PENDING'),('qa_id',''),('pair_A','other'),('edited_text','')])
def test_invalid_source_fails_closed(field,value):
    rows=m.workbook_rows((ROOT/m.SOURCE).read_bytes())
    originals={r['input_id']:r for r in map(json.loads,(ROOT/'reports/annotation/semantic_stress_v1/public_tasks_DRAFT.jsonl').read_text().splitlines())}
    rows=copy.deepcopy(rows);rows[0][field]=value
    with pytest.raises(ValueError):m.validate_rows(rows,originals)

def test_sentence_offsets_preserve_unicode_and_whitespace():
    text='  First α.\nNext β? Last γ!  '
    rows=m.segment(text)
    assert len(rows)==3
    assert all(text[s['start']:s['end']]==s['text'] for s in rows)
