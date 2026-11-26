"""Offline 0-API SCM density feasibility sweep CLI for P1V5 v5.6 Step 3.1."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from fourgraph.p1_v5_scm_generator import (  # noqa: E402
    CELL_B_CLASSES,
    MIN_ELIGIBLE_SCENES_PER_CLASS,
    run_density_sweep,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run P1V5 Step 3.1 offline 0-API SCM density sweep.")
    parser.add_argument("--cohort", default="SWEEP", help="Cohort namespace to evaluate (default: SWEEP)")
    parser.add_argument("--scenes-per-stratum", type=int, default=20, help="Scenes per node stratum (default: 20 -> 80 scenes)")
    parser.add_argument("--min-eligible", type=int, default=MIN_ELIGIBLE_SCENES_PER_CLASS, help="Min eligible scenes per GT class")
    parser.add_argument("--also-verify-test", action="store_true", help="Also verify TEST topologies at the selected degree")
    parser.add_argument("--out", type=Path, help="Optional JSON output path")
    args = parser.parse_args()

    report = run_density_sweep(
        cohort=args.cohort,
        scenes_per_stratum=args.scenes_per_stratum,
        min_eligible=args.min_eligible,
    )
    print(f"[DENSITY SWEEP] cohort={args.cohort} status={report['status']} selected_degree={report['selected_avg_degree']}")
    for deg_key, row in report["by_degree"].items():
        elig = row["eligible_scenes_by_class"]
        a_sum = row["cell_a_summary"]
        elig_str = " ".join(f"{cls}={elig[cls]}/{row['scene_count']}" for cls in CELL_B_CLASSES)
        print(
            f"  deg={deg_key:<3} edges={a_sum['total_reference_edges']:>3} "
            f"text={a_sum['text_bearing_edges']:>3} ({100*a_sum['text_coverage_fraction']:.1f}%) "
            f"sup={a_sum['supported_edges']:>3} {elig_str} feasible={row['feasible']}"
        )

    payload: dict[str, object] = {"sweep": report}
    if args.also_verify_test:
        test_report = run_density_sweep(
            cohort="TEST",
            scenes_per_stratum=args.scenes_per_stratum,
            min_eligible=args.min_eligible,
        )
        payload["test_verification"] = test_report
        print(
            f"[TEST TOPOLOGY CHECK] status={test_report['status']} selected_degree={test_report['selected_avg_degree']}"
        )
        for deg_key, row in test_report["by_degree"].items():
            elig = row["eligible_scenes_by_class"]
            elig_str = " ".join(f"{cls}={elig[cls]}/{row['scene_count']}" for cls in CELL_B_CLASSES)
            print(f"  deg={deg_key:<3} {elig_str} feasible={row['feasible']}")

    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(f"Wrote {args.out}")
    return 0 if report["status"] == "PASS_DENSITY_FEASIBLE" else 1


if __name__ == "__main__":
    raise SystemExit(main())

