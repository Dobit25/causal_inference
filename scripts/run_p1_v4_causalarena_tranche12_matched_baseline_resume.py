#!/usr/bin/env python3
"""Freeze, resume and audit the interrupted tranche-12 matched baselines."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "configs/p1_v4_causalarena_tranche12_matched_baseline_resume_amendment.yaml"
WORKER = ROOT / "scripts/p1_v4_causalarena_tranche12_baseline_resume_worker.py"
FROZEN_WORKER = ROOT / "scripts/p1_v4_causalarena_tranche12_baseline_worker.py"
sys.path.insert(0, str(ROOT / "scripts"))
from causalarena_smoke_resources import available_physical_memory, run_guarded  # noqa: E402


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def write_once(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() != payload:
        raise RuntimeError(f"artifact drift: {path}")
    if not path.exists():
        path.write_bytes(payload)


def load_cfg() -> dict:
    return yaml.safe_load(CFG.read_text(encoding="utf-8"))


def records(root: Path) -> dict[tuple[str, str], Path]:
    out = {}
    for path in root.glob("*/*.json"):
        row = json.loads(path.read_text(encoding="utf-8"))
        key = (row["method"], row["source_identity"])
        if key in out:
            raise RuntimeError(f"duplicate prediction identity: {key}")
        out[key] = path
    return out


def freeze(cfg: dict) -> tuple[dict, list[dict]]:
    parent_path = ROOT / cfg["parents"]["plan_v2"]
    parent = json.loads(parent_path.read_text(encoding="utf-8"))
    output_root = ROOT / yaml.safe_load((ROOT / cfg["parents"]["prediction_config"]).read_text(encoding="utf-8"))["inputs"]["predictions_root"]
    cached = records(output_root)
    successor_path = ROOT / cfg["outputs"]["successor_plan"]
    if successor_path.exists():
        plan = json.loads(successor_path.read_text(encoding="utf-8"))
        if plan["parent_plan_sha256"] != sha(parent_path) or plan["amendment_sha256"] != sha(CFG):
            raise RuntimeError("successor plan dependency drift")
        for key, digest in plan["cached_prediction_hashes"].items():
            method, identity = key.split("|", 1)
            path = output_root / method / f"{identity}.json"
            if not path.exists() or sha(path) != digest:
                raise RuntimeError(f"cached prediction drift: {key}")
        return plan, plan["jobs"]
    missing = [j for j in parent["jobs"] if (j["method"], j["source_identity"]) not in cached]
    if len(cached) != cfg["execution"]["cache_records_at_incident"] or len(missing) != cfg["execution"]["expected_missing_records"]:
        raise RuntimeError(f"incident scope drift: cached={len(cached)}, missing={len(missing)}")
    allowed = set(cfg["execution"]["run_order"])
    if {j["method"] for j in missing} - allowed:
        raise RuntimeError("unexpected missing method")
    plan = {
        "schema_version": "fourgraph.p1_v4_causalarena_tranche12_matched_baseline_resume_plan.v1",
        "status": "FROZEN_MISSING_ONLY_19_IDENTITIES",
        "parent_plan_sha256": sha(parent_path),
        "amendment_sha256": sha(CFG),
        "successor_worker_sha256": sha(WORKER),
        "frozen_predictor_worker_sha256": sha(FROZEN_WORKER),
        "cached_prediction_hashes": {f"{m}|{i}": sha(p) for (m, i), p in sorted(cached.items())},
        "jobs": sorted(missing, key=lambda j: (cfg["execution"]["run_order"].index(j["method"]), j["source_identity"])),
        "limits": {k: cfg["execution"][k] for k in ("concurrency", "per_logical_job_timeout_seconds", "job_memory_bytes", "minimum_free_memory_bytes", "automatic_retry")},
        "reference_graph_access": 0,
    }
    write_once(successor_path, canonical(plan))
    return plan, missing


def freeze_incident(cfg: dict, plan: dict) -> None:
    incident = {
        "schema_version": "fourgraph.p1_v4_causalarena_tranche12_foundcause_hang_incident.v1",
        "status": "DISPOSITIONED_TECHNICAL_PROCESS_TREE_HANG",
        "completed_before_hang": {"External-PC-alpha-0.05": 12, "DAGMA": 12, "FoundCause": 5, "TabCausal": 0},
        "total_cached": 29,
        "missing": 19,
        "classification": "implementation_execution_granularity_and_process_tree_cleanup",
        "scientific_method_failure": False,
        "old_outputs_preserved": True,
        "resolution": "one logical job per guarded subprocess; no method/parameter/input change; no automatic retry",
        "successor_plan_sha256": sha(ROOT / cfg["outputs"]["successor_plan"]),
        "reference_graph_reads": 0,
        "semantic_api_calls": 0,
        "oracle_holdout_access": 0,
    }
    write_once(ROOT / cfg["outputs"]["incident_audit"], canonical(incident))


def readiness(cfg: dict, plan: dict) -> dict:
    checks = {
        "missing_exactly_19": len(plan["jobs"]) == 19,
        "cached_exactly_29": len(plan["cached_prediction_hashes"]) == 29,
        "only_foundcause_tabcausal_missing": {j["method"] for j in plan["jobs"]} <= {"FoundCause", "TabCausal"},
        "one_worker": plan["limits"]["concurrency"] == 1,
        "no_automatic_retry": plan["limits"]["automatic_retry"] is False,
        "reference_zero": plan["reference_graph_access"] == 0,
    }
    if not all(checks.values()):
        raise RuntimeError(checks)
    audit = {
        "schema_version": "fourgraph.p1_v4_causalarena_tranche12_matched_baseline_resume_readiness.v1",
        "status": "PASS_READY_MISSING_ONLY_NOT_EXECUTED",
        "checks": checks,
        "successor_plan_sha256": sha(ROOT / cfg["outputs"]["successor_plan"]),
        "minimum_free_memory_bytes": cfg["execution"]["minimum_free_memory_bytes"],
        "reference_graph_reads": 0,
    }
    write_once(ROOT / cfg["outputs"]["readiness_audit"], canonical(audit))
    body = f"""# CausalArena tranche-12 matched-baseline resume readiness\n\nStatus: **{audit['status']}**\n\n- Cached records reused byte-for-byte: 29\n- Missing identities authorized for guarded execution: 19\n- Missing methods: FoundCause and TabCausal only\n- Execution unit: one logical input per Windows Job Object\n- Timeout: {cfg['execution']['per_logical_job_timeout_seconds']} seconds per logical job\n- Job memory cap: {cfg['execution']['job_memory_bytes']} bytes\n- Minimum free-RAM gate: {cfg['execution']['minimum_free_memory_bytes']} bytes\n- Automatic retry: forbidden\n- Reference graph, semantic API and P1V4 Oracle/holdout access: 0\n\nThe five completed FoundCause outputs and all PC/DAGMA outputs remain immutable. A timeout is written as a retained failure record rather than silently retried. Live execution remains resource-gated.\n"""
    write_once(ROOT / cfg["outputs"]["readiness_report"], body.encode("utf-8"))
    return audit


