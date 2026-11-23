from fractions import Fraction
from itertools import permutations

from fourgraph.p1_v5_scoring_math import expected_prefix_risks, matched_prefix_counts


def test_risk_against_all_small_permutations():
    for n in range(1, 7):
        for e in range(n + 1):
            orders = list(permutations([1] * e + [0] * (n - e)))
            expected = tuple(
                Fraction(sum(sum(o[:j]) for o in orders), len(orders) * (j + 1))
                for j in range(1, n + 1)
            )
            assert expected_prefix_risks([(1, 0), (n, e)], n + 1) == (0, *expected)


def test_yield_stopping_against_all_small_permutations():
    for n in range(1, 7):
        for c in range(1, n + 1):
            for u in range(n - c + 1):
                w = n - c - u
                orders = tuple(permutations("C" * c + "U" * u + "W" * w))
                for target in range(1, c + 1):
                    nu = nw = 0
                    for order in orders:
                        remaining = target
                        for symbol in order:
                            nu += symbol == "U"
                            nw += symbol == "W"
                            remaining -= symbol == "C"
                            if not remaining:
                                break
                    assert matched_prefix_counts([(0, 2, 1), (c, u, w)], target) == (
                        2 + Fraction(nu, len(orders)), 1 + Fraction(nw, len(orders))
                    )
