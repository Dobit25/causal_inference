#!/usr/bin/env python3
"""Build deterministic paper-facing tables, figure and claim boundary."""
from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import yaml

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "configs/p1_v4_causalarena_tranche50_paper_result_package.yaml"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def write(path: Path, body: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)


def csv_bytes(header: list[str], rows: list[list[object]]) -> bytes:
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return stream.getvalue().encode()


def fmt(value: float | None) -> str:
    return "NA" if value is None else f"{100 * value:.2f}"


def main() -> int:
    cfg = yaml.safe_load(CFG.read_text(encoding="utf-8"))
    parent_paths = {key: ROOT / value for key, value in cfg["parents"].items()}
    results = json.loads(parent_paths["metric_results"].read_text(encoding="utf-8"))
    scoring = json.loads(parent_paths["scoring_audit"].read_text(encoding="utf-8"))
    review = json.loads(parent_paths["review_decision"].read_text(encoding="utf-8"))
    review_audit = json.loads(parent_paths["review_audit"].read_text(encoding="utf-8"))
    conditions = cfg["package"]["conditions"]
    checks = {
        "review_stops_at_50": review["decision"] == "STOP_AT_50_FOR_PAPER" and review["full250_authorized"] is False,
        "review_audit_pass": review_audit["status"] == "PASS_STOP_AT_50_FOR_PAPER",
        "reference_scoring_pass": scoring["status"].startswith("PASS") and scoring["metric_rows"] == 600,
        "exact_12_conditions": set(conditions) == set(results["conditions"]) and len(conditions) == 12,
        "exact_50_scenarios": results["files"] == 50,
    }
    if not all(checks.values()):
        raise RuntimeError(checks)

    outputs = {key: ROOT / value for key, value in cfg["outputs"].items()}
    main_rows: list[list[object]] = []
    for condition in conditions:
        item = results["conditions"][condition]
        ci = results["confidence_intervals_95"][condition]
        directed_applicable = item["directed"]["precision"] is not None
        main_rows.append([
            condition,
            fmt(item["skeleton"]["precision"]), fmt(item["skeleton"]["recall"]), fmt(item["skeleton"]["f1"]),
            fmt(ci["skeleton_f1"][0]), fmt(ci["skeleton_f1"][1]),
            fmt(item["directed"]["precision"]) if directed_applicable else "NA",
            fmt(item["directed"]["recall"]) if directed_applicable else "NA",
            fmt(item["directed"]["f1"]) if directed_applicable else "NA",
            fmt(ci["directed_f1"][0]) if directed_applicable and ci["directed_f1"] is not None else "NA",
            fmt(ci["directed_f1"][1]) if directed_applicable and ci["directed_f1"] is not None else "NA",
            fmt(item["graph_validity"]), f"{item['mean_shd']:.2f}" if item["mean_shd"] is not None else "NA",
        ])
    main_header = ["condition", "skeleton_precision_pct", "skeleton_recall_pct", "skeleton_f1_pct", "skeleton_f1_ci95_low_pct", "skeleton_f1_ci95_high_pct", "directed_precision_pct", "directed_recall_pct", "directed_f1_pct", "directed_f1_ci95_low_pct", "directed_f1_ci95_high_pct", "graph_validity_pct", "mean_shd_valid_graphs"]
    write(outputs["main_table_csv"], csv_bytes(main_header, main_rows))

    tex_lines = ["\\begin{tabular}{lrrrrr}", "\\toprule", "Method & Skel. P & Skel. R & Skel. F1 & Dir. F1 & Valid \\\\", "\\midrule"]
    for row in main_rows:
        name = str(row[0]).replace("_", "\\_").replace("-", "{-}")
        tex_lines.append(f"{name} & {row[1]} & {row[2]} & {row[3]} & {row[8]} & {row[11]} \\\\")
    tex_lines += ["\\bottomrule", "\\end{tabular}", "% All numeric entries except method names are percentages; NA means the condition does not publish directed edges."]
    write(outputs["main_table_tex"], ("\n".join(tex_lines) + "\n").encode())

    effect_rows: list[list[object]] = []
    labels: list[str] = []
    points: list[float] = []
    lows: list[float] = []
    highs: list[float] = []
    for comparison, family, metric in cfg["package"]["forest_effects"]:
        effect = review["paired_comparisons"][comparison][family][metric]
        label = comparison.replace("_vs_", " vs ") + f" ({family} {metric.upper()})"
        effect_rows.append([comparison, family, metric, effect["point_difference"], effect["ci95"][0], effect["ci95"][1], 50, 10000])
        labels.append(label)
        points.append(100 * effect["point_difference"])
        lows.append(100 * effect["ci95"][0])
        highs.append(100 * effect["ci95"][1])
    write(outputs["paired_effects_csv"], csv_bytes(["comparison", "metric_family", "metric", "difference", "ci95_low", "ci95_high", "paired_scenarios", "bootstrap_replicates"], effect_rows))

    matplotlib.rcParams["svg.hashsalt"] = "p1v4-causalarena-tranche50"
    fig, ax = plt.subplots(figsize=(10.5, 5.8))
    y = list(range(len(labels)))[::-1]
    errors = [[p - lo for p, lo in zip(points, lows)], [hi - p for p, hi in zip(points, highs)]]
    colors = ["#1565C0" if "directed" not in label else "#D55E00" for label in labels]
    for index, ypos in enumerate(y):
        ax.errorbar(points[index], ypos, xerr=[[errors[0][index]], [errors[1][index]]], fmt="o", color=colors[index], ecolor=colors[index], capsize=3, markersize=6)
    ax.axvline(0, color="#333333", linewidth=1, linestyle="--")
    ax.set_yticks(y, labels)
    ax.set_xlabel("Paired F1 difference (percentage points; positive favours P1V4 condition)")
    ax.set_title("CausalArena: paired effects across 50 scenarios")
    ax.grid(axis="x", alpha=0.22)
    fig.tight_layout()
    outputs["forest_plot_svg"].parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(outputs["forest_plot_svg"], format="svg", metadata={"Date": None, "Creator": "fourgraph deterministic paper package"})
    plt.close(fig)

    failures = review["failure_analysis"]["invalid_graphs_by_condition"]
    resources = review["resource_projection"]
    failure_resource_rows = [["failure", method, count, "retained in 50-scenario denominator"] for method, count in sorted(failures.items())]
    failure_resource_rows += [
        ["failure", "External-PC singular-matrix execution", 3, "subset of External-PC failures; no repair"],
        ["resource_observed", "internal worker-hours", f"{resources['observed_50']['internal_worker_hours']:.4f}", "10,300 fits"],
        ["resource_observed", "external worker-hours", f"{resources['observed_50']['external_worker_hours']:.4f}", "200 predictions"],
        ["resource_observed", "peak internal RAM MiB", f"{resources['observed_50']['peak_internal_ram_mib']:.2f}", "maximum observed job"],
        ["resource_projected", "additional full250 worker-hours", f"{resources['incremental_to_250']['projected_combined_worker_hours']:.4f}", "41,200 fits + 800 predictions; not authorized"],
        ["resource_projected", "additional full250 storage bytes", int(resources['incremental_to_250']['projected_additional_storage_bytes']), "linear projection; not authorized"],
    ]
    write(outputs["failure_resource_csv"], csv_bytes(["category", "item", "value", "interpretation"], failure_resource_rows))

    claim_text = """# Claim boundary — CausalArena tranche 50

## Supported

- On one preregistered file from each of 50 CausalArena scenarios, Bootstrap-BOSS achieved higher skeleton F1 than rerun FoundCause; the paired 95% bootstrap interval excluded zero.
- Single-BOSS achieved higher directed F1 than rerun FoundCause on the same files; the paired 95% bootstrap interval excluded zero.
- Ensemble 3/5 and Constrained-BOSS achieved higher skeleton F1 than PC, DAGMA and TabCausal on the same inputs, with paired intervals excluding zero.
- The ensemble/constrained conditions exhibit the intended precision–recall trade-off: higher skeleton precision and lower recall than less selective alternatives.
- All failures and invalid graphs remain in the registered denominator.

## Not supported

- This package does not evaluate the semantic/LLM stage or the complete P1V4 hybrid framework.
- It does not establish performance across all five replicates per scenario; only one preregistered file per scenario was scored.
- It does not establish superiority on real-world causal discovery, universal algorithm dominance, or calibrated causal probabilities.
- The paired percentile intervals describe uncertainty across the 50 selected scenarios; they are not a multiplicity-adjusted confirmatory family of hypothesis tests.
- CausalArena reference graphs are benchmark references. They do not replace the still-sealed P1V4 holdout.

## Reporting language

Use “competitive statistical-layer performance across 50 heterogeneous CausalArena scenarios” and report exact paired differences and intervals. Do not write “the full P1V4 framework beats all baselines” or claim full-250 replicate stability.
"""
    write(outputs["claim_scope"], claim_text.encode())

    artifact_hashes = {key: sha(path) for key, path in outputs.items() if key not in {"package_manifest", "audit", "report"}}
    package = {
        "schema_version": "fourgraph.p1_v4_causalarena_tranche50_paper_result_package.v1",
        "status": "PASS_FROZEN",
        "decision": "STOP_AT_50_FOR_PAPER",
        "parent_hashes": {key: sha(path) for key, path in parent_paths.items()},
        "artifact_hashes": artifact_hashes,
        "contents": {"main_table_rows": len(main_rows), "paired_effect_rows": len(effect_rows), "failure_resource_rows": len(failure_resource_rows), "forest_plot_format": "SVG"},
        "claim_scope": "statistical_layer_one_file_per_50_scenarios",
        "boundaries": cfg["boundaries"],
    }
    write(outputs["package_manifest"], canonical(package))
    audit = {
        "schema_version": "fourgraph.p1_v4_causalarena_tranche50_paper_result_package_audit.v1",
        "status": "PASS_PAPER_PACKAGE_FROZEN",
        "checks": checks | {"all_artifacts_present": all(path.exists() for key, path in outputs.items() if key not in {"audit", "report"}), "forest_effects_8": len(effect_rows) == 8, "main_table_conditions_12": len(main_rows) == 12},
        "config_sha256": sha(CFG),
        "package_manifest_sha256": sha(outputs["package_manifest"]),
        "artifact_hashes": artifact_hashes,
        "new_fits": 0,
        "new_baseline_predictions": 0,
        "reference_graph_decodes": 0,
        "semantic_api_calls": 0,
        "p1v4_holdout_access": 0,
        "full250_authorized": False,
    }
    write(outputs["audit"], canonical(audit))
    report = f"""# P1V4 CausalArena tranche-50 paper-facing result package

Status: **PASS_PAPER_PACKAGE_FROZEN**

Decision: **STOP_AT_50_FOR_PAPER**. The package reports the frozen statistical-only benchmark on one file from each of 50 scenarios. It contains 12-condition main results, eight paired F1 effects with 95% scenario-bootstrap intervals, failure/resource accounting, a vector forest plot, and explicit claim boundaries.

## Package contents

- Main table: `{cfg['outputs']['main_table_csv']}` and LaTeX companion.
- Paired effects: `{cfg['outputs']['paired_effects_csv']}`.
- Forest plot: `{cfg['outputs']['forest_plot_svg']}`.
- Failure/resource table: `{cfg['outputs']['failure_resource_csv']}`.
- Claim boundary: `{cfg['outputs']['claim_scope']}`.

No fit, baseline prediction, reference decode, semantic API call, or P1V4 holdout access occurred. Full 250 remains unauthorized.
"""
    write(outputs["report"], report.encode())
    print(json.dumps(audit, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
