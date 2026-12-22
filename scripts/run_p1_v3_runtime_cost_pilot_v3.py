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
sys.path.insert(0, str(ROOT / "scripts"))

import run_p1_v3_runtime_cost_pilot_v2 as base
from fourgraph.runtime_cost_pilot import cost_usd
from fourgraph.semantic_pair_contract_v2 import StablePairContractError, validate_stable_pair_response


DEFAULT_CONFIG = ROOT / "configs/p1_v3_runtime_cost_pilot_v3_successor.yaml"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def classify_response(raw_text: str, input_row: dict[str, Any]) -> tuple[str, str | None]:
    """Classify one provider response without repairing or changing its answer."""
    try:
        parsed = json.loads(raw_text)
        validate_stable_pair_response(parsed, base.stable_pairs(input_row), input_row["story"])
    except (json.JSONDecodeError, StablePairContractError) as exc:
        return "INVALID", f"{type(exc).__name__}: {exc}"
    return "VALID", None


def validate_successor(config_path: Path) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    for item in config["dependencies"]:
        path = ROOT / item["path"]
        if not path.is_file() or sha256(path) != item["sha256"]:
            raise RuntimeError(f"successor dependency drift: {item['path']}")
    base_path = ROOT / config["parent"]["base_preflight_config"]
    base_config, inputs, _ = base.validate_preflight(base_path)
    parent_raw = jsonl(ROOT / config["parent"]["v2_raw_cache"])
    if len(parent_raw) != 20 or len({(row["call_id"], row["attempt"]) for row in parent_raw}) != 20:
        raise RuntimeError("successor requires the exact 20-record v2 cache")
    by_id = {row["call_id"]: row for row in inputs}
    valid = invalid = 0
    for row in parent_raw:
        if row["call_id"] not in by_id or row["model_snapshot"] != base_config["semantic"]["model_snapshot"]:
            raise RuntimeError("parent cache identity/model drift")
        classification, error = classify_response(row["raw_text"], by_id[row["call_id"]])
        if classification == "VALID":
            if row["status"] != "completed":
                raise RuntimeError("v2 parent status disagrees with successor classification")
            valid += 1
        else:
            if row["status"] != "terminal_response_contract_error" or error is None:
                raise RuntimeError("v2 invalid parent status disagrees with successor classification")
            invalid += 1
    expected = config["parent_cache_expected"]
    if (valid, invalid, len(inputs) - len(parent_raw)) != (
        expected["valid_responses"], expected["invalid_responses"], expected["unstarted_inputs"]
    ):
        raise RuntimeError("parent-cache counts drift")
    policy = config["response_handling"]
    if policy != {
        "semantic_contract_failure": "mark_response_INVALID_and_continue",
        "corrective_retry": False,
        "provider_recall_of_invalid_parent_response": False,
        "use_invalid_directions": False,
        "repair_direction_from_evidence_quote": False,
        "unit_of_abstention": "whole_graph_response",
    }:
        raise RuntimeError("per-call abstention policy drift")
    return config, base_config, inputs, parent_raw


def require_live_authorization(path: Path, config: dict[str, Any]) -> dict[str, Any]:
    if not path.is_file():
        raise RuntimeError("separate successor live authorization is missing")
    record = json.loads(path.read_text(encoding="utf-8"))
    if record.get("schema_version") != "fourgraph.p1_v3_runtime_cost_pilot_v3_live_authorization.v1":
        raise RuntimeError("successor authorization schema mismatch")
    if record.get("explicit_user_authorization") is not True or record.get("live_remaining_88") is not True:
        raise RuntimeError("successor live execution remains forbidden")
    parent_raw = ROOT / config["parent"]["v2_raw_cache"]
    if record.get("parent_raw_cache_sha256") != sha256(parent_raw):
        raise RuntimeError("authorization does not match frozen parent cache")
    if any(record.get(key) is not False for key in (
        "boss_or_bootstrap_runs", "successor_cohort_generation", "final_holdout_access"
    )):
        raise RuntimeError("authorization expands outside the semantic pilot")
    return record


def classify_retryable(exc: Exception) -> bool:
    status = getattr(exc, "status_code", None)
    return status == 429 or (isinstance(status, int) and status >= 500) or type(exc).__name__ in {
        "APIConnectionError", "APITimeoutError"
    }


