from copy import deepcopy
from fractions import Fraction
import numpy as np
import pytest
from fourgraph import p1_v5_simulation_harness as h
from fourgraph.p1_v5_simulation_fixture_dgp import fixture_dgp
from fourgraph.p1_v5_scoring_replay import digest, canonical, score_simulation_fixture


@pytest.mark.parametrize("cell", ["P3", "F4"])
def test_paired_rq_contract(monkeypatch, cell):
    # Known scene weights only, not an inferential run.
    draws = np.tile(np.arange(80), (10000, 1))
    monkeypatch.setattr(h, "paired_draws", lambda *args: draws)
    one, two = [fixture_dgp(cell, phase="CAL", rq=r) for r in (1, 2)]
    # Hand oracle: RQ1 reader reverses every published direction; RQ2
    # reader/parser exactly copy the primary (matched UDR difference zero).
    for stream, wrong in [(one, True), (two, False)]:
        for rec in stream[0]:
            c = rec["context"]
            edges = c["supported"][:2]
            if wrong and c["method"] == "llm_only":
                edges = [e[::-1] for e in edges]
            rec["prediction"].update(published=edges, scores=[[1]]*len(edges))
    item = h.paired_fixture_study("CAL", cell, 0, one, two)
    def tally(x):
        return h.score_fixture_tally("CAL", cell, [0], [x], dict.fromkeys(("rq1","rq2"),Fraction(1)))
    result = tally(item)
    got = result["rows"][0]["decisions"]
    assert got["rq1_llm_only"]["lower"] == "1"
    assert got["rq2_llm_only"]["effect"] == got["rq2_parser"]["effect"] == "0"
    for stream, keys in ((one,h.RQ1),(two,h.RQ2)):
        standalone = score_simulation_fixture(*stream, draws.tolist())
        assert all(got[k] == standalone[k] for k in keys)
    assert canonical(result) == canonical(tally(item))
    verify = h.paired_fixture_study("VERIFY", cell, 0, one, two)
    v = h.score_fixture_tally("VERIFY", cell, [0], [verify],
                              dict(rq1=Fraction(4,5), rq2=Fraction(1)))
    bounds = v["rows"][0]["bound_report"]["rq1_llm_only"]
    assert bounds["nominal"]["alpha"] == "1/60"
    assert bounds["selected"]["alpha"] == "1/75"
    assert bounds["selected"]["lower"] == bounds["nominal"]["lower"] == "1"
    print(cell, "paired replay:", digest(result))
    def forbidden(*args, **kwargs):
        pytest.fail("scoring before contract validation")
    monkeypatch.setattr("fourgraph.p1_v5_scoring_replay.score_simulation_fixture", forbidden)
    for fault in ("missing","swap","scene","draw"):
        bad = deepcopy(item)
        parts = bad["parts"]
        if fault == "missing":
            del parts["rq2"]
        elif fault == "swap":
            parts["rq1"], parts["rq2"] = parts["rq2"], parts["rq1"]
        elif fault == "scene":
            parts["rq2"]["records"][0]["context"]["scene"] += "_wrong"
        else:
            parts["rq2"]["draws_sha256"] = "0"*64
        bad.update(payload_sha256=digest(parts), rq_hashes={k:digest(v) for k,v in parts.items()})
        with pytest.raises(ValueError):
            tally(bad)
