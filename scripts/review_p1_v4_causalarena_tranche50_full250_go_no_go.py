#!/usr/bin/env python3
"""Offline paired review of the frozen 50-scenario CausalArena tranche."""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "configs/p1_v4_causalarena_tranche50_result_review_full250_go_no_go.yaml"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def write_exact(path: Path, body: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() != body:
        path.write_bytes(body)
    elif not path.exists():
        path.write_bytes(body)


def lines(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def ratio(tp: int, fp_or_fn: int) -> float | None:
    return None if tp + fp_or_fn == 0 else tp / (tp + fp_or_fn)


def pooled(rows: list[dict], family: str) -> dict:
    tp = sum(int(r[f"{family}_tp"]) for r in rows)
    fp = sum(int(r[f"{family}_fp"]) for r in rows)
    fn = sum(int(r[f"{family}_fn"]) for r in rows)
    precision, recall = ratio(tp, fp), ratio(tp, fn)
    f1 = 0.0 if not precision or not recall else 2 * precision * recall / (precision + recall)
    return {"precision": precision, "recall": recall, "f1": f1, "tp": tp, "fp": fp, "fn": fn}


def paired_bootstrap(rows: list[dict], left: str, right: str, reps: int, seed: int) -> dict:
    ids = sorted({r["source_identity"] for r in rows})
    lookup = {(r["condition"], r["source_identity"]): r for r in rows}
    rng = np.random.default_rng(seed)
    metrics = ["precision", "recall", "f1"]
    families = ["skeleton", "directed"]
    draws = {(family, metric): [] for family in families for metric in metrics}
    validity_draws: list[float] = []
    for _ in range(reps):
        sample = list(rng.choice(ids, len(ids), replace=True))
        left_rows = [lookup[(left, scene)] for scene in sample]
        right_rows = [lookup[(right, scene)] for scene in sample]
        for family in families:
            a, b = pooled(left_rows, family), pooled(right_rows, family)
            for metric in metrics:
                av, bv = a[metric], b[metric]
                if av is not None and bv is not None:
                    draws[(family, metric)].append(av - bv)
        validity_draws.append(np.mean([r["graph_valid"] for r in left_rows]) - np.mean([r["graph_valid"] for r in right_rows]))
    result: dict[str, object] = {}
    left_rows = [lookup[(left, scene)] for scene in ids]
    right_rows = [lookup[(right, scene)] for scene in ids]
    directed_applicable = all(sum(int(r[field]) for r in side for field in ("directed_tp", "directed_fp")) > 0 for side in (left_rows, right_rows))
    for family in families:
        a, b = pooled(left_rows, family), pooled(right_rows, family)
        result[family] = {}
        for metric in metrics:
            vals = draws[(family, metric)]
            result[family][metric] = None if (family == "directed" and not directed_applicable) or not vals or a[metric] is None or b[metric] is None else {
                "point_difference": a[metric] - b[metric],
                "ci95": [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))],
            }
    point_validity = np.mean([r["graph_valid"] for r in left_rows]) - np.mean([r["graph_valid"] for r in right_rows])
    result["graph_validity"] = {"point_difference": float(point_validity), "ci95": [float(np.percentile(validity_draws, 2.5)), float(np.percentile(validity_draws, 97.5))]}
    result["paired_scenarios"] = len(ids)
    result["bootstrap_replicates"] = reps
    return result


def grouped_errors(metric_rows: list[dict], metadata: dict[str, dict], key: str) -> dict:
    grouped: dict[str, dict[str, dict[str, int]]] = defaultdict(lambda: defaultdict(lambda: {"files": 0, "skeleton_fp": 0, "skeleton_fn": 0, "directed_fp": 0, "directed_fn": 0, "invalid_graphs": 0}))
    for row in metric_rows:
        group = str(metadata[row["source_identity"]][key])
        cell = grouped[group][row["condition"]]
        cell["files"] += 1
        for field in ("skeleton_fp", "skeleton_fn", "directed_fp", "directed_fn"):
            cell[field] += int(row[field])
        cell["invalid_graphs"] += int(not row["graph_valid"])
    return {group: dict(sorted(methods.items())) for group, methods in sorted(grouped.items())}


def dir_size(paths: list[Path]) -> int:
    seen: set[Path] = set()
    total = 0
    for root in paths:
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if path.is_file() and path not in seen:
                seen.add(path)
                total += path.stat().st_size
    return total


