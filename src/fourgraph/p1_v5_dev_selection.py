"""P1V5 v5.6 Step 3.3 DEV selection engine: 3-candidate paired 1-SE rule, Gate 1, and DEV diagnostics."""
from __future__ import annotations

from collections import Counter, defaultdict
from fractions import Fraction
import hashlib
import math
from typing import Any, Mapping, Sequence

import numpy as np

from fourgraph.p1_v5_scoring_math import partial_aurc_float64
from fourgraph.p1_v5_statistical_pipeline import _acyclic_tie_filter, tie_group_greedy_filter
from fourgraph.partial_graph import Edge, PartialGraph

DEV_SELECTION_SEED = "P1V5_DEV_SELECTION_SEED_20261130"


def _canon_pair(u: str, v: str) -> Edge:
    return (u, v) if u < v else (v, u)


def _sha_u64(payload: str) -> int:
    return int.from_bytes(hashlib.sha256(payload.encode("utf-8")).digest()[:8], "big")


def _aggregate_pair_votes(
    ab_tiers: Sequence[int],
    ba_tiers: Sequence[int],
    m_star: int,
    pair: Edge,
) -> tuple[Edge, int, Fraction] | None:
    """Aggregate up to m* directional votes into (winning_edge, agree_count, mean_tier_frac) or None."""
    a, b = pair
    if m_star == 1:
        if ab_tiers:
            return (a, b), 1, Fraction(int(ab_tiers[0]))
        if ba_tiers:
            return (b, a), 1, Fraction(int(ba_tiers[0]))
        return None
    if m_star == 2:
        if len(ab_tiers) == 2:
            return (a, b), 2, Fraction(sum(int(x) for x in ab_tiers), 2)
        if len(ba_tiers) == 2:
            return (b, a), 2, Fraction(sum(int(x) for x in ba_tiers), 2)
        if len(ab_tiers) == 1 and len(ba_tiers) == 1:
            t_ab, t_ba = int(ab_tiers[0]), int(ba_tiers[0])
            if t_ab > t_ba:
                return (a, b), 1, Fraction(t_ab)
            if t_ba > t_ab:
                return (b, a), 1, Fraction(t_ba)
            return None
        if len(ab_tiers) == 1:
            return (a, b), 1, Fraction(int(ab_tiers[0]))
        if len(ba_tiers) == 1:
            return (b, a), 1, Fraction(int(ba_tiers[0]))
        return None
    if m_star == 3:
        if len(ab_tiers) >= 2:
            return (a, b), len(ab_tiers), Fraction(sum(int(x) for x in ab_tiers), len(ab_tiers))
        if len(ba_tiers) >= 2:
            return (b, a), len(ba_tiers), Fraction(sum(int(x) for x in ba_tiers), len(ba_tiers))
        return None
    raise ValueError(f"m_star must be in {{1, 2, 3}}, got {m_star}")


def _s_ij_frac(stat_entry: Mapping[str, Any], b_total: int) -> Fraction:
    counts = stat_entry.get("counts", {})
    present = b_total - int(counts.get("absent", 0))
    return Fraction(present, b_total)


def _collect_pair_votes(
    samples: Sequence[Sequence[tuple[Edge, int]]],
    m_star: int,
    allowed_pairs: frozenset[Edge] | None = None,
) -> dict[Edge, tuple[list[int], list[int]]]:
    """Collect directional confidence tiers per canonical pair across the first m* samples."""
    votes: dict[Edge, tuple[list[int], list[int]]] = defaultdict(lambda: ([], []))
    for s_idx in range(m_star):
        for raw_edge, tier in samples[s_idx]:
            u, v = str(raw_edge[0]), str(raw_edge[1])
            pair = _canon_pair(u, v)
            if allowed_pairs is not None and pair not in allowed_pairs:
                continue
            ab, ba = votes[pair]
            if (u, v) == pair:
                ab.append(int(tier))
            else:
                ba.append(int(tier))
    return votes


