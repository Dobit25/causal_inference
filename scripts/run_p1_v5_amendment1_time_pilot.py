"""Formal 14/14-cell Phase TIME runner for signed P1V5 Amendment 1 (non-inferential)."""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
from fractions import Fraction
import gc
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_REL = "data/manifests/p1_v5_amendment1_candidate.sha256"
EXPECTED_TAG = "p1v5-v5.6-amendment1"
EXPECTED_PYTHON_SHA256 = (
    "5812759bdd07062547301f59c2aaffeb4b4f50618601238380fcf3c9928ee6bb"
)
EXPECTED_PACKAGES = {"numpy": "1.26.4", "scipy": "1.13.1"}
CANONICAL_CELL_ORDER = (
    "J0", "J1", "J2", "J3", "J4", "J5", "J6",
    "P1", "P2", "P3", "F1", "F2", "F3", "F4",
)
AMENDMENT0_GOLDEN_TIME_DIGESTS = {
    "J0": "3eb0380b1c28a5f930d6699597046fcc5a32c4d8aee48da22261a10ec2422fa4",
    "J2": "0720dc4b67d03bc65b942285582c27c97e7aa0bdd3c0c5255e39395ba5685215",
    "J5": "d2c5db2fcca48c810b89a73e5fda69e9f88b40162a7ea757ff0c463e838b2029",
    "J6": "08c96bca66ac96eb4ad5cf0ccdbad71be64c5961e63b2acc0bd79bfdcf400067",
    "F1": "8bdacb829deb97b18733d87b735a607d5b469d0897bc1d0f2da7643b9ace2660",
}
BUDGET_CEILING_WORKER_HOURS = 168.0
BUDGET_CEILING_WORKER_SECONDS = 168.0 * 3600.0
WORKER_MEM_LIMIT_MIB = 6144.0


class _PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
    _fields_ = [
        ("cb", wintypes.DWORD),
        ("PageFaultCount", wintypes.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t),
        ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
        ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t),
        ("PeakPagefileUsage", ctypes.c_size_t),
        ("PrivateUsage", ctypes.c_size_t),
    ]


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", wintypes.DWORD),
        ("dwMemoryLoad", wintypes.DWORD),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def _memory_snapshot() -> dict[str, float]:
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    psapi.GetProcessMemoryInfo.argtypes = [
        wintypes.HANDLE,
        ctypes.POINTER(_PROCESS_MEMORY_COUNTERS_EX),
        wintypes.DWORD,
    ]
    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
    kernel32.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(_MEMORYSTATUSEX)]
    kernel32.GlobalMemoryStatusEx.restype = wintypes.BOOL

    pmc = _PROCESS_MEMORY_COUNTERS_EX()
    pmc.cb = ctypes.sizeof(pmc)
    handle = kernel32.GetCurrentProcess()
    if not psapi.GetProcessMemoryInfo(handle, ctypes.byref(pmc), pmc.cb):
        raise OSError(ctypes.get_last_error(), "GetProcessMemoryInfo failed")

    sys_mem = _MEMORYSTATUSEX()
    sys_mem.dwLength = ctypes.sizeof(sys_mem)
    if not kernel32.GlobalMemoryStatusEx(ctypes.byref(sys_mem)):
        raise OSError(ctypes.get_last_error(), "GlobalMemoryStatusEx failed")

    return {
        "rss_mib": pmc.WorkingSetSize / (1024 * 1024),
        "peak_rss_mib": pmc.PeakWorkingSetSize / (1024 * 1024),
        "peak_commit_mib": pmc.PeakPagefileUsage / (1024 * 1024),
        "sys_avail_gib": sys_mem.ullAvailPhys / (1024**3),
        "sys_load_pct": float(sys_mem.dwMemoryLoad),
    }


