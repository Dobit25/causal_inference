"""Read-only Phase TIME timing pilot driver for signed P1V5 Amendment 0."""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
import gc
import hashlib
import importlib.metadata
import json
import os
from fractions import Fraction
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_REL = "data/manifests/p1_v5_amendment0_j6_candidate.sha256"
EXPECTED_PYTHON_SHA256 = (
    "5812759bdd07062547301f59c2aaffeb4b4f50618601238380fcf3c9928ee6bb"
)
EXPECTED_PACKAGES = {"numpy": "1.26.4", "scipy": "1.13.1"}
CANONICAL_CELL_ORDER = (
    "J0",
    "J1",
    "J2",
    "J3",
    "J4",
    "J5",
    "J6",
    "P1",
    "P2",
    "P3",
    "F1",
    "F2",
    "F3",
    "F4",
)


class _PROCESS_MEMORY_COUNTERS(ctypes.Structure):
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
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest().lower()


def _preflight_verify() -> dict[str, object]:
    src_path = str(ROOT / "src")
    if src_path not in sys.path:
        sys.path.insert(0, src_path)

    manifest_path = ROOT / MANIFEST_REL
    if not manifest_path.is_file():
        raise RuntimeError(f"Missing Amendment 0 manifest: {manifest_path}")
    lines = [line.strip() for line in manifest_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    mismatches = []
    for line in lines:
        expected_hash, rel_path = line.split(None, 1)
        target = ROOT / rel_path
        if not target.is_file() or _sha256_file(target) != expected_hash:
            mismatches.append(rel_path)
    if mismatches:
        raise RuntimeError(f"Manifest hash mismatch on: {mismatches}")

    py_hash = _sha256_file(Path(sys.executable))
    if py_hash != EXPECTED_PYTHON_SHA256:
        raise RuntimeError(f"Python SHA-256 mismatch: {py_hash} != {EXPECTED_PYTHON_SHA256}")

    pkg_versions = {name: importlib.metadata.version(name) for name in EXPECTED_PACKAGES}
    for name, expected_ver in EXPECTED_PACKAGES.items():
        if pkg_versions[name] != expected_ver:
            raise RuntimeError(f"Package version mismatch for {name}: {pkg_versions[name]} != {expected_ver}")

    return {
        "manifest_total": len(lines),
        "manifest_verified": len(lines) - len(mismatches),
        "python_executable": sys.executable,
        "python_sha256": py_hash,
        "packages": pkg_versions,
        "env": {
            "PYTHONNOUSERSITE": os.environ.get("PYTHONNOUSERSITE"),
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": os.environ.get("PYTEST_DISABLE_PLUGIN_AUTOLOAD"),
            "PYTHONPATH": os.environ.get("PYTHONPATH"),
        },
    }


def _memory_snapshot() -> dict[str, float]:
    counters = _PROCESS_MEMORY_COUNTERS()
    counters.cb = ctypes.sizeof(counters)
    kernel32 = ctypes.windll.kernel32
    psapi = ctypes.windll.psapi
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    psapi.GetProcessMemoryInfo.argtypes = [
        wintypes.HANDLE,
        ctypes.POINTER(_PROCESS_MEMORY_COUNTERS),
        wintypes.DWORD,
    ]
    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
    handle = kernel32.GetCurrentProcess()
    ok = psapi.GetProcessMemoryInfo(handle, ctypes.byref(counters), counters.cb)
    if not ok:
        raise ctypes.WinError()

    sys_mem = _MEMORYSTATUSEX()
    sys_mem.dwLength = ctypes.sizeof(sys_mem)
    if not kernel32.GlobalMemoryStatusEx(ctypes.byref(sys_mem)):
        raise ctypes.WinError()

    mib = 1024 * 1024
    gib = 1024 * 1024 * 1024
    return {
        "rss_mib": counters.WorkingSetSize / mib,
        "peak_rss_mib": counters.PeakWorkingSetSize / mib,
        "commit_mib": counters.PagefileUsage / mib,
        "peak_commit_mib": counters.PeakPagefileUsage / mib,
        "sys_avail_gib": sys_mem.ullAvailPhys / gib,
        "sys_load_pct": float(sys_mem.dwMemoryLoad),
    }


def _count_unique_draw_patterns(cell: str, index: int) -> tuple[int, tuple[int, int]]:
    import numpy as np
    from fourgraph.p1_v5_simulation_harness import paired_draws

    draws_arr = paired_draws("TIME", cell, index)
    weights = np.zeros((draws_arr.shape[0], 80), dtype=np.uint8)
    np.add.at(weights, (np.arange(draws_arr.shape[0])[:, None], draws_arr), 1)
    unique_rows = len({row.tobytes() for row in weights})
    return unique_rows, (int(draws_arr.shape[0]), int(draws_arr.shape[1]))


def _measure_study_with_draw_check(cell: str, index: int, preflight: dict[str, object]) -> dict[str, object]:
    from fourgraph.p1_v5_scoring_replay import digest
    from fourgraph.p1_v5_simulation_fixture_dgp import fixture_dgp
    from fourgraph.p1_v5_simulation_harness import (
        CELLS,
        _score_phase_fixture_tallies,
        paired_fixture_study,
    )

    if cell not in CELLS:
        raise ValueError(f"Unknown scenario cell: {cell}")

    gc.collect()
    mem_before = _memory_snapshot()
    t0_wall = time.perf_counter()
    t0_cpu = time.process_time()

    t_a = time.perf_counter()
    rq1 = fixture_dgp(cell, rq=1, index=index, phase="TIME")
    dgp_rq1_s = time.perf_counter() - t_a

    t_b = time.perf_counter()
    rq2 = fixture_dgp(cell, rq=2, index=index, phase="TIME")
    dgp_rq2_s = time.perf_counter() - t_b

    t_c = time.perf_counter()
    item = paired_fixture_study("TIME", cell, index, rq1, rq2)
    pair_bind_s = time.perf_counter() - t_c

    t_d = time.perf_counter()
    tally = _score_phase_fixture_tallies(
        ("TIME", {cell: [item]}),
        {"rq1": Fraction(1), "rq2": Fraction(1)},
    )
    phase_tally_s = time.perf_counter() - t_d

    t_e = time.perf_counter()
    cell_tally = tally[cell]
    diagnostics = cell_tally.get("diagnostics", {})
    payload = {
        "phase": "TIME",
        "cell": cell,
        "index": index,
        "study_count_in_round": CELLS[cell]["studies"],
        "kind": CELLS[cell]["kind"],
        "max_scm_edges_across_scenes": max(len(r["context"]["scm_edges"]) for r in rq1[0]),
        "n_records_per_rq": len(rq1[0]),
        "n_priors_per_rq": len(rq1[1]),
        "tally_digest_sha256": digest(cell_tally),
        "logic_violations": cell_tally["logic_violations"],
        "j6_cutoffs": diagnostics.get("cutoffs"),
    }
    _ = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    serialize_s = time.perf_counter() - t_e

    total_worker_s = time.perf_counter() - t0_wall
    total_cpu_s = time.process_time() - t0_cpu
    mem_after = _memory_snapshot()

    unique_patterns, draw_shape = _count_unique_draw_patterns(cell, index)

    return {
        **payload,
        "draws_shape": list(draw_shape),
        "unique_draw_patterns": unique_patterns,
        "dgp_rq1_s": dgp_rq1_s,
        "dgp_rq2_s": dgp_rq2_s,
        "pair_bind_s": pair_bind_s,
        "phase_tally_s": phase_tally_s,
        "serialize_s": serialize_s,
        "total_worker_s": total_worker_s,
        "total_cpu_s": total_cpu_s,
        "rss_before_mib": mem_before["rss_mib"],
        "rss_after_mib": mem_after["rss_mib"],
        "process_peak_rss_mib": mem_after["peak_rss_mib"],
        "process_peak_commit_mib": mem_after["peak_commit_mib"],
        "sys_avail_gib_after": mem_after["sys_avail_gib"],
        "preflight_python_sha256": preflight["python_sha256"],
    }


def _cmd_single(args: argparse.Namespace, preflight: dict[str, object]) -> int:
    cells = [c.strip() for c in args.cells.split(",") if c.strip()]
    indices = [int(i.strip()) for i in args.indices.split(",") if i.strip()]
    out_path = ROOT / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    mode = "a" if args.append else "w"
    with out_path.open(mode, encoding="utf-8", newline="\n") as handle:
        for cell in cells:
            for idx in indices:
                row = _measure_study_with_draw_check(cell, idx, preflight)
                line = json.dumps(row, sort_keys=True)
                handle.write(line + "\n")
                handle.flush()
                print(
                    f"[TIME single] {cell}:{idx} worker={row['total_worker_s']:.4f}s "
                    f"(dgp={row['dgp_rq1_s']+row['dgp_rq2_s']:.4f}s, bind={row['pair_bind_s']:.4f}s, "
                    f"score={row['phase_tally_s']:.4f}s) cpu={row['total_cpu_s']:.4f}s "
                    f"peak_rss={row['process_peak_rss_mib']:.2f}MiB unique_draws={row['unique_draw_patterns']}"
                )
    return 0


def _cmd_parallel2(args: argparse.Namespace) -> int:
    pairs = [p.strip() for p in args.pairs.split(",") if p.strip()]
    if len(pairs) != 2:
        raise ValueError(f"--parallel2 requires exactly 2 worker pairs (appendix max=2 workers), got: {pairs}")

    worker_files = []
    procs = []
    env = os.environ.copy()
    env["PYTHONNOUSERSITE"] = "1"
    env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    env["PYTHONPATH"] = str(ROOT / "src")

    out_path = ROOT / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    for worker_idx, spec in enumerate(pairs):
        cell, idx_str = spec.split(":", 1)
        sub_out = out_path.parent / f".tmp_time_w{worker_idx}_{cell}_{idx_str}.jsonl"
        if sub_out.exists():
            sub_out.unlink()
        worker_files.append(sub_out)
        cmd = [
            sys.executable,
            str(Path(__file__).resolve()),
            "--mode",
            "single",
            "--cells",
            cell,
            "--indices",
            idx_str,
            "--out",
            str(sub_out.relative_to(ROOT)),
        ]
        procs.append(subprocess.Popen(cmd, cwd=str(ROOT), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True))

    stdouts, stderrs = [], []
    for proc in procs:
        out_txt, err_txt = proc.communicate()
        stdouts.append(out_txt)
        stderrs.append(err_txt)
        if proc.returncode != 0:
            raise RuntimeError(f"Worker failed rc={proc.returncode}: {err_txt}")
    joint_wall_s = time.perf_counter() - t0

    worker_rows = []
    for sub_out in worker_files:
        worker_rows.append(json.loads(sub_out.read_text(encoding="utf-8").strip()))
        sub_out.unlink()

    sum_worker_s = sum(r["total_worker_s"] for r in worker_rows)
    max_peak_rss_mib = max(r["process_peak_rss_mib"] for r in worker_rows)
    sum_peak_rss_mib = sum(r["process_peak_rss_mib"] for r in worker_rows)
    payload = {
        "phase": "TIME",
        "workers": 2,
        "pairs": pairs,
        "joint_wall_s": joint_wall_s,
        "sum_worker_s": sum_worker_s,
        "max_worker_peak_rss_mib": max_peak_rss_mib,
        "sum_worker_peak_rss_mib": sum_peak_rss_mib,
        "within_6gib_per_worker_limit": max_peak_rss_mib <= 6144.0,
        "worker_records": worker_rows,
    }
    out_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"[TIME parallel2] pairs={pairs} joint_wall={joint_wall_s:.4f}s "
        f"sum_worker={sum_worker_s:.4f}s max_peak_rss={max_peak_rss_mib:.2f}MiB"
    )
    return 0


