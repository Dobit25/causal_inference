#!/usr/bin/env python3
"""Freeze live authorization for the exact CausalArena tranche-12 plan.

This script verifies and records authority. It never invokes the fit runner.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v4_causalarena_tranche12_live_authorization.yaml"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def canonical(payload: object) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")


def runner_canonical(payload: object) -> bytes:
    """Match the frozen tranche runner's newline-terminated canonical JSON."""
    return canonical(payload) + b"\n"


def main() -> None:
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    checks: dict[str, bool] = {}
    for name, item in {**config["parents"], **config["implementation"]}.items():
        path = ROOT / item["path"]
        checks[f"{name}_exists"] = path.is_file()
        checks[f"{name}_hash"] = path.is_file() and sha(path) == item["sha256"]

    plan_path = ROOT / config["parents"]["execution_plan"]["path"]
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    jobs = plan.get("jobs", [])
    run_ids = [job.get("run_id") for job in jobs]
    source_ids = {job.get("source_identity") for job in jobs}
    observed_counts: dict[str, int] = {}
    for job in jobs:
        observed_counts[job["algorithm"]] = observed_counts.get(job["algorithm"], 0) + 1

    requested = config["authorization"]
    checks.update(
        {
            "explicit_user_authorization": config["explicit_user_authorization"] is True,
            "exact_2472_jobs": len(jobs) == requested["exact_execution_identities"] == 2472,
            "unique_2472_run_ids": len(run_ids) == len(set(run_ids)) == 2472,
            "exact_12_sources": len(source_ids) == requested["exact_files"] == 12,
            "algorithm_counts": observed_counts == requested["jobs_by_algorithm"],
            "runner_readiness_pass": json.loads((ROOT / config["parents"]["runner_readiness_audit"]["path"]).read_text(encoding="utf-8"))["status"] == "PASS_DRY_RUN_STATISTICAL_RUNNER_LIVE_LOCKED",
            "baseline_fixture_pass": json.loads((ROOT / config["parents"]["baseline_fixture_audit"]["path"]).read_text(encoding="utf-8"))["status"] == "PASS",
            "concurrency_one": requested["concurrency"] == 1,
            "no_automatic_retry": requested["automatic_retry"] is False,
            "zero_prior_fits": config["execution_state_at_checkpoint"]["actual_fits"] == 0,
            "zero_reference_reads": config["execution_state_at_checkpoint"]["reference_graph_reads"] == 0,
            "zero_api_calls": config["execution_state_at_checkpoint"]["semantic_api_calls"] == 0,
        }
    )
    passed = all(checks.values())
    authorization = {
        "schema_version": "fourgraph.p1_v4_causalarena_tranche12_live_authorization.v1",
        "checkpoint": config["checkpoint"],
        "status": "AUTHORIZED_P1V4_CAUSALARENA_TRANCHE12_STATISTICAL_EXECUTION" if passed else "FAIL_CLOSED",
        "explicit_user_authorization": config["explicit_user_authorization"],
        "config_sha256": sha(CONFIG),
        "execution_plan_sha256": sha(plan_path),
        "plan_sha256": hashlib.sha256(runner_canonical(plan)).hexdigest().upper(),
        "readiness_audit_sha256": hashlib.sha256(runner_canonical(json.loads((ROOT / config["parents"]["runner_readiness_audit"]["path"]).read_text(encoding="utf-8")))).hexdigest().upper(),
        "maximum_planned_identities": 2472,
        "baseline_fits_authorized": False,
        "semantic_api_calls_authorized": False,
        "reference_graph_access_authorized": False,
        "p1v4_holdout_access_authorized": False,
        "exact_execution_identities": run_ids if passed else [],
        "exact_execution_identities_sha256": hashlib.sha256(canonical(run_ids)).hexdigest().upper(),
        "scope": {
            "files": len(source_ids),
            "jobs": len(jobs),
            "jobs_by_algorithm": observed_counts,
            "concurrency": requested["concurrency"],
            "automatic_retry": requested["automatic_retry"],
        },
        "permitted": config["boundaries"]["permitted"],
        "forbidden": config["boundaries"]["forbidden"],
        "execution_started": False,
        "next_action": "RUN_PINNED_TRANCHE12_AND_STOP_FOR_AUDIT" if passed else "STOP",
    }
    audit = {
        "schema_version": "fourgraph.p1_v4_causalarena_tranche12_live_authorization_audit.v1",
        "checkpoint": config["checkpoint"],
        "status": "PASS" if passed else "FAIL",
        "checks": checks,
        "authorization_sha256": hashlib.sha256(canonical(authorization)).hexdigest().upper(),
        "execution_boundary": {
            "statistical_fits": 0,
            "reference_graph_reads": 0,
            "semantic_api_calls": 0,
            "p1v4_validation_oracle_access": 0,
            "p1v4_holdout_access": 0,
        },
    }
    report = f"""# CausalArena tranche-12 live statistical authorization

Status: **{audit['status']}**. This checkpoint authorizes the exact frozen plan but does not execute it.

- Execution plan: `{authorization['execution_plan_sha256']}`
- Files: **{authorization['scope']['files']}**
- Unique execution identities: **{authorization['scope']['jobs']}**
- Concurrency: **1**
- Automatic retry: **forbidden**
- Fits performed while creating this checkpoint: **0**

Authorized counts: Single-BOSS 12, Bootstrap-BOSS 2,400, PC 12, MMPC 12,
FGES 12, Constrained-BOSS 12 and Constrained-FGES 12.

Reference graph access, accuracy scoring, semantic API calls, P1V4 validation
Oracle/holdout access, external baseline performance execution and expansion to
250 files remain forbidden. The runner must stop and preserve evidence on the
first failure; a replacement attempt requires an amendment.
"""
    outputs = config["outputs"]
    (ROOT / outputs["authorization"]).write_bytes(canonical(authorization))
    (ROOT / outputs["audit"]).write_bytes(canonical(audit))
    (ROOT / outputs["report"]).write_text(report, encoding="utf-8")
    if not passed:
        raise SystemExit("authorization failed closed")


if __name__ == "__main__":
    main()