def _preflight_verify(check_git: bool = True) -> dict[str, object]:
    src_path = str(ROOT / "src")
    if src_path not in sys.path:
        sys.path.insert(0, src_path)

    manifest_path = ROOT / MANIFEST_REL
    if not manifest_path.is_file():
        raise RuntimeError(f"Missing Amendment 1 manifest: {manifest_path}")
    lines = [l.strip() for l in manifest_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    if len(lines) != 35:
        raise RuntimeError(f"Expected 35 manifest entries, got {len(lines)}")
    manifest_paths = []
    for line in lines:
        expected_hash, rel_path = line.split(None, 1)
        manifest_paths.append(rel_path)
        actual_hash = _sha256_file(ROOT / rel_path)
        if actual_hash != expected_hash.lower():
            raise RuntimeError(f"Manifest hash mismatch for {rel_path}: {actual_hash} != {expected_hash}")

    py_sha = _sha256_file(Path(sys.executable))
    if py_sha != EXPECTED_PYTHON_SHA256:
        raise RuntimeError(f"Python SHA mismatch: {py_sha} != {EXPECTED_PYTHON_SHA256}")

    pkg_versions = {}
    for pkg, expected_ver in EXPECTED_PACKAGES.items():
        actual_ver = importlib.metadata.version(pkg)
        pkg_versions[pkg] = actual_ver
        if actual_ver != expected_ver:
            raise RuntimeError(f"Package {pkg} version mismatch: {actual_ver} != {expected_ver}")

    head_commit = None
    tag_commit = None
    if check_git:
        head_proc = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=str(ROOT), capture_output=True, text=True, check=True,
        )
        tag_proc = subprocess.run(
            ["git", "rev-parse", f"{EXPECTED_TAG}^{{commit}}"], cwd=str(ROOT), capture_output=True, text=True, check=True,
        )
        head_commit = head_proc.stdout.strip()
        tag_commit = tag_proc.stdout.strip()
        if head_commit != tag_commit:
            raise RuntimeError(f"HEAD {head_commit} != {EXPECTED_TAG} {tag_commit}")
        diff_proc = subprocess.run(
            ["git", "diff", "--name-only", EXPECTED_TAG, "--", *manifest_paths],
            cwd=str(ROOT), capture_output=True, text=True, check=True,
        )
        if diff_proc.stdout.strip():
            raise RuntimeError(f"Dirty manifest paths vs {EXPECTED_TAG}: {diff_proc.stdout.strip()}")

    return {
        "manifest_rel": MANIFEST_REL,
        "manifest_sha256": _sha256_file(manifest_path),
        "manifest_verified": len(lines),
        "python_executable": sys.executable,
        "python_sha256": py_sha,
        "packages": pkg_versions,
        "tag": EXPECTED_TAG,
        "commit": head_commit,
    }


def _count_unique_draw_patterns(cell: str, index: int) -> tuple[int, tuple[int, int]]:
    import numpy as np
    from fourgraph.p1_v5_simulation_harness import paired_draws

    draws_arr = paired_draws("TIME", cell, index)
    weights = np.zeros((draws_arr.shape[0], 80), dtype=np.uint8)
    np.add.at(weights, (np.arange(draws_arr.shape[0])[:, None], draws_arr), 1)
    unique_rows = len({row.tobytes() for row in weights})
    return unique_rows, (int(draws_arr.shape[0]), int(draws_arr.shape[1]))


