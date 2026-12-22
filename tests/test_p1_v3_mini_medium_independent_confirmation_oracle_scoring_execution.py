import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCORES = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_oracle_scores.jsonl"
AUDIT = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_oracle_scoring_audit.json"
FINAL = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_oracle_scoring_execution_finalization.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def test_exact_authorized_candidates_are_scored():
    scores = rows(SCORES)
    assert len(scores) == 153
    assert len({(row["study_id"], row["story_variant"], row["pair_id"]) for row in scores}) == 153
    assert len({row["study_id"] for row in scores}) == 20
    assert Counter(row["story_variant"] for row in scores) == {"full": 99, "partial": 54}
    assert Counter(row["agreement"] for row in scores) == {"VERY_HIGH": 120, "HIGH": 33}


def test_all_frozen_candidates_match_oracle_and_gates_pass():
    audit = load(AUDIT)
    assert audit["status"] == "PASS_CONFIRMATION_GATES"
    assert all(audit["checks"].values())
    assert audit["answered"] == 153
    assert audit["correct"] == 153
    assert audit["precision"] == 1.0
    assert audit["coverage"] == 153 / 357
    assert audit["wilson_one_sided_95_lower"] == 0.9826239747533906
    assert audit["by_story_variant"]["full"] == {"answered": 99, "correct": 99, "precision": 1.0}
    assert audit["by_story_variant"]["partial"] == {"answered": 54, "correct": 54, "precision": 1.0}
    assert audit["by_story_variant"]["ambiguous"] == {"answered": 0, "correct": 0, "precision": None}
    assert Counter(row["oracle_relationship"] for row in rows(SCORES)) == {"MATCH": 153}


def test_oracle_commitments_and_evidence_boundaries_are_recorded():
    audit = load(AUDIT)
    assert audit["oracle_commitments_verified"] == 20
    assert audit["threshold_selection"] is False
    assert audit["api_calls"] == 0
    assert audit["existing_p1_holdout_access"] is False
    final = load(FINAL)
    assert final["evidence_boundary"]["oracle_access"] is True
    assert final["evidence_boundary"]["oracle_access_purpose"] == "authorized_scoring_only"
    assert final["interpretation_guard"]["not_whole_graph_accuracy"] is True
    assert final["interpretation_guard"]["not_external_dataset_generalization"] is True


def test_output_hashes_are_frozen():
    final = load(FINAL)
    assert final["hashes"]["scores"] == hashlib.sha256(SCORES.read_bytes()).hexdigest().upper()
    assert final["hashes"]["scoring_audit"] == hashlib.sha256(AUDIT.read_bytes()).hexdigest().upper()
    assert final["status"] == "PASS_ORACLE_SCORING_EXECUTION_FREEZE"


def test_oracle_scoring_execution_replays_byte_exact_without_api():
    completed = subprocess.run(
        [sys.executable, "scripts/finalize_p1_v3_mini_medium_independent_confirmation_oracle_scoring_execution.py", "--check"],
        cwd=ROOT, text=True, capture_output=True, check=True,
    )
    assert "API calls=0" in completed.stdout
    assert "holdout access=0" in completed.stdout
