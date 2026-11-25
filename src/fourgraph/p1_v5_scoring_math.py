"""Exact arithmetic primitives and certified fast helpers for the v5.6 scorer; no study I/O."""
from fractions import Fraction
import numpy as np

_HARMONIC_CACHE = np.array([0.0], dtype=np.float64)
_HARMONIC_SUM = 0.0
_HARMONIC_COMP = 0.0


def expected_prefix_risks(groups, limit):
    """Groups are (accepted count, error count), in descending score order."""
    groups = tuple(groups)
    if any(n <= 0 or not 0 <= e <= n for n, e in groups):
        raise ValueError("invalid tie counts")
    if not 1 <= limit <= sum(n for n, _ in groups):
        raise ValueError("invalid prefix")
    seen = errors = 0
    risks = []
    for n, e in groups:
        for j in range(1, min(n, limit - seen) + 1):
            risks.append((errors + Fraction(j * e, n)) / (seen + j))
        seen += n
        errors += e
        if seen >= limit:
            break
    return tuple(risks)


def partial_aurc(groups, limit):
    return sum(expected_prefix_risks(groups, limit)) / limit


def matched_prefix_counts(groups, target):
    """Expected (non-supported, misoriented supported) at correct-yield target."""
    groups = tuple(groups)
    if any(min(c, u, w) < 0 for c, u, w in groups):
        raise ValueError("negative counts")
    if not 1 <= target <= sum(c for c, _, _ in groups):
        raise ValueError("unreachable target")
    unsupported = wrong = 0
    for correct, u, w in groups:
        if target <= correct:
            return (unsupported + Fraction(target * u, correct + 1),
                    wrong + Fraction(target * w, correct + 1))
        target -= correct
        unsupported += u
        wrong += w
    raise AssertionError("unreachable")


def expected_risk_at_rank(groups, rank):
    """Exact expected prefix risk at position `rank`, matching expected_prefix_risks[-1]."""
    groups = tuple(groups)
    if any(n <= 0 or not 0 <= e <= n for n, e in groups):
        raise ValueError("invalid tie counts")
    total = sum(n for n, _ in groups)
    if not 1 <= rank <= total:
        raise ValueError("invalid prefix")
    seen = errors = 0
    for n, e in groups:
        if seen + n >= rank:
            j = rank - seen
            return Fraction(errors * n + j * e, n * rank)
        seen += n
        errors += e
    raise AssertionError("unreachable")


def harmonic_table(limit):
    """Return cached float64 harmonic sums H[0..limit] using Kahan compensated summation."""
    if limit < 0:
        raise ValueError("invalid harmonic limit")
    global _HARMONIC_CACHE, _HARMONIC_SUM, _HARMONIC_COMP
    if limit >= len(_HARMONIC_CACHE):
        cur = len(_HARMONIC_CACHE)
        ext = np.empty(limit + 1, dtype=np.float64)
        ext[:cur] = _HARMONIC_CACHE
        s = _HARMONIC_SUM
        c = _HARMONIC_COMP
        for i in range(cur, limit + 1):
            y = (1.0 / i) - c
            t = s + y
            c = (t - s) - y
            s = t
            ext[i] = s
        _HARMONIC_CACHE = ext
        _HARMONIC_SUM = s
        _HARMONIC_COMP = c
    return _HARMONIC_CACHE[: limit + 1]


def partial_aurc_float64(groups, limit):
    """O(len(groups)) float64 partial AURC matching partial_aurc within ~1e-13."""
    groups = tuple(groups)
    if any(n <= 0 or not 0 <= e <= n for n, e in groups):
        raise ValueError("invalid tie counts")
    if not 1 <= limit <= sum(n for n, _ in groups):
        raise ValueError("invalid prefix")
    h = harmonic_table(limit)
    seen = errors = 0
    total_risk = 0.0
    for n, e in groups:
        k = min(n, limit - seen)
        if k <= 0:
            break
        rate = e / n
        total_risk += k * rate + (errors - seen * rate) * float(h[seen + k] - h[seen])
        seen += n
        errors += e
        if seen >= limit:
            break
    return total_risk / limit
