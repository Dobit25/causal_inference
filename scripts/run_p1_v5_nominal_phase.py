"""Crash-resumable 2-worker Phase NOMINAL runner (49,000 studies) for P1V5 Amendment 1."""
from __future__ import annotations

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
import os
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


def _worker_init() -> None:
    _ = _preflight_verify(check_git=False)
    from fourgraph.p1_v5_scoring_math import harmonic_table
    _ = harmonic_table(2800)


def _run_chunk(phase: str, cell: str, indices: list[int]) -> list[dict[str, object]]:
    from fourgraph.p1_v5_scoring_replay import digest
    from fourgraph.p1_v5_simulation_fixture_dgp import fixture_dgp
    from fourgraph.p1_v5_simulation_harness import (
        _score_phase_fixture_tallies, paired_fixture_study,
    )

    multipliers = {"rq1": Fraction(1), "rq2": Fraction(1)}
    records: list[dict[str, object]] = []
    for idx in indices:
        tw = time.perf_counter()
        tc = time.process_time()
        rq1 = fixture_dgp(cell, rq=1, index=idx, phase=phase)
        rq2 = fixture_dgp(cell, rq=2, index=idx, phase=phase)
        item = paired_fixture_study(phase, cell, idx, rq1, rq2)
        tally = _score_phase_fixture_tallies((phase, {cell: [item]}), multipliers)[cell]
        worker_s = time.perf_counter() - tw
        cpu_s = time.process_time() - tc
        rss_mib = _peak_rss_mib()
        if rss_mib > WORKER_MEM_LIMIT_MIB:
            raise MemoryError(f"Worker RSS {rss_mib:.2f} MiB exceeded 6 GiB limit")

        rec: dict[str, object] = {
            "phase": phase,
            "cell": cell,
            "index": idx,
            "studies": tally["studies"],
            "null": tally["null"],
            "positive": tally["positive"],
            "positive_na": tally["positive_na"],
            "logic_violations": tally["logic_violations"],
            "null_contrasts": {
                k: {"eligible": v["eligible"], "rejected": v["rejected"]}
                for k, v in tally["diagnostics"]["null_contrasts"].items()
            },
            "study_digest_sha256": digest(tally),
            "worker_s": worker_s,
            "cpu_s": cpu_s,
            "peak_rss_mib": rss_mib,
            "utc_end": datetime.now(timezone.utc).isoformat(),
        }
        if "invariants" in tally:
            rec["invariants"] = tally["invariants"]
        if cell == "J6":
            rec["j6_cutoffs"] = tally["diagnostics"]["cutoffs"]
        records.append(rec)
    gc.collect()
    return records


def _load_existing_cell(jsonl_path: Path, cell: str, total_studies: int) -> tuple[dict[int, dict[str, object]], int]:
    """Load complete valid lines; safely trim any torn trailing line from a crash."""
    seen: dict[int, dict[str, object]] = {}
    if not jsonl_path.is_file():
        return seen, 0
    raw_lines = jsonl_path.read_text(encoding="utf-8").splitlines()
    valid_lines: list[str] = []
    repaired = 0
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
        if obj.get("cell") != cell:
            raise ValueError(f"Cell mismatch in {jsonl_path}: {obj.get('cell')} != {cell}")
        idx = obj["index"]
        if type(idx) is not int or not 0 <= idx < total_studies:
            raise ValueError(f"Invalid index {idx} in {jsonl_path}")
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
        seen, rep = _load_existing_cell(jsonl_path, cell, n_cell)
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

    # Re-read cleanly from disk for canonical verification of all completed files
    raw_tallies: dict[str, dict[str, object]] = {}
    file_hashes: dict[str, str] = {}
    for cell in EXECUTION_ORDER:
        if cell not in cell_limits:
            continue
        jsonl_path = out_dir / f"{phase.lower()}_{cell}.jsonl"
        seen, _ = _load_existing_cell(jsonl_path, cell, cell_limits[cell])
        if len(seen) != cell_limits[cell]:
            raise RuntimeError(f"Incomplete cell {cell}: {len(seen)} != {cell_limits[cell]}")
        ordered_rows = [seen[i] for i in range(cell_limits[cell])]
        raw_tallies[cell] = _aggregate_cell_from_records(cell, ordered_rows)
        file_hashes[str(jsonl_path.name)] = _sha256_file(jsonl_path)

    write_progress("COMPLETED")
    return {
        "preflight": preflight,
        "raw_tallies": raw_tallies,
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
        _score_phase_fixture_tallies, paired_fixture_study,
    )

    preflight = _preflight_verify(check_git=True)
    smoke_cells = {"F1": 2, "J6": 2, "P3": 2, "J0": 2}
    with tempfile.TemporaryDirectory(prefix="p1v5-nominal-smoke-") as tmp:
        out_dir = Path(tmp)
        # Step A: run first study of F1, then inject torn trailing line to test crash recovery
        part_res = _execute_phase_run(
            phase="TIME", out_dir=out_dir, cell_limits={"F1": 1},
            workers=1, chunk_size=1, preflight=preflight,
        )
        assert part_res["raw_tallies"]["F1"]["studies"] == 1
        with (out_dir / "time_F1.jsonl").open("a", encoding="utf-8", newline="\n") as fh:
            fh.write('{"partial_torn_line": true\n')

        # Step B: resume full smoke grid across 2 workers
        res = _execute_phase_run(
            phase="TIME", out_dir=out_dir, cell_limits=smoke_cells,
            workers=workers, chunk_size=1, preflight=preflight,
        )
        # Step C: direct in-memory reference call on identical studies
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
        direct = _score_phase_fixture_tallies(("TIME", fixtures), {"rq1": Fraction(1), "rq2": Fraction(1)})
        for cell in smoke_cells:
            assert canonical(res["raw_tallies"][cell]) == canonical(direct[cell]), f"Parity mismatch in {cell}"
    print("[SMOKE PASS] Chunked 2-worker execution, torn-line crash resume, and canonical aggregation parity 100% verified.")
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
        raise RuntimeError(f"Another NOMINAL runner instance already holds {lock_path}") from exc
    fh.seek(0)
    fh.truncate(0)
    fh.write(f"pid={os.getpid()}\n".encode("ascii"))
    fh.flush()
    return fh


