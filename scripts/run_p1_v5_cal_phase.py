"""Crash-resumable 6-worker Phase CAL runner (rq1 grid, 49,000 studies) for P1V5 Amendment 1."""
from __future__ import annotations

import os

for _thread_var in (
    "OMP_NUM_THREADS",
    "MKL_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
):
    os.environ[_thread_var] = "1"

import argparse
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
from fractions import Fraction
import gc
import hashlib
import importlib.metadata
import json
import msvcrt
from pathlib import Path
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_REL = "data/manifests/p1_v5_amendment1_candidate.sha256"
EXPECTED_TAG = "p1v5-v5.6-amendment1"
EXPECTED_PYTHON_SHA256 = (
    "5812759bdd07062547301f59c2aaffeb4b4f50618601238380fcf3c9928ee6bb"
)
EXPECTED_PACKAGES = {"numpy": "1.26.4", "scipy": "1.13.1"}
WORKER_MEM_LIMIT_MIB = 6144.0
CANDIDATES = ("0.9", "0.8", "0.7", "0.6", "0.5")

# Fail-fast logic cells first, then P3 & J6, then remaining 5,000-study cells.
EXECUTION_ORDER = (
    "F1", "F2", "F3", "F4",
    "P3", "J6", "J5",
    "J0", "J1", "J2", "J3", "J4", "P1", "P2",
)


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


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def _peak_rss_mib() -> float:
    psapi = ctypes.WinDLL("psapi", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = wintypes.HANDLE
    psapi.GetProcessMemoryInfo.argtypes = [
        wintypes.HANDLE, ctypes.POINTER(_PROCESS_MEMORY_COUNTERS_EX), wintypes.DWORD,
    ]
    psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
    pmc = _PROCESS_MEMORY_COUNTERS_EX()
    pmc.cb = ctypes.sizeof(pmc)
    if not psapi.GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(pmc), pmc.cb):
        raise OSError(ctypes.get_last_error(), "GetProcessMemoryInfo failed")
    return pmc.PeakWorkingSetSize / (1024 * 1024)


def _set_keep_awake(enable: bool) -> int:
    flags = 0x80000001 if enable else 0x80000000
    try:
        return int(ctypes.windll.kernel32.SetThreadExecutionState(flags))
    except Exception:
        return 0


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
            raise RuntimeError(f"Package {pkg} mismatch: {actual_ver} != {expected_ver}")

    from fourgraph.p1_v5_simulation_harness import CONFIG

    if tuple(CONFIG["fallback"]) != CANDIDATES:
        raise RuntimeError(f"Fallback grid mismatch: {CONFIG['fallback']} != {CANDIDATES}")

    head_commit = None
    if check_git:
        head_commit = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=str(ROOT), text=True,
        ).strip()
        tag_commit = subprocess.check_output(
            ["git", "rev-parse", f"{EXPECTED_TAG}^{{commit}}"], cwd=str(ROOT), text=True,
        ).strip()
        if head_commit != tag_commit:
            raise RuntimeError(f"HEAD {head_commit} != {EXPECTED_TAG} {tag_commit}")
        dirty = subprocess.check_output(
            ["git", "diff", "--name-only", EXPECTED_TAG, "--", *manifest_paths],
            cwd=str(ROOT), text=True,
        ).strip()
        if dirty:
            raise RuntimeError(f"Dirty manifest paths vs {EXPECTED_TAG}: {dirty}")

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


def _verify_nominal_trigger() -> str:
    summary_path = ROOT / "data" / "manifests" / "p1_v5_nominal_phase" / "nominal_summary.json"
    if not summary_path.is_file():
        raise RuntimeError(f"Missing NOMINAL summary: {summary_path}")
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    if summary.get("disposition") != "TRIGGER_CAL_REQUIRED":
        raise RuntimeError(f"Unexpected NOMINAL disposition: {summary.get('disposition')}")
    if summary.get("affected_families_needing_cal") != ["rq1"]:
        raise RuntimeError(
            f"Expected affected_families_needing_cal=['rq1'], got {summary.get('affected_families_needing_cal')}"
        )
    return _sha256_file(summary_path)


def _worker_init() -> None:
    _ = _preflight_verify(check_git=False)
    from fourgraph.p1_v5_scoring_math import harmonic_table

    _ = harmonic_table(2800)


