import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/freeze_p1_v3_successor_method_development_preflight.py"
MANIFEST = ROOT / "data/manifests/p1_v3_successor_method_development_preflight.json"
AUDIT = ROOT / "data/manifests/p1_v3_successor_method_development_preflight_audit.json"


def run(*args: str) -> None:
    subprocess.run([sys.executable, str(SCRIPT), *args], cwd=ROOT, check=True, capture_output=True, text=True)


def test_preflight_freeze_replays() -> None:
    run("--check")


def test_exact_development_identity_scope() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    ids = manifest["identity_scope"]["study_ids"]
    assert len(ids) == 30
    assert set(ids) == {f"P1V3SD{i:03d}" for i in range(30)}
    assert manifest["identity_scope"]["calibration_or_validation_ids_in_execution_manifest"] == 0
    assert manifest["identity_scope"]["existing_holdout_ids_in_execution_manifest"] == 0


def test_method_contract_and_workload_are_pinned() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    assert manifest["generator"]["family"] == "linear_non_gaussian_acyclic"
    assert manifest["generator"]["observational_sample_size"] == 2000
    assert manifest["statistical_parent"]["bootstrap_boss"]["repetitions_per_scene"] == 200
    assert manifest["statistical_parent"]["bootstrap_boss"]["threshold_candidates"] == 6
    assert manifest["semantic"]["model_snapshot"] == "gpt-5.4-nano-2026-03-17"
    assert manifest["workload"]["expected_semantic_calls"] == 630
    assert manifest["workload"]["bootstrap_boss_fits"] == 6000


def test_ambiguous_and_nonedge_are_explicitly_disabled() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    scope = manifest["semantic_input_scope"]
    assert scope["ambiguous"]["enabled"] is False
    assert scope["nonedge"]["enabled"] is False
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    assert audit["verdict"]["ambiguous_nonedge_development_subset_frozen"] is False


def test_fail_closed_execution_boundary() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    boundary = manifest["execution_boundary"]
    assert boundary["successor_scenes_materialized"] == 0
    assert boundary["bootstrap_boss_fits"] == 0
    assert boundary["semantic_api_calls"] == 0
    assert boundary["calibration_access"] is False
    assert boundary["validation_access"] is False
    assert boundary["final_holdout_access"] is False
