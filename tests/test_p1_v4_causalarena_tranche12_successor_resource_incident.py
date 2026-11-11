import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "data/manifests/p1_v4_causalarena_tranche12_successor_resource_incident_audit.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def test_successor_progress_and_resource_stop_are_exact():
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert audit["status"] == "STOP_RESOURCE_GUARD_DISPOSITION_REQUIRED"
    assert audit["classification"] == "EXPECTED_FAIL_CLOSED_RESOURCE_GUARD"
    assert audit["completeness"] == {
        "completed_normalized": 26,
        "failed_pre_worker_attempts": 1,
        "planned": 2472,
        "untouched": 2445,
    }
    assert audit["completed"]["replacement_completed"] is True
    assert audit["completed"]["graph_status"] == {"INVALID_NO_VOTE": 0, "VALID": 26}
    assert audit["retry"]["performed_for_resource_incident"] == 0


def test_failed_attempt_evidence_and_boundaries_are_frozen():
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    run_id = audit["failed_identity"]["run_id"]
    root = ROOT / "results/raw/p1_v4_causalarena_tranche12"
    assert sha(root / "attempts" / f"{run_id}.json") == audit["failed_identity"]["attempt_sha256"]
    assert sha(root / "errors" / f"{run_id}.json") == audit["failed_identity"]["error_sha256"]
    assert audit["failed_identity"]["worker_started"] is False
    assert all(value == 0 for value in audit["execution_boundary"].values())
    assert audit["resource_summary_completed"]["peak_job_memory_mib"] < 6144
