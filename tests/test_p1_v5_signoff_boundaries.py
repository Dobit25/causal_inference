from fractions import Fraction as F
from fourgraph.p1_v5_scoring_core import score_cell_a
from fourgraph.p1_v5_scoring_sensitivity import sensitivity


def test_fallback_rq2_tipping_order_statistic():
    scenes, rows, labels = {}, [], {}
    for i in range(80):
        s = f"FIXTURE_{i:02}"
        scenes[s] = dict(scm_count=1,supported_pairs=1,non_supported_pairs=1)
        for edge, sup in [(("A","B"), True), (("A","C"), False)]:
            labels[s,edge] = sup
            for m in (("p1v5","parser","llm_only") if sup else ("parser","llm_only")):
                rows.append(dict(scene=s,method=m,edge=edge,score=(1 if sup else 2,),
                                 supported=sup,rq2_eligible=True,rq1_error=not sup))
    audits = {k:(v,False) for k,v in labels.items() if k != ("FIXTURE_00",("A","C"))}
    draws = [[0]*80]*220 + [[1]*80]*9780
    for tail, expected in [(F(1,40),"not reached"),(F(1,50),"1")]:
        settings=dict(rq2_tails=dict.fromkeys(("rq2_parser","rq2_llm_only"),tail))
        primary=score_cell_a(rows,scenes,[],draws,**settings)
        out=sensitivity(rows,scenes,[],draws,labels,audits,primary,**settings)
        for name in settings["rq2_tails"]:
            assert primary[name]["lower"] == "1"
            assert out["tipping"][name]["rho_star"] == expected


def test_empty_denominator_and_both():
    scenes={f"FIXTURE_{i:02}":dict(scm_count=1,supported_pairs=1,non_supported_pairs=int(i>=2)) for i in range(80)}
    rows=[dict(scene=s,edge=("A","B"),method=m,score=(1,),supported=True,
               rq1_error=False,rq2_eligible=True) for i,s in enumerate(scenes) if i!=1
          for m in ("p1v5","parser","llm_only")]
    result=score_cell_a(rows,scenes,[],[[0]*80]*123+[[1]*80]*234+[[2]*80]*9643,report=True)
    for name in ("rq2_parser","rq2_llm_only"):
        summary=result["bootstrap"]["contrasts"][name]
        counts=summary["empty_reasons"]
        assert [counts[k]["count"] for k in ("zero_match","empty_non_supported","both")] == [0,123,234]
        assert summary["empty_draws"] == 357
        assert sum(F(v["rate"]) for v in counts.values()) == F(357,10000)
def test_naive_frozen_point_and_reference_denominator():
    from fourgraph.p1_v5_descriptive_report import cell_a_point_report
    from fourgraph.p1_v5_scoring_replay import digest
    import pytest
    cs, ps = [], []
    for method, pub in (("p1v5",[["A","B"]]),("bootstrap",[]),
                        ("naive_hybrid",[["A","B"],["A","C"]])):
        c=dict(scene="FIXTURE_0",method=method,scm_edges=[["A","B"],["B","C"]],
               nodes=list("ABC"),parent_pairs=[["A","B"],["A","C"]],
               queried_pairs=[["A","B"],["A","C"]],supported=[["A","B"]])
        cs.append(c)
        ps.append(dict(scene=c["scene"],method=method,context_sha256=digest(c),published=pub))
    r=cell_a_point_report(cs,ps)
    assert r["delta_cmax_p1v5_minus_bootstrap"]=="1/2"
    assert r["points"]["naive_hybrid"]["risk"]=="1/2"
    ps[-1]["published"].pop()
    with pytest.raises(ValueError,match="cannot abstain"):
        cell_a_point_report(cs,ps)
