import hashlib
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load(name: str) -> dict:
    return json.loads((ROOT / "data/manifests" / name).read_text(encoding="utf-8"))


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def test_fresh_attestation_is_frozen_and_budget_gate_passes():
    item = load("p1_v3_mini_medium_independent_confirmation_fresh_spend_attestation.json")
    assert item["status"] == "FRESH_ATTESTATION_FROZEN"
    assert item["attestation"]["current_project_spend_usd"] == 5.87
    assert item["attestation"]["project_spend_limit_usd"] == 18.0
    assert item["attestation"]["hard_limit_enforced"] is True
    assert item["attestation"]["calculated_headroom_usd"] == 12.13
    assert item["budget_gate"]["passes"] is True
    assert item["evidence_boundary"]["api_calls"] == 0


def test_successor_authorizes_exact_smoke_only():
    item = load("p1_v3_mini_medium_independent_confirmation_smoke_live_authorization.json")
    assert item["status"] == "ELIGIBLE_WAITING_FOR_SMOKE_EXECUTION_ORDER"
    assert item["semantic_smoke_authorized"] is True
    assert item["authorized_logical_calls"] == 12
    assert len(item["smoke_call_ids"]) == len(set(item["smoke_call_ids"])) == 12
    assert item["provider_attempt_ceiling"] == 16
    assert item["remaining_348_calls_authorized"] is False
    assert item["automatic_full_run_authorized"] is False
    assert item["nano_comparator_authorized"] is False
    assert item["oracle_scoring_access"] is False
    assert item["existing_p1_holdout_access"] is False


def test_authorization_pins_runner_config_attestation_and_inputs():
    item = load("p1_v3_mini_medium_independent_confirmation_smoke_live_authorization.json")
    expected = {
        "config_sha256": ROOT / "configs/p1_v3_mini_medium_independent_confirmation_smoke_live_authorization.yaml",
        "runner_sha256": ROOT / "scripts/run_p1_v3_mini_medium_independent_confirmation_smoke.py",
        "fresh_attestation_sha256": ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_fresh_spend_attestation.json",
        "input_manifest_sha256": ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_semantic_inputs.jsonl",
        "smoke_manifest_sha256": ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_smoke_manifest.jsonl",
    }
    for key, path in expected.items():
        assert item[key] == digest(path)


def test_prior_denial_is_preserved():
    item = load("p1_v3_mini_medium_independent_confirmation_semantic_live_authorization.json")
    assert item["status"] == "DENY_PENDING_FRESH_SPEND_AND_LIMIT_ATTESTATION"
    assert item["semantic_smoke_authorized"] is False


def test_default_successor_runner_is_offline_preflight():
    completed = subprocess.run(
        [sys.executable, "scripts/run_p1_v3_mini_medium_independent_confirmation_smoke.py"],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=True,
    )
    result = json.loads(completed.stdout)
    assert result["status"] == "PASS_OFFLINE_RUNNER_PREFLIGHT"
    assert result["smoke_calls"] == 12
    assert result["semantic_smoke_authorized"] is True
    assert result["api_calls"] == 0


def test_freeze_replays_are_byte_exact():
    for script in (
        "scripts/freeze_p1_v3_mini_medium_independent_confirmation_fresh_spend_attestation.py",
        "scripts/freeze_p1_v3_mini_medium_independent_confirmation_smoke_live_authorization.py",
    ):
        subprocess.run([sys.executable, script, "--check"], cwd=ROOT, check=True)
