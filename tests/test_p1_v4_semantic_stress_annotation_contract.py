import csv
import importlib.util
import io
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('stress_freeze',ROOT/'scripts/freeze_p1_v4_semantic_stress_annotation_contract.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def test_deterministic_and_no_fabricated_gold():
    a,audit=m.build();assert a==m.build()[0]
    assert not audit['gold_freeze_pass'] and not audit['API_authorization_eligible']
    assert audit['independent_annotations']==audit['materialized_texts']==0

def test_balanced_unique_reservations():
    out,_=m.build();rows=[json.loads(x) for x in out['data/manifests/p1_v4_semantic_stress_reserved_identities.jsonl'].splitlines()]
    assert len({r['scenario_id'] for r in rows})==len({r['seed'] for r in rows})==120
    assert len({x for r in rows for x in r['input_ids']})==240
    assert all(sum(r['design_stratum']==s for r in rows)==20 for s in {r['design_stratum'] for r in rows})

def test_annotation_exports_blank_and_stratum_blind():
    out,_=m.build()
    for p,b in out.items():
        if not p.endswith('.csv'):continue
        rows=list(csv.DictReader(io.StringIO(b.decode())))
        assert len(rows)==240
        assert all(all(not v for k,v in r.items() if k!='input_id') for r in rows)
        assert 'design_stratum' not in rows[0]