PROXY_MAP_49K = {
    "J0": "J0",
    "J1": "J0",
    "J2": "J2",
    "J3": "J0",
    "J4": "J6",
    "J5": "J5",
    "J6": "J6",
    "P1": "J0",
    "P2": "J0",
    "P3": "J0",
    "F1": "F1",
    "F2": "F1",
    "F3": "F1",
    "F4": "F1",
}


def _cmd_summarize(args: argparse.Namespace, preflight: dict[str, object]) -> int:
    from fourgraph.p1_v5_simulation_harness import CELLS

    rows: list[dict[str, object]] = []
    if args.in_file:
        in_path = ROOT / args.in_file
        if in_path.is_file():
            rows.extend(
                json.loads(line)
                for line in in_path.read_text(encoding="utf-8").splitlines()
                if line.strip()
            )

    parallel_batches: list[dict[str, object]] = []
    p_paths = [p.strip() for p in (args.parallel_list or args.parallel).split(",") if p.strip()]
    for rel in p_paths:
        p_path = ROOT / rel
        if not p_path.is_file():
            raise RuntimeError(f"Missing parallel2 artifact: {p_path}")
        pdata = json.loads(p_path.read_text(encoding="utf-8"))
        pdata["_source_rel"] = rel
        parallel_batches.append(pdata)

    by_cell: dict[str, list[dict[str, object]]] = {c: [] for c in CANONICAL_CELL_ORDER}
    single_wall_s = sum(float(r["total_worker_s"]) for r in rows)
    single_cpu_s = sum(float(r["total_cpu_s"]) for r in rows)
    for r in rows:
        by_cell[r["cell"]].append({**r, "_source": "single"})

    parallel_worker_s = 0.0
    parallel_cpu_s = 0.0
    parallel_joint_wall_s = 0.0
    parallel_n = 0
    for pdata in parallel_batches:
        parallel_worker_s += float(pdata["sum_worker_s"])
        parallel_joint_wall_s += float(pdata["joint_wall_s"])
        for r in pdata["worker_records"]:
            parallel_n += 1
            parallel_cpu_s += float(r["total_cpu_s"])
            by_cell[r["cell"]].append({**r, "_source": pdata["_source_rel"]})

    measured_cells = [c for c in CANONICAL_CELL_ORDER if by_cell[c]]
    unmeasured_cells = [c for c in CANONICAL_CELL_ORDER if not by_cell[c]]
    if not measured_cells:
        raise RuntimeError("No measured cells supplied")

    per_cell_summary = {}
    for cell in measured_cells:
        items = by_cell[cell]
        ws = [float(x["total_worker_s"]) for x in items]
        cs = [float(x["total_cpu_s"]) for x in items]
        dgps = [float(x["dgp_rq1_s"]) + float(x["dgp_rq2_s"]) for x in items]
        binds = [float(x["pair_bind_s"]) for x in items]
        scores = [float(x["phase_tally_s"]) for x in items]
        peaks = [float(x["process_peak_rss_mib"]) for x in items]
        commits = [float(x["process_peak_commit_mib"]) for x in items]
        unique_draws = [int(x["unique_draw_patterns"]) for x in items]

        mean_w = sum(ws) / len(ws)
        mean_c = sum(cs) / len(cs)
        studies_in_round = int(CELLS[cell]["studies"])

        per_cell_summary[cell] = {
            "n_measured": len(items),
            "sources": [x["_source"] for x in items],
            "studies_per_round": studies_in_round,
            "mean_worker_s": mean_w,
            "mean_cpu_s": mean_c,
            "mean_dgp_s": sum(dgps) / len(dgps),
            "mean_bind_s": sum(binds) / len(binds),
            "mean_score_s": sum(scores) / len(scores),
            "max_peak_rss_mib": max(peaks),
            "max_peak_commit_mib": max(commits),
            "min_unique_draw_patterns": min(unique_draws),
            "max_unique_draw_patterns": max(unique_draws),
            "max_scm_edges_across_scenes": max(int(x["max_scm_edges_across_scenes"]) for x in items),
            "j6_cutoffs": items[0].get("j6_cutoffs"),
            "logic_violations": sum(int(x["logic_violations"]) for x in items),
            "round_direct_worker_s": mean_w * studies_in_round,
            "round_direct_cpu_s": mean_c * studies_in_round,
        }

    total_studies_per_round = sum(int(CELLS[c]["studies"]) for c in CANONICAL_CELL_ORDER)
    lb_studies_per_round = sum(int(CELLS[c]["studies"]) for c in measured_cells)
    time_pilot_worker_s = single_wall_s + parallel_worker_s
    time_pilot_cpu_s = single_cpu_s + parallel_cpu_s
    time_pilot_wall_s = single_wall_s + parallel_joint_wall_s
    budget_worker_s = 168 * 3600.0

    def _compute_budget_block(round_s: float, pilot_s: float, studies_n: int) -> dict[str, object]:
        gross_1 = round_s + pilot_s
        safe_1 = 1.5 * round_s + pilot_s
        gross_3 = 3.0 * round_s + pilot_s
        safe_3 = 1.5 * (3.0 * round_s) + pilot_s
        safe_3_all = 1.5 * gross_3
        return {
            "studies_per_round": studies_n,
            "weighted_mean_s_per_study": round_s / studies_n,
            "round_s": round_s,
            "round_h": round_s / 3600.0,
            "gross_1round_plus_time_s": gross_1,
            "gross_1round_plus_time_h": gross_1 / 3600.0,
            "safe_1p5_1round_plus_time_s": safe_1,
            "safe_1p5_1round_plus_time_h": safe_1 / 3600.0,
            "gross_3round_plus_time_s": gross_3,
            "gross_3round_plus_time_h": gross_3 / 3600.0,
            "safe_1p5_3round_plus_time_s": safe_3,
            "safe_1p5_3round_plus_time_h": safe_3 / 3600.0,
            "safe_1p5_gross_3round_s": safe_3_all,
            "safe_1p5_gross_3round_h": safe_3_all / 3600.0,
            "pass_168h_gross_3round": gross_3 <= budget_worker_s,
            "pass_168h_safe_1p5_3round": safe_3 <= budget_worker_s,
            "pass_168h_safe_1p5_1round": safe_1 <= budget_worker_s,
            "cal_1fam_signed_rescore_8x_h": (8.0 * round_s + pilot_s) / 3600.0,
            "cal_2fam_signed_rescore_13x_h": (13.0 * round_s + pilot_s) / 3600.0,
            "ratio_safe_1p5_3round_to_168h_ceiling": safe_3 / budget_worker_s,
            "ratio_gross_1round_to_168h_ceiling": gross_1 / budget_worker_s,
        }

    # 1. Zero-assumption direct lower bound (setting unmeasured cells to 0s)
    lb_round_cpu_s = sum(per_cell_summary[c]["round_direct_cpu_s"] for c in measured_cells)
    lb_round_worker_s = sum(per_cell_summary[c]["round_direct_worker_s"] for c in measured_cells)

    # 2. Full 49,000-study structural-regime projection (explicitly proxy-mapped for 9 unmeasured cells)
    full_round_cpu_s = sum(
        per_cell_summary[PROXY_MAP_49K[c]]["mean_cpu_s"] * int(CELLS[c]["studies"])
        for c in CANONICAL_CELL_ORDER
    )
    full_round_worker_s = sum(
        per_cell_summary[PROXY_MAP_49K[c]]["mean_worker_s"] * int(CELLS[c]["studies"])
        for c in CANONICAL_CELL_ORDER
    )

    batch_details = []
    for pdata in parallel_batches:
        p_sum_w = float(pdata["sum_worker_s"])
        p_wall = float(pdata["joint_wall_s"])
        p_sum_c = sum(float(r["total_cpu_s"]) for r in pdata["worker_records"])
        batch_details.append(
            {
                "source": pdata["_source_rel"],
                "pairs": pdata["pairs"],
                "joint_wall_s": p_wall,
                "sum_worker_s": p_sum_w,
                "sum_cpu_s": p_sum_c,
                "cpu_utilization_ratio": p_sum_c / p_sum_w if p_sum_w else None,
                "worker_wall_speedup": p_sum_w / p_wall if p_wall else None,
                "cpu_to_wall_effective_parallelism": p_sum_c / p_wall if p_wall else None,
                "max_worker_peak_rss_mib": float(pdata["max_worker_peak_rss_mib"]),
                "sum_worker_peak_rss_mib": float(pdata["sum_worker_peak_rss_mib"]),
                "within_6gib_per_worker_limit": bool(pdata["within_6gib_per_worker_limit"]),
            }
        )

    all_peak_rss = [v["max_peak_rss_mib"] for v in per_cell_summary.values()]
    summary = {
        "preflight": preflight,
        "measured_cells": measured_cells,
        "unmeasured_cells": unmeasured_cells,
        "proxy_map_for_49k_projection": PROXY_MAP_49K,
        "appendix_pre_overhead_ref_worker_s_per_study": 168 * 3600 / (3 * 49000) / 1.5,
        "budget_ceiling_worker_s": budget_worker_s,
        "budget_ceiling_worker_h": 168.0,
        "measured_time_pilot": {
            "single_studies": len(rows),
            "parallel2_studies": parallel_n,
            "total_studies": len(rows) + parallel_n,
            "total_cpu_s": time_pilot_cpu_s,
            "total_worker_s": time_pilot_worker_s,
            "total_wall_s": time_pilot_wall_s,
            "total_cpu_h": time_pilot_cpu_s / 3600.0,
            "total_worker_h": time_pilot_worker_s / 3600.0,
            "total_wall_h": time_pilot_wall_s / 3600.0,
        },
        "zero_assumption_measured_cells_lower_bound": {
            "cpu_seconds_sleep_immune": _compute_budget_block(
                lb_round_cpu_s, time_pilot_cpu_s, lb_studies_per_round
            ),
            "worker_wall_seconds_includes_sleep_in_batch_a": _compute_budget_block(
                lb_round_worker_s, time_pilot_worker_s, lb_studies_per_round
            ),
        },
        "structural_proxy_full_49k_projection": {
            "cpu_seconds_sleep_immune": _compute_budget_block(
                full_round_cpu_s, time_pilot_cpu_s, total_studies_per_round
            ),
            "worker_wall_seconds_includes_sleep_in_batch_a": _compute_budget_block(
                full_round_worker_s, time_pilot_worker_s, total_studies_per_round
            ),
        },
        "memory": {
            "max_single_worker_peak_rss_mib": max(all_peak_rss),
            "within_6gib_worker_limit": max(all_peak_rss) <= 6144.0,
        },
        "parallel2_batches": batch_details,
        "per_cell": per_cell_summary,
    }
    out_path = ROOT / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("Zero-assumption 5-cell CPU lower bound:", json.dumps(summary["zero_assumption_measured_cells_lower_bound"]["cpu_seconds_sleep_immune"], indent=2))
    print("Full 49k structural-proxy CPU projection:", json.dumps(summary["structural_proxy_full_49k_projection"]["cpu_seconds_sleep_immune"], indent=2))
    print(f"Summary written to {out_path}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Phase TIME pilot runner for P1V5 Amendment 0.")
    parser.add_argument("--mode", choices=("single", "parallel2", "summarize"), required=True)
    parser.add_argument("--cells", default=",".join(CANONICAL_CELL_ORDER))
    parser.add_argument("--indices", default="0")
    parser.add_argument("--pairs", default="")
    parser.add_argument("--in", dest="in_file", default="")
    parser.add_argument("--parallel", default="")
    parser.add_argument("--parallel-list", dest="parallel_list", default="")
    parser.add_argument("--out", required=True)
    parser.add_argument("--append", action="store_true")
    args = parser.parse_args()

    preflight = _preflight_verify()
    if args.mode == "single":
        return _cmd_single(args, preflight)
    if args.mode == "parallel2":
        return _cmd_parallel2(args)
    return _cmd_summarize(args, preflight)


if __name__ == "__main__":
    raise SystemExit(main())
