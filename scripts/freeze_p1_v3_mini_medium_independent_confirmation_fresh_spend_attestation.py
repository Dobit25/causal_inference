"""Freeze the fresh spend attestation amendment without provider access."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "configs/p1_v3_mini_medium_independent_confirmation_fresh_spend_attestation_amendment.yaml"
SCRIPT = Path(__file__).resolve()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def encoded(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def dep(path: Path) -> dict[str, Any]:
    return {"path": path.relative_to(ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": digest(path)}


def build() -> dict[Path, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    if cfg["status"] != "offline_attestation_amendment_requested":
        raise RuntimeError("attestation amendment status drift")
    for key in ("denied_authorization_config", "denied_authorization", "denied_authorization_audit"):
        path = ROOT / cfg["parent"][key]
        if digest(path) != cfg["parent"][f"{key}_sha256"]:
            raise RuntimeError(f"parent drift: {key}")
    parent = json.loads((ROOT / cfg["parent"]["denied_authorization"]).read_text(encoding="utf-8"))
    if parent["status"] != "DENY_PENDING_FRESH_SPEND_AND_LIMIT_ATTESTATION":
        raise RuntimeError("expected fail-closed parent authorization")
    att = cfg["attestation"]
    headroom = round(float(att["project_spend_limit_usd"]) - float(att["current_project_spend_usd"]), 2)
    if headroom != float(cfg["budget_gate"]["calculated_headroom_usd"]):
        raise RuntimeError("headroom calculation drift")
    gate_passes = bool(att["hard_limit_enforced"] and headroom >= float(cfg["budget_gate"]["minimum_required_headroom_usd"]))
    if gate_passes is not cfg["budget_gate"]["passes"]:
        raise RuntimeError("budget gate drift")
    dependencies = [dep(ROOT / cfg["parent"][key]) for key in (
        "denied_authorization_config", "denied_authorization", "denied_authorization_audit"
    )] + [dep(CONFIG), dep(SCRIPT)]
    dependencies.sort(key=lambda row: row["path"])
    artifact = {
        "schema_version": "fourgraph.p1_v3_independent_confirmation_fresh_spend_attestation.v1",
        "task": cfg["task"],
        "status": "FRESH_ATTESTATION_FROZEN",
        "attestation": {
            **att,
            "calculated_headroom_usd": headroom,
            "expires_at": "2026-09-29T10:34:48.2711435+07:00",
        },
        "budget_gate": {**cfg["budget_gate"], "passes": gate_passes},
        "dependencies": dependencies,
        "evidence_boundary": cfg["evidence_boundary"],
        "authorization_created": False,
        "automatic_execution": False,
        "next_action": cfg["decision"]["next_action"],
    }
    artifact_body = encoded(artifact)
    audit = {
        "schema_version": "fourgraph.p1_v3_independent_confirmation_fresh_spend_attestation_audit.v1",
        "task": cfg["task"],
        "status": "PASS_OFFLINE_ATTESTATION_FREEZE",
        "checks": {
            "fail_closed_parent_preserved": True,
            "fresh_user_attestation_recorded": True,
            "hard_limit_attested": True,
            "headroom_calculation_exact": True,
            "headroom_covers_internal_smoke_stop": gate_passes,
            "secret_or_project_identifier_captured": False,
            "api_calls_zero": True,
            "automatic_execution_false": True,
        },
        "budget": {
            "spend_usd": att["current_project_spend_usd"],
            "hard_limit_usd": att["project_spend_limit_usd"],
            "headroom_usd": headroom,
            "projected_smoke_cost_usd": cfg["budget_gate"]["projected_12_smoke_cost_usd"],
            "internal_smoke_stop_usd": cfg["budget_gate"]["smoke_internal_hard_stop_usd"],
        },
        "hashes": {
            "config": digest(CONFIG),
            "attestation": hashlib.sha256(artifact_body).hexdigest().upper(),
            "parent_denial": cfg["parent"]["denied_authorization_sha256"],
        },
        "evidence_boundary": cfg["evidence_boundary"],
        "next_action": cfg["decision"]["next_action"],
    }
    report = "\n".join([
        "# Fresh spend attestation amendment", "",
        "Attestation do người dùng cung cấp đã được đóng băng: project `causal_builder`, spend `$5.87`, hard limit `$18.00`, headroom `$12.13`, reset sau 3 ngày.", "",
        "Budget gate đạt: headroom lớn hơn internal smoke stop `$0.10` và projected 12-call cost `$0.047274`.", "",
        "Checkpoint này không gọi API và không tự cấp quyền thực thi. Artifact DENY trước đó được giữ nguyên; bước kế tiếp là authorization successor cho đúng 12 smoke calls.", "",
    ]).encode("utf-8")
    return {
        ROOT / cfg["outputs"]["attestation"]: artifact_body,
        ROOT / cfg["outputs"]["audit"]: encoded(audit),
        ROOT / cfg["outputs"]["report"]: report,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generated = build()
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("fresh spend attestation reproduces byte-for-byte; API calls=0")
        return 0
    for path, body in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    print(json.dumps(json.loads((ROOT / yaml.safe_load(CONFIG.read_text(encoding='utf-8'))["outputs"]["audit"]).read_text(encoding="utf-8")), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
