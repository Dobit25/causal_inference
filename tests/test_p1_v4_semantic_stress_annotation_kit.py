import importlib.util
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location('kit',ROOT/'scripts/prepare_p1_v4_semantic_stress_annotation_kit.py')
m=importlib.util.module_from_spec(s);s.loader.exec_module(m)

def test_counts_and_determinism():
    out,a=m.build();assert out==m.build()[0]
    assert a['renderings']==240 and a['gold_labels']==0
    assert a['status'].endswith('NOT_CORPUS_OR_GOLD_FREEZE')

def test_spans_hashes_and_pair_mentions():
    out,_=m.build();rows=[json.loads(x) for x in out[m.PREFIX+'public_tasks_DRAFT.jsonl'].splitlines()]
    assert len({r['input_id'] for r in rows})==240
    for r in rows:
        assert m.digest(r['text'].encode())==r['text_sha256']
        assert r['requested_pair']['A'] in r['text'] and r['requested_pair']['B'] in r['text']
        assert 'Within this process, changes in' not in r['text']
        assert all(r['text'][s['start']:s['end']]==s['text'] for s in r['sentences'])
        assert 'direction' not in r and 'design_stratum' not in r

def test_forms_blind_and_no_prefilled_labels():
    import csv,io
    out,_=m.build();orders=[]
    for name in ('A','B'):
        rows=list(csv.DictReader(io.StringIO(out[m.PREFIX+f'annotator_{name}_DRAFT.csv'].decode())))
        assert len(rows)==240 and all(not r['direction'] and not r['annotator_id'] and not r['blind_attestation'] for r in rows)
        assert 'design_stratum' not in rows[0]
        orders.append([r['input_id'] for r in rows])
    assert orders[0]!=orders[1]
