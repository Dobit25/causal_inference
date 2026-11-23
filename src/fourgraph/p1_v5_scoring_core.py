"""Shared Cell A primary scorer, presently reachable only from fixture adapters."""
from collections import Counter
from fractions import Fraction as F
import numpy as np

from .p1_v5_scoring_math import expected_prefix_risks, matched_prefix_counts


def _groups(rows, weights, rq2=False):
    groups = {}
    for row in rows:
        w = weights[row["scene"]]
        if not w or (rq2 and not row["rq2_eligible"]):
            continue
        v = groups.setdefault(row["score"], [0, 0, 0] if rq2 else [0, 0])
        if rq2:
            v[1 if not row["supported"] else 2 if row["rq1_error"] else 0] += w
        else:
            v[0] += w
            v[1] += w * row["rq1_error"]
    return [groups[k] for k in sorted(groups, reverse=True)]


def _guaranteed(rows, limit):
    by_score = {}
    for row in rows:
        by_score.setdefault(row["score"], Counter())[row["scene"]] += 1
    guaranteed = set()
    for score in sorted(by_score, reverse=True):
        group = by_score[score]
        n = sum(group.values())
        j = min(n, limit)
        guaranteed.update(s for s, k in group.items() if j > n - k)
        limit -= j
        if not limit:
            break
    return guaranteed


def _prior(primary, thresholds, weights, pooled=None, inventory=None):
    seen, matches = set(), []
    limit = sum(n for n, _ in primary)
    for i, (label, constraints, counts) in enumerate(thresholds):
        key = tuple((s, constraints[s]) for s in sorted(weights) if weights[s])
        published, errors = (pooled[i] if pooled is not None else (
            sum(weights[s] * counts[s][0] for s in weights),
            sum(weights[s] * counts[s][1] for s in weights)))
        status = ("duplicate" if key in seen else "undefined_risk" if not published
                  else "above_primary_coverage" if published > limit else "matched")
        if inventory is not None:
            inventory.append(dict(threshold=label, published=published, errors=errors,
                                  risk=str(F(errors, published)) if published else None, status=status))
        if key in seen:
            continue
        seen.add(key)
        if 0 < published <= limit:
            matches.append((label, F(errors, published) - expected_prefix_risks(primary, published)[-1]))
    return matches


def _bootstrap_value(value):
    return F(0) if value is None else value