def write_timeout_failure(path: Path, job: dict, seconds: float, message: str) -> None:
    row = {
        "schema_version": "fourgraph.p1_v4_causalarena_matched_baseline_failure.v1",
        "status": "FAILED_RETAINED_IN_DENOMINATOR",
        "method": job["method"],
        "source_identity": job["source_identity"],
        "input_sha256": job["input_sha256"],
        "runtime_seconds": seconds,
        "error_type": "ExternalWatchdogTimeout",
        "error": message,
        "reference_graph_access": 0,
    }
    write_once(path, canonical(row))


def execute(cfg: dict, plan: dict) -> None:
    parent_cfg = yaml.safe_load((ROOT / cfg["parents"]["prediction_config"]).read_text(encoding="utf-8"))
    output_root = ROOT / parent_cfg["inputs"]["predictions_root"]
    conda_exe = os.environ.get("CONDA_EXE") or str(Path(sys.prefix).parents[1] / "Scripts/conda.exe")
    environments = {m: v["environment"] for m, v in parent_cfg["methods"].items()}
    for job in plan["jobs"]:
        output = output_root / job["method"] / f"{job['source_identity']}.json"
        if output.exists():
            continue
        command = [conda_exe, "run", "-n", environments[job["method"]], "python", str(WORKER),
                   "--method", job["method"], "--source-identity", job["source_identity"],
                   "--plan", str(ROOT / cfg["parents"]["plan_v2"]), "--output-root", str(output_root)]
        started = time.perf_counter()
        try:
            result = run_guarded(command,
                                 timeout_seconds=cfg["execution"]["per_logical_job_timeout_seconds"],
                                 job_memory_bytes=cfg["execution"]["job_memory_bytes"],
                                 minimum_free_bytes=cfg["execution"]["minimum_free_memory_bytes"])
            if result.returncode != 0:
                raise RuntimeError(result.stderr.decode(errors="replace")[-2000:])
            if not output.exists():
                raise RuntimeError("guarded worker returned without prediction artifact")
        except TimeoutError as exc:
            write_timeout_failure(output, job, time.perf_counter() - started, str(exc))
        # Resource and launch failures stop the resume. They are not scientific failures.


