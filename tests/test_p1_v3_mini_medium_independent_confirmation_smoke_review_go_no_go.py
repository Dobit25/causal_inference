import hashlib
import json
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DECISION = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_smoke_review_go_no_go.json"
AUDIT = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_smoke_review_go_no_go_audit.json"
RAW = ROOT / "results/raw/p1_v3_mini_medium_independent_confirmation_semantic/openai_calls.jsonl"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_decision_is_go_ready_but_not_authorization():
    item = load(DECISION)
    assert item["decision"] == "GO"
    assert item["status"] == "GO_READY_NOT_AUTHORIZED"
    assert item["scientific_full_run_ready_for_separate_authorization"] is True
    assert item["remaining_348_live_authorized"] is False
    assert item["automatic_execution"] is False
    assert all(item["smoke_gate_checks"].values())
    assert all(item["budget_gate_checks"].values())


def test_budget_projection_preserves_internal_cap():
    budget = load(DECISION)["full_run_budget_projection"]
    assert budget["remaining_logical_calls"] == 348
    assert budget["observed_rate_remaining_projection_usd"] == 1.092024
    assert budget["conservative_remaining_projection_usd"] == 1.370946
    assert budget["remaining_internal_cap_usd"] == 1.962344
    assert budget["conservative_remaining_projection_usd"] < budget["remaining_internal_cap_usd"]


def test_checkpoint_has_zero_live_side_effects_and_preserves_embargo():
    item = load(DECISION)
    boundary = item["evidence_boundary"]
    assert boundary["api_calls_in_checkpoint"] == 0
    assert boundary["new_tokens_in_checkpoint"] == 0
    assert boundary["new_spend_usd"] == 0.0
    assert boundary["remaining_348_calls_executed"] == 0
    assert boundary["oracle_scoring_access"] is False
    assert boundary["threshold_selection"] is False
    assert boundary["existing_p1_holdout_access"] is False


def test_audit_hash_pins_decision_and_original_smoke_prefix():
    audit = load(AUDIT)
    assert audit["status"] == "PASS_OFFLINE_GO_NO_GO_FREEZE"
    assert audit["verdict"]["live_authorization_created"] is False
    assert audit["hashes"]["decision"] == hashlib.sha256(DECISION.read_bytes()).hexdigest().upper()
    prefix = b"".join(RAW.read_bytes().splitlines(keepends=True)[:12])
    raw_dep = next(dep for dep in load(DECISION)["dependencies"] if dep["path"].endswith("openai_calls.jsonl"))
    assert len(prefix) == raw_dep["bytes"]
    assert hashlib.sha256(prefix).hexdigest().upper() == raw_dep["sha256"]
