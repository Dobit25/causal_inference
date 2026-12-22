"""Staged GPT-5.4 Mini-medium runner for the frozen 108-input ablation."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fourgraph.runtime_cost_pilot import cost_usd
from fourgraph.semantic_pair_contract_v2 import StablePair
from fourgraph.semantic_sentence_id_contract import validate_response_by_pair

CONFIG = ROOT / "configs/p1_v3_sentence_id_union_mini_medium_diagnostic.yaml"
FINAL_STATUSES = {"completed_valid", "completed_pair_invalid", "completed_schema_invalid"}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def encoded(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def append(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(encoded(row).decode("utf-8"))


def stable_pairs(item: dict) -> tuple[StablePair, ...]:
    return tuple(
        StablePair(row["pair_id"], row["A"], row["B"], row["node_A_id"], row["node_B_id"])
        for row in item["pairs"]
    )


def load_frozen() -> tuple[dict, list[dict], dict]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    out = cfg["outputs"]
    inputs = rows(ROOT / out["input_manifest"])
    preflight = json.loads((ROOT / out["preflight_audit"]).read_text(encoding="utf-8"))
    auth = json.loads((ROOT / out["authorization"]).read_text(encoding="utf-8"))
    if len(inputs) != 108 or preflight["status"] != "PASS_OFFLINE_PREFLIGHT":
        raise RuntimeError("frozen preflight is absent")
    if auth["explicit_user_authorization"] is not True or auth["authorized_logical_calls"] != 108:
        raise RuntimeError("live authorization scope mismatch")
    if preflight["hashes"]["config"] != sha(CONFIG) or preflight["hashes"]["runner"] != sha(Path(__file__)):
        raise RuntimeError("config/runner drift")
    if auth["preflight_audit_sha256"] != sha(ROOT / out["preflight_audit"]):
        raise RuntimeError("preflight hash drift")
    if auth["input_manifest_sha256"] != sha(ROOT / out["input_manifest"]):
        raise RuntimeError("input hash drift")
    if auth["model_snapshot"] != cfg["model"]["model_snapshot"] or auth["reasoning_effort"] != "medium":
        raise RuntimeError("model/reasoning authorization mismatch")
    if auth["boss_or_bootstrap_runs"] or auth["cohort_or_holdout_access"]:
        raise RuntimeError("authorization boundary mismatch")
    for item in inputs:
        if hashlib.sha256(item["prompt"].encode("utf-8")).hexdigest().upper() != item["prompt_sha256"]:
            raise RuntimeError(f"prompt drift: {item['call_id']}")
    return cfg, inputs, auth


def retryable(exc: Exception) -> bool:
    status = getattr(exc, "status_code", None)
    return status == 429 or (isinstance(status, int) and status >= 500) or type(exc).__name__ in {"APIConnectionError", "APITimeoutError"}


def execute(cfg: dict, inputs: list[dict], call_limit: int) -> dict:
    from openai import OpenAI

    load_dotenv(ROOT / ".env", override=True)
    key = os.environ.get(cfg["model"]["credential_env"], "")
    if not key:
        raise RuntimeError("OPENAI_API_KEY missing")
    client = OpenAI(api_key=key, timeout=cfg["model"]["timeout_seconds"], max_retries=0)
    schema = json.loads((ROOT / cfg["contract"]["response_schema"]).read_text(encoding="utf-8"))
    raw_path = ROOT / cfg["outputs"]["raw_calls"]
    cache = rows(raw_path)
    if len({(row["call_id"], row["attempt"]) for row in cache}) != len(cache):
        raise RuntimeError("duplicate raw cache key")
    by_call: dict[str, list[dict]] = {}
    for row in cache:
        by_call.setdefault(row["call_id"], []).append(row)
    rates = cfg["execution"]["rates_usd_per_million"]
    spent = sum(float(row.get("accounted_cost_usd", 0.0)) for row in cache)
    new_calls = 0
    last_request = 0.0

    for item in inputs:
        existing = sorted(by_call.get(item["call_id"], []), key=lambda row: row["attempt"])
        if any(row["status"] in FINAL_STATUSES for row in existing):
            continue
        if new_calls >= call_limit:
            break
        attempt = len(existing)
        while True:
            if len(cache) >= cfg["execution"]["provider_attempt_ceiling"]:
                raise RuntimeError("provider attempt ceiling reached")
            reserve = cost_usd(
                input_tokens=len(item["prompt"].encode("utf-8")),
                cached_input_tokens=0,
                output_tokens=cfg["model"]["max_output_tokens"],
                uncached_input_rate=rates["input"],
                cached_input_rate=rates["cached_input"],
                output_rate=rates["output"],
            )
            if spent + reserve > cfg["execution"]["hard_cost_cap_usd"]:
                raise RuntimeError("hard cost cap reserve exceeded")
            delay = cfg["execution"]["minimum_seconds_between_requests"] - (time.perf_counter() - last_request)
            if delay > 0:
                time.sleep(delay)
            started = time.perf_counter()
            response = None
            try:
                response = client.responses.create(
                    model=cfg["model"]["model_snapshot"],
                    input=item["prompt"],
                    max_output_tokens=cfg["model"]["max_output_tokens"],
                    temperature=cfg["model"]["temperature"],
                    reasoning={"effort": cfg["model"]["reasoning_effort"]},
                    service_tier=cfg["model"]["service_tier"],
                    store=cfg["model"]["store"],
                    text={"format": {"type": "json_schema", "name": "semantic_sentence_id_response_v1", "schema": schema, "strict": True}},
                    metadata={"task": cfg["task"], "call_id": item["call_id"], "attempt": str(attempt)},
                )
                last_request = time.perf_counter()
                if response.status != "completed" or response.model != cfg["model"]["model_snapshot"] or not response.output_text:
                    raise RuntimeError(f"provider completion failure: status={response.status}")
                try:
                    parsed = json.loads(response.output_text)
                    validation = validate_response_by_pair(parsed, stable_pairs(item), item["story"])
                except json.JSONDecodeError:
                    validation = {"response_valid": False, "pairs": []}
                usage = response.usage
                cached = int(usage.input_tokens_details.cached_tokens or 0)
                amount = cost_usd(
                    input_tokens=int(usage.input_tokens),
                    cached_input_tokens=cached,
                    output_tokens=int(usage.output_tokens),
                    uncached_input_rate=rates["input"],
                    cached_input_rate=rates["cached_input"],
                    output_rate=rates["output"],
                )
                spent += amount
                status = "completed_schema_invalid" if not validation["pairs"] else "completed_valid" if validation["response_valid"] else "completed_pair_invalid"
                record = {
                    "schema_version": "fourgraph.p1_v3_sentence_id_mini_medium_raw_call.v1",
                    "call_id": item["call_id"],
                    "attempt": attempt,
                    "status": status,
                    "response_valid": validation["response_valid"],
                    "valid_pair_count": sum(pair.get("pair_valid") is True for pair in validation["pairs"]),
                    "invalid_pair_count": sum(pair.get("pair_valid") is False for pair in validation["pairs"]),
                    "model_snapshot": response.model,
                    "reasoning_effort": cfg["model"]["reasoning_effort"],
                    "max_output_tokens": cfg["model"]["max_output_tokens"],
                    "request_id": getattr(response, "_request_id", None),
                    "input_tokens": int(usage.input_tokens),
                    "cached_input_tokens": cached,
                    "output_tokens": int(usage.output_tokens),
                    "reasoning_tokens": int(usage.output_tokens_details.reasoning_tokens or 0),
                    "latency_ms": round((time.perf_counter() - started) * 1000),
                    "accounted_cost_usd": amount,
                    "raw_text": response.output_text,
                }
                append(raw_path, record)
                cache.append(record)
                by_call.setdefault(item["call_id"], []).append(record)
                new_calls += 1
                break
            except Exception as exc:
                last_request = time.perf_counter()
                can_retry = response is None and retryable(exc) and attempt < cfg["execution"]["transport_retries_per_call"]
                record = {
                    "schema_version": "fourgraph.p1_v3_sentence_id_mini_medium_raw_call.v1",
                    "call_id": item["call_id"],
                    "attempt": attempt,
                    "status": "provider_error",
                    "retryable": can_retry,
                    "error_type": type(exc).__name__,
                    "error_message": str(exc)[:500],
                    "latency_ms": round((time.perf_counter() - started) * 1000),
                    "accounted_cost_usd": 0.0,
                }
                append(raw_path, record)
                cache.append(record)
                by_call.setdefault(item["call_id"], []).append(record)
                if not can_retry:
                    raise
                attempt += 1
                time.sleep(3.34 * attempt)

    finals = {row["call_id"]: row for row in cache if row["status"] in FINAL_STATUSES}
    completed_records = list(finals.values())
    return {
        "logical_inputs": 108,
        "completed": len(finals),
        "new_logical_calls": new_calls,
        "fully_valid_responses": sum(row["status"] == "completed_valid" for row in completed_records),
        "provider_attempts": len(cache),
        "input_tokens": sum(int(row.get("input_tokens", 0)) for row in cache),
        "output_tokens": sum(int(row.get("output_tokens", 0)) for row in cache),
        "reasoning_tokens": sum(int(row.get("reasoning_tokens", 0)) for row in cache),
        "accounted_cost_usd": sum(float(row.get("accounted_cost_usd", 0.0)) for row in cache),
        "ready_to_score": len(finals) == 108,
    }


def smoke_payload(cfg: dict, auth: dict) -> dict:
    smoke_ids = set(auth["smoke_call_ids"])
    raw = [row for row in rows(ROOT / cfg["outputs"]["raw_calls"]) if row["call_id"] in smoke_ids]
    finals = {row["call_id"]: row for row in raw if row["status"] in FINAL_STATUSES}
    completed = list(finals.values())
    schema_ok = sum(row["status"] != "completed_schema_invalid" for row in completed)
    first_ok = sum(row["status"] != "completed_schema_invalid" and row["attempt"] == 0 for row in completed)
    exact_model = sum(row.get("model_snapshot") == cfg["model"]["model_snapshot"] for row in completed)
    incomplete = sum(row["status"] == "provider_error" and "completion failure" in row.get("error_message", "") for row in raw)
    gate = cfg["execution"]["smoke_gate"]
    passed = bool(completed) and len(completed) == gate["completed_calls"] and schema_ok / len(completed) == gate["final_schema_success"] \
        and first_ok / len(completed) >= gate["first_attempt_schema_success_minimum"] and exact_model == len(completed) \
        and incomplete <= gate["incomplete_or_truncated_maximum"]
    return {
        "schema_version": "fourgraph.p1_v3_sentence_id_union_mini_medium_smoke_audit.v1",
        "task": cfg["task"],
        "status": "PASS_SMOKE" if passed else "FAIL_SMOKE",
        "counts": {
            "authorized_calls": 12,
            "completed_calls": len(completed),
            "provider_attempts": len(raw),
            "final_schema_success": schema_ok,
            "first_attempt_schema_success": first_ok,
            "exact_model_snapshot": exact_model,
            "incomplete_or_truncated": incomplete,
        },
        "usage": {
            "input_tokens": sum(int(row.get("input_tokens", 0)) for row in raw),
            "output_tokens": sum(int(row.get("output_tokens", 0)) for row in raw),
            "reasoning_tokens": sum(int(row.get("reasoning_tokens", 0)) for row in raw),
            "maximum_reasoning_tokens_single_call": max((int(row.get("reasoning_tokens", 0)) for row in completed), default=0),
            "maximum_total_output_tokens_single_call": max((int(row.get("output_tokens", 0)) for row in completed), default=0),
            "accounted_cost_usd": sum(float(row.get("accounted_cost_usd", 0.0)) for row in raw),
        },
        "selected_final_record_hashes": {
            call_id: hashlib.sha256(encoded(row)).hexdigest().upper()
            for call_id, row in sorted(finals.items())
        },
        "checks": {
            "same_exact_frozen_inputs": True,
            "scientific_scoring_not_used_for_smoke_gate": True,
            "no_boss_or_bootstrap_runs": True,
            "no_holdout_access": True,
        },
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
    cfg, inputs, auth = load_frozen()
    smoke_ids = set(auth["smoke_call_ids"])
    if not args.execute:
        raw = rows(ROOT / cfg["outputs"]["raw_calls"])
        completed = {row["call_id"] for row in raw if row["status"] in FINAL_STATUSES}
        result = {"mode": "check" if args.check else "preflight", "stage": args.stage, "logical_inputs": 108,
                  "cached_final_responses": len(completed), "cached_smoke_responses": len(completed & smoke_ids), "api_calls": 0}
        if args.check and (ROOT / cfg["outputs"]["smoke_audit"]).exists():
            result["smoke_status"] = write_or_check_smoke(cfg, auth, check=True)["status"]
        print(json.dumps(result, indent=2))
        return 0
    if args.stage == "smoke":
        selected = [row for row in inputs if row["call_id"] in smoke_ids]
        result = execute(cfg, selected, 12)
        smoke = write_or_check_smoke(cfg, auth)
        print(json.dumps({"execution": result, "smoke": smoke}, indent=2))
        if smoke["status"] != "PASS_SMOKE":
            raise SystemExit("smoke gate failed; full execution remains locked")
        return 0
    if args.stage == "full":
        smoke = write_or_check_smoke(cfg, auth, check=True)
        if smoke["status"] != "PASS_SMOKE" or not auth["resume_after_smoke_authorized"]:
            raise RuntimeError("full execution is not authorized")
        result = execute(cfg, inputs, 96)
        if not result["ready_to_score"]:
            raise RuntimeError("full execution did not complete all 108 inputs")
        print(json.dumps(result, indent=2))
        return 0
    raise RuntimeError("preflight cannot make live calls")


if __name__ == "__main__":
    raise SystemExit(main())