def _run_chunk(phase: str, cell: str, indices: list[int]) -> list[dict[str, object]]:
    from fourgraph.p1_v5_scoring_replay import digest
    from fourgraph.p1_v5_simulation_fixture_dgp import fixture_dgp
    from fourgraph.p1_v5_simulation_harness import (
        _score_phase_fixture_tallies_grid,
        paired_fixture_study,
    )

    multiplier_list = [{"rq1": Fraction(c), "rq2": Fraction(1)} for c in CANDIDATES]
    records: list[dict[str, object]] = []
    for idx in indices:
        tw = time.perf_counter()
        tc = time.process_time()
        rq1 = fixture_dgp(cell, rq=1, index=idx, phase=phase)
        rq2 = fixture_dgp(cell, rq=2, index=idx, phase=phase)
        item = paired_fixture_study(phase, cell, idx, rq1, rq2)
        grid_out = _score_phase_fixture_tallies_grid((phase, {cell: [item]}), multiplier_list)
        worker_s = time.perf_counter() - tw
        cpu_s = time.process_time() - tc
        rss_mib = _peak_rss_mib()
        if rss_mib > WORKER_MEM_LIMIT_MIB:
            raise MemoryError(f"Worker RSS {rss_mib:.2f} MiB exceeded 6 GiB limit")

        by_candidate: dict[str, dict[str, object]] = {}
        total_logic_viol = 0
        for cand_str, tally_map in zip(CANDIDATES, grid_out):
            tally = tally_map[cell]
            viol = int(tally["logic_violations"])
            total_logic_viol += viol
            c_rec: dict[str, object] = {
                "studies": tally["studies"],
                "null": tally["null"],
                "positive": tally["positive"],
                "positive_na": tally["positive_na"],
                "logic_violations": viol,
                "null_contrasts": {
                    k: {"eligible": v["eligible"], "rejected": v["rejected"]}
                    for k, v in tally["diagnostics"]["null_contrasts"].items()
                },
                "study_digest_sha256": digest(tally),
            }
            if "invariants" in tally:
                c_rec["invariants"] = tally["invariants"]
            if cell == "J6":
                c_rec["j6_cutoffs"] = tally["diagnostics"]["cutoffs"]
            by_candidate[cand_str] = c_rec

        records.append(
            {
                "phase": phase,
                "cell": cell,
                "index": idx,
                "logic_violations": total_logic_viol,
                "by_candidate": by_candidate,
                "worker_s": worker_s,
                "cpu_s": cpu_s,
                "peak_rss_mib": rss_mib,
                "utc_end": datetime.now(timezone.utc).isoformat(),
            }
        )
    gc.collect()
    return records


def _load_existing_cell(
    jsonl_path: Path, phase: str, cell: str, total_studies: int,
) -> tuple[dict[int, dict[str, object]], int]:
    """Load complete valid lines; safely trim any torn trailing line from a crash."""
    seen: dict[int, dict[str, object]] = {}
    if not jsonl_path.is_file():
        return seen, 0
    raw_lines = jsonl_path.read_text(encoding="utf-8").splitlines()
    valid_lines: list[str] = []
    repaired = 0
    expected_cands = set(CANDIDATES)
    for pos, line in enumerate(raw_lines):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            if pos == len(raw_lines) - 1:
                repaired += 1
                break
            raise
        if obj.get("phase") != phase:
            raise ValueError(f"Phase mismatch in {jsonl_path}: {obj.get('phase')} != {phase}")
        if obj.get("cell") != cell:
            raise ValueError(f"Cell mismatch in {jsonl_path}: {obj.get('cell')} != {cell}")
        idx = obj["index"]
        if type(idx) is not int or not 0 <= idx < total_studies:
            raise ValueError(f"Invalid index {idx} in {jsonl_path}")
        if set(obj.get("by_candidate", {})) != expected_cands:
            raise ValueError(f"Incomplete candidate keys in {jsonl_path} idx={idx}")
        if idx not in seen:
            seen[idx] = obj
            valid_lines.append(line)
    if repaired:
        jsonl_path.write_text("".join(l + "\n" for l in valid_lines), encoding="utf-8", newline="\n")
    return seen, repaired