def summarize_compelled_confirmation(
    scene_stats: Sequence[Mapping[str, Any]],
    p1_samples_by_scene: Mapping[str, Sequence[Sequence[tuple[Edge, int]]]],
    *,
    m_star: int,
) -> dict[str, int]:
    """Summarize compelled confirmation vs withheld/blocked counts across scenes for sample count m*."""
    totals = {
        "total_parent_compelled": 0,
        "certified_compelled": 0,
        "certified_compelled_correct": 0,
        "certified_compelled_errors": 0,
        "blocked_compelled_errors": 0,
        "withheld_true_compelled": 0,
        "compelled_text_conflicts": 0,
    }
    for st in scene_stats:
        sid = str(st["scene_id"])
        sb_dir = frozenset((str(e[0]), str(e[1])) for e in st["single_boss"]["directed"])
        sb_undir = frozenset(_canon_pair(str(p[0]), str(p[1])) for p in st["single_boss"]["undirected"])
        sb_skel = frozenset(_canon_pair(*e) for e in sb_dir) | sb_undir
        true_dir = frozenset((str(e[0]), str(e[1])) for e in st["true_directed"])
        votes = _collect_pair_votes(p1_samples_by_scene[sid], m_star, sb_skel)

        for e in sorted(sb_dir):
            totals["total_parent_compelled"] += 1
            pair = _canon_pair(*e)
            ab, ba = votes.get(pair, ([], []))
            agg = _aggregate_pair_votes(ab, ba, m_star, pair)
            if agg is not None and agg[0] == e:
                totals["certified_compelled"] += 1
                if e in true_dir:
                    totals["certified_compelled_correct"] += 1
                else:
                    totals["certified_compelled_errors"] += 1
            else:
                if agg is not None and agg[0] != e:
                    totals["compelled_text_conflicts"] += 1
                if e in true_dir:
                    totals["withheld_true_compelled"] += 1
                else:
                    totals["blocked_compelled_errors"] += 1
    return totals


def build_p1v5_scene_rows(
    scene_stat: Mapping[str, Any],
    p1_samples: Sequence[Sequence[tuple[Edge, int]]],
    *,
    m_star: int,
) -> list[dict[str, Any]]:
    """Build ranked post-feasibility P1V5 (Single-BOSS) rows for one scene at sample count m*."""
    nodes = tuple(scene_stat["nodes"])
    sb_dir = frozenset((str(e[0]), str(e[1])) for e in scene_stat["single_boss"]["directed"])
    sb_undir = frozenset(_canon_pair(str(p[0]), str(p[1])) for p in scene_stat["single_boss"]["undirected"])
    sb_skel = frozenset(_canon_pair(*e) for e in sb_dir) | sb_undir
    single_boss = PartialGraph.build(nodes, directed=sb_dir, undirected=sb_undir)
    true_dir = frozenset((str(e[0]), str(e[1])) for e in scene_stat["true_directed"])
    b_total = int(scene_stat["bootstrap_b"])
    edge_stats = scene_stat["bootstrap_edge_stats"]

    # Primary P1V5 operates strictly on Single-BOSS; ignore Constrained-BOSS \ Single-BOSS edges
    votes = _collect_pair_votes(p1_samples, m_star, sb_skel)

    rows: list[dict[str, Any]] = []
    # Compelled confirmation retained: publish parent compelled edge only when P1 confirms exact same direction
    for e in sorted(sb_dir):
        pair = _canon_pair(*e)
        ab, ba = votes.get(pair, ([], []))
        agg = _aggregate_pair_votes(ab, ba, m_star, pair)
        if agg is None or agg[0] != e:
            continue
        _, agree, mean_tier = agg
        s_ij = _s_ij_frac(edge_stats[f"{pair[0]}__{pair[1]}"], b_total)
        rows.append(
            {
                "scene": scene_stat["scene_id"],
                "edge": e,
                "kind": "certified_compelled",
                "score": (int(agree), mean_tier, s_ij),
                "rq1_error": int(e not in true_dir),
            }
        )

    undir_candidates: list[tuple[Edge, tuple[Any, ...]]] = []
    for pair in sorted(sb_undir):
        ab, ba = votes.get(pair, ([], []))
        agg = _aggregate_pair_votes(ab, ba, m_star, pair)
        if agg is None:
            continue
        win_edge, agree, mean_tier = agg
        s_ij = _s_ij_frac(edge_stats[f"{pair[0]}__{pair[1]}"], b_total)
        undir_candidates.append((win_edge, (int(agree), mean_tier, s_ij)))

    filtered = tie_group_greedy_filter(single_boss, undir_candidates)
    for e, sc_tuple in filtered["accepted"]:
        agree, mean_tier, s_ij = sc_tuple
        rows.append(
            {
                "scene": scene_stat["scene_id"],
                "edge": e,
                "kind": "certified_semantic_orientation",
                "score": (int(agree), mean_tier, s_ij),
                "rq1_error": int(e not in true_dir),
            }
        )
    return rows


