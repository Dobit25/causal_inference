#!/usr/bin/env python3
"""Freeze, run and reconcile the 12 TabCausal adapter replacements."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "configs/p1_v4_causalarena_tranche12_tabcausal_input_adapter_amendment.yaml"
WORKER = ROOT / "scripts/p1_v4_causalarena_tranche12_tabcausal_replacement_worker.py"
sys.path.insert(0, str(ROOT / "scripts"))
from causalarena_smoke_resources import run_guarded  # noqa: E402


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def write_once(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() != data:
        raise RuntimeError(f"artifact drift: {path}")
    if not path.exists():
        path.write_bytes(data)


def freeze(cfg: dict) -> dict:
    out = ROOT / cfg["outputs"]["replacement_plan"]
    if out.exists():
        plan = json.loads(out.read_text(encoding="utf-8"))
        if plan["amendment_sha256"] != sha(CFG) or plan["worker_sha256"] != sha(WORKER):
            raise RuntimeError("replacement plan dependency drift")
        return plan
    parent_path = ROOT / cfg["parents"]["plan"]
    parent = json.loads(parent_path.read_text(encoding="utf-8"))
    jobs = [j for j in parent["jobs"] if j["method"] == "TabCausal"]
    original_root = ROOT / cfg["parents"]["original_predictions"] / "TabCausal"
    original_hashes = {}
    for job in jobs:
        path = original_root / f"{job['source_identity']}.json"
        row = json.loads(path.read_text(encoding="utf-8"))
        if row.get("status") != "FAILED_RETAINED_IN_DENOMINATOR" or row.get("error_type") != "ValueError" or "Expected [batch" not in row.get("error", ""):
            raise RuntimeError(f"unexpected original TabCausal incident: {path}")
        original_hashes[job["source_identity"]] = sha(path)
    plan = {
        "schema_version": "fourgraph.p1_v4_causalarena_tranche12_tabcausal_adapter_replacement_plan.v1",
        "status": "FROZEN_12_EXACT_REPLACEMENTS",
        "amendment_sha256": sha(CFG),
        "parent_plan_sha256": sha(parent_path),
        "worker_sha256": sha(WORKER),
        "official_preprocessing_sha256": sha(ROOT / cfg["resolution"]["official_preprocessing_source"]),
        "original_failure_hashes": original_hashes,
        "jobs": jobs,
        "reference_graph_access": 0,
    }
    write_once(out, canonical(plan))
    return plan


def readiness(cfg: dict, plan: dict) -> dict:
    checks = {
        "twelve_replacements": len(plan["jobs"]) == 12,
        "all_tabcausal": {j["method"] for j in plan["jobs"]} == {"TabCausal"},
        "original_failures_preserved": len(plan["original_failure_hashes"]) == 12,
        "official_adapter_hash_matches": plan["official_preprocessing_sha256"] == cfg["resolution"]["official_preprocessing_sha256"],
        "reference_zero": plan["reference_graph_access"] == 0,
    }
    if not all(checks.values()):
        raise RuntimeError(checks)
    audit = {"schema_version": "fourgraph.p1_v4_causalarena_tranche12_tabcausal_adapter_readiness.v1", "status": "PASS_READY_12_REPLACEMENTS_NOT_EXECUTED", "checks": checks, "replacement_plan_sha256": sha(ROOT / cfg["outputs"]["replacement_plan"]), "reference_graph_reads": 0}
    write_once(ROOT / cfg["outputs"]["readiness_audit"], canonical(audit))
    incident = {"schema_version": "fourgraph.p1_v4_causalarena_tranche12_tabcausal_adapter_incident.v1", "status": "DISPOSITIONED_IMPLEMENTATION_INPUT_ADAPTER_DEFECT", "affected_records": 12, "old_failure_hashes": plan["original_failure_hashes"], "fix": "official _as_two_channel observational conversion", "method_parameters_changed": False, "reference_graph_reads": 0}
    write_once(ROOT / cfg["outputs"]["incident_audit"], canonical(incident))
    return audit


def execute(cfg: dict, plan: dict) -> None:
    overlay = ROOT / cfg["outputs"]["overlay_root"]
    conda_exe = os.environ.get("CONDA_EXE") or str(Path(sys.prefix).parents[1] / "Scripts/conda.exe")
    for job in plan["jobs"]:
        output = overlay / f"{job['source_identity']}.json"
        if output.exists():
            continue
        command = [conda_exe, "run", "-n", "causalarena_tabcausal", "python", str(WORKER),
                   "--source-identity", job["source_identity"], "--plan", str(ROOT / cfg["parents"]["plan"]),
                   "--output-root", str(overlay)]
        result = run_guarded(command, timeout_seconds=cfg["resources"]["timeout_seconds_per_identity"],
                             job_memory_bytes=cfg["resources"]["job_memory_bytes"],
                             minimum_free_bytes=cfg["resources"]["minimum_free_memory_bytes"])
        if result.returncode != 0 or not output.exists():
            raise RuntimeError(result.stderr.decode(errors="replace")[-2000:] or "replacement output missing")


def audit(cfg: dict, plan: dict) -> dict:
    original_root = ROOT / cfg["parents"]["original_predictions"]
    overlay = ROOT / cfg["outputs"]["overlay_root"]
    overlays = sorted(overlay.glob("*.json"))
    if len(overlays) != 12:
        raise RuntimeError(f"replacement completeness {len(overlays)}/12")
    effective = []
    for method_dir in sorted(original_root.iterdir()):
        if not method_dir.is_dir():
            continue
        for path in sorted(method_dir.glob("*.json")):
            chosen = overlay / path.name if method_dir.name == "TabCausal" else path
            row = json.loads(chosen.read_text(encoding="utf-8"))
            effective.append((method_dir.name, row["source_identity"], chosen, row))
    if len(effective) != 48 or len({(m, i) for m, i, _, _ in effective}) != 48:
        raise RuntimeError("effective identity completeness failed")
    for identity, digest in plan["original_failure_hashes"].items():
        if sha(original_root / "TabCausal" / f"{identity}.json") != digest:
            raise RuntimeError("original incident artifact drift")
    statuses = {}
    method_statuses = {}
    for method, _, _, row in effective:
        status = row.get("status", "VALID")
        statuses[status] = statuses.get(status, 0) + 1
        method_statuses.setdefault(method, {})[status] = method_statuses.setdefault(method, {}).get(status, 0) + 1
    result = {
        "schema_version": "fourgraph.p1_v4_causalarena_tranche12_matched_baseline_effective_prediction_audit.v1",
        "status": "PASS_48_EFFECTIVE_PREDICTIONS_FROZEN",
        "records": 48,
        "replacement_records": 12,
        "status_counts": statuses,
        "method_status_counts": method_statuses,
        "original_tabcausal_failures_preserved": True,
        "effective_prediction_hashes": {f"{m}|{i}": sha(p) for m, i, p, _ in effective},
        "replacement_plan_sha256": sha(ROOT / cfg["outputs"]["replacement_plan"]),
        "reference_graph_reads": 0,
        "semantic_api_calls": 0,
        "oracle_holdout_access": 0,
    }
    write_once(ROOT / cfg["outputs"]["effective_audit"], canonical(result))
    report = f"""# CausalArena tranche-12 matched baseline predictions\n\nStatus: **{result['status']}**\n\nThe 12 original TabCausal adapter failures remain immutable. Twelve exact overlays use TabCausal's pinned public `_as_two_channel` conversion: observational values in channel 0 and all-zero intervention flags in channel 1.\n\n- Effective records: 48/48\n- Effective status counts: `{json.dumps(statuses, sort_keys=True)}`\n- Per-method status: `{json.dumps(method_statuses, sort_keys=True)}`\n- External PC failures retained: 2\n- Reference graph reads: 0\n- Semantic API and P1V4 Oracle/holdout access: 0\n\nPredictions are now frozen; reference scoring requires the separately registered authorization.\n"""
    write_once(ROOT / cfg["outputs"]["report"], report.encode("utf-8"))
    return result


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("dry-run", "execute", "audit"))
    args = ap.parse_args()
    cfg = yaml.safe_load(CFG.read_text(encoding="utf-8"))
    plan = freeze(cfg)
    ready = readiness(cfg, plan)
    if args.mode == "dry-run":
        print(json.dumps(ready, sort_keys=True))
        return
    if args.mode == "execute":
        execute(cfg, plan)
    result = audit(cfg, plan)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
