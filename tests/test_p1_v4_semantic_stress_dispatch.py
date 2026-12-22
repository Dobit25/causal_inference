from datetime import datetime, timezone, timedelta
from pathlib import Path
import sys
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from fourgraph import semantic_stress_dispatch as d

BEFORE=datetime(2026,11,20,23,59,59,tzinfo=timezone.utc)
AFTER=BEFORE+timedelta(seconds=1)
PLAN=[{'logical_id':f'synthetic/{n}','request_hash':f'fixture-{n}'} for n in range(10)]
IDS=[r['logical_id'] for r in PLAN]


def receipt(i=298,o=90,reason=40):
    return {'request_id':'synthetic','status':'completed','response':None,
            'usage':{'input_tokens':i,'output_tokens':o,'total_tokens':i+o,'reasoning_tokens':reason}}


def test_exact_reset_and_no_auto_resume(tmp_path):
    assert d.window(BEFORE)=='2026-11-20'
    assert d.window(AFTER)=='2026-11-21'
    ledger=d.Ledger(tmp_path/'ledger','plan')
    clock=iter([BEFORE,AFTER])
    sent=[]
    def send(r):
        sent.append(r['logical_id'])
        return receipt()
    with pytest.raises(d.Blocked,match='no automatic resume'):
        d.dispatch_slice(ledger,PLAN,IDS[:2],d.window(BEFORE),lambda:next(clock),send)
    assert sent==IDS[:1]
    d.dispatch_slice(ledger,PLAN,IDS[:2],d.window(AFTER),lambda:AFTER,send)
    assert sent==IDS[:2]
    assert ledger.totals(d.window(BEFORE))==(388,2*628_500)
    assert ledger.totals(d.window(AFTER))==(388,2*628_500)
    ledger.close()


def test_exact_daily_ceiling_pre_dispatch(tmp_path,monkeypatch):
    ledger=d.Ledger(tmp_path/'ledger','plan')
    sent=[]
    def send(r):
        sent.append(r['logical_id'])
        return receipt(400_000,8192)
    # Exercise production ceiling first.
    with pytest.raises(d.Blocked,match='token hard stop'):
        d.dispatch_slice(ledger,PLAN,IDS[:7],d.window(BEFORE),lambda:BEFORE,send)
    assert sent==IDS[:6]
    assert ledger.totals(d.window(BEFORE))[0]==6*408_192<d.DAILY
    # Test the equality boundary separately without changing the frozen config.
    monkeypatch.setattr(d,'DAILY',7*408_192)
    d.dispatch_slice(ledger,PLAN,IDS[6:7],d.window(BEFORE),lambda:BEFORE,send)
    assert ledger.totals(d.window(BEFORE))[0]==d.DAILY
    ledger.close()


def test_cost_persists_across_day_and_stops_before_dispatch(tmp_path):
    ledger=d.Ledger(tmp_path/'ledger','plan',budget_nano=d.RESERVED_NANOUSD)
    send=lambda _:receipt(400_000,8192)
    d.dispatch_slice(ledger,PLAN,IDS[:1],d.window(BEFORE),lambda:BEFORE,send)
    assert ledger.totals(d.window(AFTER))==(0,d.RESERVED_NANOUSD)
    with pytest.raises(d.Blocked,match='dollar hard stop'):
        d.dispatch_slice(ledger,PLAN,IDS[1:2],d.window(AFTER),lambda:AFTER,send)
    ledger.close()


@pytest.mark.parametrize('fault',['exception','no_usage','wrong_total','exceeds_reservation','incomplete','bad_reasoning'])
def test_fail_closed_persists_after_restart(tmp_path,fault):
    path=tmp_path/'ledger'
    ledger=d.Ledger(path,'plan')
    def send(_):
        r=receipt()
        if fault=='exception':raise TimeoutError('ambiguous')
        if fault=='no_usage':del r['usage']
        if fault=='wrong_total':r['usage']['total_tokens']+=1
        if fault=='exceeds_reservation':r=receipt(o=8193)
        if fault=='incomplete':r['status']='incomplete'
        if fault=='bad_reasoning':r['usage']['reasoning_tokens']=91
        return r
    with pytest.raises((TimeoutError,d.Blocked)):
        d.dispatch_slice(ledger,PLAN,IDS[:1],d.window(BEFORE),lambda:BEFORE,send)
    ledger.close()
    ledger=d.Ledger(path,'plan')
    assert ledger.totals(d.window(BEFORE))==(d.RESERVED_TOKENS,d.RESERVED_NANOUSD)
    with pytest.raises(d.Blocked,match='unresolved'):
        d.dispatch_slice(ledger,PLAN,IDS[1:2],d.window(AFTER),lambda:AFTER,lambda _:pytest.fail('transport called'))
    ledger.close()


def test_atomic_reservation_blocks_second_worker_and_resume_reuses_cache(tmp_path):
    path=tmp_path/'ledger'
    first=d.Ledger(path,'plan')
    other=d.Ledger(path,'plan')
    assert first.reserve(PLAN[0],BEFORE,d.window(BEFORE)) is None
    with pytest.raises(d.Blocked,match='unresolved'):
        other.reserve(PLAN[1],BEFORE,d.window(BEFORE))
    cached=first.settle(PLAN[0],receipt())
    first.close();other.close()
    restarted=d.Ledger(path,'plan')
    got=d.dispatch_slice(restarted,PLAN,IDS[:1],d.window(AFTER),lambda:AFTER,lambda _:pytest.fail('duplicate call'))
    assert got==[cached]
    with pytest.raises(d.Blocked,match='identity drift'):
        restarted.reserve(dict(PLAN[0],request_hash='drift'),AFTER,d.window(AFTER))
    restarted.close()
    with pytest.raises(d.Blocked,match='budget drift'):
        d.Ledger(path,'plan',budget_nano=d.CEILING_NANOUSD-1)
