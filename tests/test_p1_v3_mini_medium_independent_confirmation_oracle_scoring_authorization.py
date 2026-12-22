import hashlib
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUTH = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_oracle_scoring_authorization.json"
AUDIT = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_oracle_scoring_authorization_audit.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_authorization_grants_only_separate_oracle_scoring_execution():
    item = load(AUTH)
    assert item["status"] == "ELIGIBLE_WAITING_FOR_ORACLE_SCORING_EXECUTION_ORDER"
    assert item["oracle_scoring_authorized"] is True
    assert item["automatic_execution"] is False
    assert item["oracle_unsealed"] is False
    assert item["scoring_started"] is False
    assert item["authorized_candidate_count"] == 153
    assert item["total_group_denominator"] == 357
    assert len(item["authorized_automatic_candidate_ids"]) == 153
    assert len(set(item["authorized_automatic_candidate_ids"])) == 153


def test_all_response_freeze_eligibility_checks_passed():
    audit = load(AUDIT)
    assert audit["status"] == "PASS_OFFLINE_ORACLE_SCORING_AUTHORIZATION_FREEZE"
    assert all(audit["checks"].values())
    assert audit["response_freeze_summary"] == {
        "terminal_calls": 360,
        "pair_records": 2142,
        "valid_pairs": 2004,
        "pair_validity": 2004 / 2142,
        "six_vote_groups": 357,
        "automatic_candidates": 153,
        "automatic_coverage": 153 / 357,
        "ambiguous_automatic_candidates": 0,
    }


def test_checkpoint_preserves_oracle_and_holdout_embargoes():
    boundary = load(AUTH)["evidence_boundary"]
    assert boundary["oracle_access_in_checkpoint"] is False
    assert boundary["oracle_edges_materialized_in_checkpoint"] is False
    assert boundary["accuracy_or_precision_computed_in_checkpoint"] is False
    assert boundary["threshold_selection"] is False
    assert boundary["api_calls"] == 0
    assert boundary["existing_p1_holdout_access"] is False
    assert boundary["automatic_follow_on"] is False


def test_default_scorer_mode_is_oracle_blind_preflight():
    completed = subprocess.run(
        [sys.executable, "scripts/run_p1_v3_mini_medium_independent_confirmation_oracle_scoring.py"],
        cwd=ROOT, text=True, capture_output=True, check=True,
    )
    result = json.loads(completed.stdout)
    assert result["status"] == "PASS_OFFLINE_ORACLE_SCORING_PREFLIGHT"
    assert result["groups"] == 357
    assert result["authorized_candidates"] == 153
    assert result["oracle_materialized"] is False
    assert result["oracle_scored"] is False
    assert result["api_calls"] == 0


def test_authorization_artifacts_replay_byte_exact():
    completed = subprocess.run(
        [sys.executable, "scripts/freeze_p1_v3_mini_medium_independent_confirmation_oracle_scoring_authorization.py", "--check"],
        cwd=ROOT, text=True, capture_output=True, check=True,
    )
    assert "Oracle access=0" in completed.stdout
    audit = load(AUDIT)
    assert audit["hashes"]["authorization"] == hashlib.sha256(AUTH.read_bytes()).hexdigest().upper()
