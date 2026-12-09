"""One-Shot Confirmatory TEST Scorer for P1V5 v5.6 (0 API calls; strictly invokes audited Amendment 1 kernels)."""
from __future__ import annotations

from collections import Counter, defaultdict
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import sys
from typing import Any, Mapping, Sequence

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from fourgraph.p1_v5_descriptive_report import (  # noqa: E402
    descriptive_tables,
    parent_direction_report,
)
from fourgraph.p1_v5_dev_selection import (  # noqa: E402
    _aggregate_pair_votes,
    _s_ij_frac,
    build_boot_directional_scene_rows,
    build_llm_only_scene_rows,
    build_p1v5_scene_rows,
    summarize_compelled_confirmation,
)
from fourgraph.p1_v5_naive_hybrid import coin  # noqa: E402
from fourgraph.p1_v5_scoring_core import score_cell_a  # noqa: E402
from fourgraph.p1_v5_scoring_math import partial_aurc_float64  # noqa: E402
from fourgraph.p1_v5_scoring_sensitivity import sensitivity  # noqa: E402
from fourgraph.p1_v5_statistical_pipeline import (  # noqa: E402
    PRIOR_THRESHOLD_LABELS,
    _acyclic_tie_filter,
    tie_group_greedy_filter,
)
from fourgraph.partial_graph import PartialGraph  # noqa: E402

TEST_STAT_PATH = ROOT / "data" / "manifests" / "p1_v5_test_statistical_parents" / "test_stat_parents.jsonl"
CELL_A_PATH = ROOT / "data" / "manifests" / "p1_v5_corpora" / "test_cell_a_blocks.jsonl"
CELL_B_PATH = ROOT / "data" / "manifests" / "p1_v5_corpora" / "test_cell_b_blocks.jsonl"
CELL_B_INJ_PATH = ROOT / "data" / "manifests" / "p1_v5_corpora" / "test_cell_b_injected_blocks.jsonl"
AUDIT_CONSENSUS_PATH = ROOT / "data" / "manifests" / "p1_v5_corpora" / "test_human_audit_r1_consensus.jsonl"
AUDIT_KEY_PATH = ROOT / "data" / "manifests" / "p1_v5_corpora" / "test_human_audit_r1_key_150.json"

TIER1_PRIMARY_PATH = ROOT / "data" / "manifests" / "p1_v5_tier1_test" / "tier1_primary_openai_calls.jsonl"
TIER1_ORACLE_PATH = ROOT / "data" / "manifests" / "p1_v5_tier1_test" / "tier1_skeleton_oracle_openai_calls.jsonl"
TIER1_PRIOR_PATH = ROOT / "data" / "manifests" / "p1_v5_tier1_test" / "tier1_llm_as_prior_boss.jsonl"
TIER1_RULE_PATH = ROOT / "data" / "manifests" / "p1_v5_tier1_test" / "tier1_rule_baseline.json"
TIER2B_CALLS_PATH = ROOT / "data" / "manifests" / "p1_v5_tier2b_test" / "tier2b_openrouter_calls.jsonl"
TIER2B_SUMMARY_PATH = ROOT / "data" / "manifests" / "p1_v5_tier2b_test" / "tier2b_execution_summary.json"

OUT_DIR = ROOT / "data" / "manifests" / "p1_v5_confirmatory_test_scoring"
CONFIRMATORY_BOOT_SEED = "P1V5_TEST_CONFIRMATORY_BOOTSTRAP_20261209"
TIER2B_BOOT_SEED = "P1V5_TEST_TIER2B_BOOTSTRAP_20261209"

STRATUM_TO_AXIS_A = {
    "direct_paraphrase_passive": "paraphrase",
    "multisentence": "multi_sentence",
    "negation_retraction": "negation",
    "hypothesis": "hypothesis",
    "association_indirect": "association",
    "internal_conflict": "conflict",
    "absent": "absent",
}
SUPPORTED_STRATA = frozenset({"direct_paraphrase_passive", "multisentence"})


def _canon_pair(u: str, v: str) -> tuple[str, str]:
    return (u, v) if u < v else (v, u)


def _sha_u64(payload: str) -> int:
    return int.from_bytes(hashlib.sha256(payload.encode("utf-8")).digest()[:8], "big")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _frac_to_float_str(val: str | None) -> float | None:
    if val is None:
        return None
    return float(Fraction(val))


