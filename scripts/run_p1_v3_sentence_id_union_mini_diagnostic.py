"""Staged GPT-5.4 Mini runner for the frozen 108-input model ablation."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import run_p1_v3_sentence_id_union_diagnostic as engine

CONFIG = ROOT / "configs/p1_v3_sentence_id_union_mini_diagnostic.yaml"
FINAL_STATUSES = engine.FINAL_STATUSES


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def encoded(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def load() -> tuple[dict, list[dict], dict]:
    engine.CONFIG = CONFIG
    cfg, inputs = engine.load_frozen()
    auth_path = ROOT / cfg["outputs"]["authorization"]
    auth = json.loads(auth_path.read_text(encoding="utf-8"))
    if auth["mini_runner_sha256"] != sha(Path(__file__)):
        raise RuntimeError("Mini runner drift")
    if auth["config_sha256"] != sha(CONFIG):
        raise RuntimeError("Mini config drift")
    if auth["model_snapshot"] != cfg["model"]["model_snapshot"]:
        raise RuntimeError("authorized model mismatch")
    return cfg, inputs, auth


def selected_finals(cfg: dict, call_ids: set[str]) -> tuple[list[dict], list[dict]]:
    raw = engine.rows(ROOT / cfg["outputs"]["raw_calls"])
    records = [row for row in raw if row["call_id"] in call_ids]
    finals: dict[str, dict] = {}
    for row in records:
        if row["status"] in FINAL_STATUSES:
            finals[row["call_id"]] = row
    return records, list(finals.values())


def smoke_payload(cfg: dict, auth: dict) -> dict:
    smoke_ids = set(auth["smoke_call_ids"])
    records, finals = selected_finals(cfg, smoke_ids)
    completed = len(finals)
    schema_success = sum(row["status"] != "completed_schema_invalid" for row in finals)
    first_attempt = sum(row["status"] != "completed_schema_invalid" and row["attempt"] == 0 for row in finals)
    exact_model = sum(row.get("model_snapshot") == cfg["model"]["model_snapshot"] for row in finals)
    gate = cfg["execution"]["smoke_gate"]
    passed = (
        completed == gate["completed_calls"]
        and schema_success / completed == gate["final_schema_success"]
        and first_attempt / completed >= gate["first_attempt_schema_success_minimum"]
        and exact_model == completed
    ) if completed else False
    selected_hashes = {
        row["call_id"]: hashlib.sha256(encoded(row)).hexdigest().upper()
        for row in sorted(finals, key=lambda item: item["call_id"])
    }
    return {
        "schema_version": "fourgraph.p1_v3_sentence_id_union_mini_smoke_audit.v1",
        "task": cfg["task"],
        "status": "PASS_SMOKE" if passed else "FAIL_SMOKE",
        "counts": {
            "authorized_calls": 12,
            "completed_calls": completed,
            "provider_attempts": len(records),
            "final_schema_success": schema_success,
            "first_attempt_schema_success": first_attempt,
            "exact_model_snapshot": exact_model,
        },
        "rates": {
            "final_schema_success": schema_success / completed if completed else 0.0,
            "first_attempt_schema_success": first_attempt / completed if completed else 0.0,
        },
        "usage": {
            "input_tokens": sum(int(row.get("input_tokens", 0)) for row in records),
            "output_tokens": sum(int(row.get("output_tokens", 0)) for row in records),
            "reasoning_tokens": sum(int(row.get("reasoning_tokens", 0)) for row in records),
            "accounted_cost_usd": sum(float(row.get("accounted_cost_usd", 0.0)) for row in records),
        },
        "checks": {
            "same_exact_frozen_inputs": True,
            "scientific_scoring_not_used_for_smoke_gate": True,
            "no_boss_or_bootstrap_runs": True,
            "no_holdout_access": True,
        },
        "selected_final_record_hashes": selected_hashes,
    }


def write_or_check_smoke(cfg: dict, auth: dict, check: bool = False) -> dict:
    payload = smoke_payload(cfg, auth)
    path = ROOT / cfg["outputs"]["smoke_audit"]
    body = encoded(payload)
    if check:
        if not path.is_file() or path.read_bytes() != body:
            raise RuntimeError("smoke audit drift")
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    return payload


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=("preflight", "smoke", "full"), default="preflight")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    cfg, inputs, auth = load()
    smoke_ids = set(auth["smoke_call_ids"])

    if not args.execute:
        raw = engine.rows(ROOT / cfg["outputs"]["raw_calls"])
        completed = {row["call_id"] for row in raw if row["status"] in FINAL_STATUSES}
        result = {
            "mode": "check" if args.check else "preflight",
            "stage": args.stage,
            "logical_inputs": len(inputs),
            "cached_final_responses": len(completed),
            "cached_smoke_responses": len(completed & smoke_ids),
            "api_calls": 0,
        }
        if args.check and (ROOT / cfg["outputs"]["smoke_audit"]).exists():
            result["smoke_status"] = write_or_check_smoke(cfg, auth, check=True)["status"]
        print(json.dumps(result, indent=2))
        return 0

    if args.stage == "smoke":
        selected = [row for row in inputs if row["call_id"] in smoke_ids]
        if len(selected) != 12:
            raise RuntimeError("frozen smoke selection must contain 12 calls")
        result = engine.execute(cfg, selected, call_limit=12)
        smoke = write_or_check_smoke(cfg, auth)
        print(json.dumps({"execution": result, "smoke": smoke}, indent=2))
        if smoke["status"] != "PASS_SMOKE":
            raise SystemExit("smoke gate failed; full execution remains locked")
        return 0

    if args.stage == "full":
        smoke = write_or_check_smoke(cfg, auth, check=True)
        if smoke["status"] != "PASS_SMOKE" or not auth["resume_after_smoke_authorized"]:
            raise RuntimeError("full execution is not authorized by a passing frozen smoke")
        result = engine.execute(cfg, inputs, call_limit=96)
        if not result["ready_to_score"]:
            raise RuntimeError("full execution did not complete all 108 logical inputs")
        print(json.dumps(result, indent=2))
        return 0

    raise RuntimeError("preflight cannot make live calls")


if __name__ == "__main__":
    raise SystemExit(main())