def main() -> int:
    parser = argparse.ArgumentParser(description="Resumable 2-worker Phase NOMINAL runner for Amendment 1")
    parser.add_argument("--workers", type=int, default=2, help="Max worker processes (<= 2 per v5.6 appendix)")
    parser.add_argument("--chunk-size", type=int, default=20, help="Studies per worker chunk (default: 20)")
    parser.add_argument("--smoke", action="store_true", help="Run temp-dir crash-resume & parity self-test using TIME phase")
    args = parser.parse_args()

    if not 1 <= args.workers <= 2:
        raise ValueError(f"Registered laptop ceiling is max 2 workers, got {args.workers}")
    if args.chunk_size < 1:
        raise ValueError("chunk-size must be >= 1")

    _set_keep_awake(True)
    lock_fh = None
    try:
        if args.smoke:
            return run_smoke(args.workers)

        preflight = _preflight_verify(check_git=True)
        from fourgraph.p1_v5_simulation_harness import CELLS, RQ1, RQ2, assess_counts

        out_dir = ROOT / "data" / "manifests" / "p1_v5_nominal_phase"
        lock_fh = _acquire_lock(out_dir)
        cell_limits = {c: CELLS[c]["studies"] for c in EXECUTION_ORDER}
        res = _execute_phase_run(
            phase="NOMINAL",
            out_dir=out_dir,
            cell_limits=cell_limits,
            workers=args.workers,
            chunk_size=args.chunk_size,
            preflight=preflight,
            stop_on_logic=True,
        )

        raw = res["raw_tallies"]
        checks = {cell: assess_counts(cell, **raw[cell]) for cell in CELLS}
        logic_viol = sum(row["logic_violations"] for row in checks.values())
        affected = sorted(
            fam for fam in ("rq1", "rq2")
            if not all(row["null"][fam]["passed"] for row in checks.values() if fam in row["null"])
        )
        if logic_viol > 0:
            disposition = "STOP_NOMINAL_LOGIC"
        elif not affected:
            disposition = "PASS_NOMINAL" if all(row["passed"] for row in checks.values()) else "STOP_NOMINAL_POSITIVE"
        else:
            disposition = "TRIGGER_CAL_REQUIRED"

        summary = {
            "phase": "NOMINAL",
            "osf_amendment1": "https://osf.io/atcsk/overview",
            "preflight": preflight,
            "studies_completed": sum(cell_limits.values()),
            "cumulative_worker_s": res["cumulative_worker_s"],
            "cumulative_worker_h": res["cumulative_worker_s"] / 3600.0,
            "cumulative_cpu_s": res["cumulative_cpu_s"],
            "cumulative_cpu_h": res["cumulative_cpu_s"] / 3600.0,
            "last_session_wall_s": res["session_wall_s"],
            "max_peak_rss_mib": res["max_peak_rss_mib"],
            "within_6gib_worker_limit": res["max_peak_rss_mib"] <= WORKER_MEM_LIMIT_MIB,
            "logic_violations": logic_viol,
            "affected_families_needing_cal": affected,
            "disposition": disposition,
            "checks": checks,
            "jsonl_sha256": res["file_sha256"],
        }
        summary_path = out_dir / "nominal_summary.json"
        summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(
            f"[NOMINAL DONE] disposition={disposition} affected={affected} "
            f"worker_h={summary['cumulative_worker_h']:.2f}h max_rss={res['max_peak_rss_mib']:.2f}MiB",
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

