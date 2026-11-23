from fourgraph.p1_v5_simulation_harness import (
    ALL, _cutoff_counts, _null_diagnostics, classify_study, assess_counts)


def test_phase_diagnostics_without_changing_family_gate():
    part=dict(records=[dict(context=dict(method="p1v5"),prediction=dict(scores=[[2],[2],[1]]))],
              priors=[dict(threshold=i,published=[0]*i) for i in range(1,4)])
    decisions={k:dict(na=None,favorable=k in ALL[:2]) for k in ALL}
    decisions["rq1_prior"]=dict(na="NA",favorable=False)
    flags=classify_study("J6",decisions)
    assert flags["null"]==dict(rq1=True,rq2=False)
    for matched, interior in (([1,2,3],1),([2,3],0),([],0)):
        row=dict(decisions=decisions,cutoffs=_cutoff_counts(part,matched))
        d=_null_diagnostics("J6",[row])
        assert sum(x["rejected"] for x in d["null_contrasts"].values())==2
        assert d["null_contrasts"]["rq1_prior"]["rejection_given_eligible"] is None
        assert d["cutoffs"]==dict(studies=1,eligible=len(matched),interior=interior,
            studies_with_interior=interior,interpretation="INTERPRETABLE" if interior else "NOT_INTERPRETABLE_NO_INTERIOR")
        # Full-size synthetic tallies only; no scored studies generated.
        full=_null_diagnostics("J6",[row]*5000)
        check=assess_counts("J6",5000,dict(rq1=5000,rq2=0),{},diagnostics=full)
        assert check["diagnostics"]==full and not check["passed"]
def test_j6_paired_phase_tally(monkeypatch):
    from fractions import Fraction
    import numpy as np
    from fourgraph import p1_v5_simulation_harness as h
    from fourgraph.p1_v5_simulation_fixture_dgp import fixture_dgp
    from fourgraph.p1_v5_scoring_replay import digest
    monkeypatch.setattr(h,"paired_draws",lambda *key: np.tile(np.arange(80),(10000,1)))
    streams=[fixture_dgp("J6",phase="NOMINAL",rq=i) for i in (1,2)]
    item=h.paired_fixture_study("NOMINAL","J6",0,*streams)
    phase=h._score_phase_fixture_tallies(("NOMINAL",{"J6":[item]}),
                                         dict.fromkeys(("rq1","rq2"),Fraction(1)))
    c=phase["J6"]["diagnostics"]["cutoffs"]
    assert 0<c["interior"]<c["eligible"]==5
    print("J6 phase diagnostics replay:",digest(phase))