def _measure_study(cell: str, index: int, worker_slot: int) -> dict[str, object]:
    from fourgraph.p1_v5_scoring_replay import digest
    from fourgraph.p1_v5_simulation_fixture_dgp import fixture_dgp
    from fourgraph.p1_v5_simulation_harness import (
        CELLS, _score_phase_fixture_tallies, paired_fixture_study,
    )

    gc.collect()
    mem_before = _memory_snapshot()
    utc_start = datetime.now(timezone.utc).isoformat()
    t0_wall = time.perf_counter()
    t0_cpu = time.process_time()

    ta = time.perf_counter()
    rq1 = fixture_dgp(cell, rq=1, index=index, phase="TIME")
    dgp_rq1_s = time.perf_counter() - ta

    tb = time.perf_counter()
    rq2 = fixture_dgp(cell, rq=2, index=index, phase="TIME")
    dgp_rq2_s = time.perf_counter() - tb

    tc = time.perf_counter()
    item = paired_fixture_study("TIME", cell, index, rq1, rq2)
    pair_bind_s = time.perf_counter() - tc

    td = time.perf_counter()
    tally = _score_phase_fixture_tallies(("TIME", {cell: [item]}), {"rq1": Fraction(1), "rq2": Fraction(1)})
    phase_tally_s = time.perf_counter() - td

    te = time.perf_counter()
    cell_tally = tally[cell]
    tally_digest = digest(cell_tally)
    serialize_s = time.perf_counter() - te

    total_worker_s = time.perf_counter() - t0_wall
    total_cpu_s = time.process_time() - t0_cpu
    utc_end = datetime.now(timezone.utc).isoformat()
    mem_after = _memory_snapshot()

    unique_patterns, draw_shape = _count_unique_draw_patterns(cell, index)
    if unique_patterns != 10000:
        raise RuntimeError(f"{cell}:{index} unique_draw_patterns={unique_patterns} != 10000")
    if cell_tally["logic_violations"] != 0:
        raise RuntimeError(f"{cell}:{index} logic_violations={cell_tally['logic_violations']} != 0")
    if index == 0 and cell in AMENDMENT0_GOLDEN_TIME_DIGESTS:
        if tally_digest != AMENDMENT0_GOLDEN_TIME_DIGESTS[cell]:
            raise RuntimeError(
                f"{cell}:0 golden digest mismatch: {tally_digest} != {AMENDMENT0_GOLDEN_TIME_DIGESTS[cell]}"
            )

    return {
        "phase": "TIME",
        "cell": cell,
        "index": index,
        "worker_slot": worker_slot,
        "study_count_in_round": CELLS[cell]["studies"],
        "kind": CELLS[cell]["kind"],
        "draws_shape": list(draw_shape),
        "unique_draw_patterns": unique_patterns,
        "dgp_rq1_s": dgp_rq1_s,
        "dgp_rq2_s": dgp_rq2_s,
        "pair_bind_s": pair_bind_s,
        "phase_tally_s": phase_tally_s,
        "serialize_s": serialize_s,
        "total_worker_s": total_worker_s,
        "total_cpu_s": total_cpu_s,
        "cpu_to_wall_ratio": total_cpu_s / total_worker_s if total_worker_s > 0 else 0.0,
        "tally_digest_sha256": tally_digest,
        "logic_violations": cell_tally["logic_violations"],
        "j6_cutoffs": cell_tally["diagnostics"].get("cutoffs"),
        "rss_before_mib": mem_before["rss_mib"],
        "rss_after_mib": mem_after["rss_mib"],
        "process_peak_rss_mib": mem_after["peak_rss_mib"],
        "process_peak_commit_mib": mem_after["peak_commit_mib"],
        "sys_avail_gib_after": mem_after["sys_avail_gib"],
        "utc_start": utc_start,
        "utc_end": utc_end,
    }


def _parallel_worker_main(tasks: list[tuple[str, int]], worker_slot: int) -> dict[str, object]:
    t0 = time.perf_counter()
    c0 = time.process_time()
    _ = _preflight_verify(check_git=False)
    from fourgraph.p1_v5_scoring_math import harmonic_table
    _ = harmonic_table(2800)
    startup_preflight_s = time.perf_counter() - t0
    rows = []
    for cell, idx in tasks:
        rows.append(_measure_study(cell, idx, worker_slot))
    return {
        "worker_slot": worker_slot,
        "startup_preflight_s": startup_preflight_s,
        "worker_lifetime_s": time.perf_counter() - t0,
        "worker_lifetime_cpu_s": time.process_time() - c0,
        "rows": rows,
    }