def build_llm_only_scene_rows(
    scene_stat: Mapping[str, Any],
    llm_only_samples: Sequence[Sequence[tuple[Edge, int]]],
    *,
    m_star: int,
) -> list[dict[str, Any]]:
    """Build ranked acyclic LLM-only rows for one scene at matched sample count m*."""
    nodes = tuple(scene_stat["nodes"])
    true_dir = frozenset((str(e[0]), str(e[1])) for e in scene_stat["true_directed"])
    votes = _collect_pair_votes(llm_only_samples, m_star)

    candidates: list[tuple[Edge, tuple[int, Fraction]]] = []
    score_by_edge: dict[Edge, tuple[int, Fraction]] = {}
    for pair in sorted(votes):
        ab, ba = votes[pair]
        agg = _aggregate_pair_votes(ab, ba, m_star, pair)
        if agg is None:
            continue
        win_edge, agree, mean_tier = agg
        sc_tuple = (int(agree), mean_tier)
        candidates.append((win_edge, sc_tuple))
        score_by_edge[win_edge] = sc_tuple

    accepted = _acyclic_tie_filter(nodes, candidates)
    return [
        {
            "scene": scene_stat["scene_id"],
            "edge": e,
            "kind": "llm_only",
            "score": score_by_edge[e],
            "rq1_error": int(e not in true_dir),
        }
        for e in accepted
    ]


