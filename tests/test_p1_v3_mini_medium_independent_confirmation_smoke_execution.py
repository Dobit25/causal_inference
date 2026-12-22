import hashlib
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_smoke_execution_audit.json"
RAW = ROOT / "results/raw/p1_v3_mini_medium_independent_confirmation_semantic/openai_calls.jsonl"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def smoke_prefix_digest(path: Path, count: int = 12) -> str:
    return hashlib.sha256(b"".join(path.read_bytes().splitlines(keepends=True)[:count])).hexdigest().upper()


def audit() -> dict:
    return json.loads(AUDIT.read_text(encoding="utf-8"))


def test_smoke_completed_exact_authorized_scope_without_retry():
    item = audit()
    assert item["status"] == "PASS_ENGINEERING_SMOKE"
    assert item["execution"]["authorized_logical_calls"] == 12
    assert item["execution"]["terminal_calls"] == 12
    assert item["execution"]["provider_attempts"] == 12
    assert item["execution"]["transport_retries"] == 0
    assert item["execution"]["provider_errors"] == 0


def test_pair_validation_and_reference_agreement_are_recorded():
    item = audit()
    assert item["execution"]["parse_success"] == 12
    assert item["execution"]["fully_valid_responses"] == 11
    assert item["execution"]["pair_level_invalid_responses"] == 1
    assert item["execution"]["pair_records"] == 63
    assert item["execution"]["valid_pairs"] == 62
    assert item["execution"]["production_reference_agreements"] == 63
    assert item["execution"]["validator_status_counts"] == {"INVALID_EVIDENCE_ID": 1, "VALID": 62}


def test_usage_headroom_and_cost_stop_passed():
    item = audit()
    assert item["usage"]["input_tokens"] == 7740
    assert item["usage"]["output_tokens_including_reasoning"] == 7078
    assert item["usage"]["reasoning_tokens"] == 4649
    assert item["usage"]["accounted_cost_usd"] == 0.037656
    assert item["usage"]["accounted_cost_usd"] < item["usage"]["internal_smoke_stop_usd"]
    assert item["output_headroom"]["maximum_observed_output_tokens"] == 974
    assert item["checks"]["output_truncations_zero"] is True


def test_raw_cache_is_hash_pinned_and_no_follow_on_was_run():
    item = audit()
    assert item["hashes"]["raw_cache"] == smoke_prefix_digest(RAW)
    assert item["evidence_boundary"]["remaining_348_calls_executed"] == 0
    assert item["evidence_boundary"]["oracle_scoring_access"] is False
    assert item["evidence_boundary"]["existing_p1_holdout_access"] is False
    assert item["automatic_full_run_authorized"] is False


def test_execution_artifacts_replay_byte_exact_without_api():
    completed = subprocess.run(
        [sys.executable, "scripts/finalize_p1_v3_mini_medium_independent_confirmation_smoke_execution.py", "--check"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
    )
    assert "API calls=0" in completed.stdout
