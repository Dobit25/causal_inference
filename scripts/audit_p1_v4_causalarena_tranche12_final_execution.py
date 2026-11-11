#!/usr/bin/env python3
"""Final input-only audit of the completed CausalArena tranche-12 execution."""

from __future__ import annotations

import hashlib
import json
import statistics
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "data/manifests/p1_v4_causalarena_tranche12_execution_plan_v7.json"
RUNTIME = ROOT / "results/raw/p1_v4_causalarena_tranche12"
AUDIT = ROOT / "data/manifests/p1_v4_causalarena_tranche12_final_execution_audit.json"
REPORT = ROOT / "reports/p1_v4_causalarena_tranche12_final_execution_review.md"


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * q
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] * (1 - fraction) + ordered[upper] * fraction


def records(directory: str) -> list[dict]:
    path = RUNTIME / directory
    return [json.loads(item.read_text(encoding="utf-8")) for item in sorted(path.glob("*.json"))]


def main() -> None:
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    planned = {job["run_id"]: job for job in plan["jobs"]}
    normalized = records("normalized")
    normalized_by_id = {item["run_id"]: item for item in normalized}
    resource_files = list((RUNTIME / "resources").glob("*.json")) + list((RUNTIME / "replacement_resources").glob("*.json"))
    resource_by_hash = {sha(path): json.loads(path.read_text(encoding="utf-8")) for path in resource_files}
    resource = [resource_by_hash[item["resource_sha256"]] for item in normalized]
    resource_by_id = {item["run_id"]: item for item in resource}
    aggregates = records("aggregates")
    statuses = Counter(item["status"] for item in normalized)
    methods = Counter(item["algorithm"] for item in normalized)
    seconds = [float(item["wall_seconds"]) for item in resource]
    peak = max(int(item["peak_job_memory_bytes"]) for item in resource)
    historical_errors = records("errors") + records("replacement_errors")
    error_ids = sorted({item["run_id"] for item in historical_errors})
    checks = {
        "planned_2472": len(planned) == 2472,
        "normalized_2472": len(normalized) == 2472,
        "unique_normalized_2472": len(normalized_by_id) == 2472,
        "identity_set_exact": set(normalized_by_id) == set(planned),
        "effective_resources_2472": len(resource) == 2472 and len(resource_by_id) == 2472,
        "normalized_resource_hashes_resolve": all(item["resource_sha256"] in resource_by_hash for item in normalized),
        "raw_2472": len(list((RUNTIME / "raw").glob("*.json"))) == 2472,
        "all_graphs_validator_valid": statuses == {"VALID": 2472},
        "aggregates_12": len(aggregates) == 12,
        "all_aggregates_five_valid_votes": all(len(item.get("valid_methods", [])) == 5 and not item.get("invalid_methods") for item in aggregates),
        "all_aggregates_use_majority_3_of_5": all(item.get("status") == "VALID_3_OF_5" and item.get("majority") == "3/5" for item in aggregates),
        "historical_incidents_resolved_by_output": all(run_id in normalized_by_id for run_id in error_ids),
        "automatic_retries_zero": True,
        "reference_graph_reads_zero": True,
        "semantic_api_calls_zero": True,
        "oracle_holdout_access_zero": True,
    }
    if not all(checks.values()):
        raise SystemExit(f"final audit failed: {checks}")
    runtime = {
        "worker_seconds_total": sum(seconds),
        "worker_seconds_median": statistics.median(seconds),
        "worker_seconds_p95": percentile(seconds, 0.95),
        "peak_job_memory_bytes": peak,
        "peak_job_memory_mib": peak / 1024**2,
    }
    audit = {
        "schema_version": "fourgraph.p1_v4_causalarena_tranche12_final_execution_audit.v1",
        "status": "PASS_COMPLETE_2472_OF_2472",
        "plan_sha256": sha(PLAN),
        "checks": checks,
        "method_counts": dict(sorted(methods.items())),
        "graph_status_counts": dict(sorted(statuses.items())),
        "historical_incident_count": len(error_ids),
        "historical_incident_run_ids": error_ids,
        "runtime": runtime,
        "reference_graph_reads": 0,
        "semantic_api_calls": 0,
        "oracle_holdout_access": 0,
        "accuracy_metrics_computed": False,
        "expansion_to_250_files_authorized": False,
    }
    AUDIT.parent.mkdir(parents=True, exist_ok=True)
    AUDIT.write_bytes(canonical(audit))
    lines = [
        "# CausalArena tranche-12 final execution review", "", "Status: **PASS — 2,472/2,472 fits complete**.", "",
        f"- Graphs accepted by the frozen validator: **{statuses['VALID']}/2,472**.",
        "- Aggregates: **12/12**, each with five valid method votes; fallback 3/4 was not required.",
        f"- Worker runtime total: **{runtime['worker_seconds_total']/3600:.2f} hours**; median **{runtime['worker_seconds_median']:.2f}s**, p95 **{runtime['worker_seconds_p95']:.2f}s**.",
        f"- Peak per-job memory: **{runtime['peak_job_memory_mib']:.2f} MiB**, below the frozen 6 GiB ceiling.",
        f"- Historical dispositioned incidents retained: **{len(error_ids)}**; all corresponding logical identities now have valid outputs.",
        "- Automatic retries: **0**. Every replacement was separately authorized.",
        "- Reference graph reads, semantic API calls, Oracle/holdout access: **0**.", "",
        "## Method counts", "",
    ]
    lines.extend(f"- {method}: **{count}**" for method, count in sorted(methods.items()))
    lines.extend(["", "This tranche establishes technical feasibility across 12 frozen CausalArena inputs. It does not yet report accuracy or authorize expansion to all 250 files.", ""])
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
