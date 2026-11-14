import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_review_replays_offline_and_stops_at_50():
    subprocess.run([sys.executable, str(ROOT / "scripts/review_p1_v4_causalarena_tranche50_full250_go_no_go.py")], cwd=ROOT, check=True, capture_output=True)
    audit = json.loads((ROOT / "data/manifests/p1_v4_causalarena_tranche50_result_review_full250_go_no_go_audit.json").read_text())
    result = json.loads((ROOT / "data/manifests/p1_v4_causalarena_tranche50_result_review_decision.json").read_text())
    assert audit["status"] == "PASS_STOP_AT_50_FOR_PAPER"
    assert result["decision"] == "STOP_AT_50_FOR_PAPER"
    assert audit["new_fits"] == audit["new_baseline_predictions"] == audit["reference_graph_decodes"] == 0
    assert audit["semantic_api_calls"] == audit["p1v4_holdout_access"] == 0
    assert result["full250_authorized"] is False


def test_registered_workload_and_failures_remain_in_denominator():
    result = json.loads((ROOT / "data/manifests/p1_v4_causalarena_tranche50_result_review_decision.json").read_text())
    failures = result["failure_analysis"]
    assert failures["external_pc_singular_matrix_execution_failures"]["count"] == 3
    assert failures["external_pc_singular_matrix_execution_failures"]["retained_in_denominator"] is True
    assert failures["scene_exclusion_count"] == 0
    projection = result["resource_projection"]["incremental_to_250"]
    assert projection["internal_fits"] == 41200
    assert projection["external_predictions"] == 800


def test_primary_paired_intervals_are_positive():
    result = json.loads((ROOT / "data/manifests/p1_v4_causalarena_tranche50_result_review_decision.json").read_text())
    comparisons = result["paired_comparisons"]
    assert comparisons["Bootstrap-BOSS_vs_FoundCause"]["skeleton"]["f1"]["ci95"][0] > 0
    assert comparisons["Single-BOSS_vs_FoundCause"]["directed"]["f1"]["ci95"][0] > 0