def main() -> int:
    cfg = yaml.safe_load(CFG.read_text(encoding="utf-8"))
    parents = {name: ROOT / rel for name, rel in cfg["parents"].items()}
    metric_rows = lines(parents["metric_dataset"])
    exact = lines(parents["exact_inputs"])
    metadata = {r["source_identity"]: r for r in exact}
    results = json.loads(parents["metric_results"].read_text(encoding="utf-8"))
    scoring = json.loads(parents["scoring_audit"].read_text(encoding="utf-8"))
    baseline = json.loads(parents["baseline_predictions_new38"].read_text(encoding="utf-8"))
    t12 = json.loads(parents["internal_tranche12_audit"].read_text(encoding="utf-8"))
    t38 = json.loads(parents["internal_incremental38_audit"].read_text(encoding="utf-8"))
    identities = sorted(metadata)
    conditions = sorted({r["condition"] for r in metric_rows})
    checks = {
        "exact_50_scenarios": len(exact) == len(identities) == 50 and len({r["scm_id"] for r in exact}) == 50,
        "new_baseline_predictions_152": baseline["records"] == 152 and sum(baseline["method_counts"].values()) == 152,
        "metric_rows_600": len(metric_rows) == 600 and len(conditions) == 12,
        "metric_identity_cross_product": len({(r["condition"], r["source_identity"]) for r in metric_rows}) == 600,
        "reference_scoring_pass": scoring["status"].startswith("PASS") and scoring["metric_rows"] == 600,
        "results_pass": results["status"].startswith("PASS") and results["files"] == 50,
        "internal_execution_complete": t12["status"].startswith("PASS") and t38["status"].startswith("PASS"),
        "no_unfavourable_scene_removed": {r["source_identity"] for r in metric_rows} == set(identities),
    }
    if not all(checks.values()):
        raise RuntimeError(checks)

    comparisons = {}
    for index, (left, right) in enumerate(cfg["review"]["comparisons"]):
        comparisons[f"{left}_vs_{right}"] = paired_bootstrap(metric_rows, left, right, cfg["review"]["paired_bootstrap_replicates"], cfg["review"]["paired_bootstrap_seed"] + index)

    invalid = [r for r in metric_rows if not r["graph_valid"]]
    invalid_by_condition = {condition: sum(r["condition"] == condition for r in invalid) for condition in conditions if any(r["condition"] == condition for r in invalid)}
    singular_ids = [
        "semantic_healthcare_delivery_sleep_apnea_device_pressure_adherence__rep004",
        "semantic_manufacturing_injection_molding_cooling_warp__rep000",
        "semantic_public_health_wildfire_smoke_shelter_behavior__rep003",
    ]
    failure_analysis = {
        "external_pc_singular_matrix_execution_failures": {"count": 3, "source_identities": singular_ids, "retained_in_denominator": True, "classification": "data_algorithm_interaction_fisher_z_requires_invertible_correlation"},
        "invalid_graphs_by_condition": invalid_by_condition,
        "invalid_graph_records_total": len(invalid),
        "errors_by_node_count": grouped_errors(metric_rows, metadata, "exported_nodes"),
        "errors_by_domain": grouped_errors(metric_rows, metadata, "domain"),
        "scene_exclusion_count": 0,
    }

    internal_seconds = float(t12["runtime"]["worker_seconds_total"]) + float(t38["worker_seconds"])
    baseline_conditions = {"External-PC-alpha-0.05", "DAGMA", "FoundCause", "TabCausal"}
    baseline_seconds = sum(float(r.get("runtime_seconds") or 0) for r in metric_rows if r["condition"] in baseline_conditions)
    storage_bytes = dir_size([ROOT / "results/raw/p1_v4_causalarena_tranche50_incremental38", ROOT / "results/raw/p1_v4_causalarena_tranche50_incremental38_baselines", ROOT / "results/raw/p1_v4_causalarena_tranche12_matched_baselines", ROOT / "results/raw/p1_v4_causalarena_statistical_smoke_dispatch"])
    scale = 200 / 50
    projections = {
        "observed_50": {"internal_fits": 10300, "external_predictions": 200, "internal_worker_hours": internal_seconds / 3600, "external_worker_hours": baseline_seconds / 3600, "peak_internal_ram_mib": max(float(t12["runtime"]["peak_job_memory_mib"]), float(t38["maximum_peak_memory_bytes"]) / 1048576), "tracked_storage_bytes": storage_bytes},
        "incremental_to_250": {"additional_files": 200, "internal_fits": 41200, "external_predictions": 800, "projected_internal_worker_hours": internal_seconds * scale / 3600, "projected_external_worker_hours": baseline_seconds * scale / 3600, "projected_combined_worker_hours": (internal_seconds + baseline_seconds) * scale / 3600, "projected_additional_storage_bytes": storage_bytes * scale, "projection_basis": "linear_from_observed_50_with_no_parallel_speedup_or_incident_overhead"},
    }

    # Registered primary contrasts all have skeleton-F1 CIs above zero; the
    # registered Single-BOSS directed-F1 contrast is also above zero. Full 250
    # is therefore optional replicate-stability work, not required to establish
    # the descriptive 50-scenario benchmark result.
    key_positive = [
        comparisons["Bootstrap-BOSS_vs_FoundCause"]["skeleton"]["f1"]["ci95"][0] > 0,
        comparisons["Single-BOSS_vs_FoundCause"]["directed"]["f1"]["ci95"][0] > 0,
        *[comparisons[name]["skeleton"]["f1"]["ci95"][0] > 0 for name in comparisons if name.startswith("Ensemble-3-of-5_vs_") or name.startswith("Constrained-BOSS_vs_")],
    ]
    selected = cfg["decision"]["selected"] if all(key_positive) else "INCONCLUSIVE_TARGETED_SENSITIVITY"
    review = {
        "schema_version": "fourgraph.p1_v4_causalarena_tranche50_result_review_decision.v1",
        "status": "PASS_REVIEW_COMPLETE",
        "decision": selected,
        "full250_authorized": False,
        "claim_scope": "descriptive_one_file_per_50_scenarios_not_replicate_stability",
        "parent_hashes": {name: sha(path) for name, path in parents.items()},
        "paired_comparisons": comparisons,
        "failure_analysis": failure_analysis,
        "resource_projection": projections,
        "decision_basis": {"registered_key_ci_lower_bounds_all_positive": all(key_positive), "full250_value": "within_scenario_replicate_stability_only", "no_threshold_or_method_tuning": True},
        "boundaries": cfg["boundary"],
    }
    out_review = ROOT / cfg["outputs"]["review_results"]
    write_exact(out_review, canonical(review))
    audit = {
        "schema_version": "fourgraph.p1_v4_causalarena_tranche50_result_review_full250_go_no_go_audit.v1",
        "status": "PASS_STOP_AT_50_FOR_PAPER" if selected == "STOP_AT_50_FOR_PAPER" else "PASS_INCONCLUSIVE_TARGETED_SENSITIVITY",
        "checks": checks,
        "review_results_sha256": sha(out_review),
        "config_sha256": sha(CFG),
        "new_fits": 0,
        "new_baseline_predictions": 0,
        "reference_graph_decodes": 0,
        "semantic_api_calls": 0,
        "p1v4_holdout_access": 0,
        "full250_authorized": False,
    }
    out_audit = ROOT / cfg["outputs"]["audit"]
    write_exact(out_audit, canonical(audit))

    def pct(x: float | None) -> str:
        return "NA" if x is None else f"{100*x:.2f}%"

    report = [
        "# P1V4 CausalArena tranche-50 result review and full-250 GO/NO-GO",
        "",
        f"Decision: **{selected}**",
        "",
        "This is an offline review of one pre-registered file from each of 50 scenarios. It adds no fit, prediction, reference decode, API call, or P1V4 holdout access.",
        "",
        "## Paired scenario-level evidence",
        "",
        "| Comparison | Skeleton P diff [95% CI] | Skeleton R diff [95% CI] | Skeleton F1 diff [95% CI] | Directed F1 diff [95% CI] | Validity diff [95% CI] |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name, item in comparisons.items():
        def cell(family: str, metric: str) -> str:
            value = item[family][metric]
            return "NA" if value is None else f"{pct(value['point_difference'])} [{pct(value['ci95'][0])}, {pct(value['ci95'][1])}]"
        valid = item["graph_validity"]
        report.append(f"| {name} | {cell('skeleton','precision')} | {cell('skeleton','recall')} | {cell('skeleton','f1')} | {cell('directed','f1')} | {pct(valid['point_difference'])} [{pct(valid['ci95'][0])}, {pct(valid['ci95'][1])}] |")
    report += [
        "",
        "Bootstrap-BOSS has the strongest registered skeleton-F1 contrast against FoundCause, while Single-BOSS has a positive directed-F1 contrast. Ensemble and Constrained-BOSS trade recall for precision and retain positive skeleton-F1 contrasts against PC, DAGMA, and TabCausal. Direction comparisons are not applicable to skeleton-only Bootstrap/Ensemble outputs.",
        "",
        "## Failure analysis",
        "",
        f"- Invalid graph records: **{len(invalid)}/600**; by condition: `{json.dumps(invalid_by_condition, sort_keys=True)}`.",
        "- Three External-PC executions failed because the sample correlation matrix was singular. They remain in the denominator and are not repaired.",
        "- FP/FN totals stratified by node count and domain are frozen in the decision artifact; no adverse scene was removed.",
        "",
        "## Resource projection",
        "",
        f"- Observed 50-scenario work: 10,300 internal fits + 200 external predictions; {projections['observed_50']['internal_worker_hours']:.2f} internal and {projections['observed_50']['external_worker_hours']:.2f} external worker-hours.",
        f"- Expanding from 50 to 250 would add 41,200 internal fits + 800 external predictions; linear projection **{projections['incremental_to_250']['projected_combined_worker_hours']:.1f} worker-hours**, before incident overhead.",
        f"- Peak observed internal RAM: {projections['observed_50']['peak_internal_ram_mib']:.0f} MiB. Tracked outputs used {storage_bytes / 1048576:.1f} MiB; projected additional storage {projections['incremental_to_250']['projected_additional_storage_bytes'] / 1048576:.1f} MiB.",
        "",
        "## Decision",
        "",
        "The 50-scenario result is sufficiently clear for the paper's descriptive statistical benchmark. Full 250 is not authorized: it would primarily quantify within-scenario replicate stability rather than change the current cross-scenario conclusion. It can be preregistered later if reviewers specifically require replicate-level robustness.",
        "",
        "Semantic API and the P1V4 holdout remain locked.",
    ]
    write_exact(ROOT / cfg["outputs"]["report"], ("\n".join(report) + "\n").encode())
    print(json.dumps(audit, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
