"""Stage 3 Step 3.2 Item #1: Statistical timing preflight on 3 synthetic 20-node scenes (0 API)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from fourgraph.p1_v5_scm_generator import (  # noqa: E402
    DEFAULT_N_ROWS,
    generate_cohort_scenes,
)
from fourgraph.p1_v5_statistical_pipeline import (  # noqa: E402
    MMPCP1V5Runner,
    TetradP1V5Runner,
    run_scene_statistical_parents,
)

TOTAL_SCENES_DEV_AND_TEST = 120  # 40 DEV + 80 TEST
CONCURRENCY = 2
C2_HOUR_THRESHOLD = 16.0


def main() -> int:
    parser = argparse.ArgumentParser(description="Run P1V5 Step 3.2 3-scene 20-node statistical timing preflight.")
    parser.add_argument("--bootstrap-sample", type=int, default=20, help="Bootstrap resamples per scene (default: 20)")
    parser.add_argument("--scenes", type=int, default=3, help="Number of 20-node scenes to time (default: 3)")
    parser.add_argument(
        "--out",
        type=Path,
        default=ROOT / "data" / "manifests" / "p1_v5_step3_2_stat_timing.json",
        help="Output JSON report path",
    )
    args = parser.parse_args()

    cohort = generate_cohort_scenes("TIMING", avg_degree=2.5, scenes_per_stratum=16)
    picked = [sc for sc in cohort if sc.node_count == 20][: args.scenes]
    if len(picked) < args.scenes:
        raise RuntimeError(f"Expected {args.scenes} 20-node scenes, found {len(picked)}")

    tetrad = TetradP1V5Runner()
    mmpc = MMPCP1V5Runner()

    scene_rows: list[dict[str, object]] = []
    for sc in picked:
        res = run_scene_statistical_parents(
            sc,
            tetrad=tetrad,
            mmpc=mmpc,
            bootstrap_b=args.bootstrap_sample,
        )
        t = res["timings_s"]
        non_boot_s = (
            t["single_boss_s"] + t["pc_s"] + t["fges_s"] + t["mmpc_s"] + t["constrained_boss_s"]
        )
        sec_per_boot_fit = t["bootstrap_boss_s"] / args.bootstrap_sample
        row = {
            "scene_id": sc.scene_id,
            "node_count": sc.node_count,
            "n_rows": DEFAULT_N_ROWS,
            "noise_family": sc.noise_family,
            "true_edge_count": len(sc.dag.directed),
            "single_boss_edges": len(res["single_boss"].skeleton),
            "constrained_boss_edges": len(res["constrained_boss"].skeleton),
            "union_edges": len(res["union_skeleton"]),
            "timings_s": {
                **t,
                "non_boot_total_s": non_boot_s,
                "sec_per_boot_fit": sec_per_boot_fit,
            },
        }
        scene_rows.append(row)
        print(
            f"[SCENE] {sc.scene_id} (n={sc.node_count}, edges={len(sc.dag.directed)}, noise={sc.noise_family}) "
            f"single={t['single_boss_s']:.3f}s pc={t['pc_s']:.3f}s fges={t['fges_s']:.3f}s "
            f"mmpc={t['mmpc_s']:.3f}s const={t['constrained_boss_s']:.3f}s "
            f"boot({args.bootstrap_sample})={t['bootstrap_boss_s']:.3f}s ({sec_per_boot_fit:.3f}s/fit)"
        )

    timing_keys = (
        "single_boss_s",
        "pc_s",
        "fges_s",
        "mmpc_s",
        "constrained_boss_s",
        "bootstrap_boss_s",
        "non_boot_total_s",
        "sec_per_boot_fit",
    )
    mean_timings = {
        k: statistics.mean(float(r["timings_s"][k]) for r in scene_rows)  # type: ignore[index]
        for k in timing_keys
    }

    projections: dict[str, dict[str, float]] = {}
    for b_val in (200, 100):
        boot_worker_h = (TOTAL_SCENES_DEV_AND_TEST * b_val * mean_timings["sec_per_boot_fit"]) / 3600.0
        total_scene_s = mean_timings["non_boot_total_s"] + b_val * mean_timings["sec_per_boot_fit"]
        total_worker_h = (TOTAL_SCENES_DEV_AND_TEST * total_scene_s) / 3600.0
        projections[f"B_{b_val}"] = {
            "bootstrap_b": b_val,
            "projected_scene_total_s": total_scene_s,
            "projected_120_boot_worker_hours": boot_worker_h,
            "projected_120_boot_c2_hours": boot_worker_h / CONCURRENCY,
            "projected_120_total_worker_hours": total_worker_h,
            "projected_120_total_c2_hours": total_worker_h / CONCURRENCY,
        }

    c2_total_b200 = projections["B_200"]["projected_120_total_c2_hours"]
    selected_b = 100 if c2_total_b200 > C2_HOUR_THRESHOLD else 200

    payload = {
        "protocol_rule": "Select B=100 if 120-scene concurrency-2 projection at B=200 exceeds 16.0h, else B=200.",
        "n_rows": DEFAULT_N_ROWS,
        "bootstrap_sample_per_scene": args.bootstrap_sample,
        "scene_count": len(scene_rows),
        "total_scenes_target": TOTAL_SCENES_DEV_AND_TEST,
        "concurrency": CONCURRENCY,
        "c2_hour_threshold": C2_HOUR_THRESHOLD,
        "mean_timings_s": mean_timings,
        "projections_120_scenes": projections,
        "selected_bootstrap_b": selected_b,
        "scenes": scene_rows,
    }

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"[STAT TIMING SUMMARY] mean sec_per_boot_fit={mean_timings['sec_per_boot_fit']:.3f}s | "
        f"non_boot={mean_timings['non_boot_total_s']:.3f}s"
    )
    print(
        f"  B=200 (120 scenes): total={projections['B_200']['projected_120_total_worker_hours']:.2f} worker-h "
        f"({projections['B_200']['projected_120_total_c2_hours']:.2f}h @ c=2) | "
        f"boot_only={projections['B_200']['projected_120_boot_c2_hours']:.2f}h @ c=2"
    )
    print(
        f"  B=100 (120 scenes): total={projections['B_100']['projected_120_total_worker_hours']:.2f} worker-h "
        f"({projections['B_100']['projected_120_total_c2_hours']:.2f}h @ c=2) -> selected_bootstrap_b={selected_b}"
    )
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