def _aggregate_cell_from_records(cell: str, rows: list[dict[str, object]]) -> dict[str, object]:
    from fourgraph.p1_v5_simulation_harness import CELLS

    cfg = CELLS[cell]
    n_total = len(rows)
    null_counts: dict[str, int] = {}
    pos_counts: dict[str, int] = {}
    pos_na_counts: dict[str, int] = {}
    logic_violations = 0
    invariants: dict[str, dict[str, int]] = {}
    nc_totals = {k: {"eligible": 0, "rejected": 0} for k in cfg["nulls"]}
    j6_cut = {"studies": 0, "eligible": 0, "interior": 0, "studies_with_interior": 0}

    for r in rows:
        for k, v in r["null"].items():
            null_counts[k] = null_counts.get(k, 0) + int(v)
        for k, v in r["positive"].items():
            pos_counts[k] = pos_counts.get(k, 0) + int(v)
        for k, v in r["positive_na"].items():
            pos_na_counts[k] = pos_na_counts.get(k, 0) + int(v)
        logic_violations += int(r["logic_violations"])
        for k, nc in r["null_contrasts"].items():
            nc_totals[k]["eligible"] += int(nc["eligible"])
            nc_totals[k]["rejected"] += int(nc["rejected"])
        if "invariants" in r:
            for ik, iv in r["invariants"].items():
                cur = invariants.setdefault(ik, {"opportunities": 0, "violations": 0})
                cur["opportunities"] += int(iv["opportunities"])
                cur["violations"] += int(iv["violations"])
        if cell == "J6":
            jc = r["j6_cutoffs"]
            j6_cut["studies"] += int(jc["studies"])
            j6_cut["eligible"] += int(jc["eligible"])
            j6_cut["interior"] += int(jc["interior"])
            j6_cut["studies_with_interior"] += int(jc["studies_with_interior"])

    contrasts = {}
    for k in cfg["nulls"]:
        elig = nc_totals[k]["eligible"]
        rej = nc_totals[k]["rejected"]
        contrasts[k] = {
            "studies": n_total,
            "eligible": elig,
            "na": n_total - elig,
            "rejected": rej,
            "na_rate": (n_total - elig) / n_total,
            "rejection_rate": rej / n_total,
            "rejection_given_eligible": rej / elig if elig else None,
        }
    diagnostics: dict[str, object] = {"null_contrasts": contrasts}
    if cell == "J6":
        diagnostics["cutoffs"] = {
            **j6_cut,
            "interpretation": "INTERPRETABLE" if j6_cut["interior"] else "NOT_INTERPRETABLE_NO_INTERIOR",
        }

    out: dict[str, object] = {
        "studies": n_total,
        "null": null_counts,
        "positive": pos_counts,
        "positive_na": pos_na_counts,
        "logic_violations": logic_violations,
        "diagnostics": diagnostics,
    }
    if invariants:
        out["invariants"] = invariants
    return out