def final_audit(cfg: dict, plan: dict) -> dict:
    parent_cfg = yaml.safe_load((ROOT / cfg["parents"]["prediction_config"]).read_text(encoding="utf-8"))
    output_root = ROOT / parent_cfg["inputs"]["predictions_root"]
    current = records(output_root)
    parent_plan = json.loads((ROOT / cfg["parents"]["plan_v2"]).read_text(encoding="utf-8"))
    expected = {(j["method"], j["source_identity"]): j for j in parent_plan["jobs"]}
    if set(current) != set(expected):
        raise RuntimeError(f"incomplete predictions: {len(current)}/48")
    statuses = {}
    for key, path in current.items():
        row = json.loads(path.read_text(encoding="utf-8"))
        if row["input_sha256"] != expected[key]["input_sha256"] or row.get("reference_graph_access") != 0:
            raise RuntimeError(f"prediction contract mismatch: {key}")
        status = row.get("status", "VALID")
        statuses[status] = statuses.get(status, 0) + 1
    audit = {
        "schema_version": "fourgraph.p1_v4_causalarena_tranche12_matched_baseline_prediction_audit.v2",
        "status": "PASS_48_OF_48_PREDICTIONS_FROZEN",
        "records": 48,
        "status_counts": statuses,
        "method_counts": {m: sum(k[0] == m for k in current) for m in parent_cfg["methods"]},
        "successor_plan_sha256": sha(ROOT / cfg["outputs"]["successor_plan"]),
        "prediction_hashes": {str(p.relative_to(ROOT)).replace("\\", "/"): sha(p) for p in sorted(current.values())},
        "cached_hashes_preserved": all(sha(current[tuple(k.split("|", 1))]) == digest for k, digest in plan["cached_prediction_hashes"].items()),
        "reference_graph_reads": 0,
        "semantic_api_calls": 0,
        "oracle_holdout_access": 0,
    }
    if not audit["cached_hashes_preserved"]:
        raise RuntimeError("cached prediction drift")
    write_once(ROOT / cfg["outputs"]["execution_audit"], canonical(audit))
    return audit


def report(cfg: dict, audit: dict) -> None:
    body = f"""# CausalArena tranche-12 matched-baseline resume\n\nStatus: **{audit['status']}**\n\nThe interrupted FoundCause batch was resumed as one guarded subprocess per logical input. All scientific parameters and 29 cached predictions were preserved byte-for-byte. A timeout becomes a retained failure row; it is never silently retried.\n\n- Records: {audit['records']}/48\n- Status counts: `{json.dumps(audit['status_counts'], sort_keys=True)}`\n- Method counts: `{json.dumps(audit['method_counts'], sort_keys=True)}`\n- Reference graph reads: 0\n- Semantic API calls: 0\n- Oracle/holdout access: 0\n\nReference scoring remains locked until a separate authorization checkpoint.\n"""
    write_once(ROOT / cfg["outputs"]["report"], body.encode("utf-8"))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("dry-run", "execute", "audit"))
    args = parser.parse_args()
    cfg = load_cfg()
    plan, _ = freeze(cfg)
    freeze_incident(cfg, plan)
    ready = readiness(cfg, plan)
    if args.mode == "dry-run":
        print(json.dumps(ready, sort_keys=True))
        return
    if args.mode == "execute":
        execute(cfg, plan)
    result = final_audit(cfg, plan)
    report(cfg, result)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
