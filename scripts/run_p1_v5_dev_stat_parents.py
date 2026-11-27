"""Zero-API resumable runner for P1V5 Step 3.3 40-scene DEV statistical parents (B=200)."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import statistics
import sys
import time
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from fourgraph.p1_v5_scm_generator import DEFAULT_N_ROWS, generate_cohort_scenes  # noqa: E402
from fourgraph.p1_v5_statistical_pipeline import (  # noqa: E402
    MMPCP1V5Runner,
    TetradP1V5Runner,
    run_scene_statistical_parents,
)
from fourgraph.partial_graph import PartialGraph  # noqa: E402


def _serialize_graph(g: PartialGraph) -> dict[str, Any]:
    return {
        "directed": [list(e) for e in sorted(g.directed)],
        "undirected": [list(p) for p in sorted(g.undirected)],
    }


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_resumable_jsonl(path: Path) -> dict[str, dict[str, Any]]:
    completed: dict[str, dict[str, Any]] = {}
    if not path.is_file():
        return completed
    valid_lines: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            # Drop trailing partial line cleanly if interrupted mid-write
            continue
        sid = str(obj["scene_id"])
        completed[sid] = obj
        valid_lines.append(json.dumps(obj, sort_keys=True))
    # Rewrite clean truncated file if needed
    path.write_text("\n".join(valid_lines) + ("\n" if valid_lines else ""), encoding="utf-8")
    return completed


def main() -> int:
    parser = argparse.ArgumentParser(description="Run 40 DEV scenes statistical parent discovery (0 API).")
    parser.add_argument("--bootstrap-b", type=int, default=200, help="Bootstrap resamples per scene (default: 200)")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=ROOT / "data" / "manifests" / "p1_v5_dev_statistical_parents",
        help="Output checkpoint directory",
    )
    args = parser.parse_args()

    scenes = generate_cohort_scenes("DEV", avg_degree=2.5, scenes_per_stratum=10)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = args.out_dir / "dev_stat_parents.jsonl"
    summary_path = args.out_dir / "dev_stat_summary.json"

    completed = _load_resumable_jsonl(jsonl_path)
    pending = [sc for sc in scenes if sc.scene_id not in completed]
    print(f"[DEV STAT PARENTS] total={len(scenes)} completed={len(completed)} pending={len(pending)} B={args.bootstrap_b}")

    t_wall0 = time.perf_counter()
    if pending:
        tetrad = TetradP1V5Runner()
        mmpc = MMPCP1V5Runner()
        with jsonl_path.open("a", encoding="utf-8") as handle:
            for idx, sc in enumerate(pending, start=1):
                res = run_scene_statistical_parents(
                    sc, tetrad=tetrad, mmpc=mmpc, bootstrap_b=args.bootstrap_b
                )
                edge_stats = {
                    f"{a}__{b}": st
                    for (a, b), st in sorted(res["bootstrap_stats"]["edge_stats"].items())
                }
                rec = {
                    "scene_id": sc.scene_id,
                    "stratum_id": sc.stratum_id,
                    "node_count": sc.node_count,
                    "n_rows": DEFAULT_N_ROWS,
                    "noise_family": sc.noise_family,
                    "bootstrap_b": args.bootstrap_b,
                    "nodes": list(sc.dag.nodes),
                    "true_directed": [list(e) for e in sorted(sc.dag.directed)],
                    "oracle_cpdag": _serialize_graph(sc.oracle_cpdag),
                    "single_boss": _serialize_graph(res["single_boss"]),
                    "constrained_boss": _serialize_graph(res["constrained_boss"]),
                    "pc_cpdag": _serialize_graph(res["pc_cpdag"]),
                    "fges_cpdag": _serialize_graph(res["fges_cpdag"]),
                    "mmpc_skeleton": [list(p) for p in sorted(res["mmpc_skeleton"])],
                    "majority_3_of_5": [list(p) for p in sorted(res["majority_3_of_5"])],
                    "union_skeleton": [list(p) for p in sorted(res["union_skeleton"])],
                    "bootstrap_skeleton": [list(p) for p in sorted(res["bootstrap_stats"]["skeleton"])],
                    "bootstrap_edge_stats": edge_stats,
                    "bootstrap_directional_accepted": [
                        {"edge": list(e), "score": list(score)}
                        for e, score in res["bootstrap_directional_baseline"]["accepted"]
                    ],
                    "timings_s": res["timings_s"],
                }
                handle.write(json.dumps(rec, sort_keys=True) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
                completed[sc.scene_id] = rec
                t = res["timings_s"]
                print(
                    f"  [{len(completed):2d}/{len(scenes)}] {sc.scene_id} (n={sc.node_count}) "
                    f"sb={len(res['single_boss'].skeleton)} cb={len(res['constrained_boss'].skeleton)} "
                    f"union={len(res['union_skeleton'])} boot={t['bootstrap_boss_s']:.2f}s mmpc={t['mmpc_s']:.2f}s"
                )
    wall_elapsed_s = time.perf_counter() - t_wall0

    ordered_recs = [completed[sc.scene_id] for sc in scenes]
    timing_keys = ("single_boss_s", "pc_s", "fges_s", "mmpc_s", "constrained_boss_s", "bootstrap_boss_s")
    mean_timings = {
        k: statistics.mean(float(r["timings_s"][k]) for r in ordered_recs) for k in timing_keys
    }

    # Mandatory DEV s_ij = 1.0 saturation & max_tie_group_fraction diagnostic on Single-BOSS undirected edges
    undir_s_vals: list[float] = []
    per_scene_max_tie_frac: list[float] = []
    for r in ordered_recs:
        scene_s: list[float] = []
        for a, b in r["single_boss"]["undirected"]:
            s_ij = float(r["bootstrap_edge_stats"][f"{a}__{b}"]["s_ij"])
            undir_s_vals.append(s_ij)
            scene_s.append(s_ij)
        if scene_s:
            max_cnt = max(Counter(scene_s).values())
            per_scene_max_tie_frac.append(max_cnt / len(scene_s))

    if undir_s_vals:
        s_eq_1_cnt = sum(1 for v in undir_s_vals if v == 1.0)
        s_eq_1_frac = s_eq_1_cnt / len(undir_s_vals)
        pooled_counts = Counter(undir_s_vals)
        most_common_val, most_common_cnt = pooled_counts.most_common(1)[0]
        max_tie_frac = most_common_cnt / len(undir_s_vals)
    else:
        s_eq_1_cnt = 0
        s_eq_1_frac = 0.0
        most_common_val = 0.0
        max_tie_frac = 0.0

    summary = {
        "cohort": "DEV",
        "scene_count": len(ordered_recs),
        "bootstrap_b": args.bootstrap_b,
        "n_rows": DEFAULT_N_ROWS,
        "wall_elapsed_s": wall_elapsed_s,
        "mean_timings_s": mean_timings,
        "mean_skeleton_sizes": {
            "true_directed": statistics.mean(len(r["true_directed"]) for r in ordered_recs),
            "single_boss": statistics.mean(
                len(r["single_boss"]["directed"]) + len(r["single_boss"]["undirected"]) for r in ordered_recs
            ),
            "single_boss_undirected": statistics.mean(len(r["single_boss"]["undirected"]) for r in ordered_recs),
            "constrained_boss": statistics.mean(
                len(r["constrained_boss"]["directed"]) + len(r["constrained_boss"]["undirected"]) for r in ordered_recs
            ),
            "union_skeleton": statistics.mean(len(r["union_skeleton"]) for r in ordered_recs),
        },
        "s_ij_saturation_diagnostic": {
            "total_single_boss_undirected_edges": len(undir_s_vals),
            "s_ij_eq_1_count": s_eq_1_cnt,
            "s_ij_eq_1_fraction": s_eq_1_frac,
            "most_common_s_ij_value": most_common_val,
            "max_tie_group_fraction": max_tie_frac,
            "mean_per_scene_max_tie_fraction": statistics.mean(per_scene_max_tie_frac) if per_scene_max_tie_frac else 0.0,
            "warning_threshold": 0.30,
            "warning_triggered": max_tie_frac > 0.30,
        },
        "jsonl_path": str(jsonl_path),
        "jsonl_sha256": _sha256_file(jsonl_path),
    }
    summary_path.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    diag = summary["s_ij_saturation_diagnostic"]
    print(
        f"[DEV STAT DONE] scenes={len(ordered_recs)} wall={wall_elapsed_s:.1f}s "
        f"undir_edges={diag['total_single_boss_undirected_edges']} "
        f"s_ij==1.0={diag['s_ij_eq_1_count']}/{diag['total_single_boss_undirected_edges']} ({100*diag['s_ij_eq_1_fraction']:.1f}%) "
        f"max_tie_group_fraction={diag['max_tie_group_fraction']:.3f} warning={diag['warning_triggered']}"
    )
    print(f"Wrote {summary_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

