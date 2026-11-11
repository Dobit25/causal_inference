import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "data/manifests/p1_v4_causalarena_tranche12_execution_incident_audit.json"


def test_incident_stopped_at_first_identity():
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert audit["status"] == "STOP_FAIL_CLOSED_IMPLEMENTATION_AMENDMENT_REQUIRED"
    assert audit["classification"] == "DETERMINISTIC_IMPLEMENTATION_WIRING_DEFECT"
    assert audit["completeness"] == {
        "attempted": 1,
        "completed_normalized": 0,
        "errors": 1,
        "planned": 2472,
        "untouched": 2471,
        "worker_outputs": 0,
    }
    assert audit["retry"]["performed"] == 0
    assert audit["retry"]["replacement_authorization_required"] is True


def test_scientific_boundaries_remain_closed():
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert all(value == 0 for value in audit["execution_boundary"].values())
    assert audit["graph_validity"] == {"invalid": 0, "not_assessable": 1, "valid": 0}
    assert audit["resource"]["timed_out"] is False
    assert audit["resource"]["peak_job_memory_mib"] < audit["resource"]["memory_limit_mib"]