def _execute_phase_run(
    *,
    phase: str,
    out_dir: Path,
    cell_limits: dict[str, int],
    workers: int,
    chunk_size: int,
    preflight: dict[str, object],
    stop_on_logic: bool = True,
) -> dict[str, object]:
    out_dir.mkdir(parents=True, exist_ok=True)
    total_target = sum(cell_limits.values())
    cells_done: dict[str, int] = {}
    pending_chunks: list[tuple[str, list[int]]] = []
    all_records: dict[str, dict[int, dict[str, object]]] = {}
    total_worker_s = 0.0
    total_cpu_s = 0.0
    max_rss_mib = 0.0
    running_violations = 0
    repaired_lines = 0

    for cell in EXECUTION_ORDER:
        if cell not in cell_limits:
            continue
        n_cell = cell_limits[cell]
        jsonl_path = out_dir / f"{phase.lower()}_{cell}.jsonl"
        seen, rep = _load_existing_cell(jsonl_path, phase, cell, n_cell)
        repaired_lines += rep
        all_records[cell] = seen
        cells_done[cell] = len(seen)
        for r in seen.values():
            total_worker_s += float(r["worker_s"])
            total_cpu_s += float(r["cpu_s"])
            max_rss_mib = max(max_rss_mib, float(r["peak_rss_mib"]))
            running_violations += int(r["logic_violations"])
        missing = [i for i in range(n_cell) if i not in seen]
        for start in range(0, len(missing), chunk_size):
            pending_chunks.append((cell, missing[start:start + chunk_size]))

    completed_before = sum(cells_done.values())
    print(
        f"[{phase}] Resume snapshot: {completed_before}/{total_target} studies complete "
        f"(repaired_lines={repaired_lines}, pending_chunks={len(pending_chunks)}, workers={workers})",
        flush=True,
    )

    t0_session = time.perf_counter()
    progress_path = out_dir / "progress.json"

    def write_progress(status_label: str) -> None:
        done_now = sum(cells_done.values())
        elapsed_s = time.perf_counter() - t0_session
        session_done = done_now - completed_before
        rate = session_done / elapsed_s if elapsed_s > 0 and session_done > 0 else 0.0
        eta_s = (total_target - done_now) / rate if rate > 0 else None
        payload = {
            "phase": phase,
            "affected_families": ["rq1"],
            "candidates": list(CANDIDATES),
            "workers": workers,
            "status": status_label,
            "completed_studies": done_now,
            "total_studies": total_target,
            "percent_complete": (100.0 * done_now / total_target) if total_target else 100.0,
            "cells_done": cells_done,
            "cell_targets": cell_limits,
            "session_elapsed_wall_s": elapsed_s,
            "session_studies_per_s_wall": rate,
            "eta_remaining_wall_s": eta_s,
            "eta_remaining_wall_h": eta_s / 3600.0 if eta_s is not None else None,
            "cumulative_worker_s": total_worker_s,
            "cumulative_cpu_s": total_cpu_s,
            "max_peak_rss_mib": max_rss_mib,
            "running_logic_violations": running_violations,
            "updated_utc": datetime.now(timezone.utc).isoformat(),
        }
        tmp = out_dir / "progress.json.tmp"
        tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        tmp.replace(progress_path)

    write_progress("RUNNING" if pending_chunks else "FINALIZING")

    if pending_chunks:
        chunk_iter = iter(pending_chunks)
        with ProcessPoolExecutor(max_workers=workers, initializer=_worker_init) as pool:
            in_flight = {}
            max_queued = workers * 2
            while len(in_flight) < max_queued:
                nxt = next(chunk_iter, None)
                if nxt is None:
                    break
                c, idxs = nxt
                fut = pool.submit(_run_chunk, phase, c, idxs)
                in_flight[fut] = (c, idxs)

            while in_flight:
                done_futs, _ = wait(in_flight.keys(), return_when=FIRST_COMPLETED)
                for fut in done_futs:
                    c, _ = in_flight.pop(fut)
                    chunk_rows = fut.result()
                    jsonl_path = out_dir / f"{phase.lower()}_{c}.jsonl"
                    with jsonl_path.open("a", encoding="utf-8", newline="\n") as handle:
                        for row in chunk_rows:
                            handle.write(json.dumps(row, sort_keys=True) + "\n")
                            all_records[c][row["index"]] = row
                            total_worker_s += float(row["worker_s"])
                            total_cpu_s += float(row["cpu_s"])
                            max_rss_mib = max(max_rss_mib, float(row["peak_rss_mib"]))
                            running_violations += int(row["logic_violations"])
                        handle.flush()
                        os.fsync(handle.fileno())
                    cells_done[c] = len(all_records[c])
                    write_progress("RUNNING")
                    done_now = sum(cells_done.values())
                    if stop_on_logic and running_violations > 0:
                        write_progress("STOPPED_LOGIC_VIOLATION")
                        raise RuntimeError(f"Logic violation detected in cell {c}: total={running_violations}")

                    nxt = next(chunk_iter, None)
                    if nxt is not None:
                        nc, nidxs = nxt
                        nfut = pool.submit(_run_chunk, phase, nc, nidxs)
                        in_flight[nfut] = (nc, nidxs)

                    print(
                        f"[{phase}] {done_now}/{total_target} ({100.0*done_now/total_target:.2f}%) "
                        f"cell={c} {cells_done[c]}/{cell_limits[c]} "
                        f"max_rss={max_rss_mib:.1f}MiB viol={running_violations}",
                        flush=True,
                    )

    raw_tallies_by_cand: dict[str, dict[str, dict[str, object]]] = {c: {} for c in CANDIDATES}
    file_hashes: dict[str, str] = {}
    for cell in EXECUTION_ORDER:
        if cell not in cell_limits:
            continue
        jsonl_path = out_dir / f"{phase.lower()}_{cell}.jsonl"
        seen, _ = _load_existing_cell(jsonl_path, phase, cell, cell_limits[cell])
        if len(seen) != cell_limits[cell]:
            raise RuntimeError(f"Incomplete cell {cell}: {len(seen)} != {cell_limits[cell]}")
        ordered_rows = [seen[i] for i in range(cell_limits[cell])]
        for cand in CANDIDATES:
            cand_rows = [r["by_candidate"][cand] for r in ordered_rows]
            raw_tallies_by_cand[cand][cell] = _aggregate_cell_from_records(cell, cand_rows)
        file_hashes[str(jsonl_path.name)] = _sha256_file(jsonl_path)

    write_progress("COMPLETED")
    return {
        "preflight": preflight,
        "raw_tallies_by_cand": raw_tallies_by_cand,
        "file_sha256": file_hashes,
        "cumulative_worker_s": total_worker_s,
        "cumulative_cpu_s": total_cpu_s,
        "max_peak_rss_mib": max_rss_mib,
        "session_wall_s": time.perf_counter() - t0_session,
    }