def run_live(config: dict[str, Any], base_config: dict[str, Any], inputs: list[dict[str, Any]], parent: list[dict[str, Any]]) -> dict[str, Any]:
    from openai import OpenAI

    load_dotenv(ROOT / ".env", override=True)
    key = os.environ.get(base_config["semantic"]["credential_env"], "")
    if not key:
        raise RuntimeError("OPENAI_API_KEY is missing")
    client = OpenAI(api_key=key, timeout=base_config["retry"]["timeout_seconds"], max_retries=0)
    schema = json.loads((ROOT / base_config["semantic"]["response_schema"]).read_text(encoding="utf-8"))
    raw_path = ROOT / config["artifacts"]["successor_raw_calls"]
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    successor = jsonl(raw_path)
    if len({(row["call_id"], row["attempt"]) for row in successor}) != len(successor):
        raise RuntimeError("duplicate successor raw cache key")
    by_call: dict[str, list[dict[str, Any]]] = {}
    for row in parent + successor:
        by_call.setdefault(row["call_id"], []).append(row)
    rates = base_config["budget"]["official_rate_usd_per_million"]
    spent = sum(float(row.get("accounted_cost_usd", 0.0)) for row in parent + successor)
    maximum_attempts = int(base_config["retry"]["maximum_total_provider_attempts"])
    last_request = 0.0
    valid = invalid = 0
    for input_row in inputs:
        existing = by_call.get(input_row["call_id"], [])
        if existing:
            final = existing[-1]
            if final.get("status") in {"completed", "completed_valid"}:
                valid += 1
            elif final.get("status") in {"terminal_response_contract_error", "completed_invalid"}:
                invalid += 1
            else:
                # Transport-only records are eligible for their preregistered retry.
                pass
            if final.get("status") in {"completed", "completed_valid", "terminal_response_contract_error", "completed_invalid"}:
                continue
        next_attempt = len(existing)
        while True:
            if len(parent) + len(successor) >= maximum_attempts:
                raise RuntimeError("maximum provider-attempt cap reached")
            reserve = cost_usd(
                input_tokens=len(input_row["prompt"].encode("utf-8")), cached_input_tokens=0,
                output_tokens=int(base_config["semantic"]["max_output_tokens"]),
                uncached_input_rate=float(rates["input"]), cached_input_rate=float(rates["cached_input"]),
                output_rate=float(rates["output"]),
            )
            if spent + reserve > float(base_config["budget"]["hard_cap_usd"]):
                raise RuntimeError("next provider attempt could exceed shared hard cost cap")
            wait = float(base_config["retry"]["minimum_seconds_between_requests"]) - (time.perf_counter() - last_request)
            if wait > 0:
                time.sleep(wait)
            started = time.perf_counter()
            response = None
            try:
                response = client.responses.create(
                    model=base_config["semantic"]["model_snapshot"], input=input_row["prompt"],
                    max_output_tokens=int(base_config["semantic"]["max_output_tokens"]), temperature=0,
                    reasoning={"effort": "none"},
                    text={"format": {"type": "json_schema", "name": "semantic_whole_graph_response_v2",
                                     "schema": schema, "strict": True}},
                    service_tier="default", store=False,
                    metadata={"task": "P1_V3_RUNTIME_COST_PILOT_V3", "call_id": input_row["call_id"],
                              "attempt": str(next_attempt)},
                )
                last_request = time.perf_counter()
                if response.status != "completed" or response.model != base_config["semantic"]["model_snapshot"] or not response.output_text:
                    raise RuntimeError("provider completion/model snapshot/output contract failed")
                classification, error = classify_response(response.output_text, input_row)
                usage = response.usage
                cached = int(usage.input_tokens_details.cached_tokens or 0)
                amount = cost_usd(
                    input_tokens=int(usage.input_tokens), cached_input_tokens=cached,
                    output_tokens=int(usage.output_tokens), uncached_input_rate=float(rates["input"]),
                    cached_input_rate=float(rates["cached_input"]), output_rate=float(rates["output"]),
                )
                spent += amount
                record = {
                    "schema_version": "fourgraph.p1_v3_runtime_cost_pilot_v3_raw_call.v1",
                    "call_id": input_row["call_id"], "attempt": next_attempt,
                    "status": "completed_valid" if classification == "VALID" else "completed_invalid",
                    "classification": classification, "invalid_reason": error, "retryable": False,
                    "model_snapshot": response.model, "request_id": getattr(response, "_request_id", None),
                    "input_tokens": usage.input_tokens, "cached_input_tokens": cached,
                    "output_tokens": usage.output_tokens,
                    "reasoning_tokens": int(usage.output_tokens_details.reasoning_tokens or 0),
                    "latency_ms": round((time.perf_counter() - started) * 1000),
                    "raw_text": response.output_text, "accounted_cost_usd": amount,
                }
                with raw_path.open("a", encoding="utf-8", newline="\n") as handle:
                    handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
                successor.append(record); by_call.setdefault(input_row["call_id"], []).append(record)
                if classification == "VALID":
                    valid += 1
                else:
                    invalid += 1
                break
            except Exception as exc:
                last_request = time.perf_counter()
                retryable = response is None and classify_retryable(exc)
                record = {
                    "schema_version": "fourgraph.p1_v3_runtime_cost_pilot_v3_raw_call.v1",
                    "call_id": input_row["call_id"], "attempt": next_attempt,
                    "status": "provider_error", "retryable": retryable,
                    "error_type": type(exc).__name__, "error_message": str(exc)[:500],
                    "latency_ms": round((time.perf_counter() - started) * 1000), "accounted_cost_usd": 0.0,
                }
                with raw_path.open("a", encoding="utf-8", newline="\n") as handle:
                    handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")
                successor.append(record); by_call.setdefault(input_row["call_id"], []).append(record)
                if not retryable or next_attempt >= int(base_config["retry"]["maximum_transport_retries_per_call"]):
                    raise
                next_attempt += 1
                time.sleep(float(base_config["retry"]["transport_backoff_seconds"][next_attempt - 1]))
    return {"logical_inputs": len(inputs), "valid_responses": valid, "invalid_responses": invalid,
            "new_provider_attempt_records": len(successor), "accounted_cost_usd_including_parent": spent}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--authorization", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    config_path = args.config if args.config.is_absolute() else ROOT / args.config
    config, base_config, inputs, parent = validate_successor(config_path)
    successor_raw = ROOT / config["artifacts"]["successor_raw_calls"]
    if args.check or not args.execute:
        print(json.dumps({
            "mode": "check" if args.check else "preflight", "logical_inputs": len(inputs),
            "parent_processed": len(parent), "parent_valid": 19, "parent_invalid": 1,
            "unstarted_inputs": 88, "successor_cache_records": len(jsonl(successor_raw)),
            "api_calls": 0, "live_execution_authorized": False,
        }, indent=2))
        return 0
    if args.authorization is None:
        raise RuntimeError("--execute requires a separately frozen successor --authorization artifact")
    auth_path = args.authorization if args.authorization.is_absolute() else ROOT / args.authorization
    require_live_authorization(auth_path, config)
    print(json.dumps(run_live(config, base_config, inputs, parent), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
