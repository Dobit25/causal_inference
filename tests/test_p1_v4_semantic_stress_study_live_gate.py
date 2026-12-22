import json
from datetime import datetime, timezone
from pathlib import Path
import sys
import pytest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import run_p1_v4_semantic_stress_study as r

NOW=datetime(2026,11,20,1,tzinfo=timezone.utc)
NEXT=datetime(2026,11,21,0,tzinfo=timezone.utc)

def test_gate_requires_exact_authorization_and_window(tmp_path,monkeypatch):
    path=tmp_path/'auth'
    monkeypatch.setattr(r,'AUTH',path)
    expected=r.authorization([{'logical_id':'a'}],{'plan':'pin'})
    with pytest.raises(r.d.Blocked,match='missing'):
        r.require_auth(expected,NOW)
    path.write_text(json.dumps(expected))
    r.require_auth(expected,NOW)
    with pytest.raises(r.d.Blocked,match='expired'):
        r.require_auth(expected,NEXT)
    path.write_text(json.dumps({**expected,'exact_logical_ids':['different']}))
    with pytest.raises(r.d.Blocked,match='drift'):
        r.require_auth(expected,NOW)

def test_charge_prior_usage_once_across_restart(tmp_path):
    path=tmp_path/'test.sqlite'
    ledger=r.d.Ledger(path,'test-plan')
    r.charge_preflight(ledger)
    ledger.close()
    ledger=r.d.Ledger(path,'test-plan')
    r.charge_preflight(ledger)
    assert ledger.totals(r.WINDOW)==(388,628500)
    ledger.close()