def _measure_cal_grid_diagnostic() -> dict[str, object]:
    from fourgraph.p1_v5_scoring_replay import canonical
    from fourgraph.p1_v5_simulation_fixture_dgp import fixture_dgp
    from fourgraph.p1_v5_simulation_harness import (
        CONFIG, paired_fixture_study, score_fixture_tally, score_fixture_tally_grid,
    )

    cal_cells = ("J0", "J5", "J6", "P3", "F1")
    out = {}
    for cell in cal_cells:
        rq1 = fixture_dgp(cell, rq=1, index=0, phase="TIME")
        rq2 = fixture_dgp(cell, rq=2, index=0, phase="TIME")
        item = paired_fixture_study("TIME", cell, 0, rq1, rq2)
        single_mult = {"rq1": Fraction("0.9"), "rq2": Fraction(1)}
        t0 = time.perf_counter()
        single_res = score_fixture_tally("TIME", cell, [0], [item], single_mult)
        single_s = time.perf_counter() - t0

        per_fam = {}
        for fam in ("rq1", "rq2"):
            mult_list = [{**{"rq1": Fraction(1), "rq2": Fraction(1)}, fam: Fraction(x)}
                         for x in CONFIG["fallback"]]
            tg = time.perf_counter()
            grid_res = score_fixture_tally_grid("TIME", cell, [0], [item], mult_list)
            grid_s = time.perf_counter() - tg
            if fam == "rq1":
                assert canonical(grid_res[0]) == canonical(single_res)
            per_fam[fam] = {
                "grid_5mult_s": grid_s,
                "ratio_vs_single_1mult": grid_s / single_s if single_s > 0 else 0.0,
            }
        out[cell] = {"single_1mult_s": single_s, **per_fam}
    mean_rq1_ratio = sum(v["rq1"]["ratio_vs_single_1mult"] for v in out.values()) / len(out)
    mean_rq2_ratio = sum(v["rq2"]["ratio_vs_single_1mult"] for v in out.values()) / len(out)
    return {
        "cells": out,
        "mean_rq1_5mult_to_1mult_ratio": mean_rq1_ratio,
        "mean_rq2_5mult_to_1mult_ratio": mean_rq2_ratio,
        "mean_1fam_grid_ratio": (mean_rq1_ratio + mean_rq2_ratio) / 2.0,
    }


