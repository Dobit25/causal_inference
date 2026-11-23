"""Exact two-scene diagnostic; not a simulation cell or production DGP."""
from fractions import Fraction as F
from itertools import product

from fourgraph.p1_v5_scoring_core import _prior
from fourgraph.p1_v5_simulation_fixture_dgp import prior_prefix
from fourgraph.p1_v5_scoring_replay import digest


def expected_match(scope, probabilities, weights):
    # Five tied high edges in A and five tied low edges in B. q=2
    # retains four pooled high edges, or two edges in each scene.
    edges = [(i, 9 if i < 5 else 0, i) for i in range(10)]
    by_scene = {"A":edges[:5], "B":edges[5:]}
    selected = (prior_prefix(edges, 2, 10, True) if scope == "pooled"
                else sum((prior_prefix(v, 2, 10, True) for v in by_scene.values()), []))
    counts = {s:sum(e in selected for e in v) for s,v in by_scene.items()}
    expectation = F(0)
    for a, b in product((0,1), repeat=2):
        # Within each bin couple errors for enumeration. The expectation
        # depends only on the marginal error rates, not this coupling.
        mass = (probabilities[0] if a else 1-probabilities[0]) * (
            probabilities[1] if b else 1-probabilities[1])
        primary = [(5*weights[s], 5*weights[s]*e)
                   for s,e in (("A",a),("B",b)) if weights[s]]
        matches = _prior(primary, [(2, dict(A=(), B=()),
                          {"A":(counts["A"], counts["A"]*a),
                           "B":(counts["B"], counts["B"]*b)})], weights)
        if not matches:
            return None
        expectation += mass * matches[0][1]
    return str(expectation)


def test_j4_j6_cutoff_scope_through_exact_prior_matching():
    rows = {}
    for cell, rates in (("J4",(F(1,5),F(1,5))), ("J6",(F(19,200),F(8,25)))):
        rows[cell] = {scope: [expected_match(scope, rates, dict(A=a,B=b))
                             for a,b in ((1,1),(2,0),(0,2))]
                      for scope in ("pooled","scene")}
    assert rows == {
        "J4": {"pooled":["0","0",None], "scene":["0","0","0"]},
        "J6": {"pooled":["0","0",None], "scene":["9/80","0","0"]},
    }
    print("cutoff fixture SHA-256:", digest(rows))


def test_frozen_pooled_prior_deduplicates_and_rematches():
    edges = [(("A" if k < 5 else "B", k), 9 if k < 5 else 0, k) for k in range(10)]
    thresholds = []
    for q in (1, 2, 3):
        keys = [key for key, _, _ in prior_prefix(edges, q, 10, True)]
        constraints = {s: tuple(k for name, k in keys if name == s) for s in ("A", "B")}
        counts = {s: (len(v), 0 if s == "A" else len(v)) for s, v in constraints.items()}
        thresholds.append((q, constraints, counts))
    for weights, primary, expected, statuses in (
        (dict(A=1, B=1), [(5, 0), (5, 5)], [(1, 0), (2, 0), (3, 0)], ["matched"]*3),
        (dict(A=0, B=2), [(10, 10)], [(3, 0)], ["undefined_risk", "duplicate", "matched"]),
    ):
        inventory = []
        assert _prior(primary, thresholds, weights, inventory=inventory) == expected
        assert [row["status"] for row in inventory] == statuses
