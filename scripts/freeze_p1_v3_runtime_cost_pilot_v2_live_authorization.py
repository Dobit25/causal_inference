from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import yaml

from fourgraph.graph_contract import canonical_json_bytes, sha256_hex


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_runtime_cost_pilot_v2_live_authorization.yaml"
AUTH = ROOT / "data/manifests/p1_v3_pilot_v2_live_authorization.json"
AUDIT = ROOT / "data/manifests/p1_v3_pilot_v2_live_authorization_audit.json"
REPORT = ROOT / "reports/p1_v3_pilot_v2_live_authorization.md"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def line(value: object) -> bytes:
    return canonical_json_bytes(value) + b"\n"


def parse_utc(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def build() -> tuple[bytes, bytes, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    parent_path = ROOT / cfg["parent"]["preflight_audit"]
    smoke_path = ROOT / cfg["parent"]["smoke_manifest"]
    runner_path = ROOT / cfg["parent"]["runner"]
    rate_path = ROOT / cfg["rate_waiver"]["rate_card"]
    for path, expected in (
        (parent_path, cfg["parent"]["preflight_audit_sha256"]),
        (smoke_path, cfg["parent"]["smoke_manifest_sha256"]),
        (runner_path, cfg["parent"]["runner_sha256"]),
        (rate_path, cfg["rate_waiver"]["rate_card_sha256"]),
    ):
        if not path.is_file() or digest(path) != expected:
            raise RuntimeError(f"authorization dependency hash drift: {path.relative_to(ROOT)}")
    parent = json.loads(parent_path.read_text(encoding="utf-8"))
    if parent["authorization"]["next_action"] != cfg["parent"]["required_next_action"]:
        raise RuntimeError("preflight did not authorize live-authorization checkpoint")
    if parent["verdict"]["live_smoke_authorized"] or parent["counts"]["api_calls"] != 0:
        raise RuntimeError("preflight boundary drift")
    smoke = [json.loads(row) for row in smoke_path.read_text(encoding="utf-8").splitlines()]
    if len(smoke) != cfg["scope"]["exact_smoke_calls"] or [row["smoke_order"] for row in smoke] != list(range(1, 13)):
        raise RuntimeError("smoke identity drift")
    attestation = cfg["user_re_attestation"]
    if round(float(attestation["project_spend_limit_usd"])-float(attestation["current_project_spend_usd"]), 2) != float(attestation["calculated_headroom_usd"]):
        raise RuntimeError("headroom arithmetic mismatch")
    if float(attestation["calculated_headroom_usd"]) < float(cfg["scope"]["hard_cost_cap_usd_shared_with_full"]):
        raise RuntimeError("attested headroom below internal cap")
    if parse_utc(attestation["expires_at_utc"]) <= parse_utc(attestation["attested_at_utc"]):
        raise RuntimeError("authorization expiry is invalid")
    waiver = cfg["rate_waiver"]
    if not waiver["user_explicitly_requested_no_reverification"] or waiver["current_network_verification_performed"]:
        raise RuntimeError("rate-waiver record does not match user instruction")
    live = cfg["live_authorization"]
    if not (live["explicit_user_authorization"] and live["live_smoke"]):
        raise RuntimeError("smoke authorization is absent")
    if live["live_full_108"] or live["boss_or_bootstrap_runs"] or live["successor_cohort_generation"] or live["final_holdout_access"]:
        raise RuntimeError("authorization expands beyond 12-call smoke")
    auth_record = {
        **live,
        "authorization_status": "eligible_waiting_for_separate_run_order",
        "attested_at_utc": attestation["attested_at_utc"],
        "expires_at_utc": attestation["expires_at_utc"],
        "project_name": attestation["project_name"],
        "rate_reverification_waived_by_user": True,
        "rate_card_sha256": cfg["rate_waiver"]["rate_card_sha256"],
        "exact_smoke_call_ids": [row["call_id"] for row in smoke],
        "hard_cost_cap_usd": cfg["scope"]["hard_cost_cap_usd_shared_with_full"],
        "maximum_total_provider_attempts": cfg["scope"]["maximum_total_provider_attempts_shared_with_full"],
    }
    auth_bytes = line(auth_record)
    report = f"""# P1-v3 pilot v2 live-authorization checkpoint

The user re-attested that project spend remains USD 5.52 of USD 15.00 (USD 9.48 headroom) and explicitly requested no new official-rate lookup. The checkpoint therefore reuses the previously frozen Nano rate card and records the limitation that actual platform cost could differ if provider pricing changed. The mitigation is a 12-call-only scope, the existing USD 1.50 internal cap and mandatory post-smoke Usage review.

This checkpoint makes exactly 12 frozen smoke calls eligible but does not start them. Full 108 execution, BOSS/bootstrap, successor generation and final holdout remain forbidden. A separate explicit smoke run order is still required, and authorization expires at {attestation['expires_at_utc']} or at project reset, whichever comes first.

No API/model call or token was consumed by this checkpoint.
""".encode("utf-8")
    outputs = ((AUTH, auth_bytes), (REPORT, report))
    audit = {
        "schema_version": "fourgraph.p1_v3_pilot_v2_live_authorization_audit.v1", "task": cfg["task"],
        "status": "smoke_eligible_waiting_for_separate_run_order",
        "dependencies": [
            {"path": path.relative_to(ROOT).as_posix(), "sha256": digest(path)}
            for path in (CONFIG, parent_path, smoke_path, runner_path, rate_path)
        ],
        "implementation": {"path": Path(__file__).relative_to(ROOT).as_posix(), "sha256": digest(Path(__file__))},
        "attestation": attestation, "rate_waiver": waiver,
        "scope": cfg["scope"],
        "outputs": [{"path": path.relative_to(ROOT).as_posix(), "bytes": len(body), "sha256": sha256_hex(body)} for path,body in outputs],
        "evidence_boundary": cfg["evidence_boundary"], "authorization": cfg["authorization_after_freeze"],
        "verdict": {"budget_headroom_gate_passed": True, "rate_reverification_waived_and_disclosed": True,
                    "smoke_execution_eligible": True, "smoke_execution_started": False,
                    "full_108_authorized": False, "successor_generation_authorized": False,
                    "final_holdout_access_authorized": False},
    }
    return auth_bytes, line(audit), report


def main() -> int:
    parser=argparse.ArgumentParser(); parser.add_argument("--check", action="store_true"); args=parser.parse_args()
    built=build(); paths=(AUTH,AUDIT,REPORT)
    if args.check:
        for path,expected in zip(paths,built):
            if not path.exists() or path.read_bytes()!=expected: raise SystemExit(f"Mismatch: {path.relative_to(ROOT)}")
        print("P1-v3 pilot v2 live authorization reproduces byte-for-byte; smoke not started"); return 0
    for path,body in zip(paths,built): path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(body)
    print("P1-v3 pilot v2 12-call smoke is eligible; execution not started"); return 0


if __name__ == "__main__": raise SystemExit(main())
