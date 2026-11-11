import hashlib
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "data/manifests/p1_v4_causalarena_tranche12_execution_plan_v2.json"
READINESS = ROOT / "data/manifests/p1_v4_causalarena_tranche12_successor_readiness_audit.json"
AUTH = ROOT / "data/manifests/p1_v4_causalarena_tranche12_live_authorization_v2.json"
INCIDENT = ROOT / "data/manifests/p1_v4_causalarena_tranche12_execution_incident_audit.json"
FAILED = "83871A0F5781906E28BEFF152DE95BB05DBBDD094FA1475EEEAE72DF48C4732A"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def test_successor_plan_and_authority_are_exact():
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    readiness = json.loads(READINESS.read_text(encoding="utf-8"))
    auth = json.loads(AUTH.read_text(encoding="utf-8"))
    ids = [job["run_id"] for job in plan["jobs"]]
    assert len(ids) == len(set(ids)) == 2472
    assert plan["replacement_run_id"] == auth["replacement_run_id"] == FAILED
    assert auth["authorized_execution_identities"] == ids
    assert auth["replacement_attempts"] == 1
    assert auth["untouched_identities"] == 2471
    assert auth["automatic_retry"] is False
    assert auth["execution_started"] is False
    assert readiness["status"] == "PASS_READY_FOR_SUCCESSOR_EXECUTION"
    assert auth["plan_sha256"] == sha(PLAN)
    assert auth["readiness_audit_sha256"] == sha(READINESS)


def test_incident_evidence_is_unchanged():
    incident = json.loads(INCIDENT.read_text(encoding="utf-8"))
    root = ROOT / "results/raw/p1_v4_causalarena_tranche12"
    mapping = {"attempt": "attempts", "resource": "resources", "error": "errors"}
    for name, directory in mapping.items():
        artifact = root / directory / f"{FAILED}.json"
        assert sha(artifact) == incident["incident_artifacts"][name]["sha256"]
    # The original incident evidence is immutable; a later separately
    # authorized replacement may legitimately add the scientific output.
    assert (root / "normalized" / f"{FAILED}.json").is_file()


def test_successor_runner_check_does_not_execute():
    before = len(list((ROOT / "results/raw/p1_v4_causalarena_tranche12/normalized").glob("*.json"))) if (ROOT / "results/raw/p1_v4_causalarena_tranche12/normalized").exists() else 0
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts/run_p1_v4_causalarena_tranche12_successor.py"), "--check"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    )
    payload = json.loads(result.stdout)
    after = len(list((ROOT / "results/raw/p1_v4_causalarena_tranche12/normalized").glob("*.json"))) if (ROOT / "results/raw/p1_v4_causalarena_tranche12/normalized").exists() else 0
    assert payload["planned_jobs"] == 2472
    assert payload["replacement"] == 1 and payload["untouched"] == 2471
    assert before == after