def _annotate_rq1_contrasts_float(contrasts: Mapping[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in contrasts.items():
        row = dict(v)
        row["effect_float"] = _frac_to_float_str(v.get("effect"))
        row["lower_float"] = _frac_to_float_str(v.get("lower"))
        out[k] = row
    return out


def _index_calls(rows: Sequence[Mapping[str, Any]]) -> dict[tuple[str, str, str], list[tuple[tuple[str, str], int]]]:
    by_key: dict[tuple[str, str, str], list[tuple[tuple[str, str], int]]] = {}
    for r in rows:
        if int(r["sample_idx"]) != 1:
            continue
        k = (str(r["scene_id"]), str(r["cell"]), str(r["method"]))
        by_key[k] = [((str(c[0][0]), str(c[0][1])), int(c[1])) for c in r["candidates"]]
    return by_key


def _build_p1v5_for_parent(
    scene_stat: Mapping[str, Any],
    p1_sample: Sequence[tuple[tuple[str, str], int]],
    *,
    parent_key: str,
    use_s_ij: bool = True,
    confirmation_on: bool = True,
) -> list[dict[str, Any]]:
    """Build P1V5 rows on Single-BOSS, Constrained-BOSS, or Oracle CPDAG."""
    nodes = tuple(scene_stat["nodes"])
    parent_obj = scene_stat[parent_key]
    p_dir = frozenset((str(e[0]), str(e[1])) for e in parent_obj["directed"])
    p_undir = frozenset(_canon_pair(str(p[0]), str(p[1])) for p in parent_obj["undirected"])
    p_skel = frozenset(_canon_pair(*e) for e in p_dir) | p_undir
    parent_cpdag = PartialGraph.build(nodes, directed=p_dir, undirected=p_undir)
    true_dir = frozenset((str(e[0]), str(e[1])) for e in scene_stat["true_directed"])
    b_total = int(scene_stat["bootstrap_b"])
    edge_stats = scene_stat["bootstrap_edge_stats"]

    votes: dict[tuple[str, str], tuple[list[int], list[int]]] = defaultdict(lambda: ([], []))
    for raw_edge, tier in p1_sample:
        u, v = str(raw_edge[0]), str(raw_edge[1])
        pair = _canon_pair(u, v)
        if pair not in p_skel:
            continue
        ab, ba = votes[pair]
        if (u, v) == pair:
            ab.append(int(tier))
        else:
            ba.append(int(tier))

    rows: list[dict[str, Any]] = []
    for e in sorted(p_dir):
        pair = _canon_pair(*e)
        ab, ba = votes.get(pair, ([], []))
        agg = _aggregate_pair_votes(ab, ba, 1, pair)
        s_ij = _s_ij_frac(edge_stats[f"{pair[0]}__{pair[1]}"], b_total) if use_s_ij else Fraction(1)
        if confirmation_on:
            if agg is None or agg[0] != e:
                continue
            _, agree, mean_tier = agg
            sc = (int(agree), mean_tier, s_ij)
        else:
            sc = (1, Fraction(6), s_ij)
        rows.append(
            {
                "scene": scene_stat["scene_id"],
                "edge": e,
                "kind": "certified_compelled",
                "score": sc,
                "rq1_error": int(e not in true_dir),
            }
        )

    undir_cands = []
    for pair in sorted(p_undir):
        ab, ba = votes.get(pair, ([], []))
        agg = _aggregate_pair_votes(ab, ba, 1, pair)
        if agg is None:
            continue
        win_edge, agree, mean_tier = agg
        s_ij = _s_ij_frac(edge_stats[f"{pair[0]}__{pair[1]}"], b_total) if use_s_ij else Fraction(1)
        undir_cands.append((win_edge, (int(agree), mean_tier, s_ij)))

    filtered = tie_group_greedy_filter(parent_cpdag, undir_cands)
    for e, sc_tuple in filtered["accepted"]:
        rows.append(
            {
                "scene": scene_stat["scene_id"],
                "edge": e,
                "kind": "certified_semantic_orientation",
                "score": sc_tuple,
                "rq1_error": int(e not in true_dir),
            }
        )
    return rows


def _endpoint_stats(rows: Sequence[Mapping[str, Any]], total_scm: int) -> dict[str, Any]:
    pub = len(rows)
    errs = sum(int(r["rq1_error"]) for r in rows)
    return {
        "published": pub,
        "correct": pub - errs,
        "errors": errs,
        "scm_total": total_scm,
        "coverage": (pub / total_scm) if total_scm else 0.0,
        "risk": (errs / pub) if pub else None,
        "precision": ((pub - errs) / pub) if pub else None,
        "reference_recall": ((pub - errs) / total_scm) if total_scm else 0.0,
    }


def _build_parser_rows(scene_stat: Mapping[str, Any], rb_scene: Mapping[str, Any]) -> list[dict[str, Any]]:
    true_dir = frozenset((str(e[0]), str(e[1])) for e in scene_stat["true_directed"])
    rows: list[dict[str, Any]] = []
    for e_raw in rb_scene["published_compelled"]:
        e = (str(e_raw[0]), str(e_raw[1]))
        rows.append({"scene": scene_stat["scene_id"], "edge": e, "score": (1,), "rq1_error": int(e not in true_dir)})
    for e_raw in rb_scene["published_undirected"]:
        e = (str(e_raw[0]), str(e_raw[1]))
        rows.append({"scene": scene_stat["scene_id"], "edge": e, "score": (1,), "rq1_error": int(e not in true_dir)})
    return rows


def _eval_pure_stat_cpdag(stats: Sequence[Mapping[str, Any]], key: str) -> dict[str, Any]:
    total_scm = sum(len(st["true_directed"]) for st in stats)
    directed_pub = 0
    directed_err = 0
    undirected_cnt = 0
    skel_tp = skel_fp = skel_fn = 0
    for st in stats:
        true_dir = frozenset((str(e[0]), str(e[1])) for e in st["true_directed"])
        true_skel = {_canon_pair(*e) for e in true_dir}
        if key in ("single_boss", "constrained_boss", "pc_cpdag", "fges_cpdag"):
            obj = st[key]
            d_edges = [(str(e[0]), str(e[1])) for e in obj["directed"]]
            u_pairs = [_canon_pair(str(p[0]), str(p[1])) for p in obj["undirected"]]
            est_skel = {_canon_pair(*e) for e in d_edges} | set(u_pairs)
            directed_pub += len(d_edges)
            directed_err += sum(1 for e in d_edges if e not in true_dir)
            undirected_cnt += len(u_pairs)
        else:
            raise ValueError(key)
        skel_tp += len(est_skel & true_skel)
        skel_fp += len(est_skel - true_skel)
        skel_fn += len(true_skel - est_skel)
    return {
        "directed_published": directed_pub,
        "directed_correct": directed_pub - directed_err,
        "directed_errors": directed_err,
        "undirected_retained": undirected_cnt,
        "scm_total": total_scm,
        "directed_coverage": directed_pub / total_scm,
        "directed_risk": (directed_err / directed_pub) if directed_pub else None,
        "skeleton_tp": skel_tp,
        "skeleton_fp": skel_fp,
        "skeleton_fn": skel_fn,
    }


def _eval_naive_hybrid(
    stats: Sequence[Mapping[str, Any]],
    p1_by_sid: Mapping[str, Sequence[tuple[tuple[str, str], int]]],
) -> dict[str, Any]:
    total_scm = sum(len(st["true_directed"]) for st in stats)
    published = errors = overrides = cyclic_graphs = cyclic_edges = 0
    src_counts = Counter()
    for st in stats:
        sid = str(st["scene_id"])
        sb_dir = frozenset((str(e[0]), str(e[1])) for e in st["single_boss"]["directed"])
        sb_undir = frozenset(_canon_pair(str(p[0]), str(p[1])) for p in st["single_boss"]["undirected"])
        comp_by_pair = {_canon_pair(*e): e for e in sb_dir}
        skel = set(comp_by_pair) | sb_undir
        true_dir = frozenset((str(e[0]), str(e[1])) for e in st["true_directed"])

        llm_dir: dict[tuple[str, str], tuple[str, str]] = {}
        for edge, _ in p1_by_sid[sid]:
            pair = _canon_pair(*edge)
            if pair in skel:
                llm_dir[pair] = edge

        chosen: list[tuple[str, str]] = []
        adj: dict[str, set[str]] = defaultdict(set)
        for pair in sorted(skel):
            comp = comp_by_pair.get(pair)
            if pair in llm_dir:
                d = llm_dir[pair]
                src_counts["llm_direction"] += 1
                if comp is not None and d != comp:
                    overrides += 1
            elif comp is not None:
                d = comp
                src_counts["parent_compelled_fallback"] += 1
            else:
                d_list, _ = coin(sid, pair)
                d = (str(d_list[0]), str(d_list[1]))
                src_counts["hash_coin"] += 1
            chosen.append(d)
            adj[d[0]].add(d[1])
            published += 1
            if d not in true_dir:
                errors += 1

        def _returns(a: str, b: str) -> bool:
            seen, todo = set(), [b]
            while todo:
                cur = todo.pop()
                if cur == a:
                    return True
                if cur not in seen:
                    seen.add(cur)
                    todo.extend(adj.get(cur, ()))
            return False

        cyc = sum(1 for u, v in chosen if _returns(u, v))
        cyclic_edges += cyc
        if cyc:
            cyclic_graphs += 1

    return {
        "published": published,
        "correct": published - errors,
        "errors": errors,
        "scm_total": total_scm,
        "coverage": published / total_scm,
        "risk": errors / published if published else None,
        "compelled_overrides": overrides,
        "cyclic_graphs": cyclic_graphs,
        "cyclic_edges": cyclic_edges,
        "source_counts": dict(src_counts),
    }


def _eval_tier2b_subset(
    sub_stats: Sequence[Mapping[str, Any]],
    t2b_calls: Mapping[tuple[str, str, str], list[tuple[tuple[str, str], int]]],
    rule_res: Mapping[str, Any],
    total_cost_usd: float,
) -> dict[str, Any]:
    sub_ids = [str(st["scene_id"]) for st in sub_stats]
    n_sub = len(sub_ids)
    rng = np.random.Generator(np.random.PCG64(_sha_u64(TIER2B_BOOT_SEED)))
    draws = rng.integers(0, n_sub, size=(10000, n_sub), dtype=np.int64)
    total_scm = sum(len(st["true_directed"]) for st in sub_stats)

    cell_reports: dict[str, Any] = {}
    for cell in ("A", "B"):
        p1_rows: list[dict[str, Any]] = []
        lo_rows: list[dict[str, Any]] = []
        boot_rows: list[dict[str, Any]] = []
        parser_rows: list[dict[str, Any]] = []
        p1_by_sid: dict[str, list[list[tuple[tuple[str, str], int]]]] = {}
        for st in sub_stats:
            sid = str(st["scene_id"])
            p1_sample = t2b_calls[(sid, cell, "P1")]
            lo_sample = t2b_calls[(sid, cell, "LLM-only")]
            p1_by_sid[sid] = [list(p1_sample)]
            p1_rows.extend(build_p1v5_scene_rows(st, [p1_sample], m_star=1))
            lo_rows.extend(build_llm_only_scene_rows(st, [lo_sample], m_star=1))
            boot_rows.extend(build_boot_directional_scene_rows(st))
            parser_rows.extend(_build_parser_rows(st, rule_res[f"cell_{cell}"]["per_scene"][sid]))

        comp_summary = summarize_compelled_confirmation(sub_stats, p1_by_sid, m_star=1)

        def _paurc_contrast(base_rows: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
            def _grouped(rows: Sequence[Mapping[str, Any]], w: Mapping[str, int]) -> list[tuple[int, int]]:
                g: dict[Any, list[int]] = {}
                for r in rows:
                    wt = w.get(r["scene"], 0)
                    if wt <= 0:
                        continue
                    b = g.setdefault(r["score"], [0, 0])
                    b[0] += wt
                    b[1] += wt * int(r["rq1_error"])
                return [tuple(g[k]) for k in sorted(g, reverse=True)]  # type: ignore[misc]

            w_obs = {s: 1 for s in sub_ids}
            gp, gb = _grouped(p1_rows, w_obs), _grouped(base_rows, w_obs)
            lim = min(sum(n for n, _ in gp), sum(n for n, _ in gb))
            obs_p1 = partial_aurc_float64(gp, lim)
            obs_b = partial_aurc_float64(gb, lim)
            obs_diff = obs_b - obs_p1
            boot_diffs: list[float] = []
            for d_idx in range(10000):
                cnts = np.bincount(draws[d_idx], minlength=n_sub)
                w = {sub_ids[i]: int(cnts[i]) for i in range(n_sub) if cnts[i] > 0}
                gp_b, gb_b = _grouped(p1_rows, w), _grouped(base_rows, w)
                lim_b = min(sum(n for n, _ in gp_b), sum(n for n, _ in gb_b))
                boot_diffs.append(0.0 if lim_b == 0 else (partial_aurc_float64(gb_b, lim_b) - partial_aurc_float64(gp_b, lim_b)))
            boot_diffs.sort()
            lcb95 = boot_diffs[499]  # 5th percentile (1-sided 95%)
            lcb9833 = boot_diffs[166]  # ~1.67th percentile (Bonferroni-3)
            return {
                "shared_limit": lim,
                "p1v5_paurc": obs_p1,
                "baseline_paurc": obs_b,
                "observed_benefit": obs_diff,
                "lcb_95": lcb95,
                "lcb_9833": lcb9833,
                "nonpositive_draw_fraction": sum(1 for x in boot_diffs if x <= 0.0) / len(boot_diffs),
            }

        cell_reports[f"cell_{cell}"] = {
            "endpoints": {
                "p1v5": _endpoint_stats(p1_rows, total_scm),
                "llm_only": _endpoint_stats(lo_rows, total_scm),
                "bootstrap_directional": _endpoint_stats(boot_rows, total_scm),
                "parser": _endpoint_stats(parser_rows, total_scm),
            },
            "compelled_confirmation": comp_summary,
            "paurc_vs_bootstrap": _paurc_contrast(boot_rows),
            "paurc_vs_llm_only": _paurc_contrast(lo_rows),
        }

    # Nominal cost per correct published direction
    correct_a = cell_reports["cell_A"]["endpoints"]["p1v5"]["correct"]
    correct_b = cell_reports["cell_B"]["endpoints"]["p1v5"]["correct"]
    total_correct_p1v5 = correct_a + correct_b
    return {
        "scene_count": n_sub,
        "scm_total_per_cell": total_scm,
        "total_api_cost_usd": total_cost_usd,
        "cost_per_correct_p1v5_direction_usd": (total_cost_usd / total_correct_p1v5) if total_correct_p1v5 else None,
        **cell_reports,
    }


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stats = sorted(_read_jsonl(TEST_STAT_PATH), key=lambda r: str(r["scene_id"]))
    assert len(stats) == 80
    stat_by_sid = {str(st["scene_id"]): st for st in stats}
    scene_ids = [str(st["scene_id"]) for st in stats]

    cell_a_blocks = _read_jsonl(CELL_A_PATH)
    cell_b_blocks = _read_jsonl(CELL_B_PATH)
    cell_b_inj = _read_jsonl(CELL_B_INJ_PATH)

    stratum_by_pair: dict[tuple[str, tuple[str, str]], str] = {}
    for blk in cell_a_blocks:
        cp = blk["canonical_pair"]
        stratum_by_pair[(str(blk["scene_id"]), _canon_pair(str(cp[0]), str(cp[1])))] = str(blk["stratum"])

    t1_calls = _index_calls(_read_jsonl(TIER1_PRIMARY_PATH))
    t1_oracle = _index_calls(_read_jsonl(TIER1_ORACLE_PATH))
    t2b_calls = _index_calls(_read_jsonl(TIER2B_CALLS_PATH))
    rule_res = json.loads(TIER1_RULE_PATH.read_text(encoding="utf-8"))
    t2b_summary = json.loads(TIER2B_SUMMARY_PATH.read_text(encoding="utf-8"))

    # Deterministic 10,000 paired scene draws
    rng = np.random.Generator(np.random.PCG64(_sha_u64(CONFIRMATORY_BOOT_SEED)))
    draws = rng.integers(0, 80, size=(10000, 80), dtype=np.int64)

    # --- SECTION A: PRIMARY CONFIRMATORY CELL A VIA score_cell_a ---
    scenes_meta: dict[str, dict[str, int]] = {}
    labels: dict[tuple[str, tuple[str, str]], bool] = {}
    p1v5_rows_a: list[dict[str, Any]] = []
    boot_rows_a: list[dict[str, Any]] = []
    lo_rows_a: list[dict[str, Any]] = []
    parser_rows_a: list[dict[str, Any]] = []
    p1_by_sid_a: dict[str, list[list[tuple[tuple[str, str], int]]]] = {}

    for st in stats:
        sid = str(st["scene_id"])
        sb_dir = frozenset((str(e[0]), str(e[1])) for e in st["single_boss"]["directed"])
        sb_undir = frozenset(_canon_pair(str(p[0]), str(p[1])) for p in st["single_boss"]["undirected"])
        sb_skel = frozenset(_canon_pair(*e) for e in sb_dir) | sb_undir

        sup_cnt = 0
        non_sup_cnt = 0
        for pair in sb_skel:
            st_name = stratum_by_pair.get((sid, pair), "absent")
            is_sup = st_name in SUPPORTED_STRATA
            labels[(sid, pair)] = is_sup
            if is_sup:
                sup_cnt += 1
            else:
                non_sup_cnt += 1
        scenes_meta[sid] = {
            "scm_count": len(st["true_directed"]),
            "supported_pairs": sup_cnt,
            "non_supported_pairs": non_sup_cnt,
        }

        p1_sample = t1_calls[(sid, "A", "P1")]
        lo_sample = t1_calls[(sid, "A", "LLM-only")]
        p1_by_sid_a[sid] = [list(p1_sample)]

        p1v5_rows_a.extend(build_p1v5_scene_rows(st, [p1_sample], m_star=1))
        boot_rows_a.extend(build_boot_directional_scene_rows(st))
        lo_rows_a.extend(build_llm_only_scene_rows(st, [lo_sample], m_star=1))
        parser_rows_a.extend(_build_parser_rows(st, rule_res["cell_A"]["per_scene"][sid]))

    scorer_rows_a: list[dict[str, Any]] = []
    for method_key, method_rows in (
        ("p1v5", p1v5_rows_a),
        ("bootstrap", boot_rows_a),
        ("llm_only", lo_rows_a),
        ("parser", parser_rows_a),
    ):
        for r in method_rows:
            sid = str(r["scene"])
            pair = _canon_pair(*r["edge"])
            rq2_elig = (sid, pair) in labels
            scorer_rows_a.append(
                {
                    "scene": sid,
                    "method": method_key,
                    "edge": tuple(r["edge"]),
                    "score": tuple(r["score"]),
                    "rq1_error": int(r["rq1_error"]),
                    "rq2_eligible": rq2_elig,
                    "supported": labels.get((sid, pair), False),
                }
            )

    # Prior thresholds L1..L5 from tier1_llm_as_prior_boss.jsonl
    prior_rows = _read_jsonl(TIER1_PRIOR_PATH)
    prior_by_key = {(str(r["threshold"]), str(r["scene_id"])): r for r in prior_rows}
    thresholds: list[tuple[int, dict[str, tuple[tuple[str, str], ...]], dict[str, tuple[int, int]]]] = []
    for t_idx, lbl in enumerate(PRIOR_THRESHOLD_LABELS, start=1):
        constraints: dict[str, tuple[tuple[str, str], ...]] = {}
        counts: dict[str, tuple[int, int]] = {}
        for sid in scene_ids:
            rec = prior_by_key[(lbl, sid)]
            true_dir = frozenset((str(e[0]), str(e[1])) for e in stat_by_sid[sid]["true_directed"])
            constraints[sid] = tuple(sorted((str(e[0]), str(e[1])) for e in rec["required_edges"]))
            dir_edges = [(str(e[0]), str(e[1])) for e in rec["directed"]]
            counts[sid] = (len(dir_edges), sum(1 for e in dir_edges if e not in true_dir))
        thresholds.append((t_idx, constraints, counts))

    primary_cal = score_cell_a(
        scorer_rows_a,
        scenes_meta,
        thresholds,
        draws,
        report=True,
        seed=CONFIRMATORY_BOOT_SEED,
        rq1_multiplier=Fraction(9, 10),
    )
    primary_nom = score_cell_a(
        scorer_rows_a,
        scenes_meta,
        thresholds,
        draws,
        report=True,
        seed=CONFIRMATORY_BOOT_SEED,
        rq1_multiplier=Fraction(1),
    )

    # --- SECTION B: PREREGISTERED SENSITIVITY & TIPPING-POINT RHO* ---
    consensus_by_bid = {str(r["block_id"]): str(r["consensus_label"]) for r in _read_jsonl(AUDIT_CONSENSUS_PATH)}
    grading_key = json.loads(AUDIT_KEY_PATH.read_text(encoding="utf-8"))
    cell_a_by_bid = {str(b["block_id"]): b for b in cell_a_blocks}
    audits: dict[tuple[str, tuple[str, str]], tuple[bool, bool, bool]] = {}
    audited_summary = {"total_in_cell_a": 0, "in_sb_queried_skeleton": 0, "outside_sb_skeleton": 0}
    for kr in grading_key:
        if str(kr["cell"]) != "A":
            continue
        audited_summary["total_in_cell_a"] += 1
        bid = str(kr["block_id"])
        blk = cell_a_by_bid[bid]
        sid = str(blk["scene_id"])
        cp = blk["canonical_pair"]
        pair = _canon_pair(str(cp[0]), str(cp[1]))
        if (sid, pair) not in labels:
            audited_summary["outside_sb_skeleton"] += 1
            continue
        audited_summary["in_sb_queried_skeleton"] += 1
        cons = consensus_by_bid[bid]
        const = str(kr["construction_label"])
        audits[(sid, pair)] = (
            cons in ("A_TO_B_DIRECT", "B_TO_A_DIRECT"),
            {cons, const} == {"A_TO_B_DIRECT", "B_TO_A_DIRECT"},
            cons != const,
        )

    sens_res = sensitivity(
        scorer_rows_a,
        scenes_meta,
        thresholds,
        draws,
        labels,
        audits,
        primary_cal["contrasts"],
        rq1_multiplier=Fraction(9, 10),
    )

    # --- SECTION C: SECONDARY / DESCRIPTIVE CELL A & ABLATIONS ---
    total_scm_a = sum(len(st["true_directed"]) for st in stats)

    # Axis A 7-stratum tables
    axis_a_by_method: dict[str, list[dict[str, Any]]] = defaultdict(list)
    comp_dir_parent_rows: list[dict[str, Any]] = []

    def _collect_axis_a(method_name: str, rows_list: Sequence[Mapping[str, Any]], parent_key: str = "single_boss") -> None:
        for st in stats:
            sid = str(st["scene_id"])
            p_obj = st[parent_key]
            p_dir = frozenset((str(e[0]), str(e[1])) for e in p_obj["directed"])
            p_undir = frozenset(_canon_pair(str(p[0]), str(p[1])) for p in p_obj["undirected"])
            p_skel = frozenset(_canon_pair(*e) for e in p_dir) | p_undir
            true_dir = frozenset((str(e[0]), str(e[1])) for e in st["true_directed"])
            pub_by_pair = {
                _canon_pair(*r["edge"]): tuple(r["edge"])
                for r in rows_list
                if r["scene"] == sid
            }
            for pair in sorted(p_skel):
                pub_e = pub_by_pair.get(pair)
                raw_st = stratum_by_pair.get((sid, pair), "absent")
                axis_a_by_method[method_name].append(
                    {
                        "method": method_name,
                        "scene": sid,
                        "pair": pair,
                        "stratum": STRATUM_TO_AXIS_A[raw_st],
                        "published": pub_e is not None,
                        "correct": (pub_e in true_dir) if pub_e is not None else False,
                        "supported": raw_st in SUPPORTED_STRATA,
                    }
                )
                if method_name == "p1v5":
                    comp_pairs = {_canon_pair(*e) for e in p_dir}
                    comp_dir_parent_rows.append(
                        {
                            "scene": sid,
                            "pair": pair,
                            "parent_state": "compelled" if pair in comp_pairs else "reversible",
                            "published": pub_e is not None,
                            "correct": (pub_e in true_dir) if pub_e is not None else False,
                        }
                    )

    p1v5_cb_rows_a: list[dict[str, Any]] = []
    conf_off_rows_a: list[dict[str, Any]] = []
    no_sij_rows_a: list[dict[str, Any]] = []
    oracle_rows_a: list[dict[str, Any]] = []
    oracle_rows_b: list[dict[str, Any]] = []

    for st in stats:
        sid = str(st["scene_id"])
        p1_a = t1_calls[(sid, "A", "P1")]
        p1v5_cb_rows_a.extend(_build_p1v5_for_parent(st, p1_a, parent_key="constrained_boss"))
        conf_off_rows_a.extend(_build_p1v5_for_parent(st, p1_a, parent_key="single_boss", confirmation_on=False))
        no_sij_rows_a.extend(_build_p1v5_for_parent(st, p1_a, parent_key="single_boss", use_s_ij=False))

        # Skeleton Oracle directly uses ground-truth oracle_cpdag
        oracle_rows_a.extend(_build_p1v5_for_parent(st, t1_oracle[(sid, "A", "Skeleton_Oracle")], parent_key="oracle_cpdag"))
        oracle_rows_b.extend(_build_p1v5_for_parent(st, t1_oracle[(sid, "B", "Skeleton_Oracle")], parent_key="oracle_cpdag"))

    _collect_axis_a("p1v5", p1v5_rows_a, "single_boss")
    _collect_axis_a("bootstrap", boot_rows_a, "single_boss")
    _collect_axis_a("llm_only", lo_rows_a, "single_boss")
    _collect_axis_a("parser", parser_rows_a, "single_boss")
    _collect_axis_a("p1v5_constrained_boss", p1v5_cb_rows_a, "constrained_boss")

    axis_a_tables = {
        m: descriptive_tables(rows, [])["axis_a"] for m, rows in axis_a_by_method.items()
    }
    parent_dir_rep = parent_direction_report(comp_dir_parent_rows, scene_ids, draws.tolist())
    comp_confirm_a = summarize_compelled_confirmation(stats, p1_by_sid_a, m_star=1)

    naive_hybrid_a = _eval_naive_hybrid(stats, {sid: t1_calls[(sid, "A", "P1")] for sid in scene_ids})
    stat_baselines = {
        "single_boss": _eval_pure_stat_cpdag(stats, "single_boss"),
        "constrained_boss": _eval_pure_stat_cpdag(stats, "constrained_boss"),
        "pc": _eval_pure_stat_cpdag(stats, "pc_cpdag"),
        "fges": _eval_pure_stat_cpdag(stats, "fges_cpdag"),
    }
    ablations_a = {
        "p1v5_single_boss": _endpoint_stats(p1v5_rows_a, total_scm_a),
        "p1v5_constrained_boss": _endpoint_stats(p1v5_cb_rows_a, total_scm_a),
        "confirmation_off": _endpoint_stats(conf_off_rows_a, total_scm_a),
        "no_s_ij": _endpoint_stats(no_sij_rows_a, total_scm_a),
        "skeleton_oracle_cell_a": _endpoint_stats(oracle_rows_a, total_scm_a),
        "skeleton_oracle_cell_b": _endpoint_stats(oracle_rows_b, total_scm_a),
    }

    # --- SECTION D: CELL B & AXIS B 3x4 TABLE ---
    p1v5_rows_b: list[dict[str, Any]] = []
    p1v5_cb_rows_b: list[dict[str, Any]] = []
    lo_rows_b: list[dict[str, Any]] = []
    parser_rows_b: list[dict[str, Any]] = []
    p1_by_sid_b: dict[str, list[list[tuple[tuple[str, str], int]]]] = {}

    p1v5_b_outcome_by_pair: dict[tuple[str, tuple[str, str]], dict[str, Any]] = {}
    for st in stats:
        sid = str(st["scene_id"])
        nodes = tuple(st["nodes"])
        sb_dir = frozenset((str(e[0]), str(e[1])) for e in st["single_boss"]["directed"])
        sb_undir = frozenset(_canon_pair(str(p[0]), str(p[1])) for p in st["single_boss"]["undirected"])
        sb_cpdag = PartialGraph.build(nodes, directed=sb_dir, undirected=sb_undir)
        b_total = int(st["bootstrap_b"])
        es = st["bootstrap_edge_stats"]

        p1_b = t1_calls[(sid, "B", "P1")]
        lo_b = t1_calls[(sid, "B", "LLM-only")]
        p1_by_sid_b[sid] = [list(p1_b)]

        p1v5_rows_b.extend(build_p1v5_scene_rows(st, [p1_b], m_star=1))
        p1v5_cb_rows_b.extend(_build_p1v5_for_parent(st, p1_b, parent_key="constrained_boss"))
        lo_rows_b.extend(build_llm_only_scene_rows(st, [lo_b], m_star=1))
        parser_rows_b.extend(_build_parser_rows(st, rule_res["cell_B"]["per_scene"][sid]))

        # Capture exact Cell B runtime outcome & tie-group rejection trace
        votes_b: dict[tuple[str, str], tuple[list[int], list[int]]] = defaultdict(lambda: ([], []))
        for raw_edge, tier in p1_b:
            pair = _canon_pair(str(raw_edge[0]), str(raw_edge[1]))
            if pair not in ({_canon_pair(*e) for e in sb_dir} | sb_undir):
                continue
            ab, ba = votes_b[pair]
            (ab if (str(raw_edge[0]), str(raw_edge[1])) == pair else ba).append(int(tier))

        undir_cands_b = []
        for pair in sorted(sb_undir):
            ab, ba = votes_b.get(pair, ([], []))
            agg = _aggregate_pair_votes(ab, ba, 1, pair)
            if agg is None:
                continue
            s_ij = _s_ij_frac(es[f"{pair[0]}__{pair[1]}"], b_total)
            undir_cands_b.append((agg[0], (int(agg[1]), agg[2], s_ij)))
        filt_b = tie_group_greedy_filter(sb_cpdag, undir_cands_b)
        acc_undir_b = {_canon_pair(*e): e for e, _ in filt_b["accepted"]}
        abst_undir_b = {_canon_pair(*e): (e, reason) for e, _, reason in filt_b["abstained"]}

        comp_by_pair = {_canon_pair(*e): e for e in sb_dir}
        for pair in sorted(set(comp_by_pair) | sb_undir):
            if pair in comp_by_pair:
                comp_e = comp_by_pair[pair]
                agg = _aggregate_pair_votes(*votes_b.get(pair, ([], [])), 1, pair)
                pub_e = comp_e if (agg is not None and agg[0] == comp_e) else None
                p1v5_b_outcome_by_pair[(sid, pair)] = {
                    "outcome": "Est-compelled",
                    "published_edge": pub_e,
                    "raw_proposal": agg[0] if agg else None,
                    "reason": "confirmed" if pub_e else ("compelled_conflict" if agg else "abstained"),
                }
            else:
                if pair in acc_undir_b:
                    p1v5_b_outcome_by_pair[(sid, pair)] = {
                        "outcome": "Est-reversible-compatible",
                        "published_edge": acc_undir_b[pair],
                        "raw_proposal": acc_undir_b[pair],
                        "reason": "accepted",
                    }
                elif pair in abst_undir_b:
                    raw_p, rsn = abst_undir_b[pair]
                    p1v5_b_outcome_by_pair[(sid, pair)] = {
                        "outcome": "Est-reversible-conflict",
                        "published_edge": None,
                        "raw_proposal": raw_p,
                        "reason": rsn,
                    }
                else:
                    p1v5_b_outcome_by_pair[(sid, pair)] = {
                        "outcome": "Est-reversible-compatible",
                        "published_edge": None,
                        "raw_proposal": None,
                        "reason": "llm_abstained",
                    }

    axis_b_rows: list[dict[str, Any]] = []
    pub_lookup = {
        "p1v5": {(r["scene"], _canon_pair(*r["edge"])): tuple(r["edge"]) for r in p1v5_rows_b},
        "p1v5_constrained_boss": {(r["scene"], _canon_pair(*r["edge"])): tuple(r["edge"]) for r in p1v5_cb_rows_b},
        "llm_only": {(r["scene"], _canon_pair(*r["edge"])): tuple(r["edge"]) for r in lo_rows_b},
        "parser": {(r["scene"], _canon_pair(*r["edge"])): tuple(r["edge"]) for r in parser_rows_b},
        "skeleton_oracle": {(r["scene"], _canon_pair(*r["edge"])): tuple(r["edge"]) for r in oracle_rows_b},
    }

    inj_by_class: dict[str, dict[str, int]] = {
        cls: {"total": 0, **{m: 0 for m in pub_lookup}}
        for cls in ("GT-i", "GT-ii", "GT-iii")
    }
    inj_p1v5_by_outcome: dict[str, Counter[str]] = defaultdict(Counter)

    for blk in cell_b_inj:
        sid = str(blk["scene_id"])
        cp = blk["canonical_pair"]
        pair = _canon_pair(str(cp[0]), str(cp[1]))
        ins_cls = str(blk["injection_class"])
        true_e = (str(blk["true_directed_edge"][0]), str(blk["true_directed_edge"][1]))
        injected_wrong_e = (true_e[1], true_e[0])

        info = p1v5_b_outcome_by_pair.get((sid, pair))
        outcome = "Not-queried" if info is None else info["outcome"]
        axis_b_rows.append({"scene": sid, "pair": pair, "insertion": ins_cls, "outcome": outcome})

        inj_by_class[ins_cls]["total"] += 1
        for m, mp in pub_lookup.items():
            if mp.get((sid, pair)) == injected_wrong_e:
                inj_by_class[ins_cls][m] += 1

        p1v5_pub = pub_lookup["p1v5"].get((sid, pair))
        status_lbl = (
            "published_wrong_injected" if p1v5_pub == injected_wrong_e
            else "published_true" if p1v5_pub == true_e
            else "blocked_or_abstained"
        )
        inj_p1v5_by_outcome[outcome][status_lbl] += 1

    axis_b_table = descriptive_tables([], axis_b_rows)["axis_b"]
    comp_confirm_b = summarize_compelled_confirmation(stats, p1_by_sid_b, m_star=1)

    cell_b_endpoints = {
        "p1v5": _endpoint_stats(p1v5_rows_b, total_scm_a),
        "p1v5_constrained_boss": _endpoint_stats(p1v5_cb_rows_b, total_scm_a),
        "llm_only": _endpoint_stats(lo_rows_b, total_scm_a),
        "parser": _endpoint_stats(parser_rows_b, total_scm_a),
        "skeleton_oracle": _endpoint_stats(oracle_rows_b, total_scm_a),
    }

    # --- SECTION E: RQ3 NOMINAL COST & TIER 2(b) SECONDARY READER ---
    # OpenAI Primary nominal cost (Cell A & Cell B P1 calls + LLM-only calls)
    t1_raw_rows = _read_jsonl(TIER1_PRIMARY_PATH)
    t1_cost_by_key = Counter()
    for r in t1_raw_rows:
        t1_cost_by_key[(str(r["cell"]), str(r["method"]))] += float(r["cost_usd"])
    t1_p1_cost_a = t1_cost_by_key[("A", "P1")]
    t1_p1_cost_b = t1_cost_by_key[("B", "P1")]
    t1_p1_correct_a = sum(1 - int(r["rq1_error"]) for r in p1v5_rows_a)
    t1_p1_correct_b = sum(1 - int(r["rq1_error"]) for r in p1v5_rows_b)
    t1_lo_cost_a = t1_cost_by_key[("A", "LLM-only")]
    t1_lo_cost_b = t1_cost_by_key[("B", "LLM-only")]
    t1_lo_correct_a = sum(1 - int(r["rq1_error"]) for r in lo_rows_a)
    t1_lo_correct_b = sum(1 - int(r["rq1_error"]) for r in lo_rows_b)

    sub_sids = set(t2b_summary["selected_scenes"])
    sub_stats = [st for st in stats if str(st["scene_id"]) in sub_sids]
    assert len(sub_stats) == 40
    tier2b_report = _eval_tier2b_subset(sub_stats, t2b_calls, rule_res, float(t2b_summary["total_cost_usd"]))

    out_payload = {
        "protocol_version": "P1V5_v5_6",
        "m_star_locked": 1,
        "bootstrap_draws": 10000,
        "bootstrap_seed": CONFIRMATORY_BOOT_SEED,
        "cell_a_primary": {
            "calibrated_alpha": {
                "rq1_tail": "3/200",
                "rq2_tail": "1/40",
                "contrasts": _annotate_rq1_contrasts_float(primary_cal["contrasts"]),
                "descriptive": primary_cal["descriptive"],
                "bootstrap": primary_cal["bootstrap"],
            },
            "nominal_diagnostic_alpha": {
                "rq1_tail": "1/60",
                "rq2_tail": "1/40",
                "contrasts": _annotate_rq1_contrasts_float(primary_nom["contrasts"]),
            },
        },
        "cell_a_sensitivity": {
            "audit_overlap_summary": audited_summary,
            "direction_inversions": sens_res["direction_inversions"],
            "rq1_clean_scenes": sens_res["rq1_clean"]["scenes"],
            "rq1_clean_contrasts": _annotate_rq1_contrasts_float(sens_res["rq1_clean"]["contrasts"]),
            "rq2_verified_pairs": len(audits),
            "rq2_verified_contrasts": _annotate_rq1_contrasts_float(sens_res["rq2_verified"]["contrasts"]),
            "rq2_corrected_contrasts": _annotate_rq1_contrasts_float(sens_res["rq2_corrected"]["contrasts"]),
            "rq2_excluded_scenes": sens_res["rq2_excluded"]["scenes"],
            "rq2_excluded_contrasts": _annotate_rq1_contrasts_float(sens_res["rq2_excluded"]["contrasts"]),
            "tipping": {
                k: {
                    "rho_star": v.get("rho_star"),
                    "rho_star_float": float(Fraction(v["rho_star"])) if v.get("rho_star") and v["rho_star"] != "not reached" else v.get("status"),
                    "evaluated_count": len(v.get("evaluated", [])),
                }
                for k, v in sens_res["tipping"].items()
            },
        },
        "cell_a_secondary_and_ablations": {
            "compelled_confirmation": comp_confirm_a,
            "parent_direction_report": parent_dir_rep,
            "axis_a_7_strata": axis_a_tables,
            "naive_hybrid": naive_hybrid_a,
            "pure_statistical_baselines": stat_baselines,
            "ablations": ablations_a,
        },
        "cell_b_and_axis_b": {
            "endpoints": cell_b_endpoints,
            "compelled_confirmation": comp_confirm_b,
            "axis_b_3x4_matrix": axis_b_table,
            "injected_wrong_edge_publications_by_class": inj_by_class,
            "p1v5_injected_fate_by_outcome": {k: dict(v) for k, v in sorted(inj_p1v5_by_outcome.items())},
        },
        "rq3_nominal_cost": {
            "tier1_openai": {
                "p1v5_cell_a_cost_usd": t1_p1_cost_a,
                "p1v5_cell_a_correct": t1_p1_correct_a,
                "p1v5_cell_a_cost_per_correct_usd": t1_p1_cost_a / t1_p1_correct_a,
                "p1v5_cell_b_cost_usd": t1_p1_cost_b,
                "p1v5_cell_b_correct": t1_p1_correct_b,
                "p1v5_cell_b_cost_per_correct_usd": t1_p1_cost_b / t1_p1_correct_b,
                "llm_only_cell_a_cost_usd": t1_lo_cost_a,
                "llm_only_cell_a_correct": t1_lo_correct_a,
                "llm_only_cell_a_cost_per_correct_usd": t1_lo_cost_a / t1_lo_correct_a,
                "llm_only_cell_b_cost_usd": t1_lo_cost_b,
                "llm_only_cell_b_correct": t1_lo_correct_b,
                "llm_only_cell_b_cost_per_correct_usd": t1_lo_cost_b / t1_lo_correct_b,
            },
            "tier2b_openrouter": tier2b_report,
        },
    }

    out_json = OUT_DIR / "test_confirmatory_results.json"
    out_json.write_text(json.dumps(out_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    out_sha = OUT_DIR / "test_confirmatory_results.sha256"
    out_sha.write_text(f"{_sha256_file(out_json)}  data/manifests/p1_v5_confirmatory_test_scoring/test_confirmatory_results.json\n", encoding="utf-8")

    c = out_payload["cell_a_primary"]["calibrated_alpha"]["contrasts"]
    print(
        "[CONFIRMATORY TEST SCORING DONE] "
        + " | ".join(
            f"{k}: eff={c[k]['effect_float']} lcb={c[k]['lower_float']} fav={c[k]['favorable']} na={c[k]['na']}"
            for k in ("rq1_bootstrap", "rq1_llm_only", "rq1_prior", "rq2_llm_only", "rq2_parser")
        )
    )
    print(f"Wrote {out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
