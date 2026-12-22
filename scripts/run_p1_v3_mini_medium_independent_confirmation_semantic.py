"""Fail-closed live runner for the independent-confirmation Mini-medium smoke.

Default execution is an offline preflight. Provider imports and requests occur
only with ``--execute-smoke`` and a separately eligible authorization artifact.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.graph_contract import canonical_json_bytes  # noqa: E402
from fourgraph.semantic_pair_contract_v2 import StablePair  # noqa: E402
from fourgraph.semantic_sentence_id_contract import validate_response_by_pair  # noqa: E402


CONFIG = ROOT / "configs/p1_v3_mini_medium_independent_confirmation_semantic_live_authorization.yaml"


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
    """Remove unsupported provider-only constraints without weakening local validation."""
    if isinstance(value, dict):
        result = {key: provider_schema(item) for key, item in value.items() if key != "uniqueItems"}
        if "const" in result and "type" not in result:
            result["type"] = "string" if isinstance(result["const"], str) else "integer"
        return result
    if isinstance(value, list):
        return [provider_schema(item) for item in value]
    return value


def load_and_validate() -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    for key in ("preflight_freeze", "preflight_audit", "input_manifest", "smoke_manifest"):
        if digest(ROOT / cfg["parent"][key]) != cfg["parent"][f"{key}_sha256"]:
            raise RuntimeError(f"parent drift: {key}")
    for key in ("prompt", "response_schema", "production_validator", "reference_validator"):
        if digest(ROOT / cfg["semantic_contract"][key]) != cfg["semantic_contract"][f"{key}_sha256"]:
            raise RuntimeError(f"semantic contract drift: {key}")
    inputs = rows(ROOT / cfg["parent"]["input_manifest"])
    smoke = rows(ROOT / cfg["parent"]["smoke_manifest"])
    if len(inputs) != 360 or len({row["call_id"] for row in inputs}) != 360:
        raise RuntimeError("exact 360 unique inputs required")
    if len(smoke) != 12 or len({row["call_id"] for row in smoke}) != 12:
        raise RuntimeError("exact 12 unique smoke IDs required")
    by_id = {row["call_id"]: row for row in inputs}
    if not set(row["call_id"] for row in smoke).issubset(by_id):
        raise RuntimeError("smoke ID is outside frozen input manifest")
    for row in inputs:
        if hashlib.sha256(row["prompt"].encode("utf-8")).hexdigest().upper() != row["prompt_sha256"]:
            raise RuntimeError(f"prompt drift: {row['call_id']}")
    return cfg, inputs, smoke


def require_authorization(cfg: dict[str, Any]) -> dict[str, Any]:
    path = ROOT / cfg["outputs"]["authorization"]
    if not path.is_file():
        raise RuntimeError("semantic live authorization artifact absent")
    auth = json.loads(path.read_text(encoding="utf-8"))
    if auth.get("semantic_smoke_authorized") is not True or auth.get("status") != "ELIGIBLE_WAITING_FOR_SMOKE_EXECUTION_ORDER":
        raise RuntimeError("semantic smoke remains fail-closed")
    if auth.get("config_sha256") != digest(CONFIG) or auth.get("runner_sha256") != digest(Path(__file__).resolve()):
        raise RuntimeError("authorization does not pin current config/runner")
    if auth.get("input_manifest_sha256") != cfg["parent"]["input_manifest_sha256"] \
            or auth.get("smoke_manifest_sha256") != cfg["parent"]["smoke_manifest_sha256"]:
        raise RuntimeError("authorization input hashes drift")
    if auth.get("authorized_logical_calls") != 12 or auth.get("provider_attempt_ceiling") != 16:
        raise RuntimeError("authorization ceiling drift")
    if auth.get("oracle_scoring_access") is not False or auth.get("automatic_full_run_authorized") is not False:
        raise RuntimeError("authorization exceeds smoke boundary")
    return auth


def preflight() -> dict[str, Any]:
    cfg, inputs, smoke = load_and_validate()
    key_present = bool(__import__("dotenv").dotenv_values(ROOT / ".env").get("OPENAI_API_KEY"))
    auth = json.loads((ROOT / cfg["outputs"]["authorization"]).read_text(encoding="utf-8"))
    return {
        "status": "PASS_OFFLINE_RUNNER_PREFLIGHT",
        "inputs": len(inputs),
        "smoke_calls": len(smoke),
        "api_key_present": key_present,
        "api_key_value_read_or_logged": False,
        "semantic_smoke_authorized": auth["semantic_smoke_authorized"],
        "api_calls": 0,
    }


def retryable(exc: Exception) -> bool:
    status = getattr(exc, "status_code", None)
    return status == 429 or (isinstance(status, int) and status >= 500) or type(exc).__name__ in {"APIConnectionError", "APITimeoutError"}


def execute_smoke() -> dict[str, Any]:
    cfg, inputs, smoke = load_and_validate()
    require_authorization(cfg)
    from openai import OpenAI

    load_dotenv(ROOT / ".env", override=True)
    key = os.environ.get("OPENAI_API_KEY", "")
    if not key:
        raise RuntimeError("OPENAI_API_KEY absent")
    by_input = {row["call_id"]: row for row in inputs}
    raw_path = ROOT / cfg["cache"]["raw_path"]
    cached = rows(raw_path)
    by_call: dict[str, list[dict[str, Any]]] = {}
    for row in cached:
        by_call.setdefault(row["call_id"], []).append(row)
    if any(sum(item.get("terminal", False) for item in attempts) > 1 for attempts in by_call.values()):
        raise RuntimeError("duplicate terminal cache record")
    schema = provider_schema(json.loads((ROOT / cfg["semantic_contract"]["response_schema"]).read_text(encoding="utf-8")))
    client = OpenAI(api_key=key, timeout=120, max_retries=0)
    attempts_total = len(cached)
    last_call_at = 0.0
    for smoke_row in smoke:
        item = by_input[smoke_row["call_id"]]
        existing = by_call.get(item["call_id"], [])
        if any(row.get("terminal") is True for row in existing):
            continue
        attempt = len(existing)
        while True:
            if attempts_total >= cfg["smoke_scope"]["provider_attempt_ceiling"]:
                raise RuntimeError("provider-attempt ceiling reached")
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
                rates = cfg["rate_card"]["rates_usd_per_million_tokens"]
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
                append(raw_path, record); attempts_total += 1; by_call.setdefault(item["call_id"], []).append(record)
                break
            except Exception as exc:
                last_call_at = time.monotonic()
                can_retry = response is None and retryable(exc) and attempt < cfg["smoke_scope"]["maximum_transport_retries_per_call"]
                record = {"call_id": item["call_id"], "attempt": attempt, "terminal": not can_retry,
                          "status": "provider_error", "retryable": can_retry,
                          "error_type": type(exc).__name__, "error_message": str(exc)[:500],
                          "latency_ms": round((time.perf_counter() - started) * 1000), "accounted_cost_usd": 0.0}
                append(raw_path, record); attempts_total += 1; by_call.setdefault(item["call_id"], []).append(record)
                if not can_retry:
                    raise
                attempt += 1
    terminal = [row for attempts in by_call.values() for row in attempts if row.get("terminal")]
    cost = sum(float(row.get("accounted_cost_usd", 0)) for row in terminal)
    if cost > cfg["budget"]["smoke_internal_hard_stop_usd"]:
        raise RuntimeError("smoke internal cost stop exceeded")
    return {"status": "SMOKE_EXECUTION_COMPLETE", "terminal_calls": len(terminal), "attempts": attempts_total,
            "accounted_cost_usd": cost, "automatic_full_run_authorized": False}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute-smoke", action="store_true")
    args = parser.parse_args()
    result = execute_smoke() if args.execute_smoke else preflight()
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