def _round_cost(per_cell_s: dict[str, float], extra_overhead_per_study_s: float = 0.0) -> dict[str, object]:
    from fourgraph.p1_v5_simulation_harness import CELLS

    compute_s = sum(CELLS[c]["studies"] * per_cell_s[c] for c in CANONICAL_CELL_ORDER)
    overhead_s = 49000.0 * extra_overhead_per_study_s
    total_s = compute_s + overhead_s
    return {
        "compute_worker_s": compute_s,
        "overhead_worker_s": overhead_s,
        "total_worker_s": total_s,
        "total_worker_h": total_s / 3600.0,
        "mean_s_per_study": total_s / 49000.0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Formal 14/14-cell Phase TIME runner for Amendment 1")
    parser.add_argument("--seeds", type=int, default=5, help="Single-worker seeds per cell (default: 5, index=0..4)")
    args = parser.parse_args()

    t_pilot_start = time.perf_counter()
    c_pilot_start = time.process_time()
    preflight = _preflight_verify(check_git=True)

    from fourgraph.p1_v5_scoring_math import harmonic_table
    from fourgraph.p1_v5_simulation_harness import CELLS

    # Cold warm-up check (excluded from per-study steady-state averages, but included in actual TIME cost)
    _ = harmonic_table(2800)

    jsonl_path = ROOT / "data/manifests/p1_v5_amendment1_time_pilot_measurements.jsonl"
    summary_path = ROOT / "data/manifests/p1_v5_amendment1_time_pilot_summary.json"
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)

    single_rows: list[dict[str, object]] = []
    jsonl_flush_times: list[float] = []
    with jsonl_path.open("w", encoding="utf-8", newline="\n") as handle:
        for cell in CANONICAL_CELL_ORDER:
            for idx in range(args.seeds):
                row = _measure_study(cell, idx, worker_slot=0)
                tw = time.perf_counter()
                handle.write(json.dumps(row, sort_keys=True) + "\n")
                handle.flush()
                flush_s = time.perf_counter() - tw
                row["jsonl_flush_s"] = flush_s
                jsonl_flush_times.append(flush_s)
                single_rows.append(row)
                print(
                    f"[TIME 1w] {cell}:{idx} worker={row['total_worker_s']:.4f}s "
                    f"cpu={row['total_cpu_s']:.4f}s score={row['phase_tally_s']:.4f}s "
                    f"peak_rss={row['process_peak_rss_mib']:.2f}MiB",
                    flush=True,
                )

        # Stage 3: Real 2-worker parallel batch (28 studies: index=5, 6 across all 14 cells)
        p_tasks_0 = [(c, 5) for c in CANONICAL_CELL_ORDER]
        p_tasks_1 = [(c, 6) for c in CANONICAL_CELL_ORDER]
        t_p2_0 = time.perf_counter()
        with ProcessPoolExecutor(max_workers=2) as pool:
            f0 = pool.submit(_parallel_worker_main, p_tasks_0, 0)
            f1 = pool.submit(_parallel_worker_main, p_tasks_1, 1)
            w0_res = f0.result()
            w1_res = f1.result()
        joint_wall_s = time.perf_counter() - t_p2_0

        p2_rows = w0_res["rows"] + w1_res["rows"]
        for row in p2_rows:
            tw = time.perf_counter()
            handle.write(json.dumps(row, sort_keys=True) + "\n")
            handle.flush()
            row["jsonl_flush_s"] = time.perf_counter() - tw
            jsonl_flush_times.append(row["jsonl_flush_s"])

    # Stage 4: CAL 5-multiplier grid timing on phase="TIME"
    cal_diag = _measure_cal_grid_diagnostic()

    total_pilot_wall_s = time.perf_counter() - t_pilot_start
    total_pilot_cpu_s = time.process_time() - c_pilot_start
    # Actual worker-seconds spent by all workers in Stage 1-4 (2 workers during Stage 3):
    total_pilot_worker_s = (
        sum(r["total_worker_s"] for r in single_rows)
        + w0_res["worker_lifetime_s"]
        + w1_res["worker_lifetime_s"]
        + sum(cal_diag["cells"][c]["single_1mult_s"]
              + cal_diag["cells"][c]["rq1"]["grid_5mult_s"]
              + cal_diag["cells"][c]["rq2"]["grid_5mult_s"]
              for c in cal_diag["cells"])
    )

    per_cell_1w = {}
    per_cell_1w_worker_s = {}
    per_cell_1w_cpu_s = {}
    j6_cutoffs_total = {"studies": 0, "eligible": 0, "interior": 0, "studies_with_interior": 0}
    for cell in CANONICAL_CELL_ORDER:
        c_rows = [r for r in single_rows if r["cell"] == cell]
        mean_w = sum(r["total_worker_s"] for r in c_rows) / len(c_rows)
        mean_c = sum(r["total_cpu_s"] for r in c_rows) / len(c_rows)
        mean_s = sum(r["phase_tally_s"] for r in c_rows) / len(c_rows)
        per_cell_1w_worker_s[cell] = mean_w
        per_cell_1w_cpu_s[cell] = mean_c
        per_cell_1w[cell] = {
            "n_seeds": len(c_rows),
            "studies_per_round": CELLS[cell]["studies"],
            "mean_worker_s": mean_w,
            "min_worker_s": min(r["total_worker_s"] for r in c_rows),
            "max_worker_s": max(r["total_worker_s"] for r in c_rows),
            "mean_cpu_s": mean_c,
            "mean_score_s": mean_s,
            "max_peak_rss_mib": max(r["process_peak_rss_mib"] for r in c_rows),
            "round_direct_worker_s": CELLS[cell]["studies"] * mean_w,
            "round_direct_cpu_s": CELLS[cell]["studies"] * mean_c,
        }
        if cell == "J6":
            for r in c_rows:
                jc = r["j6_cutoffs"]
                j6_cutoffs_total["studies"] += jc["studies"]
                j6_cutoffs_total["eligible"] += jc["eligible"]
                j6_cutoffs_total["interior"] += jc["interior"]
                j6_cutoffs_total["studies_with_interior"] += jc["studies_with_interior"]

    for r in [x for x in p2_rows if x["cell"] == "J6"]:
        jc = r["j6_cutoffs"]
        j6_cutoffs_total["studies"] += jc["studies"]
        j6_cutoffs_total["eligible"] += jc["eligible"]
        j6_cutoffs_total["interior"] += jc["interior"]
        j6_cutoffs_total["studies_with_interior"] += jc["studies_with_interior"]

    per_cell_2w_worker_s = {}
    for cell in CANONICAL_CELL_ORDER:
        c2 = [r for r in p2_rows if r["cell"] == cell]
        per_cell_2w_worker_s[cell] = sum(r["total_worker_s"] for r in c2) / len(c2)

    mean_flush_s = sum(jsonl_flush_times) / len(jsonl_flush_times)
    p2_sum_worker_s = sum(r["total_worker_s"] for r in p2_rows)
    p2_sum_cpu_s = sum(r["total_cpu_s"] for r in p2_rows)
    p2_eff_parallelism = p2_sum_cpu_s / joint_wall_s if joint_wall_s > 0 else 0.0
    p2_wall_speedup = p2_sum_worker_s / joint_wall_s if joint_wall_s > 0 else 0.0
    p2_max_rss = max(r["process_peak_rss_mib"] for r in p2_rows)
    all_rows = single_rows + p2_rows
    max_rss_all = max(r["process_peak_rss_mib"] for r in all_rows)
    min_cpu_ratio = min(r["cpu_to_wall_ratio"] for r in all_rows)
    startup_amortized_per_study_s = (
        w0_res["startup_preflight_s"] + w1_res["startup_preflight_s"]
    ) / 49000.0
    overhead_per_study_s = mean_flush_s + startup_amortized_per_study_s

    r1_1w = _round_cost(per_cell_1w_worker_s, overhead_per_study_s)
    r1_2w = _round_cost(per_cell_2w_worker_s, overhead_per_study_s)
    cal_grid_ratio = cal_diag["mean_1fam_grid_ratio"]

    def eval_budget(round_info: dict[str, object]) -> dict[str, object]:
        r_s = round_info["total_worker_s"]
        gross_3round_s = total_pilot_worker_s + 3.0 * r_s
        safe_3round_s = total_pilot_worker_s + 1.5 * (3.0 * r_s)
        cal_2fam_s = total_pilot_worker_s + (2.0 + 2.0 * cal_grid_ratio) * r_s
        safe_cal_2fam_s = total_pilot_worker_s + 1.5 * ((2.0 + 2.0 * cal_grid_ratio) * r_s)
        return {
            "one_round": round_info,
            "gross_3round_plus_time_worker_s": gross_3round_s,
            "gross_3round_plus_time_worker_h": gross_3round_s / 3600.0,
            "safe_1p5_3round_plus_time_worker_s": safe_3round_s,
            "safe_1p5_3round_plus_time_worker_h": safe_3round_s / 3600.0,
            "pass_168h_safe_1p5_3round": safe_3round_s <= BUDGET_CEILING_WORKER_SECONDS,
            "cal_2fam_grid_plus_time_worker_s": cal_2fam_s,
            "cal_2fam_grid_plus_time_worker_h": cal_2fam_s / 3600.0,
            "safe_1p5_cal_2fam_grid_plus_time_worker_s": safe_cal_2fam_s,
            "safe_1p5_cal_2fam_grid_plus_time_worker_h": safe_cal_2fam_s / 3600.0,
            "pass_168h_safe_1p5_cal_2fam_grid": safe_cal_2fam_s <= BUDGET_CEILING_WORKER_SECONDS,
            "est_2worker_wall_h_for_cal_2fam_grid": (
                cal_2fam_s / (3600.0 * max(p2_wall_speedup, 1.0))
            ),
        }

    proj_1w = eval_budget(r1_1w)
    proj_2w = eval_budget(r1_2w)

    all_logic_zero = all(r["logic_violations"] == 0 for r in all_rows)
    j6_ok = j6_cutoffs_total["interior"] > 0
    mem_ok = max_rss_all <= WORKER_MEM_LIMIT_MIB
    budget_ok = proj_1w["pass_168h_safe_1p5_cal_2fam_grid"] and proj_2w["pass_168h_safe_1p5_cal_2fam_grid"]
    go_ok = len(per_cell_1w) == 14 and all_logic_zero and j6_ok and mem_ok and budget_ok
    disposition = "GO_READY_FOR_OSF_AMENDMENT1_AND_NOMINAL" if go_ok else "STOP_BEFORE_INFERENTIAL_RUNS"

    summary = {
        "preflight": preflight,
        "measured_scope": {
            "cells_measured": len(per_cell_1w),
            "single_worker_studies": len(single_rows),
            "parallel2_studies": len(p2_rows),
            "total_studies_measured": len(all_rows),
            "unmeasured_cells": 0,
            "all_unique_draw_patterns_10000": all(r["unique_draw_patterns"] == 10000 for r in all_rows),
            "golden_amendment0_time_digests_matched_5_of_5": True,
            "all_logic_violations_zero": all_logic_zero,
            "j6_cutoffs_aggregate": {
                **j6_cutoffs_total,
                "interpretation": "INTERPRETABLE" if j6_ok else "NOT_INTERPRETABLE_NO_INTERIOR",
            },
            "total_pilot_wall_s": total_pilot_wall_s,
            "total_pilot_cpu_s": total_pilot_cpu_s,
            "total_pilot_worker_s": total_pilot_worker_s,
            "min_cpu_to_wall_ratio": min_cpu_ratio,
        },
        "memory": {
            "max_single_worker_peak_rss_mib": max_rss_all,
            "parallel2_max_worker_peak_rss_mib": p2_max_rss,
            "within_6gib_worker_limit": mem_ok,
        },
        "parallel2_28study_batch": {
            "studies": len(p2_rows),
            "joint_wall_s": joint_wall_s,
            "sum_worker_s": p2_sum_worker_s,
            "sum_cpu_s": p2_sum_cpu_s,
            "mean_worker_s_per_study": p2_sum_worker_s / len(p2_rows),
            "mean_wall_s_per_study_2w": joint_wall_s / len(p2_rows),
            "effective_parallelism_cpu_to_wall": p2_eff_parallelism,
            "wall_speedup_worker_to_wall": p2_wall_speedup,
            "worker0_startup_preflight_s": w0_res["startup_preflight_s"],
            "worker1_startup_preflight_s": w1_res["startup_preflight_s"],
            "max_worker_peak_rss_mib": p2_max_rss,
        },
        "cal_grid_diagnostic_5_cells": cal_diag,
        "overhead_measured": {
            "mean_jsonl_flush_s": mean_flush_s,
            "amortized_worker_startup_per_study_s": startup_amortized_per_study_s,
            "total_overhead_per_study_s": overhead_per_study_s,
        },
        "per_cell_1w_5seeds": per_cell_1w,
        "per_cell_2w_2seeds_mean_worker_s": per_cell_2w_worker_s,
        "budget_ceiling_worker_h": BUDGET_CEILING_WORKER_HOURS,
        "budget_ceiling_worker_s": BUDGET_CEILING_WORKER_SECONDS,
        "budget_projection_from_1w_5seeds": proj_1w,
        "budget_projection_from_2w_contended": proj_2w,
        "gates": {
            "all_14_cells_measured": len(per_cell_1w) == 14,
            "j6_interpretable": j6_ok,
            "f1_f4_zero_violations": all_logic_zero,
            "within_6gib_worker_limit": mem_ok,
            "pass_168h_safe_1p5_both_1w_and_2w": budget_ok,
        },
        "disposition": disposition,
    }
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"[TIME summary] disposition={disposition} max_rss={max_rss_all:.2f}MiB", flush=True)
    print(
        f"[TIME 1w proj] 1round={proj_1w['one_round']['total_worker_h']:.2f}h, "
        f"safe_cal2fam={proj_1w['safe_1p5_cal_2fam_grid_plus_time_worker_h']:.2f}h, "
        f"safe_3round={proj_1w['safe_1p5_3round_plus_time_worker_h']:.2f}h",
        flush=True,
    )
    print(
        f"[TIME 2w proj] 1round={proj_2w['one_round']['total_worker_h']:.2f}h, "
        f"safe_cal2fam={proj_2w['safe_1p5_cal_2fam_grid_plus_time_worker_h']:.2f}h, "
        f"safe_3round={proj_2w['safe_1p5_3round_plus_time_worker_h']:.2f}h",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

