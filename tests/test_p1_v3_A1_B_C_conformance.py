import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "data/manifests/p1_v3_A1_B_C_conformance_audit.json"
CASES = ROOT / "data/manifests/p1_v3_A1_B_C_conformance.jsonl"
INVALID = ROOT / "data/manifests/p1_v3_A1_B_C_invalid.jsonl"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_A1_B_C_audit_passes_all_registered_gates():
    audit = load_json(AUDIT)
    assert audit["status"] == "PASS_OFFLINE"
    assert audit["gates"] == {
        "A1_B_single_parent_identity": 30,
        "common_B_C_cache_identity": 420,
        "comparison_isolation_passes": 30,
        "coverage_denominator_checks": 450,
        "invalid_mutations_rejected": 36,
        "production_reference_A1_agreement": 30,
        "production_reference_B_agreement": 30,
        "production_reference_C_agreement": 420,
        "production_reference_union_agreement": 30,
    }
    assert audit["verdict"]["paired_comparison_isolation_ready"] is True
    assert audit["verdict"]["synthetic_conformance_passed"] is True


def test_A1_B_C_evidence_boundary_remains_strictly_offline():
    boundary = load_json(AUDIT)["evidence_boundary"]
    assert boundary == {
        "bootstrap_boss_executions": 0,
        "cohort_scenes_generated": 0,
        "final_holdout_accessed": False,
        "historical_results_modified": False,
        "observations_loaded": False,
        "semantic_api_calls": 0,
        "single_boss_executions": 0,
        "synthetic_graphs_and_votes_only": True,
    }
    authorization = load_json(AUDIT)["authorization"]
    assert authorization["next_action"] == "P1_V3_COHORT_GENERATOR_AND_EXACT_SPLIT_FREEZE_OFFLINE"
    assert not any(value for key, value in authorization.items() if key.endswith("_authorized"))


def test_each_case_preserves_the_controlled_comparisons():
    rows = load_jsonl(CASES)
    assert len(rows) == 30
    assert {row["node_count"] for row in rows} == {3, 4, 5}
    for row in rows:
        comparison = row["comparison"]
        assert row["synthetic_only"] is True
        assert row["production_reference_agreement"] is True
        assert len(comparison["branches"]["C"]) == 14
        assert len(comparison["invalid_bootstrap_candidates"]) == 1
        flags = comparison["comparability"]
        assert flags["A1_B_same_single_parent"] is True
        assert flags["B_C_same_semantic_cache"] is True
        assert flags["B_C_only_statistical_parent_differs"] is True
        assert flags["A0_excluded_from_inferential_comparison"] is True
        assert flags["A1_threshold_retuned"] is False
        common = comparison["semantic_cache_sha256"]
        assert comparison["branches"]["B"]["semantic_cache_sha256"] == common
        assert all(branch["semantic_cache_sha256"] == common for branch in comparison["branches"]["C"].values())


def test_three_coverage_denominators_are_bounded():
    for row in load_jsonl(CASES):
        coverage_rows = [
            row["comparison"]["coverage"]["B"],
            *row["comparison"]["coverage"]["C"].values(),
        ]
        for coverage in coverage_rows:
            assert 0.0 <= coverage["method_relative"] <= 1.0
            assert 0.0 <= coverage["common_universe"] <= 1.0
            assert 0.0 <= coverage["intersection"] <= 1.0


def test_all_invalid_contract_mutations_fail_closed():
    rows = load_jsonl(INVALID)
    assert len(rows) == 36
    assert all(row["rejected"] is True and row["error"] for row in rows)
    assert {row["fixture_type"] for row in rows} == {
        "cache_hash_mutation", "missing_cache_record", "wrong_agreement",
        "wrong_publication", "candidate_order", "candidate_node_universe",
    }


def test_A1_B_C_artifacts_replay_byte_for_byte():
    result = subprocess.run(
        [sys.executable, "scripts/build_p1_v3_A1_B_C_conformance.py", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
