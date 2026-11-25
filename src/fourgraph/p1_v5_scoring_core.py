"""Shared Cell A primary scorer, presently reachable only from fixture adapters."""
from collections import Counter
from fractions import Fraction as F
import numpy as np

from .p1_v5_scoring_math import (
    expected_prefix_risks, expected_risk_at_rank, harmonic_table, matched_prefix_counts,
)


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
            matches.append((label, F(errors, published) - expected_risk_at_rank(primary, published)))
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


def _format_decision(detail, effect, na, lower, empty, tail, prior=False):
    if na is None and prior and empty >= 167:
        na = "NA_UNSTABLE_MATCHING"
        lower = None
    elif na is not None:
        lower = None
    return {**detail, "effect": None if effect is None else str(effect), "na": na,
            "lower": None if lower is None else str(lower),
            "favorable": lower is not None and lower > 0, "empty_draws": empty, "alpha": str(tail)}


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


def _parse_and_dedup_draws(draws, ids, active):
    """Validate 10,000 paired draws and collapse identical scene-weight patterns."""
    n_scenes = len(ids)
    try:
        arr = np.asarray(draws)
    except ValueError as exc:
        raise ValueError("invalid paired draw") from exc
    if arr.ndim != 2 or arr.shape != (10000, n_scenes) or arr.dtype.kind not in "iu":
        raise ValueError("invalid paired draw")
    if int(arr.min()) < 0 or int(arr.max()) >= n_scenes:
        raise ValueError("invalid paired draw")
    weights = np.zeros((10000, n_scenes), dtype=np.uint8)
    np.add.at(weights, (np.arange(10000)[:, None], arr), 1)
    if len(active) < n_scenes:
        inactive = np.array([s not in active for s in ids], dtype=bool)
        weights[:, inactive] = 0
    row_view = np.ascontiguousarray(weights).view(np.dtype((np.void, n_scenes))).ravel()
    _, first_idx, mults = np.unique(row_view, return_index=True, return_counts=True)
    return weights[first_idx].astype(np.int64, copy=False), mults.astype(np.int64, copy=False)


def _batch_paurc_f64(n_arr, e_arr, limits, h_table):
    """Vectorized float64 partial AURC over a batch of tie-group matrices."""
    if n_arr.shape[1] == 0:
        return np.zeros(len(limits), dtype=np.float64)
    cum_n = np.cumsum(n_arr, axis=1)
    seen = cum_n - n_arr
    cum_e = np.cumsum(e_arr, axis=1)
    err_before = cum_e - e_arr
    k = np.clip(limits[:, None] - seen, 0, n_arr)
    seen_clamped = np.minimum(seen, limits[:, None])
    end = seen_clamped + k
    rate = np.divide(e_arr, n_arr, out=np.zeros_like(e_arr, dtype=np.float64), where=n_arr > 0)
    contrib = k * rate + (err_before - seen * rate) * (h_table[end] - h_table[seen_clamped])
    return np.divide(contrib.sum(axis=1), limits, out=np.zeros(len(limits), dtype=np.float64), where=limits > 0)