def run_smoke(workers: int) -> int:
    from fourgraph.p1_v5_scoring_replay import canonical
    from fourgraph.p1_v5_simulation_fixture_dgp import fixture_dgp
    from fourgraph.p1_v5_simulation_harness import (
        _score_phase_fixture_tallies_grid,
        paired_fixture_study,
    )

    preflight = _preflight_verify(check_git=True)
    smoke_cells = {"F1": 2, "J6": 2, "P3": 2, "J0": 2, "J1": 2, "J5": 2}
    with tempfile.TemporaryDirectory(prefix="p1v5-cal-smoke-") as tmp:
        out_dir = Path(tmp)
        part_res = _execute_phase_run(
            phase="TIME", out_dir=out_dir, cell_limits={"F1": 1},
            workers=1, chunk_size=1, preflight=preflight,
        )
        assert part_res["raw_tallies_by_cand"]["0.9"]["F1"]["studies"] == 1
        with (out_dir / "time_F1.jsonl").open("a", encoding="utf-8", newline="\n") as fh:
            fh.write('{"partial_torn_line": true\n')

        res = _execute_phase_run(
            phase="TIME", out_dir=out_dir, cell_limits=smoke_cells,
            workers=workers, chunk_size=1, preflight=preflight,
        )
        fixtures = {
            cell: [
                paired_fixture_study(
                    "TIME", cell, i,
                    fixture_dgp(cell, rq=1, index=i, phase="TIME"),
                    fixture_dgp(cell, rq=2, index=i, phase="TIME"),
                )
                for i in range(n)
            ]
            for cell, n in smoke_cells.items()
        }
        multiplier_list = [{"rq1": Fraction(c), "rq2": Fraction(1)} for c in CANDIDATES]
        direct = _score_phase_fixture_tallies_grid(("TIME", fixtures), multiplier_list)
        for cand_idx, cand in enumerate(CANDIDATES):
            for cell in smoke_cells:
                assert (
                    canonical(res["raw_tallies_by_cand"][cand][cell])
                    == canonical(direct[cand_idx][cell])
                ), f"Parity mismatch in cand={cand} cell={cell}"
    print(
        f"[SMOKE PASS] Chunked {workers}-worker 5-candidate CAL grid execution, "
        f"torn-line crash resume, and canonical aggregation parity 100% verified across all 6 cells x 5 candidates."
    )
    return 0


def _acquire_lock(out_dir: Path):
    """Hold an OS-enforced non-blocking file lock so <=1 coordinator runs at once."""
    out_dir.mkdir(parents=True, exist_ok=True)
    lock_path = out_dir / ".phase.lock"
    fh = lock_path.open("a+b")
    fh.seek(0)
    try:
        msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError as exc:
        fh.close()
        raise RuntimeError(f"Another CAL runner instance already holds {lock_path}") from exc
    fh.seek(0)
    fh.truncate(0)
    fh.write(f"pid={os.getpid()}\n".encode("ascii"))
    fh.flush()
    return fh


