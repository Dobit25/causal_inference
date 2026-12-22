"""Two-part read-only profiler for one full Phase TIME study on Amendment 0.

Part A: Full 10,000-draw J6:0 run with low-overhead module-boundary timing
        (measures exact function shares and Call #1 vs Call #2 without
        CPython per-call cProfile hook distortion).
Part B: Fine-grained cProfile sub-profile on 200 unique real draws of J6:0
        tiled to 10,000 rows (strictly diagnostic for primitive-level shares
        such as builtins.sum / Fraction.__new__ / _add / math.gcd).
"""
from __future__ import annotations

import argparse
import cProfile
from fractions import Fraction
import gc
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import pstats
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
AMENDMENT0_MANIFEST_REL = "data/manifests/p1_v5_amendment0_j6_candidate.sha256"
EXPECTED_PYTHON_SHA256 = (
    "5812759bdd07062547301f59c2aaffeb4b4f50618601238380fcf3c9928ee6bb"
)
EXPECTED_PACKAGES = {"numpy": "1.26.4", "scipy": "1.13.1"}
EXPECTED_J6_0_DIGEST = (
    "08c96bca66ac96eb4ad5cf0ccdbad71be64c5961e63b2acc0bd79bfdcf400067"
)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().lower()


def _preflight_verify() -> dict[str, object]:
    src_path = str(ROOT / "src")
    if src_path not in sys.path:
        sys.path.insert(0, src_path)

    manifest_path = ROOT / AMENDMENT0_MANIFEST_REL
    lines = [
        line.strip()
        for line in manifest_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    mismatches = []
    for line in lines:
        expected_hash, rel_path = line.split(None, 1)
        target = ROOT / rel_path
        if not target.is_file() or _sha256_file(target) != expected_hash:
            mismatches.append(rel_path)
    if mismatches:
        raise RuntimeError(f"Amendment 0 manifest mismatch: {mismatches}")

    py_hash = _sha256_file(Path(sys.executable))
    if py_hash != EXPECTED_PYTHON_SHA256:
        raise RuntimeError(f"Python SHA-256 mismatch: {py_hash}")

    pkg_versions = {name: importlib.metadata.version(name) for name in EXPECTED_PACKAGES}
    for name, expected_ver in EXPECTED_PACKAGES.items():
        if pkg_versions[name] != expected_ver:
            raise RuntimeError(f"Package mismatch for {name}: {pkg_versions[name]}")

    return {
        "manifest_total": len(lines),
        "manifest_ok": len(lines) - len(mismatches),
        "python_executable": sys.executable,
        "python_sha256": py_hash,
        "packages": pkg_versions,
        "env": {
            "PYTHONNOUSERSITE": os.environ.get("PYTHONNOUSERSITE"),
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": os.environ.get("PYTEST_DISABLE_PLUGIN_AUTOLOAD"),
            "PYTHONPATH": os.environ.get("PYTHONPATH"),
        },
    }


def _fmt_func(func_key: tuple[str, int, str]) -> str:
    filename, lineno, func_name = func_key
    try:
        rel = Path(filename).resolve().relative_to(ROOT).as_posix()
    except Exception:
        rel = filename.replace("\\", "/")
    return f"{rel}:{lineno}:{func_name}"


def _count_unique_draw_patterns(cell: str, index: int) -> tuple[int, list[int]]:
    import numpy as np
    from fourgraph.p1_v5_simulation_harness import paired_draws

    draws_arr = paired_draws("TIME", cell, index)
    weights = np.zeros((draws_arr.shape[0], 80), dtype=np.uint8)
    np.add.at(weights, (np.arange(draws_arr.shape[0])[:, None], draws_arr), 1)
    unique_rows = len({row.tobytes() for row in weights})
    return unique_rows, [int(draws_arr.shape[0]), int(draws_arr.shape[1])]


def _run_part_a_full_10k_profile(cell: str, idx: int) -> dict[str, object]:
    from fourgraph import (
        p1_v5_scoring_core as core_mod,
        p1_v5_scoring_math as math_mod,
        p1_v5_scoring_replay as replay_mod,
        p1_v5_scoring_scope as scope_mod,
        p1_v5_simulation_fixture_dgp as dgp_mod,
        p1_v5_simulation_harness as harness_mod,
    )

    stats: dict[str, dict[str, float | int]] = {}
    state = {"in_prior": 0, "score_call_idx": 0}
    patches: list[tuple[object, str, object]] = []

    def _rec(name: str, dt: float) -> None:
        entry = stats.setdefault(name, {"calls": 0, "time_s": 0.0})
        entry["calls"] += 1
        entry["time_s"] += dt

    def _wrap_attr(mod: object, attr: str, stat_name: str) -> None:
        orig = getattr(mod, attr)
        patches.append((mod, attr, orig))

        def wrapped(*args, **kwargs):
            t0 = time.perf_counter()
            try:
                return orig(*args, **kwargs)
            finally:
                _rec(stat_name, time.perf_counter() - t0)

        setattr(mod, attr, wrapped)

    # Custom wrappers for nested attribution
    orig_prior = core_mod._prior
    patches.append((core_mod, "_prior", orig_prior))

    def wrapped_prior(*args, **kwargs):
        state["in_prior"] += 1
        t0 = time.perf_counter()
        try:
            return orig_prior(*args, **kwargs)
        finally:
            _rec("core._prior", time.perf_counter() - t0)
            state["in_prior"] -= 1

    core_mod._prior = wrapped_prior

    orig_epr = core_mod.expected_prefix_risks
    patches.append((core_mod, "expected_prefix_risks", orig_epr))
    patches.append((math_mod, "expected_prefix_risks", math_mod.expected_prefix_risks))

    def wrapped_epr(*args, **kwargs):
        t0 = time.perf_counter()
        try:
            return orig_epr(*args, **kwargs)
        finally:
            dt = time.perf_counter() - t0
            _rec("math.expected_prefix_risks_total", dt)
            if state["in_prior"] > 0:
                _rec("math.expected_prefix_risks_from_prior", dt)
            else:
                _rec("math.expected_prefix_risks_from_evaluate_paurc", dt)

    core_mod.expected_prefix_risks = wrapped_epr
    math_mod.expected_prefix_risks = wrapped_epr

    orig_score_cell_a = core_mod.score_cell_a
    patches.append((core_mod, "score_cell_a", orig_score_cell_a))
    patches.append((replay_mod, "score_cell_a", replay_mod.score_cell_a))

    def wrapped_score_cell_a(*args, **kwargs):
        state["score_call_idx"] += 1
        call_num = state["score_call_idx"]
        t0 = time.perf_counter()
        try:
            return orig_score_cell_a(*args, **kwargs)
        finally:
            dt = time.perf_counter() - t0
            _rec("core.score_cell_a_total", dt)
            _rec(f"core.score_cell_a_call_{call_num}", dt)

    core_mod.score_cell_a = wrapped_score_cell_a
    replay_mod.score_cell_a = wrapped_score_cell_a

    # Wrap remaining high-level functions
    _wrap_attr(dgp_mod, "fixture_dgp", "dgp.fixture_dgp")
    _wrap_attr(harness_mod, "paired_fixture_study", "harness.paired_fixture_study")
    _wrap_attr(harness_mod, "_score_phase_fixture_tallies", "harness._score_phase_fixture_tallies")
    _wrap_attr(harness_mod, "score_fixture_tally", "harness.score_fixture_tally")
    _wrap_attr(replay_mod, "score_simulation_fixture", "replay.score_simulation_fixture")
    _wrap_attr(replay_mod, "_score_fixture", "replay._score_fixture")
    _wrap_attr(replay_mod, "_normalize", "replay._normalize")
    _wrap_attr(replay_mod, "classify_publication", "scope.classify_publication")
    patches.append((scope_mod, "classify_publication", scope_mod.classify_publication))
    scope_mod.classify_publication = replay_mod.classify_publication
    _wrap_attr(core_mod, "_batched_counts", "core._batched_counts")
    _wrap_attr(core_mod, "matched_prefix_counts", "math.matched_prefix_counts")
    _wrap_attr(core_mod, "_decision", "core._decision")
    _wrap_attr(core_mod, "_guaranteed", "core._guaranteed")

    # _batched_counts is a generator: wrap its iteration time properly!
    orig_batched_wrapped = core_mod._batched_counts

    def wrapped_batched_gen(*args, **kwargs):
        t0 = time.perf_counter()
        gen = orig_batched_wrapped(*args, **kwargs)
        _rec("core._batched_counts_setup", time.perf_counter() - t0)
        while True:
            ts = time.perf_counter()
            try:
                val = next(gen)
            except StopIteration:
                _rec("core._batched_counts_iter", time.perf_counter() - ts)
                break
            _rec("core._batched_counts_iter", time.perf_counter() - ts)
            yield val

    core_mod._batched_counts = wrapped_batched_gen

    gc.collect()
    t0_wall = time.perf_counter()
    t0_cpu = time.process_time()
    try:
        rq1 = dgp_mod.fixture_dgp(cell, rq=1, index=idx, phase="TIME")
        rq2 = dgp_mod.fixture_dgp(cell, rq=2, index=idx, phase="TIME")
        item = harness_mod.paired_fixture_study("TIME", cell, idx, rq1, rq2)
        tally = harness_mod._score_phase_fixture_tallies(
            ("TIME", {cell: [item]}),
            {"rq1": Fraction(1), "rq2": Fraction(1)},
        )
    finally:
        for mod, attr, orig in reversed(patches):
            setattr(mod, attr, orig)

    wall_s = time.perf_counter() - t0_wall
    cpu_s = time.process_time() - t0_cpu

    cell_tally = tally[cell]
    tally_digest = replay_mod.digest(cell_tally)
    if cell == "J6" and idx == 0 and tally_digest != EXPECTED_J6_0_DIGEST:
        raise RuntimeError(
            f"J6:0 tally digest mismatch: {tally_digest} != {EXPECTED_J6_0_DIGEST}"
        )

    total_score_s = float(stats["core.score_cell_a_total"]["time_s"])
    epr_total_s = float(stats["math.expected_prefix_risks_total"]["time_s"])
    epr_prior_s = float(stats["math.expected_prefix_risks_from_prior"]["time_s"])
    epr_paurc_s = float(stats["math.expected_prefix_risks_from_evaluate_paurc"]["time_s"])
    prior_total_s = float(stats["core._prior"]["time_s"])
    matched_s = float(stats["math.matched_prefix_counts"]["time_s"])
    decision_s = float(stats["core._decision"]["time_s"])
    guaranteed_s = float(stats["core._guaranteed"]["time_s"])
    batched_iter_s = float(stats["core._batched_counts_iter"]["time_s"])
    score_cell_a_remainder_s = (
        total_score_s
        - epr_paurc_s
        - prior_total_s
        - matched_s
        - decision_s
        - guaranteed_s
        - batched_iter_s
    )

    return {
        "mode": "part_a_full_10000_draws_boundary_profile",
        "cell": cell,
        "index": idx,
        "wall_s": wall_s,
        "cpu_s": cpu_s,
        "tally_digest_sha256": tally_digest,
        "j6_cutoffs": cell_tally.get("diagnostics", {}).get("cutoffs"),
        "logic_violations": cell_tally["logic_violations"],
        "breakdown": stats,
        "derived_shares_of_wall": {
            "dgp_rq1_plus_rq2_pct": 100.0 * float(stats["dgp.fixture_dgp"]["time_s"]) / wall_s,
            "paired_fixture_study_pct": 100.0 * float(stats["harness.paired_fixture_study"]["time_s"]) / wall_s,
            "score_cell_a_total_pct": 100.0 * total_score_s / wall_s,
            "score_cell_a_call1_rq1_pct": 100.0 * float(stats["core.score_cell_a_call_1"]["time_s"]) / wall_s,
            "score_cell_a_call2_rq2_pct": 100.0 * float(stats["core.score_cell_a_call_2"]["time_s"]) / wall_s,
            "expected_prefix_risks_total_pct": 100.0 * epr_total_s / wall_s,
            "expected_prefix_risks_from_evaluate_paurc_pct": 100.0 * epr_paurc_s / wall_s,
            "expected_prefix_risks_from_prior_pct": 100.0 * epr_prior_s / wall_s,
            "prior_non_epr_overhead_pct": 100.0 * (prior_total_s - epr_prior_s) / wall_s,
            "matched_prefix_counts_pct": 100.0 * matched_s / wall_s,
            "batched_counts_iter_pct": 100.0 * batched_iter_s / wall_s,
            "decision_pct": 100.0 * decision_s / wall_s,
            "score_cell_a_other_loop_and_sum_fraction_s": score_cell_a_remainder_s,
            "score_cell_a_other_loop_and_sum_fraction_pct": 100.0 * score_cell_a_remainder_s / wall_s,
        },
    }


def _run_part_b_200unique_cprofile(cell: str, idx: int, prof_out: Path) -> dict[str, object]:
    import numpy as np
    from fourgraph import (
        p1_v5_simulation_fixture_dgp as dgp_mod,
        p1_v5_simulation_harness as harness_mod,
    )

    real_draws = harness_mod.paired_draws("TIME", cell, idx)
    tiled_200 = np.tile(real_draws[:200], (50, 1))
    orig_paired_draws = harness_mod.paired_draws

    profiler = cProfile.Profile()
    harness_mod.paired_draws = lambda *args, **kwargs: tiled_200
    gc.collect()
    t0_wall = time.perf_counter()
    t0_cpu = time.process_time()
    try:
        profiler.enable()
        rq1 = dgp_mod.fixture_dgp(cell, rq=1, index=idx, phase="TIME")
        rq2 = dgp_mod.fixture_dgp(cell, rq=2, index=idx, phase="TIME")
        item = harness_mod.paired_fixture_study("TIME", cell, idx, rq1, rq2)
        _ = harness_mod._score_phase_fixture_tallies(
            ("TIME", {cell: [item]}),
            {"rq1": Fraction(1), "rq2": Fraction(1)},
        )
        profiler.disable()
    finally:
        harness_mod.paired_draws = orig_paired_draws

    wall_s = time.perf_counter() - t0_wall
    cpu_s = time.process_time() - t0_cpu

    prof_out.parent.mkdir(parents=True, exist_ok=True)
    profiler.dump_stats(str(prof_out))
    ps = pstats.Stats(profiler)
    total_tt = float(ps.total_tt)

    entries = []
    for func_key, (cc, nc, tt, ct, callers) in ps.stats.items():
        caller_rows = sorted(
            [
                {
                    "caller": _fmt_func(ck),
                    "prim_calls": p_cc,
                    "ncalls": p_nc,
                    "tottime": p_tt,
                    "cumtime": p_ct,
                }
                for ck, (p_cc, p_nc, p_tt, p_ct) in callers.items()
            ],
            key=lambda x: x["cumtime"],
            reverse=True,
        )
        entries.append(
            {
                "func": _fmt_func(func_key),
                "raw_name": func_key[2],
                "prim_calls": cc,
                "ncalls": nc,
                "tottime": tt,
                "pct_tottime": (100.0 * tt / total_tt) if total_tt else 0.0,
                "cumtime": ct,
                "pct_cumtime": (100.0 * ct / total_tt) if total_tt else 0.0,
                "callers": caller_rows,
            }
        )

    top_cumtime = [{k: v for k, v in e.items() if k != "callers"} for e in sorted(entries, key=lambda x: x["cumtime"], reverse=True)[:35]]
    top_tottime = [{k: v for k, v in e.items() if k != "callers"} for e in sorted(entries, key=lambda x: x["tottime"], reverse=True)[:35]]
    epr_callers = [e["callers"] for e in entries if e["raw_name"] == "expected_prefix_risks"]
    sum_callers = [e["callers"] for e in entries if e["func"].endswith(":sum")]

    return {
        "mode": "part_b_cprofile_200_unique_real_draws_diagnostic_only",
        "warning": "200 unique draws tiled 50x; NEVER use as study runtime or budget evidence; use only for internal primitive cost attribution.",
        "unique_draws_input": 200,
        "total_draw_rows": int(tiled_200.shape[0]),
        "wall_s": wall_s,
        "cpu_s": cpu_s,
        "cprofile_total_tt_s": total_tt,
        "total_calls": int(ps.total_calls),
        "prim_calls": int(ps.prim_calls),
        "top_35_cumtime": top_cumtime,
        "top_35_tottime": top_tottime,
        "expected_prefix_risks_callers": epr_callers[0] if epr_callers else [],
        "builtins_sum_callers": sum_callers[0] if sum_callers else [],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Two-part profiler for P1V5 TIME study.")
    parser.add_argument("--cell", default="J6")
    parser.add_argument("--index", type=int, default=0)
    parser.add_argument("--prof-out", required=True)
    parser.add_argument("--json-out", required=True)
    args = parser.parse_args()

    preflight = _preflight_verify()
    part_a = _run_part_a_full_10k_profile(args.cell, args.index)
    unique_draws, draws_shape = _count_unique_draw_patterns(args.cell, args.index)
    part_b = _run_part_b_200unique_cprofile(args.cell, args.index, ROOT / args.prof_out)

    summary = {
        "preflight": preflight,
        "verified_study": {
            "cell": args.cell,
            "index": args.index,
            "draws_shape": draws_shape,
            "unique_draw_patterns": unique_draws,
            "tally_digest_sha256": part_a["tally_digest_sha256"],
        },
        "part_a_full_10k_profile": part_a,
        "part_b_200unique_cprofile": part_b,
    }
    json_path = ROOT / args.json_out
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(
        f"[Part A full 10k {args.cell}:{args.index}] wall={part_a['wall_s']:.4f}s "
        f"cpu={part_a['cpu_s']:.4f}s digest={part_a['tally_digest_sha256']}"
    )
    print(json.dumps(part_a["derived_shares_of_wall"], indent=2))
    print(
        f"[Part B cProfile 200-unique {args.cell}:{args.index}] "
        f"wall={part_b['wall_s']:.4f}s total_tt={part_b['cprofile_total_tt_s']:.4f}s "
        f"calls={part_b['total_calls']}"
    )
    for row in part_b["top_35_tottime"][:15]:
        print(
            f"  tot={row['pct_tottime']:6.2f}% ({row['tottime']:7.4f}s) "
            f"cum={row['pct_cumtime']:6.2f}% ncalls={row['ncalls']:9d} {row['func']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
