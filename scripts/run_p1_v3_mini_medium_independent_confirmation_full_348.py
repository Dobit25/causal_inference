"""Fail-closed runner for the 348 non-smoke Mini-medium confirmation calls."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml
from dotenv import dotenv_values, load_dotenv


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.graph_contract import canonical_json_bytes  # noqa: E402
from fourgraph.semantic_pair_contract_v2 import StablePair  # noqa: E402
from fourgraph.semantic_sentence_id_contract import validate_response_by_pair  # noqa: E402


CONFIG = ROOT / "configs/p1_v3_mini_medium_independent_confirmation_full_348_live_authorization.yaml"
RUNNER = Path(__file__).resolve()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def rows(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def append(path: Path, row: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("ab") as handle:
        handle.write(canonical_json_bytes(row) + b"\n")


def provider_schema(value: Any) -> Any:
    if isinstance(value, dict):
        result = {key: provider_schema(item) for key, item in value.items() if key != "uniqueItems"}
        if "const" in result and "type" not in result:
            result["type"] = "string" if isinstance(result["const"], str) else "integer"
        return result
    if isinstance(value, list):
        return [provider_schema(item) for item in value]
    return value


def retryable(exc: Exception) -> bool:
    status = getattr(exc, "status_code", None)
    return status == 429 or (isinstance(status, int) and status >= 500) \
        or type(exc).__name__ in {"APIConnectionError", "APITimeoutError"}


def load_and_validate() -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    auth_path = ROOT / cfg["outputs"]["authorization"]
    auth = json.loads(auth_path.read_text(encoding="utf-8"))
    if auth["status"] != "ELIGIBLE_WAITING_FOR_FULL_348_EXECUTION_ORDER" \
            or auth["config_sha256"] != digest(CONFIG) or auth["runner_sha256"] != digest(RUNNER):
        raise RuntimeError("full-run authorization/config/runner drift")
    if not auth["full_348_authorized"] or auth["authorized_logical_calls"] != 348 \
            or auth["new_provider_attempt_ceiling"] != 464:
        raise RuntimeError("full-run authorization scope drift")
    for key in ("input_manifest", "smoke_manifest", "smoke_execution_audit", "fresh_attestation"):
        if digest(ROOT / cfg["parent"][key]) != cfg["parent"][f"{key}_sha256"]:
            raise RuntimeError(f"parent drift: {key}")
    for key in ("prompt", "response_schema", "production_validator", "reference_validator"):
        if digest(ROOT / cfg["semantic_contract"][key]) != cfg["semantic_contract"][f"{key}_sha256"]:
            raise RuntimeError(f"contract drift: {key}")
    remaining_path = ROOT / cfg["outputs"]["remaining_manifest"]
    if digest(remaining_path) != auth["remaining_manifest_sha256"]:
        raise RuntimeError("remaining manifest drift")
    inputs = rows(ROOT / cfg["parent"]["input_manifest"])
    remaining = rows(remaining_path)
    if len(inputs) != 360 or len(remaining) != 348 or len({row["call_id"] for row in remaining}) != 348:
        raise RuntimeError("exact 360/348 cardinality drift")
    return cfg, auth, inputs, remaining


def validate_cache(cfg: dict[str, Any], auth: dict[str, Any], inputs: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, list[dict[str, Any]]]]:
    raw_path = ROOT / cfg["resume_policy"]["raw_path"]
    cached = rows(raw_path)
    known = {row["call_id"] for row in inputs}
    if any(row.get("call_id") not in known for row in cached):
        raise RuntimeError("unexpected raw-cache call ID")
    by_call: dict[str, list[dict[str, Any]]] = {}
    for row in cached:
        by_call.setdefault(row["call_id"], []).append(row)
    for call_id, attempts in by_call.items():
        indices = [int(row["attempt"]) for row in attempts]
        if indices != list(range(len(indices))):
            raise RuntimeError(f"non-contiguous attempts: {call_id}")
        if sum(bool(row.get("terminal")) for row in attempts) > 1:
            raise RuntimeError(f"duplicate terminal cache record: {call_id}")
    smoke_ids = set(auth["completed_smoke_call_ids"])
    if not smoke_ids.issubset(by_call) or any(not any(row.get("terminal") for row in by_call[sid]) for sid in smoke_ids):
        raise RuntimeError("frozen smoke cache is incomplete")
    if len(cached) == 12 and digest(raw_path) != cfg["parent"]["smoke_raw_cache_sha256"]:
        raise RuntimeError("initial smoke cache hash drift")
    return cached, by_call


def preflight() -> dict[str, Any]:
    cfg, auth, inputs, remaining = load_and_validate()
    cached, by_call = validate_cache(cfg, auth, inputs)
    completed_remaining = sum(any(row.get("terminal") for row in by_call.get(item["call_id"], [])) for item in remaining)
    return {
        "status": "PASS_OFFLINE_FULL_348_RUNNER_PREFLIGHT",
        "frozen_inputs": len(inputs),
        "completed_smoke_reused": 12,
        "remaining_scope": len(remaining),
        "completed_remaining": completed_remaining,
        "planned_new_calls": len(remaining) - completed_remaining,
        "cached_attempt_records": len(cached),
        "api_key_present": bool(dotenv_values(ROOT / ".env").get("OPENAI_API_KEY")),
        "api_key_value_read_or_logged": False,
        "full_348_authorized": auth["full_348_authorized"],
        "api_calls": 0,
    }


def execute() -> dict[str, Any]:
    cfg, auth, inputs, remaining = load_and_validate()
    if datetime.now().astimezone() >= datetime.fromisoformat(auth["authorization_expires_at"]):
        raise RuntimeError("spend attestation/live authorization expired")
    cached, by_call = validate_cache(cfg, auth, inputs)
    from openai import OpenAI

    load_dotenv(ROOT / ".env", override=True)
    key = os.environ.get("OPENAI_API_KEY", "")
    if not key:
        raise RuntimeError("OPENAI_API_KEY absent")
    by_input = {row["call_id"]: row for row in inputs}
    raw_path = ROOT / cfg["resume_policy"]["raw_path"]
    schema = provider_schema(json.loads((ROOT / cfg["semantic_contract"]["response_schema"]).read_text(encoding="utf-8")))
    rates = json.loads((ROOT / "configs/p1_v3_mini_medium_official_rate_card.json").read_text(encoding="utf-8"))["rates"]
    client = OpenAI(api_key=key, timeout=120, max_retries=0)
    new_attempts = sum(len(attempts) for call_id, attempts in by_call.items() if call_id not in set(auth["completed_smoke_call_ids"]))
    last_call_at = 0.0
    for manifest_row in remaining:
        item = by_input[manifest_row["call_id"]]
        existing = by_call.get(item["call_id"], [])
        if any(row.get("terminal") for row in existing):
            continue
        attempt = len(existing)
        while True:
            if new_attempts >= cfg["execution_scope"]["new_provider_attempt_ceiling"]:
                raise RuntimeError("new provider-attempt ceiling reached")
            cumulative_cost = sum(float(row.get("accounted_cost_usd", 0.0)) for row in rows(raw_path))
            if cumulative_cost + cfg["budget"]["per_next_call_reserve_usd"] > cfg["budget"]["cumulative_internal_cost_stop_usd"]:
                raise RuntimeError("cumulative cost reserve stop reached before next call")
            wait = 15.1 - (time.monotonic() - last_call_at)
            if wait > 0:
                time.sleep(wait)
            started = time.perf_counter()
            response = None
            try:
                response = client.responses.create(
                    model=cfg["model"]["snapshot"], input=item["prompt"],
                    reasoning={"effort": cfg["model"]["reasoning_effort"]},
                    max_output_tokens=cfg["model"]["max_output_tokens"], service_tier="default", store=False,
                    text={"format": {"type": "json_schema", "name": "p1_v3_independent_confirmation",
                                     "schema": schema, "strict": True}},
                    metadata={"task": cfg["task"], "call_id": item["call_id"], "attempt": str(attempt)},
                )
                last_call_at = time.monotonic()
                if response.status != "completed" or response.model != cfg["model"]["snapshot"] or not response.output_text:
                    raise RuntimeError("provider completion/model/output mismatch")
                parsed = json.loads(response.output_text)
                pairs = tuple(StablePair(**row) for row in item["pairs"])
                validation = validate_response_by_pair(parsed, pairs, item["story"])
                usage = response.usage
                cached_tokens = int(usage.input_tokens_details.cached_tokens or 0)
                amount = ((int(usage.input_tokens) - cached_tokens) * rates["uncached_input"]
                          + cached_tokens * rates["cached_input"]
                          + int(usage.output_tokens) * rates["output_including_reasoning"]) / 1_000_000
                record = {
                    "call_id": item["call_id"], "attempt": attempt, "terminal": True,
                    "status": "completed_response_valid" if validation["response_valid"] else "completed_pair_level_invalid",
                    "model_snapshot": response.model, "request_id": getattr(response, "_request_id", None),
                    "prompt_sha256": item["prompt_sha256"],
                    "response_schema_sha256": cfg["semantic_contract"]["response_schema_sha256"],
                    "input_tokens": int(usage.input_tokens), "cached_input_tokens": cached_tokens,
                    "output_tokens": int(usage.output_tokens),
                    "reasoning_tokens": int(usage.output_tokens_details.reasoning_tokens or 0),
                    "latency_ms": round((time.perf_counter() - started) * 1000),
                    "accounted_cost_usd": amount, "raw_text": response.output_text,
                }
                append(raw_path, record)
                new_attempts += 1
                by_call.setdefault(item["call_id"], []).append(record)
                if cumulative_cost + amount > cfg["budget"]["cumulative_internal_cost_stop_usd"]:
                    raise RuntimeError("cumulative internal cost stop exceeded")
                break
            except Exception as exc:
                last_call_at = time.monotonic()
                can_retry = response is None and retryable(exc) \
                    and attempt < cfg["execution_scope"]["maximum_transport_retries_per_call"]
                record = {"call_id": item["call_id"], "attempt": attempt, "terminal": not can_retry,
                          "status": "provider_error", "retryable": can_retry,
                          "error_type": type(exc).__name__, "error_message": str(exc)[:500],
                          "latency_ms": round((time.perf_counter() - started) * 1000), "accounted_cost_usd": 0.0}
                append(raw_path, record)
                new_attempts += 1
                by_call.setdefault(item["call_id"], []).append(record)
                if not can_retry:
                    raise
                attempt += 1
    terminal_remaining = sum(any(row.get("terminal") for row in by_call.get(item["call_id"], [])) for item in remaining)
    cumulative_cost = sum(float(row.get("accounted_cost_usd", 0.0)) for row in rows(raw_path))
    return {"status": "FULL_348_EXECUTION_COMPLETE", "completed_remaining": terminal_remaining,
            "new_provider_attempts": new_attempts, "cumulative_360_cost_usd": cumulative_cost,
            "automatic_oracle_scoring_authorized": False}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute-full", action="store_true")
    args = parser.parse_args()
    print(json.dumps(execute() if args.execute_full else preflight(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
