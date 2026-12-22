from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_runtime_cost_pilot_v2_full_108_authorization.yaml"
AUTH = ROOT / "data/manifests/p1_v3_pilot_v2_full_108_authorization.json"
AUDIT = ROOT / "data/manifests/p1_v3_pilot_v2_full_108_authorization_audit.json"
REPORT = ROOT / "reports/p1_v3_pilot_v2_full_108_authorization.md"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def encoded(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def build() -> tuple[bytes, bytes, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    parent = cfg["parent"]
    for path_key, hash_key in (
        ("preflight_audit", "preflight_audit_sha256"),
        ("smoke_execution_audit", "smoke_execution_audit_sha256"),
        ("smoke_scores", "smoke_scores_sha256"),
        ("smoke_raw_cache", "smoke_raw_cache_sha256"),
        ("runner", "runner_sha256"),
    ):
        path = ROOT / parent[path_key]
        if sha256(path) != parent[hash_key]:
            raise RuntimeError(f"dependency hash drift: {parent[path_key]}")
    rate_path = ROOT / cfg["budget"]["rate_card"]
    if sha256(rate_path) != cfg["budget"]["rate_card_sha256"]:
        raise RuntimeError("rate-card hash drift")

    smoke_audit = json.loads((ROOT / parent["smoke_execution_audit"]).read_text(encoding="utf-8"))
    raw = read_jsonl(ROOT / parent["smoke_raw_cache"])
    scores = read_jsonl(ROOT / parent["smoke_scores"])
    if smoke_audit["status"] != "PASS" or not smoke_audit["all_smoke_gates_pass"]:
        raise RuntimeError("smoke did not pass all frozen gates")
    if len(raw) != 12 or len(scores) != 12:
        raise RuntimeError("exactly 12 frozen smoke cache entries are required")
    if [row["call_id"] for row in raw] != [row["call_id"] for row in scores]:
        raise RuntimeError("raw cache and smoke scores differ")
    if any(row["status"] != "completed" or int(row["attempt"]) != 0 for row in raw):
        raise RuntimeError("smoke cache contains a failed or retried item")

    scope = cfg["cache_and_scope"]
    if scope["frozen_logical_inputs"] - scope["completed_cached_calls"] != scope["maximum_new_logical_calls"]:
        raise RuntimeError("new logical-call arithmetic mismatch")
    cached_cost = sum(float(row["accounted_cost_usd"]) for row in raw)
    if abs(cached_cost - float(scope["cached_cost_usd"])) > 1e-12:
        raise RuntimeError("cached cost mismatch")
    budget = cfg["budget"]
    if abs(float(budget["hard_cost_cap_usd_shared_with_smoke"]) - cached_cost - float(budget["remaining_internal_cap_usd"])) > 1e-12:
        raise RuntimeError("remaining internal cap arithmetic mismatch")
    if float(budget["conservative_headroom_after_smoke_usd"]) < float(budget["remaining_internal_cap_usd"]):
        raise RuntimeError("conservative headroom is below remaining internal cap")
    if scope["call_limit_argument"] is not None or scope["full_execution_mode"] != "full":
        raise RuntimeError("full run must rely on cache skipping over all 108 logical targets")

    live = cfg["live_authorization"]
    if not live["explicit_user_authorization"] or not live["live_full_108"]:
        raise RuntimeError("full live authorization is absent")
    if live["automatic_execution"] or live["execution_started"]:
        raise RuntimeError("checkpoint must not start execution")
    if any(live[key] for key in ("boss_or_bootstrap_runs", "successor_cohort_generation", "final_holdout_access")):
        raise RuntimeError("authorization expands outside the semantic pilot")
    datetime.fromisoformat(cfg["user_authorization"]["authorized_at_utc"].replace("Z", "+00:00"))
    datetime.fromisoformat(cfg["user_authorization"]["expires_at_utc"].replace("Z", "+00:00"))

    auth = {
        **live,
        "authorization_status": "eligible_waiting_for_separate_full_run_order",
        "authorized_at_utc": cfg["user_authorization"]["authorized_at_utc"],
        "expires_at_utc": cfg["user_authorization"]["expires_at_utc"],
        "frozen_logical_inputs": 108,
        "completed_cached_calls": 12,
        "maximum_new_logical_calls": 96,
        "smoke_raw_cache_sha256": parent["smoke_raw_cache_sha256"],
        "cached_cost_usd": cached_cost,
        "remaining_internal_cap_usd": budget["remaining_internal_cap_usd"],
        "maximum_total_provider_attempts_including_cache": scope["maximum_total_provider_attempts_including_cache"],
        "separate_full_execution_order_required": True,
    }
    audit = {
        "schema_version": "fourgraph.p1_v3_pilot_v2_full_108_authorization_audit.v1",
        "task": cfg["task"],
        "status": "full_108_eligible_waiting_for_separate_run_order",
        "authorization": {
            "frozen_logical_inputs": 108,
            "cached_completed_calls": 12,
            "maximum_new_logical_calls": 96,
            "full_execution_started": False,
            "automatic_execution": False,
            "next_action": cfg["authorization_after_freeze"]["next_action"],
        },
        "cache": {
            "raw_cache_sha256": parent["smoke_raw_cache_sha256"],
            "completed_entries": len(raw),
            "strict_first_attempt_entries": sum(row["status"] == "completed" and int(row["attempt"]) == 0 for row in raw),
            "reused_not_recalled": True,
        },
        "budget": {
            "previously_attested_headroom_usd": budget["previously_attested_project_headroom_usd"],
            "smoke_cost_usd": cached_cost,
            "conservative_headroom_after_smoke_usd": budget["conservative_headroom_after_smoke_usd"],
            "shared_hard_cap_usd": budget["hard_cost_cap_usd_shared_with_smoke"],
            "remaining_internal_cap_usd": budget["remaining_internal_cap_usd"],
            "platform_hard_limit_enforced": budget["platform_hard_limit_enforced"],
            "limitation": budget["limitation"],
        },
        "dependencies": [
            {"path": str(CONFIG.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(CONFIG)},
            *({"path": parent[path_key], "sha256": parent[hash_key]} for path_key, hash_key in (
                ("preflight_audit", "preflight_audit_sha256"),
                ("smoke_execution_audit", "smoke_execution_audit_sha256"),
                ("smoke_scores", "smoke_scores_sha256"),
                ("smoke_raw_cache", "smoke_raw_cache_sha256"),
                ("runner", "runner_sha256"),
            )),
        ],
        "evidence_boundary": cfg["evidence_boundary"],
        "verdict": {
            "full_108_execution_eligible": True,
            "maximum_new_logical_calls": 96,
            "automatic_execution_authorized": False,
            "boss_or_bootstrap_authorized": False,
            "successor_generation_authorized": False,
            "final_holdout_access_authorized": False,
        },
    }
    report = f"""# P1-v3 pilot v2 full-108 authorization checkpoint

The 12 frozen smoke responses passed every gate and are pinned by raw-cache hash `{parent['smoke_raw_cache_sha256']}`. The full runner must iterate all 108 frozen logical inputs, reuse those 12 responses and make at most 96 new logical calls.

The smoke consumed USD {cached_cost:.7f}; USD {budget['remaining_internal_cap_usd']:.7f} remains under the shared USD 1.50 internal cap. The prior project headroom minus recorded smoke cost is conservatively USD {budget['conservative_headroom_after_smoke_usd']:.7f}. This does not observe unrelated concurrent project spend, so pre-call reservation and the post-run Usage review remain mandatory.

This checkpoint makes the full-108 semantic pilot eligible but does not start it. A separate execution order remains required. BOSS/bootstrap, successor cohorts, historical cohorts and final holdout remain forbidden.
""".encode("utf-8")
    return encoded(auth), encoded(audit), report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generated = dict(zip((AUTH, AUDIT, REPORT), build()))
    if args.check:
        for path, content in generated.items():
            if path.read_bytes() != content:
                raise SystemExit(f"artifact does not reproduce byte-for-byte: {path.relative_to(ROOT)}")
        print("P1-v3 pilot v2 full-108 authorization reproduces byte-for-byte; execution not started")
        return 0
    for path, content in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    print("P1-v3 pilot v2 full-108 is eligible; at most 96 new logical calls; execution not started")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
