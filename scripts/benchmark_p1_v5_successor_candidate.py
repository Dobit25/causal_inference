"""Diagnostic timing & golden-digest benchmark for the unsigned Amendment 1 candidate.

This script performs offline TIME-phase and single-study CAL-grid diagnostic checks
only. It does NOT touch OSF, git tags, Amendment 0 manifests, or run NOMINAL/CAL/VERIFY
inferential rounds.
"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
import ctypes
from ctypes import wintypes
from fractions import Fraction
import gc
import json
from pathlib import Path
import time

REPO_ROOT = Path(__file__).resolve().parents[1]

AMENDMENT0_GOLDEN_TIME_DIGESTS = {
    "J0": "3eb0380b1c28a5f930d6699597046fcc5a32c4d8aee48da22261a10ec2422fa4",
    "J2": "0720dc4b67d03bc65b942285582c27c97e7aa0bdd3c0c5255e39395ba5685215",
    "J5": "d2c5db2fcca48c810b89a73e5fda69e9f88b40162a7ea757ff0c463e838b2029",
    "J6": "08c96bca66ac96eb4ad5cf0ccdbad71be64c5961e63b2acc0bd79bfdcf400067",
    "F1": "8bdacb829deb97b18733d87b735a607d5b469d0897bc1d0f2da7643b9ace2660",
}

PROXY_MAP = {
    "J0": "J0", "J1": "J0", "J2": "J2", "J3": "J0", "J4": "J6", "J5": "J5", "J6": "J6",
    "P1": "J0", "P2": "J0", "P3": "J0", "F1": "F1", "F2": "F1", "F3": "F1", "F4": "F1",
}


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


def _memory_snapshot() -> dict[str, float]:
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    psapi.GetProcessMemoryInfo.argtypes = [
        wintypes.HANDLE, ctypes.POINTER(_PROCESS_MEMORY_COUNTERS_EX), wintypes.DWORD,
    ]
    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
    pmc = _PROCESS_MEMORY_COUNTERS_EX()
    pmc.cb = ctypes.sizeof(pmc)
    handle = kernel32.GetCurrentProcess()
    if not psapi.GetProcessMemoryInfo(handle, ctypes.byref(pmc), pmc.cb):
        raise OSError(ctypes.get_last_error())
    return {
        "peak_rss_mib": pmc.PeakWorkingSetSize / (1024 * 1024),
        "rss_mib": pmc.WorkingSetSize / (1024 * 1024),
        "peak_commit_mib": pmc.PeakPagefileUsage / (1024 * 1024),
    }


def measure_time_study(cell: str, index: int = 0) -> dict[str, object]:
    from fourgraph.p1_v5_scoring_replay import digest
    from fourgraph.p1_v5_simulation_fixture_dgp import fixture_dgp
    from fourgraph.p1_v5_simulation_harness import (
        _score_phase_fixture_tallies, paired_fixture_study,
    )

    gc.collect()
    t0_w = time.perf_counter()
    t0_c = time.process_time()

    ta = time.perf_counter()
    rq1 = fixture_dgp(cell, rq=1, index=index, phase="TIME")
    dgp1_s = time.perf_counter() - ta

    tb = time.perf_counter()
    rq2 = fixture_dgp(cell, rq=2, index=index, phase="TIME")
    dgp2_s = time.perf_counter() - tb

    tc = time.perf_counter()
    item = paired_fixture_study("TIME", cell, index, rq1, rq2)
    bind_s = time.perf_counter() - tc

    td = time.perf_counter()
    tally = _score_phase_fixture_tallies(("TIME", {cell: [item]}), {"rq1": Fraction(1), "rq2": Fraction(1)})
    score_s = time.perf_counter() - td

    worker_s = time.perf_counter() - t0_w
    cpu_s = time.process_time() - t0_c
    mem = _memory_snapshot()
    got_digest = digest(tally[cell])
    expected_digest = AMENDMENT0_GOLDEN_TIME_DIGESTS.get(cell)
    return {
        "cell": cell,
        "index": index,
        "dgp_s": dgp1_s + dgp2_s,
        "bind_s": bind_s,
        "score_s": score_s,
        "worker_s": worker_s,
        "cpu_s": cpu_s,
        "peak_rss_mib": mem["peak_rss_mib"],
        "tally_digest_sha256": got_digest,
        "golden_digest_match": expected_digest is None or got_digest == expected_digest,
        "logic_violations": tally[cell]["logic_violations"],
        "j6_cutoffs": tally[cell]["diagnostics"].get("cutoffs"),
    }


def main() -> None:
    from fourgraph.p1_v5_simulation_fixture_dgp import fixture_dgp
    from fourgraph.p1_v5_simulation_harness import (
        CELLS, CONFIG, _score_phase_fixture_tallies, _score_phase_fixture_tallies_grid,
        paired_fixture_study,
    )

    # Warm harmonic cache cleanly once before single-study timing (negligible ~0.1ms).
    _ = measure_time_study("J0", 0)

    cells_5 = ("J0", "J2", "J5", "J6", "F1")
    single = {c: measure_time_study(c, 0) for c in cells_5}
    assert all(v["golden_digest_match"] and v["logic_violations"] == 0 for v in single.values())

    # 2-worker parallel batches mirroring Amendment 0 Batch A and Batch B
    batches = {}
    for bname, pair in (("batch_j5_j6", ("J5", "J6")), ("batch_j2_f1", ("J2", "F1"))):
        t0 = time.perf_counter()
        with ProcessPoolExecutor(max_workers=2) as pool:
            futs = [pool.submit(measure_time_study, c, 0) for c in pair]
            res = [f.result() for f in futs]
        joint_wall = time.perf_counter() - t0
        assert all(r["golden_digest_match"] and r["logic_violations"] == 0 for r in res)
        sum_worker = sum(r["worker_s"] for r in res)
        batches[bname] = {
            "cells": list(pair),
            "joint_wall_s": joint_wall,
            "sum_worker_s": sum_worker,
            "sum_cpu_s": sum(r["cpu_s"] for r in res),
            "effective_parallelism": sum(r["cpu_s"] for r in res) / joint_wall,
            "max_peak_rss_mib": max(r["peak_rss_mib"] for r in res),
            "results": res,
        }

    # Diagnostic 1-study CAL 5-multiplier grid vs 1-multiplier call on J6:0
    cal_rq1 = fixture_dgp("J6", rq=1, index=0, phase="CAL")
    cal_rq2 = fixture_dgp("J6", rq=2, index=0, phase="CAL")
    cal_item = paired_fixture_study("CAL", "J6", 0, cal_rq1, cal_rq2)
    frozen = ("CAL", {"J6": [cal_item]})
    mult_1 = {"rq1": Fraction("0.9"), "rq2": Fraction(1)}
    mult_5 = [dict(rq1=Fraction(x), rq2=Fraction(1)) for x in CONFIG["fallback"]]
    t_s = time.perf_counter()
    res_1 = _score_phase_fixture_tallies(frozen, mult_1)
    cal_1_s = time.perf_counter() - t_s
    t_g = time.perf_counter()
    res_5 = _score_phase_fixture_tallies_grid(frozen, mult_5)
    cal_5_s = time.perf_counter() - t_g
    assert res_5[0] == res_1

    # Structural proxy projection across 49,000 studies/round
    round_worker_s = sum(CELLS[c]["studies"] * single[PROXY_MAP[c]]["worker_s"] for c in CELLS)
    round_cpu_s = sum(CELLS[c]["studies"] * single[PROXY_MAP[c]]["cpu_s"] for c in CELLS)

    summary = {
        "note": "Unsigned Amendment 1 candidate diagnostic benchmark (not a formal post-signoff TIME rerun).",
        "single_worker_5_cells": single,
        "parallel2_batches": batches,
        "cal_single_study_grid_diagnostic_j6_0": {
            "single_multiplier_score_s": cal_1_s,
            "five_multipliers_grid_score_s": cal_5_s,
            "five_mult_to_one_mult_ratio": cal_5_s / cal_1_s,
        },
        "structural_proxy_49k_projection": {
            "weighted_mean_worker_s_per_study": round_worker_s / 49000.0,
            "weighted_mean_cpu_s_per_study": round_cpu_s / 49000.0,
            "one_round_worker_h": round_worker_s / 3600.0,
            "three_rounds_worker_h": (3.0 * round_worker_s) / 3600.0,
            "three_rounds_effective_2worker_wall_h": (3.0 * round_worker_s) / (3600.0 * 1.75),
        },
    }
    out_path = REPO_ROOT / "data" / "manifests" / "p1_v5_amendment1_candidate_benchmark.json"
    out_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

