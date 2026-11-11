#!/usr/bin/env python3
"""Freeze the one-incident worker-output amendment and successor authority."""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v4_causalarena_tranche12_worker_output_amendment.yaml"
WORKER = ROOT / "scripts/causalarena_tranche12_fit_worker.py"
RUNNER = ROOT / "scripts/run_p1_v4_causalarena_tranche12_successor.py"
FIXTURE_TEST = ROOT / "tests/test_p1_v4_causalarena_tranche12_worker_output_amendment.py"


def file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def canonical(obj: object) -> bytes:
    return (json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def write_once(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_bytes() != payload:
        raise RuntimeError(f"Frozen successor artifact drift: {path}")
    if not path.exists():
        path.write_bytes(payload)


def main() -> None:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    incident_path = ROOT / cfg["parents"]["incident_audit"]["path"]
    cfg["parents"]["incident_audit"]["sha256"] = file_sha(incident_path)
    # This field is resolved into the generated artifacts; the config remains a
    # transparent amendment target rather than being rewritten in place.
    checks = {}
    for name in ("original_plan", "original_authorization"):
        item = cfg["parents"][name]
        checks[f"{name}_hash"] = file_sha(ROOT / item["path"]) == item["sha256"]
    incident = json.loads(incident_path.read_text(encoding="utf-8"))
    checks["incident_classification"] = incident["classification"] == "DETERMINISTIC_IMPLEMENTATION_WIRING_DEFECT"
    run_id = cfg["incident_artifacts"]["run_id"]
    runtime = ROOT / "results/raw/p1_v4_causalarena_tranche12"
    for kind, key in (("attempts", "attempt_sha256"), ("resources", "resource_sha256"), ("errors", "error_sha256")):
        checks[f"incident_{kind}_immutable"] = file_sha(runtime / kind / f"{run_id}.json") == cfg["incident_artifacts"][key]
    checks["worker_fixture_registered"] = FIXTURE_TEST.is_file()

    parent_plan = json.loads((ROOT / cfg["parents"]["original_plan"]["path"]).read_text(encoding="utf-8"))
    jobs = parent_plan["jobs"]
    ids = [job["run_id"] for job in jobs]
    checks["exact_identity_set"] = len(ids) == len(set(ids)) == 2472 and ids[0] == run_id
    checks["replacement_has_no_scientific_output"] = not (runtime / "normalized" / f"{run_id}.json").exists()
    checks["untouched_count"] = sum(not (runtime / "attempts" / f"{identity}.json").exists() for identity in ids[1:]) == 2471
    if not all(checks.values()):
        raise SystemExit(f"amendment checks failed: {checks}")

    plan = copy.deepcopy(parent_plan)
    plan["schema_version"] = "fourgraph.p1_v4_causalarena_tranche12_execution_plan.v2"
    plan["status"] = "FROZEN_SUCCESSOR_REPLACEMENT_PLUS_UNTOUCHED"
    plan["parent_plan_sha256"] = cfg["parents"]["original_plan"]["sha256"]
    plan["incident_audit_sha256"] = file_sha(incident_path)
    plan["dependency_hashes"]["scripts/causalarena_tranche12_fit_worker.py"] = file_sha(WORKER)
    plan["dependency_hashes"]["scripts/run_p1_v4_causalarena_tranche12_successor.py"] = file_sha(RUNNER)
    plan["replacement_run_id"] = run_id
    plan["replacement_attempts_authorized"] = 1
    plan["untouched_identities"] = 2471
    plan_bytes = canonical(plan)

    readiness = {
        "schema_version": "fourgraph.p1_v4_causalarena_tranche12_successor_readiness_audit.v1",
        "checkpoint": cfg["checkpoint"], "status": "PASS_READY_FOR_SUCCESSOR_EXECUTION",
        "checks": checks, "plan_sha256": hashlib.sha256(plan_bytes).hexdigest().upper(),
        "worker_sha256": file_sha(WORKER), "successor_runner_sha256": file_sha(RUNNER),
        "fixture_test_sha256": file_sha(FIXTURE_TEST), "replacement_run_id": run_id,
        "scope": {"replacement_attempts": 1, "untouched_identities": 2471, "total": 2472},
        "execution_boundary": {"new_statistical_fits": 0, "reference_graph_reads": 0,
                               "semantic_api_calls": 0, "oracle_or_holdout_access": 0},
    }
    readiness_bytes = canonical(readiness)
    authorization = {
        "schema_version": "fourgraph.p1_v4_causalarena_tranche12_live_authorization.v2",
        "status": "AUTHORIZED_P1V4_CAUSALARENA_TRANCHE12_SUCCESSOR_EXECUTION",
        "explicit_user_authorization": True,
        "plan_sha256": hashlib.sha256(plan_bytes).hexdigest().upper(),
        "readiness_audit_sha256": hashlib.sha256(readiness_bytes).hexdigest().upper(),
        "replacement_run_id": run_id, "replacement_attempts": 1,
        "untouched_identities": 2471, "maximum_planned_identities": 2472,
        "authorized_execution_identities": ids, "automatic_retry": False,
        "incident_artifacts_immutable": True, "execution_started": False,
        "forbidden": ["reference_graph_access", "accuracy_scoring", "semantic_api",
                      "p1v4_validation_oracle", "p1v4_holdout", "expansion_to_250_files"],
    }
    auth_bytes = canonical(authorization)
    audit = {
        "schema_version": "fourgraph.p1_v4_causalarena_tranche12_live_authorization_v2_audit.v1",
        "status": "PASS", "plan_sha256": hashlib.sha256(plan_bytes).hexdigest().upper(),
        "readiness_sha256": hashlib.sha256(readiness_bytes).hexdigest().upper(),
        "authorization_sha256": hashlib.sha256(auth_bytes).hexdigest().upper(),
        "replacement": 1, "untouched": 2471, "new_fits_during_freeze": 0,
        "incident_preserved": True, "checks": checks,
    }
    report = f"""# CausalArena tranche-12 worker-output amendment

Status: **PASS — successor authorized but not executed**.

The only implementation repair creates the worker output parent directory before
write-once serialization. No algorithm, input, parameter, resource limit or
scientific scoring rule changed. A clean-workspace fixture covers the original
failure mode.

The original incident and its attempt/resource/error files remain immutable.
The successor plan contains the same 2,472 logical run IDs: one explicitly
authorized replacement (`{run_id}`) and 2,471 previously untouched identities.
Replacement attempt artifacts use separate directories and cannot overwrite the
incident evidence. Automatic retry remains forbidden.

No fits, reference reads, API calls, Oracle access or holdout access occurred
while freezing this amendment. The next action is execution with the successor
runner, followed by the registered runtime/RAM/graph-validity audit.
""".encode("utf-8")
    outputs = cfg["outputs"]
    write_once(ROOT / outputs["plan"], plan_bytes)
    write_once(ROOT / outputs["readiness"], readiness_bytes)
    write_once(ROOT / outputs["authorization"], auth_bytes)
    write_once(ROOT / outputs["authorization_audit"], canonical(audit))
    write_once(ROOT / outputs["report"], report)


if __name__ == "__main__":
    main()
