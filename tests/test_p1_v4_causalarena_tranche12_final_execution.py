import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "data/manifests/p1_v4_causalarena_tranche12_final_execution_audit.json"


def test_final_execution_is_complete_and_input_only() -> None:
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert audit["status"] == "PASS_COMPLETE_2472_OF_2472"
    assert audit["graph_status_counts"] == {"VALID": 2472}
    assert audit["method_counts"] == {
        "Single-BOSS": 12, "Bootstrap-BOSS": 2400, "PC": 12,
        "MMPC": 12, "FGES": 12, "Constrained-BOSS": 12,
        "Constrained-FGES": 12,
    }
    assert audit["reference_graph_reads"] == 0
    assert audit["semantic_api_calls"] == 0
    assert audit["oracle_holdout_access"] == 0
    assert audit["accuracy_metrics_computed"] is False
    assert audit["expansion_to_250_files_authorized"] is False


def test_final_artifact_sets_are_exact() -> None:
    runtime = ROOT / "results/raw/p1_v4_causalarena_tranche12"
    assert len(list((runtime / "raw").glob("*.json"))) == 2472
    assert len(list((runtime / "normalized").glob("*.json"))) == 2472
    assert len(list((runtime / "aggregates").glob("*.json"))) == 12
    aggregates = [json.loads(path.read_text(encoding="utf-8"))
                  for path in (runtime / "aggregates").glob("*.json")]
    assert all(item["status"] == "VALID_3_OF_5" for item in aggregates)
    assert all(item["majority"] == "3/5" for item in aggregates)
    assert all(len(item["valid_methods"]) == 5 for item in aggregates)
    assert all(not item["invalid_methods"] for item in aggregates)
