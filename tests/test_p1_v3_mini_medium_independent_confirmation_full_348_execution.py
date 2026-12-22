import hashlib
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_full_348_execution_audit.json"
RAW = ROOT / "results/raw/p1_v3_mini_medium_independent_confirmation_semantic/openai_calls.jsonl"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def audit() -> dict:
    return json.loads(AUDIT.read_text(encoding="utf-8"))


def test_full_execution_completed_exact_scope_without_retry():
    item = audit()
    run = item["execution"]
    assert item["status"] == "PASS_FULL_360_RESPONSE_FREEZE"
    assert run["total_logical_calls"] == 360
    assert run["reused_smoke_calls"] == 12
    assert run["new_calls"] == 348
    assert run["provider_attempts"] == 360
    assert run["transport_retries"] == 0
    assert run["provider_errors"] == 0


def test_pair_validation_and_six_vote_aggregation_are_frozen():
    item = audit()
    run = item["execution"]
    assert run["fully_valid_responses"] == 311
    assert run["pair_level_invalid_responses"] == 49
    assert run["pair_records"] == 2142
    assert run["valid_pairs"] == 2004
    assert run["pair_validity"] == 2004 / 2142
    assert run["validator_status_counts"] == {
        "INVALID_EVIDENCE_ID": 6,
        "INVALID_FALSE_NO_EVIDENCE": 105,
        "INVALID_MAPPING": 27,
        "VALID": 2004,
    }
    assert run["production_reference_pair_agreements"] == 2142
    assert run["production_reference_group_agreements"] == 357


def test_agreement_coverage_is_reported_without_oracle_scoring():
    item = audit()
    run = item["execution"]
    assert run["six_vote_groups"] == 357
    assert run["automatic_candidates"] == 153
    assert run["automatic_candidate_coverage"] == 153 / 357
    assert run["review_candidates"] == 0
    assert item["by_story_variant"]["full"]["automatic_candidates"] == 99
    assert item["by_story_variant"]["partial"]["automatic_candidates"] == 54
    assert item["by_story_variant"]["ambiguous"]["automatic_candidates"] == 0
    assert item["evidence_boundary"]["oracle_scoring_access"] is False
    assert item["evidence_boundary"]["threshold_selection"] is False


def test_usage_cost_and_raw_hash_are_pinned():
    item = audit()
    usage = item["usage"]
    assert usage["input_tokens"] == 237882
    assert usage["output_tokens_including_reasoning"] == 266556
    assert usage["reasoning_tokens"] == 186069
    assert usage["visible_output_tokens_estimate"] == 80487
    assert usage["accounted_cost_usd"] == 1.3779134999999996
    assert usage["accounted_cost_usd"] < usage["cumulative_internal_cost_stop_usd"]
    assert item["hashes"]["raw_cache"] == digest(RAW)
    assert item["output_headroom"]["maximum_observed_output_tokens"] == 2487


def test_full_execution_artifacts_replay_byte_exact_without_api():
    completed = subprocess.run(
        [sys.executable, "scripts/finalize_p1_v3_mini_medium_independent_confirmation_full_348_execution.py", "--check"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
    )
    assert "API calls=0" in completed.stdout
    assert "Oracle access=0" in completed.stdout
