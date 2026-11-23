from itertools import permutations
from fractions import Fraction

from fourgraph.p1_v5_scoring_replay import canonical, digest, score_simulation_fixture, score_test_fixture
from fourgraph.p1_v5_simulation_fixture_dgp import fixture_dgp, prior_prefix
from fourgraph.p1_v5_simulation_harness import CELLS


def test_j6_interior_tie_exact_expectation():
    errors = [0, 1, 0, 1, 0]
    # First edge is in a higher bin; ceil(2*5/5)=2 includes one
    # of four tied edges, exactly two of which are errors.
    totals = []
    for order in permutations(range(4)):
        items = [(0, 9, 0)] + [(i+1, 4, k) for i,k in enumerate(order)]
        selected = prior_prefix(items, 2, 10, True)
        assert len(selected) == 2 and selected[0][0] == 0
        totals.append(sum(errors[i] for i,_,_ in selected))
    assert Fraction(sum(totals), 2*len(totals)) == Fraction(1,4)


def test_all_cells_replay_and_rq_specific_perturbations():
    for cell in CELLS:
        for rq in (1, 2):
            a = fixture_dgp(cell, rq=rq)
            assert a == fixture_dgp(cell, rq=rq)
            records, priors = a
            assert len(records) == 320 and len(priors) == 400
            if cell == "J5":
                assert len(records[-1]["context"]["scm_edges"]) == 35
            if cell.startswith("F") and rq == 2:
                per_scene = {(r["context"]["scene"],r["context"]["method"]):r["prediction"] for r in records}
                cutoff = {"F1":16,"F2":15,"F3":14,"F4":19}[cell]
                for (s,m), p in per_scene.items():
                    if m == "parser" or (cell == "F4" and m == "llm_only"):
                        primary = per_scene[s,"p1v5"]
                        assert p["published"] == [e for e,(k,) in zip(primary["published"],primary["scores"]) if k>=cutoff]
    for cell, method in (("P2","parser"),("P3","llm_only")):
        a,_ = fixture_dgp(cell, rq=1)
        b,_ = fixture_dgp(cell, rq=2)
        # P2 changes no supported outputs; P3's RQ1 reversal perturbation
        # must not leak into the RQ2 construction.
        for x,y in zip(a,b):
            if x["context"]["method"] != method:
                assert x == y
            elif cell == "P2":
                assert all(e in y["prediction"]["published"] for e in x["prediction"]["published"])


def test_j6_generated_fixture_through_shared_scorer():
    records, priors = fixture_dgp("J6")
    c,p = ([r[k] for r in records] for k in ("context","prediction"))
    # Fixed diagnostic indices only, not a generated bootstrap experiment.
    draws = [list(range(80))] * 10000
    sim = score_simulation_fixture(records, priors, draws)
    test = score_test_fixture(c,p,priors,draws,digest([p,priors]))
    assert canonical(sim) == canonical(test)
    print("J6 fixture inputs/results:", digest([records,priors]), digest(sim))
