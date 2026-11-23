"""Exact arithmetic primitives for the v5.6 scorer; no study I/O."""
from fractions import Fraction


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
