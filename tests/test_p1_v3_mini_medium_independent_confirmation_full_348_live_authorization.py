import hashlib
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
AUTH = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_full_348_live_authorization.json"
AUDIT = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_full_348_live_authorization_audit.json"
REMAINING = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_full_348_manifest.jsonl"
RAW = ROOT / "results/raw/p1_v3_mini_medium_independent_confirmation_semantic/openai_calls.jsonl"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def test_exact_remaining_scope_is_set_difference():
    inputs = rows(ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_semantic_inputs.jsonl")
    smoke = rows(ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_smoke_manifest.jsonl")
    remaining = rows(REMAINING)
    input_ids = {row["call_id"] for row in inputs}
    smoke_ids = {row["call_id"] for row in smoke}
    remaining_ids = {row["call_id"] for row in remaining}
    assert len(input_ids) == 360
    assert len(smoke_ids) == 12
    assert len(remaining_ids) == 348
    assert remaining_ids == input_ids - smoke_ids
    assert remaining_ids.isdisjoint(smoke_ids)


def test_authorization_pins_attempt_resume_and_budget_guards():
    item = load(AUTH)
    assert item["status"] == "ELIGIBLE_WAITING_FOR_FULL_348_EXECUTION_ORDER"
    assert item["full_348_authorized"] is True
    assert item["execution_started"] is False
    assert item["automatic_execution"] is False
    assert item["authorized_logical_calls"] == 348
    assert len(item["exact_remaining_call_ids"]) == 348
    assert item["new_provider_attempt_ceiling"] == 464
    assert item["maximum_transport_retries_per_call"] == 2
    assert item["semantic_or_schema_retry"] is False
    assert item["resume_policy"]["append_only"] is True
    assert item["resume_policy"]["terminal_call"] == "skip_without_recall"
    assert item["budget"]["cumulative_internal_cost_stop_usd"] == 2.0
    assert item["budget"]["per_next_call_reserve_usd"] == 0.05


def test_hashes_and_evidence_boundaries_are_frozen():
    item = load(AUTH)
    assert item["remaining_manifest_sha256"] == digest(REMAINING)
    assert item["config_sha256"] == digest(ROOT / "configs/p1_v3_mini_medium_independent_confirmation_full_348_live_authorization.yaml")
    assert item["runner_sha256"] == digest(ROOT / "scripts/run_p1_v3_mini_medium_independent_confirmation_full_348.py")
    assert item["oracle_scoring_access"] is False
    assert item["threshold_selection"] is False
    assert item["nano_comparator_authorized"] is False
    assert item["existing_p1_holdout_access"] is False
    assert item["automatic_follow_on"] is False
    audit = load(AUDIT)
    assert audit["evidence_boundary"]["api_calls_in_checkpoint"] == 0
    assert audit["evidence_boundary"]["full_execution_started"] is False


def test_default_runner_is_offline_and_reuses_smoke_cache():
    completed = subprocess.run(
        [sys.executable, "scripts/run_p1_v3_mini_medium_independent_confirmation_full_348.py"],
        cwd=ROOT, text=True, capture_output=True, check=True,
    )
    result = json.loads(completed.stdout)
    assert result["status"] == "PASS_OFFLINE_FULL_348_RUNNER_PREFLIGHT"
    assert result["completed_smoke_reused"] == 12
    assert result["remaining_scope"] == 348
    assert result["completed_remaining"] == 348
    assert result["planned_new_calls"] == 0
    assert result["cached_attempt_records"] == 360
    assert result["api_calls"] == 0


def test_authorization_preserves_the_immutable_smoke_prefix_after_append_only_completion():
    item = load(AUTH)
    prefix = b"".join(RAW.read_bytes().splitlines(keepends=True)[:12])
    assert hashlib.sha256(prefix).hexdigest().upper() == item["smoke_raw_cache_sha256_at_authorization"]
    assert len(rows(RAW)) == 360
