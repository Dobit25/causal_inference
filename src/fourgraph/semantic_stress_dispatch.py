"""Persistent dispatch controls; transport is injected, never imported here."""
from contextlib import contextmanager
from datetime import datetime, timedelta
import json
import sqlite3
from zoneinfo import ZoneInfo

DAILY = 2_500_000
CEILING_NANOUSD = 18_000_000_000
RESERVED_TOKENS = 408_192
RESERVED_NANOUSD = 336_864_000


def window(now):
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError('timezone-aware timestamp required')
    local = now.astimezone(ZoneInfo('Asia/Ho_Chi_Minh'))
    return (local - timedelta(hours=7)).date().isoformat()


class Blocked(RuntimeError):
    pass


class Ledger:
    def __init__(self, path, plan_hash, budget_nano=CEILING_NANOUSD):
        if type(budget_nano) is not int or not 0 < budget_nano <= CEILING_NANOUSD:
            raise ValueError('Invalid available study budget')
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.execute('PRAGMA synchronous=FULL')
        with self.transaction():
            self.db.execute('CREATE TABLE IF NOT EXISTS policy (id INTEGER PRIMARY KEY CHECK(id=1),plan TEXT,budget INTEGER)')
            self.db.execute("""CREATE TABLE IF NOT EXISTS attempts (
                id TEXT PRIMARY KEY, request_hash TEXT NOT NULL, window TEXT NOT NULL,
                dispatched_at TEXT NOT NULL, state TEXT NOT NULL, tokens INTEGER NOT NULL,
                nano INTEGER NOT NULL, cache TEXT)""")
            self.db.execute('INSERT OR IGNORE INTO policy VALUES (1,?,?)',(plan_hash,budget_nano))
            if self.db.execute('SELECT plan,budget FROM policy WHERE id=1').fetchone() != (plan_hash,budget_nano):
                raise Blocked('ledger plan or cumulative budget drift')
        self.budget = budget_nano

    def close(self):
        self.db.close()

    @contextmanager
    def transaction(self):
        self.db.execute('BEGIN IMMEDIATE')
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def totals(self, day):
        tokens, spend = self.db.execute(
            'SELECT COALESCE(SUM(CASE WHEN window=? THEN tokens ELSE 0 END),0), COALESCE(SUM(nano),0) FROM attempts',
            (day,)).fetchone()
        return tokens, spend

    def reserve(self, row, now, permitted_window):
        day = window(now)
        if day != permitted_window:
            raise Blocked('07:00 rollover: no automatic resume')
        with self.transaction():
            if self.db.execute("SELECT 1 FROM attempts WHERE state!='settled' LIMIT 1").fetchone():
                raise Blocked('unresolved reservation; no retry or further dispatch')
            previous = self.db.execute('SELECT request_hash,cache FROM attempts WHERE id=?',(row['logical_id'],)).fetchone()
            if previous:
                if previous[0] != row['request_hash']:
                    raise Blocked('logical request identity drift')
                return json.loads(previous[1])
            tokens, spend = self.totals(day)
            if tokens + RESERVED_TOKENS > DAILY:
                raise Blocked('daily token hard stop before dispatch')
            if spend + RESERVED_NANOUSD > self.budget:
                raise Blocked('cumulative dollar hard stop before dispatch')
            self.db.execute('INSERT INTO attempts VALUES (?,?,?,?,?,?,?,NULL)',
                (row['logical_id'],row['request_hash'],day,now.isoformat(),'reserved',RESERVED_TOKENS,RESERVED_NANOUSD))
        return None

    def settle(self, row, receipt):
        if not isinstance(receipt,dict) or receipt.get('status')!='completed' or not receipt.get('request_id') or 'response' not in receipt:
            raise Blocked('missing or ambiguous completion; reservation retained')
        u=receipt.get('usage')
        keys=('input_tokens','output_tokens','total_tokens')
        if not isinstance(u,dict) or any(type(u.get(k)) is not int or u[k]<0 for k in keys):
            raise Blocked('missing or invalid provider usage; reservation retained')
        i,o,t=(u[k] for k in keys)
        r=u.get('reasoning_tokens')
        if t!=i+o or i>400_000 or o>8192 or (r is not None and (type(r) is not int or not 0<=r<=o)):
            raise Blocked('inconsistent provider usage; reservation retained')
        cost=i*750+o*4500
        # Preserve a completed malformed model response as an observed outcome.
        cache={**receipt,'logical_id':row['logical_id'],'request_hash':row['request_hash'],
               'billed_upper_nano_usd':cost}
        value=json.dumps(cache,sort_keys=True,allow_nan=False)
        with self.transaction():
            found=self.db.execute("UPDATE attempts SET state='settled', tokens=?, nano=?, cache=? "
                "WHERE id=? AND request_hash=? AND state='reserved'",(t,cost,value,row['logical_id'],row['request_hash']))
            if found.rowcount!=1:
                raise Blocked('no matching reservation to settle')
        return cache


def dispatch_slice(ledger, plan, exact_ids, permitted_window, clock, transport):
    """A caller must authorize the exact slice first. Never retries the transport."""
    indexed={r['logical_id']:r for r in plan}
    if (not exact_ids or len(indexed)!=len(plan) or len(set(exact_ids))!=len(exact_ids)
            or any(i not in indexed for i in exact_ids)):
        raise Blocked('invalid execution slice')
    receipts=[]
    for identity in exact_ids:
        row=indexed[identity]
        cached=ledger.reserve(row,clock(),permitted_window)
        if cached is None:
            # Any exception leaves the durable reservation globally blocking.
            cached=ledger.settle(row,transport(row))
        receipts.append(cached)
    return receipts