def main() -> int:
    parser = argparse.ArgumentParser(description="Resumable 6-worker Phase CAL runner (rq1 grid) for Amendment 1")
    parser.add_argument("--workers", type=int, default=6, help="Worker processes (1..6; owner-approved deviation=6)")
    parser.add_argument("--chunk-size", type=int, default=20, help="Studies per worker chunk (default: 20)")
    parser.add_argument("--smoke", action="store_true", help="Run temp-dir crash-resume & 1:1 grid parity self-test using TIME phase")
    args = parser.parse_args()

    if not 1 <= args.workers <= 6:
        raise ValueError(f"Workers must be between 1 and 6, got {args.workers}")
    if args.chunk_size < 1:
        raise ValueError("chunk-size must be >= 1")

    _set_keep_awake(True)
    lock_fh = None
    try:
        if args.smoke:
            return run_smoke(args.workers)

        preflight = _preflight_verify(check_git=True)
        nominal_summary_sha256 = _verify_nominal_trigger()
        from fourgraph.p1_v5_simulation_harness import CELLS, assess_counts, select_cal_multipliers

        out_dir = ROOT / "data" / "manifests" / "p1_v5_cal_phase"
        lock_fh = _acquire_lock(out_dir)
        cell_limits = {c: CELLS[c]["studies"] for c in EXECUTION_ORDER}
        res = _execute_phase_run(
            phase="CAL",
            out_dir=out_dir,
            cell_limits=cell_limits,
            workers=args.workers,
            chunk_size=args.chunk_size,
            preflight=preflight,
            stop_on_logic=True,
        )

        checks_by_cand: dict[str, dict[str, object]] = {}
        logic_viol_by_cand: dict[str, int] = {}
        rq1_null_flags: dict[str, bool] = {}
        rq2_null_flags: dict[str, bool] = {}

        for cand in CANDIDATES:
            raw_cand = res["raw_tallies_by_cand"][cand]
            checks = {cell: assess_counts(cell, **raw_cand[cell]) for cell in CELLS}
            checks_by_cand[cand] = checks
            logic_viol_by_cand[cand] = sum(row["logic_violations"] for row in checks.values())
            rq1_null_flags[cand] = all(
                row["null"]["rq1"]["passed"] for row in checks.values() if "rq1" in row["null"]
            )
            rq2_null_flags[cand] = all(
                row["null"]["rq2"]["passed"] for row in checks.values() if "rq2" in row["null"]
            )

        total_logic_viol = sum(logic_viol_by_cand.values())
        selected = select_cal_multipliers({"rq1"}, {"rq1": rq1_null_flags})

        if total_logic_viol > 0:
            disposition = "STOP_CAL_LOGIC"
            selected_multipliers = None
        elif selected is None:
            disposition = "STOP_CAL_NO_CANDIDATE"
            selected_multipliers = None
        else:
            disposition = "CAL_SELECTED_READY_FOR_VERIFY"
            selected_multipliers = {k: str(v) for k, v in selected.items()}

        summary = {
            "phase": "CAL",
            "osf_amendment1": "https://osf.io/atcsk/overview",
            "nominal_summary_sha256": nominal_summary_sha256,
            "affected_families": ["rq1"],
            "candidates": list(CANDIDATES),
            "preflight": preflight,
            "operational_deviation": {
                "owner_approved": True,
                "registered_appendix_limit_workers": 2,
                "actual_workers": args.workers,
                "blas_threads_per_worker": 1,
                "scientific_or_rng_impact": "none (independent PCG64 study keys; 1:1 parity verified by --smoke)",
            },
            "workers": args.workers,
            "chunk_size": args.chunk_size,
            "studies_completed": sum(cell_limits.values()),
            "cumulative_worker_s": res["cumulative_worker_s"],
            "cumulative_worker_h": res["cumulative_worker_s"] / 3600.0,
            "cumulative_cpu_s": res["cumulative_cpu_s"],
            "cumulative_cpu_h": res["cumulative_cpu_s"] / 3600.0,
            "last_session_wall_s": res["session_wall_s"],
            "max_peak_rss_mib": res["max_peak_rss_mib"],
            "within_6gib_worker_limit": res["max_peak_rss_mib"] <= WORKER_MEM_LIMIT_MIB,
            "logic_violations": total_logic_viol,
            "logic_violations_by_candidate": logic_viol_by_cand,
            "rq1_null_pass_by_candidate": rq1_null_flags,
            "rq2_null_pass_by_candidate": rq2_null_flags,
            "selected_multipliers": selected_multipliers,
            "disposition": disposition,
            "checks_by_candidate": checks_by_cand,
            "jsonl_sha256": res["file_sha256"],
        }
        summary_path = out_dir / "cal_summary.json"
        summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(
            f"[CAL DONE] disposition={disposition} selected_multipliers={selected_multipliers} "
            f"worker_h={summary['cumulative_worker_h']:.2f}h wall_s={summary['last_session_wall_s']:.1f}s "
            f"max_rss={res['max_peak_rss_mib']:.2f}MiB",
            flush=True,
        )
        return 0
    finally:
        if lock_fh is not None:
            try:
                lock_fh.seek(0)
                msvcrt.locking(lock_fh.fileno(), msvcrt.LK_UNLCK, 1)
            except Exception:
                pass
            lock_fh.close()
        _set_keep_awake(False)


if __name__ == "__main__":
    raise SystemExit(main())