def build_boot_directional_scene_rows(scene_stat: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Build Bootstrap-BOSS CPDAG directional frequency baseline rows ranked uniformly over Single-BOSS skeleton."""
    nodes = tuple(scene_stat["nodes"])
    sb_dir = frozenset((str(e[0]), str(e[1])) for e in scene_stat["single_boss"]["directed"])
    sb_undir = frozenset(_canon_pair(str(p[0]), str(p[1])) for p in scene_stat["single_boss"]["undirected"])
    sb_skel = frozenset(_canon_pair(*e) for e in sb_dir) | sb_undir
    true_dir = frozenset((str(e[0]), str(e[1])) for e in scene_stat["true_directed"])
    b_total = int(scene_stat["bootstrap_b"])
    edge_stats = scene_stat["bootstrap_edge_stats"]

    candidates: list[tuple[Edge, tuple[Fraction]]] = []
    score_by_edge: dict[Edge, tuple[Fraction]] = {}
    for pair in sorted(sb_skel):
        counts = edge_stats[f"{pair[0]}__{pair[1]}"].get("counts", {})
        a_to_b = int(counts.get("a_to_b", 0))
        b_to_a = int(counts.get("b_to_a", 0))
        if a_to_b > b_to_a:
            win_edge = (pair[0], pair[1])
            sc_tuple = (Fraction(a_to_b, b_total),)
        elif b_to_a > a_to_b:
            win_edge = (pair[1], pair[0])
            sc_tuple = (Fraction(b_to_a, b_total),)
        else:
            continue
        candidates.append((win_edge, sc_tuple))
        score_by_edge[win_edge] = sc_tuple

    accepted = _acyclic_tie_filter(nodes, candidates)
    return [
        {
            "scene": scene_stat["scene_id"],
            "edge": e,
            "kind": "boot_dir",
            "score": score_by_edge[e],
            "rq1_error": int(e not in true_dir),
        }
        for e in accepted
    ]


def _groups_from_rows(rows: Sequence[Mapping[str, Any]], weights: Mapping[str, int]) -> list[tuple[int, int]]:
    groups: dict[Any, list[int]] = {}
    for row in rows:
        w = int(weights.get(row["scene"], 0))
        if w <= 0:
            continue
        bucket = groups.setdefault(row["score"], [0, 0])
        bucket[0] += w
        bucket[1] += w * int(row["rq1_error"])
    return [(v[0], v[1]) for _, v in sorted(groups.items(), reverse=True)]


def _paurc_for_weights(
    rows_a: Sequence[Mapping[str, Any]],
    rows_b: Sequence[Mapping[str, Any]],
    weights: Mapping[str, int],
) -> tuple[float, float, int] | None:
    ga = _groups_from_rows(rows_a, weights)
    gb = _groups_from_rows(rows_b, weights)
    cap_a = sum(n for n, _ in ga)
    cap_b = sum(n for n, _ in gb)
    limit = min(cap_a, cap_b)
    if limit <= 0:
        return None
    return partial_aurc_float64(ga, limit), partial_aurc_float64(gb, limit), limit


def _paurc_multi_shared(
    streams: Mapping[Any, Sequence[Mapping[str, Any]]],
    weights: Mapping[str, int],
) -> tuple[dict[Any, float], int] | None:
    grouped = {k: _groups_from_rows(rows, weights) for k, rows in streams.items()}
    limit = min((sum(n for n, _ in g) for g in grouped.values()), default=0)
    if limit <= 0:
        return None
    vals = {k: partial_aurc_float64(g, limit) for k, g in grouped.items()}
    return vals, limit


def evaluate_dev_selection(
    scene_stats: Sequence[Mapping[str, Any]],
    p1_samples_by_scene: Mapping[str, Sequence[Sequence[tuple[Edge, int]]]],
    llm_only_samples_by_scene: Mapping[str, Sequence[Sequence[tuple[Edge, int]]]],
    *,
    n_boot: int = 10000,
    seed: str = DEV_SELECTION_SEED,
) -> dict[str, Any]:
    """Run Step 3.3 3-way 1-SE selection, Gate 1 evaluation, and DEV tie diagnostics."""
    scene_ids = [str(st["scene_id"]) for st in scene_stats]
    n_scenes = len(scene_ids)
    obs_weights = {sid: 1 for sid in scene_ids}

    p1v5_rows_by_m: dict[int, list[dict[str, Any]]] = {}
    llm_only_rows_by_m: dict[int, list[dict[str, Any]]] = {}
    for m_star in (1, 2, 3):
        p1_all: list[dict[str, Any]] = []
        lo_all: list[dict[str, Any]] = []
        for st in scene_stats:
            sid = str(st["scene_id"])
            p1_all.extend(build_p1v5_scene_rows(st, p1_samples_by_scene[sid], m_star=m_star))
            lo_all.extend(build_llm_only_scene_rows(st, llm_only_samples_by_scene[sid], m_star=m_star))
        p1v5_rows_by_m[m_star] = p1_all
        llm_only_rows_by_m[m_star] = lo_all

    boot_rows: list[dict[str, Any]] = []
    for st in scene_stats:
        boot_rows.extend(build_boot_directional_scene_rows(st))

    obs_shared = _paurc_multi_shared(p1v5_rows_by_m, obs_weights)
    if obs_shared is None:
        return {
            "status": "NOT_ESTIMABLE_ZERO_SHARED_DOMAIN",
            "scene_count": n_scenes,
            "m_shared_dev": 0,
            "selected_m_star": None,
        }
    obs_paurc, m_shared_dev = obs_shared
    best_m = min((1, 2, 3), key=lambda m: (obs_paurc[m], m))

    rng = np.random.Generator(np.random.PCG64(_sha_u64(seed)))
    draws = rng.integers(0, n_scenes, size=(n_boot, n_scenes), dtype=np.int64)

    diff_vs_best: dict[int, list[float]] = {m: [] for m in (1, 2, 3)}
    for d_idx in range(n_boot):
        counts = np.bincount(draws[d_idx], minlength=n_scenes)
        w = {scene_ids[i]: int(counts[i]) for i in range(n_scenes) if counts[i] > 0}
        res_d = _paurc_multi_shared(p1v5_rows_by_m, w)
        if res_d is None:
            continue
        vals_d, _ = res_d
        for m in (1, 2, 3):
            diff_vs_best[m].append(vals_d[m] - vals_d[best_m])

    one_se_candidates: dict[str, dict[str, Any]] = {}
    selected_m_star: int | None = None
    for m in (1, 2, 3):
        obs_diff = obs_paurc[m] - obs_paurc[best_m]
        arr = np.asarray(diff_vs_best[m], dtype=np.float64)
        se_paired = float(np.std(arr, ddof=1)) if len(arr) > 1 else 0.0
        within_1se = obs_diff <= se_paired + 1e-12
        if within_1se and selected_m_star is None:
            selected_m_star = m
        one_se_candidates[f"m{m}"] = {
            "m_star": m,
            "accepted_edges_total": len(p1v5_rows_by_m[m]),
            "shared_domain_paurc": obs_paurc[m],
            "diff_vs_best": obs_diff,
            "paired_se": se_paired,
            "within_1_se": within_1se,
            "valid_draws": len(arr),
        }

    assert selected_m_star is not None
    # Gate 1 evaluation at locked m*
    p1_sel_rows = p1v5_rows_by_m[selected_m_star]
    lo_sel_rows = llm_only_rows_by_m[selected_m_star]

    def _gate_contrast(base_rows: Sequence[Mapping[str, Any]], label: str) -> dict[str, Any]:
        obs_pair = _paurc_for_weights(p1_sel_rows, base_rows, obs_weights)
        if obs_pair is None:
            return {"comparator": label, "status": "NOT_ESTIMABLE", "pass_lower_gt_0": False}
        obs_p1, obs_base, obs_lim = obs_pair
        obs_benefit = obs_base - obs_p1  # positive => P1V5 lower risk than baseline
        diffs: list[float] = []
        for d_idx in range(n_boot):
            counts = np.bincount(draws[d_idx], minlength=n_scenes)
            w = {scene_ids[i]: int(counts[i]) for i in range(n_scenes) if counts[i] > 0}
            pair_d = _paurc_for_weights(p1_sel_rows, base_rows, w)
            diffs.append(0.0 if pair_d is None else (pair_d[1] - pair_d[0]))
        diffs.sort()
        rank_5pct = math.ceil(n_boot * 0.05) - 1
        lower_95 = diffs[rank_5pct]
        return {
            "comparator": label,
            "shared_limit": obs_lim,
            "p1v5_paurc": obs_p1,
            "baseline_paurc": obs_base,
            "observed_benefit": obs_benefit,
            "one_sided_95_lower_bound": lower_95,
            "nonpositive_draw_fraction": sum(1 for x in diffs if x <= 0.0) / len(diffs),
            "pass_lower_gt_0": lower_95 > 0.0,
        }

    c_boot = _gate_contrast(boot_rows, "bootstrap_boss_cpdag_directional")
    c_llm_only = _gate_contrast(lo_sel_rows, f"llm_only_m{selected_m_star}")
    gate1_pass = bool(c_boot["pass_lower_gt_0"] and c_llm_only["pass_lower_gt_0"])

    # Mandatory DEV tie / distinct-score & compelled confirmation diagnostics
    tie_diag: dict[str, dict[str, Any]] = {}
    compelled_confirmation_by_m: dict[str, dict[str, int]] = {}
    for m in (1, 2, 3):
        m_rows = p1v5_rows_by_m[m]
        all_scores = [r["score"] for r in m_rows]
        cnt = Counter(all_scores)
        tied_edges = sum(v for v in cnt.values() if v > 1)
        largest_group = cnt.most_common(1)[0][1] if cnt else 0
        comp_cnt = sum(1 for r in m_rows if r["kind"] == "certified_compelled")
        sem_cnt = sum(1 for r in m_rows if r["kind"] == "certified_semantic_orientation")
        tie_diag[f"m{m}"] = {
            "published_edges": len(m_rows),
            "certified_compelled_edges": comp_cnt,
            "certified_semantic_orientation_edges": sem_cnt,
            "distinct_scores": len(cnt),
            "max_tie_group_fraction": (largest_group / len(m_rows)) if m_rows else 0.0,
            "residual_tie_rate": (tied_edges / len(m_rows)) if m_rows else 0.0,
            "published_errors": sum(int(r["rq1_error"]) for r in m_rows),
        }
        compelled_confirmation_by_m[f"m{m}"] = summarize_compelled_confirmation(
            scene_stats, p1_samples_by_scene, m_star=m
        )

    undir_s_vals = [
        float(st["bootstrap_edge_stats"][f"{p[0]}__{p[1]}"]["s_ij"])
        for st in scene_stats
        for p in st["single_boss"]["undirected"]
    ]
    s_eq_1_cnt = sum(1 for v in undir_s_vals if v == 1.0)
    max_tie_group_frac = (Counter(undir_s_vals).most_common(1)[0][1] / len(undir_s_vals)) if undir_s_vals else 0.0

    return {
        "status": "PASS_GATE_1" if gate1_pass else "GATE_1_FAIL_BENCHMARK_PIVOT",
        "scene_count": n_scenes,
        "n_boot": n_boot,
        "m_shared_dev": m_shared_dev,
        "best_point_estimate_m_star": best_m,
        "selected_m_star": selected_m_star,
        "candidates": one_se_candidates,
        "gate_1": {
            "pass": gate1_pass,
            "vs_bootstrap_directional": c_boot,
            "vs_llm_only": c_llm_only,
        },
        "diagnostics": {
            "compelled_confirmation_selected": compelled_confirmation_by_m[f"m{selected_m_star}"],
            "compelled_confirmation_by_m": compelled_confirmation_by_m,
            "tie_stats_by_m": tie_diag,
            "s_ij_eq_1_count": s_eq_1_cnt,
            "total_single_boss_undirected": len(undir_s_vals),
            "max_tie_group_fraction": max_tie_group_frac,
            "s_ij_saturation_warning": max_tie_group_frac > 0.30,
        },
    }