def _select_certified_lower(approx, mults, is_empty, exact_fn, err_bound, order, sorted_approx, cum_mults, tail):
    """Select the exact rank-r Fraction using a guard band around the float64 quantile."""
    total = int(cum_mults[-1])
    target_rank = -(-total * tail.numerator // tail.denominator) - 1
    pos = int(np.searchsorted(cum_mults, target_rank + 1, side="left"))
    v_r = float(sorted_approx[pos])
    band = 2.5 * err_bound
    left_idx = int(np.searchsorted(sorted_approx, v_r - band, side="left"))
    right_idx = int(np.searchsorted(sorted_approx, v_r + band, side="right"))
    below_count = int(cum_mults[left_idx - 1]) if left_idx > 0 else 0
    window = []
    for i in range(left_idx, right_idx):
        p = int(order[i])
        val = F(0) if is_empty[p] else exact_fn(p)
        window.append((val, int(mults[p])))
    window.sort(key=lambda item: item[0])
    acc = below_count
    for val, mult in window:
        acc += mult
        if acc > target_rank:
            return val
    raise AssertionError("certified rank outside guard band")


def _extract_rq1_groups(row_vec, offset, count):
    return [(int(row_vec[j]), int(row_vec[j + 1]))
            for j in range(offset, offset + 2 * count, 2) if row_vec[j]]


def _extract_rq2_groups(row_vec, offset, count):
    return [[int(row_vec[j]), int(row_vec[j + 1]), int(row_vec[j + 2])]
            for j in range(offset, offset + 3 * count, 3)
            if row_vec[j] or row_vec[j + 1] or row_vec[j + 2]]


def _build_contrast_spec(fam_set, rows, ids, scenes, thresholds):
    """Build compact scene-level sufficient-statistic matrices for active families."""
    by_scene = {s: [] for s in ids}
    for r in rows:
        by_scene[r["scene"]].append(r)
    rq1_methods = ("p1v5", "bootstrap", "llm_only") if "rq1" in fam_set else ()
    rq2_methods = ("p1v5", "llm_only", "parser") if "rq2" in fam_set else ()
    columns = {}
    offset = 0
    lookup = {}
    for rq2, methods in ((False, rq1_methods), (True, rq2_methods)):
        width = 3 if rq2 else 2
        for m in methods:
            keys = sorted({r["score"] for r in rows if r["method"] == m
                           and (not rq2 or r["rq2_eligible"])}, reverse=True)
            columns[rq2, m] = (offset, width, len(keys))
            for idx, score in enumerate(keys):
                lookup[rq2, m, score] = offset + idx * width
            offset += width * len(keys)
    n_extra = (2 * len(thresholds) if "rq1" in fam_set else 0) + (2 if "rq2" in fam_set else 0)
    matrix = np.zeros((len(ids), offset + n_extra), dtype=np.int64)
    for i, s in enumerate(ids):
        for r in by_scene[s]:
            if "rq1" in fam_set and r["method"] in rq1_methods:
                j = lookup[False, r["method"], r["score"]]
                matrix[i, j] += 1
                matrix[i, j + 1] += r["rq1_error"]
            if "rq2" in fam_set and r["method"] in rq2_methods and r["rq2_eligible"]:
                j = lookup[True, r["method"], r["score"]]
                matrix[i, j + (1 if not r["supported"] else 2 if r["rq1_error"] else 0)] += 1
        col = offset
        if "rq1" in fam_set:
            for _, _, counts in thresholds:
                matrix[i, col], matrix[i, col + 1] = counts[s]
                col += 2
        if "rq2" in fam_set:
            matrix[i, col] = scenes[s]["supported_pairs"]
            matrix[i, col + 1] = scenes[s]["non_supported_pairs"]
    if int(matrix.max(initial=0)) * len(ids) > np.iinfo(np.int64).max:
        raise ValueError("bootstrap count overflow")
    return matrix, columns, offset


def _compute_observed(fam_set, partitions, scenes, ids, observed, thresholds, active, selected):
    """Evaluate exact observed point estimates, details, and fixed NA gates."""
    point, details, na = {}, {}, {}
    total = sum(scenes[s]["scm_count"] for s in active)
    if total <= 0 and selected is None:
        raise ValueError("empty SCM denominator")
    obs_rq1 = None
    if "rq1" in fam_set:
        obs_rq1 = {m: _groups(partitions[m], observed) for m in ("p1v5", "bootstrap", "llm_only")}
        primary = obs_rq1["p1v5"]
        for m in ("bootstrap", "llm_only"):
            n = min(sum(x[0] for x in primary), sum(x[0] for x in obs_rq1[m]))
            k = "rq1_" + m
            point[k] = ((sum(expected_prefix_risks(obs_rq1[m], n)) -
                         sum(expected_prefix_risks(primary, n))) / n if n else None)
            count = len(_guaranteed(partitions["p1v5"], n) &
                        _guaranteed(partitions[m], n)) if n else 0
            details[k] = {"shared_count": n, "guaranteed_scenes": count, "scm_count": total}
            na[k] = ("NA_NO_SHARED_DOMAIN" if not n else "NA_INSUFFICIENT_SHARED_DOMAIN"
                     if selected is None and (n < (total + 9) // 10 or count < 40) else None)
        matches = _prior(primary, thresholds, observed)
        point["rq1_prior"] = sum(v for _, v in matches) / len(matches) if matches else None
        details["rq1_prior"] = {"matched_thresholds": [label for label, _ in matches]}
        na["rq1_prior"] = "NA_NO_MATCHED_PRIOR_POINT" if point["rq1_prior"] is None else None
    if "rq2" in fam_set:
        n_sup = sum(observed[s] * scenes[s]["supported_pairs"] for s in ids)
        n_other = sum(observed[s] * scenes[s]["non_supported_pairs"] for s in ids)
        obs_rq2 = {m: _groups(partitions[m], observed, True) for m in ("p1v5", "llm_only", "parser")}
        a = sum(x[0] for x in obs_rq2["p1v5"])
        for m in ("llm_only", "parser"):
            b = sum(x[0] for x in obs_rq2[m])
            t = min(a, b)
            k = "rq2_" + m
            point[k] = ((matched_prefix_counts(obs_rq2[m], t)[0] -
                         matched_prefix_counts(obs_rq2["p1v5"], t)[0]) / n_other
                        if t and n_other else None)
            d = dict(primary_yield=a, baseline_yield=b, matched_yield=t,
                     supported_pairs=n_sup, non_supported_pairs=n_other)
            details[k] = d
            na[k] = ("NA_UNDEFINED_YIELD_OR_STRATUM" if not all(d[x] for x in
                     ("primary_yield", "supported_pairs", "non_supported_pairs"))
                     else "NA_LOW_COVERAGE_COMPARATOR"
                     if d["baseline_yield"] < (d["primary_yield"] + 3) // 4 else None)
    return point, details, na, obs_rq1, total


def _build_descriptive_report(partitions, observed, thresholds, details, total):
    """Build exact observed endpoint summary across all four methods."""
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
    return dict(rq1={m: endpoint(g) for m, g in observed_groups.items()},
                prior=inventory, rq2=endpoint_rq2)


def _score_cell_a_fast(rows, ids, scenes, thresholds, draws, active, selected, partitions,
                       fam_set, batch_size, tail_configs, single_tail, report, seed, clone_audit):
    unique_w, mults = _parse_and_dedup_draws(draws, ids, active)
    observed = {s: int(s in active) for s in ids}
    point, details, na, obs_rq1, total = _compute_observed(
        fam_set, partitions, scenes, ids, observed, thresholds, active, selected)
    matrix, columns, extra_off = _build_contrast_spec(fam_set, rows, ids, scenes, thresholds)
    n_patterns = len(unique_w)
    approx = {k: np.zeros(n_patterns, dtype=np.float64) for k in point}
    is_empty = {k: np.zeros(n_patterns, dtype=bool) for k in point}
    err_bound = {}
    exact_fns = {}
    exact_caches = {k: {} for k in point}
    zero_reasons = {k: Counter() for k in ("rq2_parser", "rq2_llm_only")} if report else {}
    rq2_exact_diffs = {}

    if "rq1" in fam_set:
        off_p, _, cnt_p = columns[False, "p1v5"]
        n_thresholds = len(thresholds)
        pair_map = []
        diff_rows = []
        for a in range(n_thresholds):
            ca = thresholds[a][1]
            for b in range(a + 1, n_thresholds):
                cb = thresholds[b][1]
                diff_rows.append([1 if ca[s] != cb[s] else 0 for s in ids])
                pair_map.append((a, b))
        d_prior = np.asarray(diff_rows, dtype=np.int32) if diff_rows else np.zeros((0, len(ids)), dtype=np.int32)
        h_table = harmonic_table(0)
        for start in range(0, n_patterns, batch_size):
            end = min(start + batch_size, n_patterns)
            w_batch = unique_w[start:end]
            pooled = w_batch @ matrix
            n_p = pooled[:, off_p:off_p + 2 * cnt_p:2]
            e_p = pooled[:, off_p + 1:off_p + 2 * cnt_p:2]
            cum_n_p = np.cumsum(n_p, axis=1) if cnt_p else np.zeros((end - start, 0), dtype=np.int64)
            limit_p = cum_n_p[:, -1] if cnt_p else np.zeros(end - start, dtype=np.int64)
            for m in ("bootstrap", "llm_only"):
                k = "rq1_" + m
                off_m, _, cnt_m = columns[False, m]
                n_m = pooled[:, off_m:off_m + 2 * cnt_m:2]
                e_m = pooled[:, off_m + 1:off_m + 2 * cnt_m:2]
                lim = np.minimum(limit_p, n_m.sum(axis=1))
                empty = (lim == 0)
                is_empty[k][start:end] = empty
                max_lim = int(lim.max(initial=0))
                if max_lim >= len(h_table):
                    h_table = harmonic_table(max_lim)
                approx[k][start:end] = np.where(
                    empty, 0.0,
                    _batch_paurc_f64(n_m, e_m, lim, h_table) - _batch_paurc_f64(n_p, e_p, lim, h_table))
            if not n_thresholds:
                is_empty["rq1_prior"][start:end] = True
            else:
                pub = pooled[:, extra_off:extra_off + 2 * n_thresholds:2]
                err = pooled[:, extra_off + 1:extra_off + 2 * n_thresholds:2]
                is_dup = np.zeros((end - start, n_thresholds), dtype=bool)
                if len(pair_map):
                    eq = ((w_batch > 0).astype(np.int32) @ d_prior.T) == 0
                    for idx, (_, b) in enumerate(pair_map):
                        is_dup[:, b] |= eq[:, idx]
                matched = (~is_dup) & (pub > 0) & (pub <= limit_p[:, None])
                cnt = matched.sum(axis=1)
                empty_p = (cnt == 0)
                is_empty["rq1_prior"][start:end] = empty_p
                if cnt_p and matched.any():
                    seen_p = cum_n_p - n_p
                    err_before_p = np.cumsum(e_p, axis=1) - e_p
                    sum_diff = np.zeros(end - start, dtype=np.float64)
                    for q in range(n_thresholds):
                        m_idx = np.flatnonzero(matched[:, q])
                        if not len(m_idx):
                            continue
                        p_q = pub[m_idx, q]
                        e_q = err[m_idx, q].astype(np.float64)
                        g = (cum_n_p[m_idx] < p_q[:, None]).sum(axis=1)
                        n_g = n_p[m_idx, g].astype(np.float64)
                        e_g = e_p[m_idx, g].astype(np.float64)
                        s_g = seen_p[m_idx, g].astype(np.float64)
                        eb_g = err_before_p[m_idx, g].astype(np.float64)
                        p_qf = p_q.astype(np.float64)
                        sum_diff[m_idx] += (e_q / p_qf) - ((eb_g + (p_qf - s_g) * (e_g / n_g)) / p_qf)
                    approx["rq1_prior"][start:end] = np.divide(
                        sum_diff, cnt, out=np.zeros(end - start, dtype=np.float64), where=~empty_p)
        for m in ("bootstrap", "llm_only"):
            k = "rq1_" + m
            off_m, _, cnt_m = columns[False, m]
            err_bound[k] = max(1e-9, 1e-11 * (cnt_p + cnt_m + 10))
            def _make_rq1_exact(om, cm, cache):
                def _exact(p):
                    if p not in cache:
                        row = unique_w[p] @ matrix
                        gp = _extract_rq1_groups(row, off_p, cnt_p)
                        gm = _extract_rq1_groups(row, om, cm)
                        n = min(sum(x[0] for x in gp), sum(x[0] for x in gm))
                        cache[p] = ((sum(expected_prefix_risks(gm, n)) -
                                     sum(expected_prefix_risks(gp, n))) / n if n and gm != gp else F(0))
                    return cache[p]
                return _exact
            exact_fns[k] = _make_rq1_exact(off_m, cnt_m, exact_caches[k])
        err_bound["rq1_prior"] = 1e-9
        def _exact_prior(p):
            cache = exact_caches["rq1_prior"]
            if p not in cache:
                row = unique_w[p] @ matrix
                gp = _extract_rq1_groups(row, off_p, cnt_p)
                w = {ids[i]: int(unique_w[p, i]) for i in range(len(ids))}
                pooled_t = [(int(row[extra_off + 2 * q]), int(row[extra_off + 2 * q + 1]))
                            for q in range(n_thresholds)]
                ms = _prior(gp, thresholds, w, pooled_t)
                cache[p] = sum(v for _, v in ms) / len(ms) if ms else F(0)
            return cache[p]
        exact_fns["rq1_prior"] = _exact_prior

    if "rq2" in fam_set:
        off_p2, _, cnt_p2 = columns[True, "p1v5"]
        n_other_col = extra_off + (2 * len(thresholds) if "rq1" in fam_set else 0) + 1
        max_c_all = max(
            int(matrix[:, off_p2:off_p2 + 3 * cnt_p2:3].sum(axis=0).max(initial=0)) * 80 if cnt_p2 else 0,
            max((int(matrix[:, columns[True, m][0]:columns[True, m][0] + 3 * columns[True, m][2]:3].sum(axis=0).max(initial=0)) * 80
                 if columns[True, m][2] else 0) for m in ("llm_only", "parser")),
        )
        max_u_all = max(
            int(matrix[:, off_p2 + 1:off_p2 + 3 * cnt_p2:3].sum()) * 80 if cnt_p2 else 0,
            max((int(matrix[:, columns[True, m][0] + 1:columns[True, m][0] + 3 * columns[True, m][2]:3].sum()) * 80
                 if columns[True, m][2] else 0) for m in ("llm_only", "parser")),
        )
        max_no_all = int(matrix[:, n_other_col].sum()) * 80
        safe_int64 = ((max_u_all + 1) * (max_c_all + 2) ** 2 < (1 << 60)
                      and (max_c_all + 2) ** 2 * (max_no_all + 1) < (1 << 60))
        if safe_int64:
            for m in ("llm_only", "parser"):
                rq2_exact_diffs["rq2_" + m] = (
                    np.zeros(n_patterns, dtype=np.int64), np.ones(n_patterns, dtype=np.int64))
        for start in range(0, n_patterns, batch_size):
            end = min(start + batch_size, n_patterns)
            w_batch = unique_w[start:end]
            pooled = w_batch @ matrix
            n_other = pooled[:, n_other_col]
            c_p = pooled[:, off_p2:off_p2 + 3 * cnt_p2:3]
            u_p = pooled[:, off_p2 + 1:off_p2 + 3 * cnt_p2:3]
            cum_c_p = np.cumsum(c_p, axis=1) if cnt_p2 else np.zeros((end - start, 0), dtype=np.int64)
            u_before_p = (np.cumsum(u_p, axis=1) - u_p) if cnt_p2 else np.zeros((end - start, 0), dtype=np.int64)
            tot_c_p = cum_c_p[:, -1] if cnt_p2 else np.zeros(end - start, dtype=np.int64)
            batch_mults = mults[start:end]
            for m in ("llm_only", "parser"):
                k = "rq2_" + m
                off_m, _, cnt_m = columns[True, m]
                c_m = pooled[:, off_m:off_m + 3 * cnt_m:3]
                u_m = pooled[:, off_m + 1:off_m + 3 * cnt_m:3]
                cum_c_m = np.cumsum(c_m, axis=1) if cnt_m else np.zeros((end - start, 0), dtype=np.int64)
                u_before_m = (np.cumsum(u_m, axis=1) - u_m) if cnt_m else np.zeros((end - start, 0), dtype=np.int64)
                tot_c_m = cum_c_m[:, -1] if cnt_m else np.zeros(end - start, dtype=np.int64)
                t = np.minimum(tot_c_p, tot_c_m)
                valid = (t > 0) & (n_other > 0)
                is_empty[k][start:end] = ~valid
                if report:
                    zr = zero_reasons[k]
                    zr["both"] += int(batch_mults[(t == 0) & (n_other == 0)].sum())
                    zr["zero_match"] += int(batch_mults[(t == 0) & (n_other > 0)].sum())
                    zr["empty_non_supported"] += int(batch_mults[(t > 0) & (n_other == 0)].sum())
                v_idx = np.flatnonzero(valid)
                if safe_int64:
                    if len(v_idx):
                        t_v = t[v_idx]
                        gp_idx = (cum_c_p[v_idx] < t_v[:, None]).sum(axis=1)
                        c_gp = c_p[v_idx, gp_idx]
                        u_gp = u_p[v_idx, gp_idx]
                        rem_p = t_v - (cum_c_p[v_idx, gp_idx] - c_gp)
                        den_p = c_gp + 1
                        num_p = u_before_p[v_idx, gp_idx] * den_p + rem_p * u_gp

                        gm_idx = (cum_c_m[v_idx] < t_v[:, None]).sum(axis=1)
                        c_gm = c_m[v_idx, gm_idx]
                        u_gm = u_m[v_idx, gm_idx]
                        rem_m = t_v - (cum_c_m[v_idx, gm_idx] - c_gm)
                        den_m = c_gm + 1
                        num_m = u_before_m[v_idx, gm_idx] * den_m + rem_m * u_gm

                        n_diff = num_m * den_p - num_p * den_m
                        d_diff = den_m * den_p * n_other[v_idx]
                        n_all, d_all = rq2_exact_diffs[k]
                        g_idx = start + v_idx
                        n_all[g_idx] = n_diff
                        d_all[g_idx] = d_diff
                        approx[k][g_idx] = n_diff.astype(np.float64) / d_diff.astype(np.float64)
                    if clone_audit is not None and k in clone_audit:
                        ca = clone_audit[k]
                        ca["empty_zero"]["opportunities"] += int(batch_mults[~valid].sum())
                        ca["matched_clone"]["opportunities"] += int(batch_mults[valid].sum())
                        if len(v_idx):
                            nz = np.flatnonzero(n_diff != 0)
                            if len(nz):
                                ca["matched_clone"]["violations"] += sum(
                                    int(batch_mults[v_idx[j]]) for j in nz
                                    if abs(F(int(n_diff[j]), int(d_diff[j]))) > F(1, 10**12))
                else:
                    for b in range(end - start):
                        p = start + b
                        mult = int(batch_mults[b])
                        if not valid[b]:
                            if clone_audit is not None and k in clone_audit:
                                clone_audit[k]["empty_zero"]["opportunities"] += mult
                            continue
                        rp = _extract_rq2_groups(pooled[b], off_p2, cnt_p2)
                        rm = _extract_rq2_groups(pooled[b], off_m, cnt_m)
                        val = (matched_prefix_counts(rm, int(t[b]))[0] -
                               matched_prefix_counts(rp, int(t[b]))[0]) / int(n_other[b])
                        exact_caches[k][p] = val
                        approx[k][p] = float(val)
                        if clone_audit is not None and k in clone_audit:
                            clone_audit[k]["matched_clone"]["opportunities"] += mult
                            if abs(val) > F(1, 10**12):
                                clone_audit[k]["matched_clone"]["violations"] += mult
        for m in ("llm_only", "parser"):
            k = "rq2_" + m
            err_bound[k] = max(1e-9, 1e-11 * (float(np.abs(approx[k]).max(initial=0.0)) + 1.0))
            if safe_int64:
                n_all, d_all = rq2_exact_diffs[k]
                def _make_rq2_int_exact(ns, ds):
                    return lambda p: F(int(ns[p]), int(ds[p]))
                exact_fns[k] = _make_rq2_int_exact(n_all, d_all)
            else:
                def _make_rq2_exact(om, cm, cache):
                    def _exact(p):
                        if p not in cache:
                            row = unique_w[p] @ matrix
                            rp = _extract_rq2_groups(row, off_p2, cnt_p2)
                            rm = _extract_rq2_groups(row, om, cm)
                            t = min(sum(x[0] for x in rp), sum(x[0] for x in rm))
                            no = int(row[n_other_col])
                            cache[p] = ((matched_prefix_counts(rm, t)[0] -
                                         matched_prefix_counts(rp, t)[0]) / no if t and no else F(0))
                        return cache[p]
                    return _exact
                exact_fns[k] = _make_rq2_exact(columns[True, m][0], columns[True, m][2], exact_caches[k])

    sorted_index = {}
    empty_counts = {}
    for k in point:
        order = np.argsort(approx[k], kind="mergesort")
        sorted_approx = approx[k][order]
        cum_mults = np.cumsum(mults[order])
        sorted_index[k] = (order, sorted_approx, cum_mults)
        empty_counts[k] = int(mults[is_empty[k]].sum())

    all_results = {}
    for label, (rq1_mult, rq2_map) in tail_configs.items():
        res = {}
        for k in point:
            tail = F(1, 60) * rq1_mult if k.startswith("rq1") else (rq2_map or {}).get(k, F(1, 40))
            prior_flag = (k == "rq1_prior")
            eff_na = na[k]
            lower = None
            if eff_na is None and not (prior_flag and empty_counts[k] >= 167):
                order, sorted_approx, cum_mults = sorted_index[k]
                lower = _select_certified_lower(
                    approx[k], mults, is_empty[k], exact_fns[k],
                    err_bound[k], order, sorted_approx, cum_mults, tail)
            res[k] = _format_decision(details[k], point[k], eff_na, lower, empty_counts[k], tail, prior_flag)
        all_results[label] = res

    if not report:
        return all_results[None] if single_tail else all_results

    results = all_results[None]
    def ratio(n, d):
        return str(F(n) / d) if d else None
    boot_contrasts = {}
    for k in point:
        emp_cnt = empty_counts[k]
        np_frac = None
        if na[k] is None:
            if k.startswith("rq2") and k in rq2_exact_diffs:
                n_all, _ = rq2_exact_diffs[k]
                nonpos = emp_cnt + int(mults[~is_empty[k] & (n_all <= 0)].sum())
            else:
                bnd = err_bound[k]
                nonpos = emp_cnt + int(mults[~is_empty[k] & (approx[k] < -bnd)].sum())
                ambig = np.flatnonzero(~is_empty[k] & (np.abs(approx[k]) <= bnd))
                if len(ambig):
                    nonpos += sum(int(mults[int(p)]) for p in ambig if exact_fns[k](int(p)) <= 0)
            np_frac = ratio(nonpos, len(draws))
        boot_contrasts[k] = dict(
            estimable_draws=len(draws) - emp_cnt, empty_draws=emp_cnt,
            **({"empty_reasons": {r: dict(count=zero_reasons[k][r],
                                          rate=ratio(zero_reasons[k][r], len(draws)))
                                  for r in ("zero_match", "empty_non_supported", "both")}}
               if k in zero_reasons else {}),
            nonpositive_fraction=np_frac)
    return dict(
        contrasts=results,
        descriptive=_build_descriptive_report(partitions, observed, thresholds, details, total),
        bootstrap=dict(seed=seed, draw_source="supplied indices", total_draws=len(draws),
                       contrasts=boot_contrasts))


def score_cell_a(rows, scenes, thresholds, draws, *, batch_size=64, reference=False,
                 selected=None, rq2_tails=None, report=False, seed=None,
                 rq1_multiplier=F(1), clone_audit=None,
                 families=("rq1", "rq2"), tail_sets=None):
    fam_set = set(families)
    if not fam_set or not fam_set <= {"rq1", "rq2"}:
        raise ValueError("invalid contrast families")
    if report and fam_set != {"rq1", "rq2"}:
        raise ValueError("full report requires both families")
    if tail_sets is not None and report:
        raise ValueError("tail_sets is incompatible with report")
    ids = tuple(sorted(scenes))
    if len(ids) != 80 or len(draws) != 10000:
        raise ValueError("expected 80 scenes and 10000 paired draws")
    if batch_size < 1:
        raise ValueError("invalid batch size")
    active = set(ids) if selected is None else set(selected)
    if not active <= set(ids):
        raise ValueError("unknown sensitivity scene")
    rows = [r for r in rows if r["scene"] in active]
    partitions = {m: [r for r in rows if r["method"] == m]
                  for m in ("p1v5", "bootstrap", "llm_only", "parser")}
    single_tail = tail_sets is None
    tail_configs = {None: (rq1_multiplier, rq2_tails)} if single_tail else dict(tail_sets)
    if not reference:
        return _score_cell_a_fast(
            rows, ids, scenes, thresholds, draws, active, selected, partitions,
            fam_set, batch_size, tail_configs, single_tail, report, seed, clone_audit)

    observed = {s: int(s in active) for s in ids}
    def digest_draw(draw):
        if len(draw) != len(ids) or any(not isinstance(i, int) or not 0 <= i < len(ids) for i in draw):
            raise ValueError("invalid paired draw")
        return tuple(sorted(Counter(i for i in draw if ids[i] in active).items()))
    patterns = Counter(map(digest_draw, draws))
    point, details, na, obs_rq1, total = _compute_observed(
        fam_set, partitions, scenes, ids, observed, thresholds, active, selected)
    samples = {k: [] for k in point}
    zero_reasons = {k: Counter() for k in ("rq2_parser", "rq2_llm_only")}
    for pattern in patterns:
        w = dict.fromkeys(ids, 0)
        w.update({ids[i]: count for i, count in pattern})
        values = {}
        if "rq1" in fam_set:
            g1 = {m: _groups(partitions[m], w) for m in ("p1v5", "bootstrap", "llm_only")}
            primary = g1["p1v5"]
            for m in ("bootstrap", "llm_only"):
                n = min(sum(x[0] for x in primary), sum(x[0] for x in g1[m]))
                values["rq1_" + m] = ((sum(expected_prefix_risks(g1[m], n)) -
                                       sum(expected_prefix_risks(primary, n))) / n if n else None)
            matches = _prior(primary, thresholds, w)
            values["rq1_prior"] = sum(v for _, v in matches) / len(matches) if matches else None
        if "rq2" in fam_set:
            n_other = sum(w[s] * scenes[s]["non_supported_pairs"] for s in ids)
            g2 = {m: _groups(partitions[m], w, True) for m in ("p1v5", "llm_only", "parser")}
            a = sum(x[0] for x in g2["p1v5"])
            for m in ("llm_only", "parser"):
                b = sum(x[0] for x in g2[m])
                t = min(a, b)
                k = "rq2_" + m
                values[k] = ((matched_prefix_counts(g2[m], t)[0] -
                              matched_prefix_counts(g2["p1v5"], t)[0]) / n_other
                             if t and n_other else None)
                if report and values[k] is None:
                    reason = ("both" if not t and not n_other
                              else "zero_match" if not t else "empty_non_supported")
                    zero_reasons[k][reason] += patterns[pattern]
                if clone_audit is not None and k in clone_audit:
                    empty = not t or not n_other
                    label = "empty_zero" if empty else "matched_clone"
                    v = values[k]
                    failed = (v is not None or _bootstrap_value(v) != 0 if empty else
                              v is None or abs(v) > F(1, 10**12))
                    clone_audit[k][label]["opportunities"] += patterns[pattern]
                    clone_audit[k][label]["violations"] += patterns[pattern] * int(failed)
        for k in samples:
            samples[k].extend([values[k]] * patterns[pattern])

    all_results = {}
    for label, (rq1_mult, rq2_map) in tail_configs.items():
        all_results[label] = {
            k: {**details[k], **_decision(
                point[k], na[k], samples[k],
                F(1, 60) * rq1_mult if k.startswith("rq1") else (rq2_map or {}).get(k, F(1, 40)),
                k == "rq1_prior")}
            for k in point
        }
    if not report:
        return all_results[None] if single_tail else all_results
    results = all_results[None]
    def ratio(n, d):
        return str(F(n) / d) if d else None
    return dict(
        contrasts=results,
        descriptive=_build_descriptive_report(partitions, observed, thresholds, details, total),
        bootstrap=dict(seed=seed, draw_source="supplied indices", total_draws=len(draws),
                       contrasts={k: dict(
                           estimable_draws=len(seq) - seq.count(None), empty_draws=seq.count(None),
                           **({"empty_reasons": {r: dict(count=zero_reasons[k][r],
                                     rate=ratio(zero_reasons[k][r], len(seq)))
                                     for r in ("zero_match", "empty_non_supported", "both")}}
                              if k in zero_reasons else {}),
                           nonpositive_fraction=(ratio(sum(x is None or x <= 0 for x in seq), len(seq))
                                                 if na[k] is None else None))
                                  for k, seq in samples.items()}))
