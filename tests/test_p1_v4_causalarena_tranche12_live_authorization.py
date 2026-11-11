import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUTH = ROOT / "data/manifests/p1_v4_causalarena_tranche12_live_authorization.json"
AUDIT = ROOT / "data/manifests/p1_v4_causalarena_tranche12_live_authorization_audit.json"


def test_authorization_is_exact_and_not_executed():
    auth = json.loads(AUTH.read_text(encoding="utf-8"))
    assert auth["status"] == "AUTHORIZED_P1V4_CAUSALARENA_TRANCHE12_STATISTICAL_EXECUTION"
    assert auth["scope"]["jobs"] == 2472
    assert len(auth["exact_execution_identities"]) == len(set(auth["exact_execution_identities"])) == 2472
    assert auth["scope"]["concurrency"] == 1
    assert auth["scope"]["automatic_retry"] is False
    assert auth["execution_started"] is False
    assert auth["maximum_planned_identities"] == 2472
    assert auth["baseline_fits_authorized"] is False
    assert auth["reference_graph_access_authorized"] is False


def test_authorization_boundary_remains_zero():
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert audit["status"] == "PASS"
    assert all(audit["checks"].values())
    assert all(value == 0 for value in audit["execution_boundary"].values())


def test_algorithm_counts_are_exact():
    auth = json.loads(AUTH.read_text(encoding="utf-8"))
    assert auth["scope"]["jobs_by_algorithm"] == {
        "Single-BOSS": 12,
        "Bootstrap-BOSS": 2400,
        "PC": 12,
        "MMPC": 12,
        "FGES": 12,
        "Constrained-BOSS": 12,
        "Constrained-FGES": 12,
    }