def _decision(effect, na, draws, tail, prior=False):
    empty = draws.count(None)
    lower = None
    if na is None:
        if prior and empty >= 167:
            na = "NA_UNSTABLE_MATCHING"
        else:
            ranked = sorted(map(_bootstrap_value, draws))
            lower = ranked[-(-len(ranked) * tail.numerator // tail.denominator) - 1]
    return dict(effect=None if effect is None else str(effect), na=na,
                lower=None if lower is None else str(lower),
                favorable=lower is not None and lower > 0, empty_draws=empty, alpha=str(tail))


def _batched_counts(rows, ids, scenes, thresholds, patterns, batch_size):
    """Pool integer sufficient statistics; retain each draw's scene support."""
    if batch_size < 1:
        raise ValueError("invalid batch size")
    by_scene = {s: [] for s in ids}
    for r in rows:
        by_scene[r["scene"]].append(r)
    methods = ("p1v5", "bootstrap", "llm_only", "parser")
    template = {}
    for rq2 in (False, True):
        for m in methods:
            template[rq2, m] = sorted({r["score"] for r in rows if r["method"] == m
                                       and (not rq2 or r["rq2_eligible"])}, reverse=True)
    columns = {}
    offset = 0
    for (rq2, m), keys in template.items():
        width = 3 if rq2 else 2
        columns[rq2, m] = (offset, width, len(keys))
        offset += width * len(keys)
    lookup = {(rq2, m, score): columns[rq2, m][0] + i * columns[rq2, m][1]
              for (rq2, m), keys in template.items() for i, score in enumerate(keys)}
    matrix = np.zeros((len(ids), offset + 2 + 2 * len(thresholds)), dtype=np.int64)
    for i, s in enumerate(ids):
        for r in by_scene[s]:
            j = lookup[False, r["method"], r["score"]]
            matrix[i, j] += 1
            matrix[i, j + 1] += r["rq1_error"]
            if r["rq2_eligible"]:
                j = lookup[True, r["method"], r["score"]]
                matrix[i, j + (1 if not r["supported"] else 2 if r["rq1_error"] else 0)] += 1
        matrix[i, offset:] = [scenes[s]["supported_pairs"], scenes[s]["non_supported_pairs"],
                              *(x for _, _, counts in thresholds for x in counts[s])]
    if int(matrix.max(initial=0)) * len(ids) > np.iinfo(np.int64).max:
        raise ValueError("bootstrap count overflow")
    keys = list(patterns)
    for start in range(0, len(keys), batch_size):
        batch = keys[start:start+batch_size]
        weights = np.zeros((len(batch), len(ids)), dtype=np.int64)
        for i, pattern in enumerate(batch):
            for j, count in pattern:
                weights[i, j] = count
        for pattern, row in zip(batch, weights @ matrix):
            v = row.tolist()
            groups = {(rq2, m): [v[j:j+width] for j in range(off, off+width*n, width)
                                  if any(v[j:j+width])]
                      for (rq2, m), (off, width, n) in columns.items()}
            yield pattern, (groups, v[offset:offset+2],
                            [v[j:j+2] for j in range(offset+2, len(v), 2)])


def score_cell_a(rows, scenes, thresholds, draws, *, batch_size=64, reference=False,
                 selected=None, rq2_tails=None, report=False, seed=None,
                 rq1_multiplier=F(1), clone_audit=None):
    ids = tuple(sorted(scenes))
    if len(ids) != 80 or len(draws) != 10000:
        raise ValueError("expected 80 scenes and 10000 paired draws")
    active = set(ids) if selected is None else set(selected)
    if not active <= set(ids):
        raise ValueError("unknown sensitivity scene")
    observed = {s: int(s in active) for s in ids}
    rows = [r for r in rows if r["scene"] in active]
    partitions = {m: [r for r in rows if r["method"] == m]
                  for m in ("p1v5", "bootstrap", "llm_only", "parser")}
    results = {}

    def digest_draw(draw):
        if len(draw) != len(ids) or any(not isinstance(i, int) or not 0 <= i < len(ids) for i in draw):
            raise ValueError("invalid paired draw")
        return tuple(sorted(Counter(i for i in draw if ids[i] in active).items()))

    patterns = Counter(map(digest_draw, draws))

    def evaluate(w, pooled=None):
        g = {m: (_groups(rs, w) if pooled is None else pooled[0][False, m])
             for m, rs in partitions.items()}
        primary = g["p1v5"]
        values = {}
        details = {}
        for m in ("bootstrap", "llm_only"):
            n = min(sum(x[0] for x in primary), sum(x[0] for x in g[m]))
            k = "rq1_" + m
            values[k] = ((sum(expected_prefix_risks(g[m], n)) -
                          sum(expected_prefix_risks(primary, n))) / n if n else None)
            details[k] = {"shared_count": n}
        matches = _prior(primary, thresholds, w, None if pooled is None else pooled[2])
        values["rq1_prior"] = sum(v for _, v in matches) / len(matches) if matches else None
        details["rq1_prior"] = {"matched_thresholds": [label for label, _ in matches]}
        n_sup, n_other = (pooled[1] if pooled is not None else
                          [sum(w[s] * scenes[s][field] for s in ids)
                           for field in ("supported_pairs", "non_supported_pairs")])
        rg = {m: (_groups(rs, w, True) if pooled is None else pooled[0][True, m])
              for m, rs in partitions.items()}
        a = sum(x[0] for x in rg["p1v5"])
        for m in ("llm_only", "parser"):
            b = sum(x[0] for x in rg[m])
            t = min(a, b)
            k = "rq2_" + m
            values[k] = ((matched_prefix_counts(rg[m], t)[0] -
                          matched_prefix_counts(rg["p1v5"], t)[0]) / n_other
                         if t and n_other else None)
            details[k] = dict(primary_yield=a, baseline_yield=b, matched_yield=t,
                              supported_pairs=n_sup, non_supported_pairs=n_other)
        return values, details

    point, details = evaluate(observed)
    na = {}
    total = sum(scenes[s]["scm_count"] for s in active)
    if total <= 0 and selected is None:
        raise ValueError("empty SCM denominator")
    for m in ("bootstrap", "llm_only"):
        k = "rq1_" + m
        n = details[k]["shared_count"]
        count = len(_guaranteed(partitions["p1v5"], n) &
                    _guaranteed(partitions[m], n)) if n else 0
        details[k].update(guaranteed_scenes=count, scm_count=total)
        na[k] = ("NA_NO_SHARED_DOMAIN" if not n else "NA_INSUFFICIENT_SHARED_DOMAIN"
                 if selected is None and (n < (total + 9) // 10 or count < 40) else None)
    na["rq1_prior"] = "NA_NO_MATCHED_PRIOR_POINT" if point["rq1_prior"] is None else None
    for m in ("llm_only", "parser"):
        k = "rq2_" + m
        d = details[k]
        na[k] = ("NA_UNDEFINED_YIELD_OR_STRATUM" if not all(d[x] for x in
                 ("primary_yield", "supported_pairs", "non_supported_pairs"))
                 else "NA_LOW_COVERAGE_COMPARATOR"
                 if d["baseline_yield"] < (d["primary_yield"] + 3) // 4 else None)
    samples = {k: [] for k in point}
    zero_reasons = {k:Counter() for k in ("rq2_parser", "rq2_llm_only")}
    batches = ((p, None) for p in patterns) if reference else _batched_counts(
        rows, ids, scenes, thresholds, patterns, batch_size)
    for pattern, pooled in batches:
        w = dict.fromkeys(ids, 0)
        w.update({ids[i]: count for i, count in pattern})
        values, draw_details = evaluate(w, pooled)
        if report:
            for k, counts in zero_reasons.items():
                d = draw_details[k]
                if values[k] is None:
                    reason = ("both" if not d["matched_yield"] and not d["non_supported_pairs"]
                              else "zero_match" if not d["matched_yield"] else "empty_non_supported")
                    counts[reason] += patterns[pattern]
        if clone_audit is not None:
            for k, counts in clone_audit.items():
                d = draw_details[k]
                empty = not d["matched_yield"] or not d["non_supported_pairs"]
                label = "empty_zero" if empty else "matched_clone"
                v = values[k]
                failed = (v is not None or _bootstrap_value(v) != 0 if empty else
                          v is None or abs(v) > F(1, 10**12))
                counts[label]["opportunities"] += patterns[pattern]
                counts[label]["violations"] += patterns[pattern] * int(failed)
        for k in samples:
            samples[k].extend([values[k]] * patterns[pattern])
    for k in point:
        tail = F(1, 60) * rq1_multiplier if k.startswith("rq1") else (rq2_tails or {}).get(k, F(1, 40))
        results[k] = {**details[k], **_decision(point[k], na[k], samples[k], tail, k == "rq1_prior")}
    if report:
        total = sum(scenes[s]["scm_count"] for s in active)
        def ratio(n, d):
            return str(F(n) / d) if d else None
        def endpoint(groups):
            p, e = (sum(g[i] for g in groups) for i in range(2))
            return dict(published=p, errors=e, scm_count=total, coverage=ratio(p, total), risk=ratio(e, p))
        observed_groups = {m: _groups(rs, observed) for m, rs in partitions.items()}
        inventory = []
        _prior(observed_groups["p1v5"], thresholds, observed, inventory=inventory)
        for item in inventory:
            item.update(scm_count=total, coverage=ratio(item["published"], total))
        endpoint_rq2 = {}
        for k in ("rq2_llm_only", "rq2_parser"):
            base = k.removeprefix("rq2_")
            d = details[k]
            target = d["matched_yield"]
            endpoint_rq2[k] = {}
            for m in ("p1v5", base):
                groups = _groups(partitions[m], observed, True)
                correct, unsupported, wrong = (sum(g[i] for g in groups) for i in range(3))
                u, w = matched_prefix_counts(groups, target) if target else (None, None)
                endpoint_rq2[k][m] = dict(
                    correct_supported=correct, published_non_supported=unsupported,
                    wrong_supported=wrong, full_udr=ratio(unsupported, d["non_supported_pairs"]),
                    matched_non_supported=None if u is None else str(u),
                    matched_supported_precision=None if w is None else ratio(target, target + w))
        return dict(
            contrasts=results,
            descriptive=dict(rq1={m:endpoint(g) for m,g in observed_groups.items()},
                             prior=inventory, rq2=endpoint_rq2),
            bootstrap=dict(seed=seed, draw_source="supplied indices", total_draws=len(draws),
                           contrasts={k:dict(
                               estimable_draws=len(seq)-seq.count(None), empty_draws=seq.count(None),
                               **({"empty_reasons": {r:dict(count=zero_reasons[k][r],
                                         rate=ratio(zero_reasons[k][r],len(seq)))
                                         for r in ("zero_match","empty_non_supported","both")}}
                                  if k in zero_reasons else {}),
                               nonpositive_fraction=(ratio(sum(x is None or x <= 0 for x in seq), len(seq))
                                                     if na[k] is None else None))
                                      for k,seq in samples.items()}))
    return results
