from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import run_p1_v3_runtime_cost_pilot_v3 as runner


CONFIG = ROOT / "configs/p1_v3_runtime_cost_pilot_v3_live_authorization.yaml"
AUTH = ROOT / "data/manifests/p1_v3_pilot_v3_live_authorization.json"
AUDIT = ROOT / "data/manifests/p1_v3_pilot_v3_live_authorization_audit.json"
REPORT = ROOT / "reports/p1_v3_pilot_v3_live_authorization.md"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def encoded(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def build() -> dict[Path, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    parent = cfg["parent"]
    for path_key, hash_key in (
        ("successor_config", "successor_config_sha256"),
        ("successor_protocol_freeze", "successor_protocol_freeze_sha256"),
        ("successor_protocol_audit", "successor_protocol_audit_sha256"),
        ("v2_raw_cache", "v2_raw_cache_sha256"),
        ("runner", "runner_sha256"),
    ):
        path = ROOT / parent[path_key]
        if not path.is_file() or sha256(path) != parent[hash_key]:
            raise RuntimeError(f"dependency hash drift: {parent[path_key]}")
    rate = ROOT / cfg["budget"]["rate_card"]
    if sha256(rate) != cfg["budget"]["rate_card_sha256"]:
        raise RuntimeError("rate-card hash drift")

    successor_config, _, inputs, parent_raw = runner.validate_successor(ROOT / parent["successor_config"])
    successor_raw = ROOT / successor_config["artifacts"]["successor_raw_calls"]
    if jsonl(successor_raw):
        raise RuntimeError("successor cache must be empty at authorization checkpoint")
    scope = cfg["scope"]
    if (len(inputs), len(parent_raw), len(inputs) - len(parent_raw)) != (
        scope["frozen_logical_inputs"], scope["parent_processed_responses"], scope["maximum_new_logical_calls"]
    ):
        raise RuntimeError("authorization scope arithmetic mismatch")
    if scope["parent_provider_attempts"] + scope["remaining_provider_attempt_capacity"] != scope["maximum_total_provider_attempts_including_parent"]:
        raise RuntimeError("provider-attempt arithmetic mismatch")
    budget = cfg["budget"]
    if abs(float(budget["original_attested_project_headroom_usd"]) - float(budget["cumulative_v2_cost_usd"]) - float(budget["conservative_headroom_after_v2_usd"])) > 1e-12:
        raise RuntimeError("project-headroom arithmetic mismatch")
    if abs(float(budget["shared_hard_cost_cap_usd"]) - float(budget["cumulative_v2_cost_usd"]) - float(budget["remaining_internal_cap_usd"])) > 1e-12:
        raise RuntimeError("internal-cap arithmetic mismatch")
    if float(budget["conservative_headroom_after_v2_usd"]) < float(budget["remaining_internal_cap_usd"]):
        raise RuntimeError("conservative project headroom is below internal remaining cap")
    datetime.fromisoformat(cfg["user_authorization"]["authorized_at_utc"].replace("Z", "+00:00"))
    datetime.fromisoformat(cfg["user_authorization"]["expires_at_utc"].replace("Z", "+00:00"))

    live = cfg["live_authorization"]
    if not live["explicit_user_authorization"] or not live["live_remaining_88"]:
        raise RuntimeError("remaining-88 authorization is absent")
    if live["automatic_execution"] or live["execution_started"]:
        raise RuntimeError("checkpoint must not start execution")
    if any(live[key] for key in ("boss_or_bootstrap_runs", "successor_cohort_generation", "final_holdout_access")):
        raise RuntimeError("authorization expands outside the semantic pilot")

    auth = {
        **live,
        "authorization_status": "eligible_waiting_for_separate_remaining_88_run_order",
        "authorized_at_utc": cfg["user_authorization"]["authorized_at_utc"],
        "expires_at_utc": cfg["user_authorization"]["expires_at_utc"],
        "frozen_logical_inputs": 108,
        "parent_processed_responses": 20,
        "parent_valid_responses": 19,
        "parent_invalid_responses": 1,
        "maximum_new_logical_calls": 88,
        "maximum_total_provider_attempts_including_parent": 120,
        "remaining_internal_cap_usd": budget["remaining_internal_cap_usd"],
        "separate_execution_order_required": True,
    }
    audit = {
        "schema_version": "fourgraph.p1_v3_runtime_cost_pilot_v3_live_authorization_audit.v1",
        "task": cfg["task"],
        "status": "remaining_88_eligible_waiting_for_separate_run_order",
        "authorization": {
            "frozen_logical_inputs": 108, "parent_processed_responses": 20,
            "parent_valid_responses": 19, "parent_invalid_responses": 1,
            "maximum_new_logical_calls": 88, "execution_started": False,
            "automatic_execution": False, "next_action": cfg["authorization_after_freeze"]["next_action"],
        },
        "policy": {
            "completed_semantic_failure": "INVALID_and_continue",
            "retry_or_repair_INVALID": False,
            "use_INVALID_directions": False,
            "parent_INVALID_recalled": False,
        },
        "budget": {
            "original_attested_headroom_usd": budget["original_attested_project_headroom_usd"],
            "cumulative_v2_cost_usd": budget["cumulative_v2_cost_usd"],
            "conservative_headroom_after_v2_usd": budget["conservative_headroom_after_v2_usd"],
            "shared_hard_cap_usd": budget["shared_hard_cost_cap_usd"],
            "remaining_internal_cap_usd": budget["remaining_internal_cap_usd"],
            "limitation": budget["limitation"],
        },
        "dependencies": [
            {"path": str(CONFIG.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(CONFIG)},
            *({"path": parent[path_key], "sha256": parent[hash_key]} for path_key, hash_key in (
                ("successor_config", "successor_config_sha256"),
                ("successor_protocol_freeze", "successor_protocol_freeze_sha256"),
                ("successor_protocol_audit", "successor_protocol_audit_sha256"),
                ("v2_raw_cache", "v2_raw_cache_sha256"),
                ("runner", "runner_sha256"),
            )),
        ],
        "evidence_boundary": cfg["evidence_boundary"],
        "verdict": {
            "remaining_88_execution_eligible": True,
            "automatic_execution_authorized": False,
            "boss_or_bootstrap_authorized": False,
            "successor_generation_authorized": False,
            "final_holdout_access_authorized": False,
        },
    }
    report = f"""# P1-v3 pilot v3 live-authorization checkpoint

The successor may process exactly the 88 frozen inputs that have never been called. It must reuse the 20 parent observations unchanged: 19 VALID and one INVALID. The INVALID response is not repaired, retried or used for direction evidence.

The v2 lineage has consumed USD {budget['cumulative_v2_cost_usd']:.8f}; USD {budget['remaining_internal_cap_usd']:.8f} remains under the shared USD 1.50 cap. Conservative project headroom is USD {budget['conservative_headroom_after_v2_usd']:.8f}. This does not observe unrelated concurrent spend, so per-call reservation and post-execution Usage review remain mandatory.

This checkpoint makes the remaining-88 execution eligible but does not start it. A separate run order remains required. BOSS/bootstrap, successor cohorts, historical cohorts and final holdout remain forbidden.
""".encode("utf-8")
    artifacts = successor_config["artifacts"]
    return {AUTH: encoded(auth), AUDIT: encoded(audit), REPORT: report}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generated = build()
    if args.check:
        for path, content in generated.items():
            if path.read_bytes() != content:
                raise SystemExit(f"artifact does not reproduce byte-for-byte: {path.relative_to(ROOT)}")
        print("P1-v3 pilot v3 live authorization reproduces byte-for-byte; execution not started")
        return 0
    for path, content in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    print("P1-v3 pilot v3 remaining 88 inputs are eligible; execution not started")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
