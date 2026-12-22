from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

from fourgraph.runtime_cost_pilot import cost_usd
from fourgraph.semantic_pair_contract_v2 import StablePair, validate_stable_pair_response


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "configs/p1_v3_runtime_cost_pilot_v2_preflight.yaml"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def canonical_hash(value: object) -> str:
    body = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(body).hexdigest().upper()


def jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def stable_pairs(row: dict[str, Any]) -> tuple[StablePair, ...]:
    return tuple(
        StablePair(item["pair_id"], item["A"], item["B"], item["node_A_id"], item["node_B_id"])
        for item in row["pairs"]
    )


def validate_preflight(config_path: Path) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]]]:
    config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    dependencies = config["dependencies"]
    for item in dependencies:
        path = ROOT / item["path"]
        if not path.is_file() or sha256(path) != item["sha256"]:
            raise RuntimeError(f"preflight dependency drift: {item['path']}")
    inputs_path = ROOT / config["artifacts"]["input_manifest"]
    smoke_path = ROOT / config["artifacts"]["smoke_manifest"]
    audit_path = ROOT / config["artifacts"]["preflight_audit"]
    if not audit_path.is_file():
        raise RuntimeError("frozen preflight audit is missing")
    audit = json.loads(audit_path.read_text(encoding="utf-8"))
    if audit.get("schema_version") != "fourgraph.p1_v3_pilot_v2_preflight_audit.v1":
        raise RuntimeError("preflight audit schema mismatch")
    pinned_outputs = {item["path"]: item["sha256"] for item in audit["outputs"]}
    inputs, smoke = jsonl(inputs_path), jsonl(smoke_path)
    if len(inputs) != 108 or len(smoke) != 12:
        raise RuntimeError("frozen input/smoke cardinality drift")
    if sha256(inputs_path) != pinned_outputs.get(config["artifacts"]["input_manifest"]):
        raise RuntimeError("input manifest hash drift")
    if sha256(smoke_path) != pinned_outputs.get(config["artifacts"]["smoke_manifest"]):
        raise RuntimeError("smoke manifest hash drift")
    smoke_ids = [row["call_id"] for row in smoke]
    if smoke_ids != [row["call_id"] for row in inputs if row["smoke"]]:
        raise RuntimeError("smoke manifest is not the ordered subset of frozen inputs")
    if len({row["call_id"] for row in inputs}) != 108 or len({row["cache_identity_sha256"] for row in inputs}) != 108:
        raise RuntimeError("call/cache identities are not unique")
    schema_hash = config["semantic"]["response_schema_sha256"]
    for row in inputs:
        if hashlib.sha256(row["prompt"].encode("utf-8")).hexdigest().upper() != row["prompt_sha256"]:
            raise RuntimeError(f"prompt hash drift: {row['call_id']}")
        identity = {
            "model_snapshot": config["semantic"]["model_snapshot"],
            "prompt_variant": row["prompt_variant"],
            "prompt_sha256": row["prompt_sha256"],
            "story_sha256": row["story_sha256"],
            "requested_pairs_sha256": row["requested_pairs_sha256"],
            "response_schema_sha256": schema_hash,
            "decoding_sha256": config["semantic"]["decoding_sha256"],
        }
        if canonical_hash(identity) != row["cache_identity_sha256"]:
            raise RuntimeError(f"cache identity drift: {row['call_id']}")
        if "X000" in row["prompt"] or any(f"X{i:03d}" in row["prompt"] for i in range(1, 7)):
            raise RuntimeError("canonical ID leaked into public prompt")
    return config, inputs, smoke


def require_live_authorization(
    authorization_path: Path, config: dict[str, Any], *, mode: str
) -> dict[str, Any]:
    if not authorization_path.is_file():
        raise RuntimeError("separate live authorization artifact is missing")
    record = json.loads(authorization_path.read_text(encoding="utf-8"))
    if record.get("schema_version") != "fourgraph.p1_v3_runtime_cost_pilot_v2_live_authorization.v1":
        raise RuntimeError("live authorization schema mismatch")
    audit = ROOT / config["artifacts"]["preflight_audit"]
    if record.get("preflight_audit_sha256") != sha256(audit):
        raise RuntimeError("live authorization does not match frozen preflight")
    if record.get("explicit_user_authorization") is not True:
        raise RuntimeError("explicit user authorization is absent")
    allowed = record.get("live_smoke") is True if mode == "smoke" else record.get("live_full_108") is True
    if not allowed:
        raise RuntimeError(f"live {mode} execution remains forbidden")
    forbidden = ("boss_or_bootstrap_runs", "successor_cohort_generation", "final_holdout_access")
    if any(record.get(key) is not False for key in forbidden):
        raise RuntimeError("authorization expands beyond semantic pilot")
    if float(record.get("attested_project_headroom_usd", -1)) < float(config["budget"]["hard_cap_usd"]):
        raise RuntimeError("attested project headroom is below pilot cap")
    return record


def classify_retryable(exc: Exception) -> bool:
    status = getattr(exc, "status_code", None)
    return status == 429 or (isinstance(status, int) and status >= 500) or type(exc).__name__ in {
        "APIConnectionError", "APITimeoutError"
    }


def run_live(config: dict[str, Any], inputs: list[dict[str, Any]], *, mode: str, call_limit: int | None) -> dict[str, Any]:
    from openai import OpenAI

    load_dotenv(ROOT / ".env", override=True)
    key = os.environ.get(config["semantic"]["credential_env"], "")
    if not key:
        raise RuntimeError("OPENAI_API_KEY is missing")
    client = OpenAI(api_key=key, timeout=config["retry"]["timeout_seconds"], max_retries=0)
    schema = json.loads((ROOT / config["semantic"]["response_schema"]).read_text(encoding="utf-8"))
    raw_path = ROOT / config["artifacts"]["raw_calls"]
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    cache_rows = jsonl(raw_path)
    keys = [(row["call_id"], int(row["attempt"])) for row in cache_rows]
    if len(keys) != len(set(keys)):
        raise RuntimeError("duplicate raw cache key")
    by_call: dict[str, list[dict[str, Any]]] = {}
    for row in cache_rows:
        by_call.setdefault(row["call_id"], []).append(row)
    targets = [row for row in inputs if mode == "full" or row["smoke"]]
    if call_limit is not None:
        if call_limit < 0 or call_limit > len(targets):
            raise RuntimeError("call limit outside frozen logical scope")
        targets = targets[:call_limit]
    rates = config["budget"]["official_rate_usd_per_million"]
    spent = sum(float(row.get("accounted_cost_usd", 0.0)) for row in cache_rows)
    maximum_attempts = int(config["retry"]["maximum_total_provider_attempts"])
    last_request = 0.0
    completed = 0
    for row in targets:
        pairs = stable_pairs(row)
        existing = sorted(by_call.get(row["call_id"], []), key=lambda item: int(item["attempt"]))
        valid_cached = False
        for attempt_row in existing:
            if attempt_row.get("status") != "completed":
                continue
            parsed = json.loads(attempt_row["raw_text"])
            validate_stable_pair_response(parsed, pairs, row["story"])
            valid_cached = True; break
        if valid_cached:
            completed += 1; continue
        next_attempt = len(existing)
        while True:
            if len(cache_rows) >= maximum_attempts:
                raise RuntimeError("maximum provider-attempt cap reached")
            reserve = cost_usd(
                input_tokens=len(row["prompt"].encode("utf-8")), cached_input_tokens=0,
                output_tokens=int(config["semantic"]["max_output_tokens"]),
                uncached_input_rate=float(rates["input"]), cached_input_rate=float(rates["cached_input"]),
                output_rate=float(rates["output"]),
            )
            if spent + reserve > float(config["budget"]["hard_cap_usd"]):
                raise RuntimeError("next provider attempt could exceed hard cost cap")
            wait = float(config["retry"]["minimum_seconds_between_requests"]) - (time.perf_counter() - last_request)
            if wait > 0: time.sleep(wait)
            started = time.perf_counter()
            response = None
            try:
                response = client.responses.create(
                    model=config["semantic"]["model_snapshot"], input=row["prompt"],
                    max_output_tokens=int(config["semantic"]["max_output_tokens"]), temperature=0,
                    reasoning={"effort": "none"},
                    text={"format": {"type": "json_schema", "name": "semantic_whole_graph_response_v2", "schema": schema, "strict": True}},
                    service_tier="default", store=False,
                    metadata={"task": "P1_V3_RUNTIME_COST_PILOT_V2", "call_id": row["call_id"], "attempt": str(next_attempt)},
                )
                last_request = time.perf_counter()
                if response.status != "completed" or response.model != config["semantic"]["model_snapshot"] or not response.output_text:
                    raise RuntimeError("provider completion/model snapshot/output contract failed")
                parsed = json.loads(response.output_text)
                # A semantic-contract violation is terminal and is never corrected/retried.
                validate_stable_pair_response(parsed, pairs, row["story"])
                usage = response.usage; cached = int(usage.input_tokens_details.cached_tokens or 0)
                amount = cost_usd(input_tokens=int(usage.input_tokens), cached_input_tokens=cached,
                                  output_tokens=int(usage.output_tokens), uncached_input_rate=float(rates["input"]),
                                  cached_input_rate=float(rates["cached_input"]), output_rate=float(rates["output"]))
                spent += amount
                record = {"schema_version": "fourgraph.p1_v3_pilot_v2_raw_call.v1", "call_id": row["call_id"],
                          "attempt": next_attempt, "status": "completed", "retryable": False,
                          "model_snapshot": response.model, "request_id": getattr(response, "_request_id", None),
                          "input_tokens": usage.input_tokens, "cached_input_tokens": cached,
                          "output_tokens": usage.output_tokens,
                          "reasoning_tokens": int(usage.output_tokens_details.reasoning_tokens or 0),
                          "latency_ms": round((time.perf_counter()-started)*1000), "raw_text": response.output_text,
                          "accounted_cost_usd": amount}
                with raw_path.open("a", encoding="utf-8", newline="\n") as handle:
                    handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"))+"\n")
                cache_rows.append(record); by_call.setdefault(row["call_id"], []).append(record)
                completed += 1; break
            except Exception as exc:
                last_request = time.perf_counter()
                retryable = response is None and classify_retryable(exc)
                record = {"schema_version": "fourgraph.p1_v3_pilot_v2_raw_call.v1", "call_id": row["call_id"],
                          "attempt": next_attempt,
                          "status": "provider_error" if response is None else "terminal_response_contract_error",
                          "retryable": retryable, "error_type": type(exc).__name__, "error_message": str(exc)[:500],
                          "latency_ms": round((time.perf_counter()-started)*1000), "accounted_cost_usd": 0.0}
                if response is not None:
                    usage = response.usage; cached = int(usage.input_tokens_details.cached_tokens or 0)
                    amount = cost_usd(input_tokens=int(usage.input_tokens), cached_input_tokens=cached,
                                      output_tokens=int(usage.output_tokens), uncached_input_rate=float(rates["input"]),
                                      cached_input_rate=float(rates["cached_input"]), output_rate=float(rates["output"]))
                    spent += amount
                    record.update({"model_snapshot": response.model, "request_id": getattr(response, "_request_id", None),
                                   "input_tokens": usage.input_tokens, "cached_input_tokens": cached,
                                   "output_tokens": usage.output_tokens,
                                   "reasoning_tokens": int(usage.output_tokens_details.reasoning_tokens or 0),
                                   "raw_text": response.output_text, "accounted_cost_usd": amount})
                with raw_path.open("a", encoding="utf-8", newline="\n") as handle:
                    handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"))+"\n")
                cache_rows.append(record); by_call.setdefault(row["call_id"], []).append(record)
                if not retryable or next_attempt >= int(config["retry"]["maximum_transport_retries_per_call"]):
                    raise
                next_attempt += 1
                time.sleep(float(config["retry"]["transport_backoff_seconds"][next_attempt-1]))
    return {"mode": mode, "logical_targets": len(targets), "completed": completed,
            "provider_attempt_records": len(cache_rows), "accounted_cost_usd": spent}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--mode", choices=("smoke", "full"), default="smoke")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--authorization", type=Path)
    parser.add_argument("--call-limit", type=int)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    config_path = args.config if args.config.is_absolute() else ROOT / args.config
    config, inputs, smoke = validate_preflight(config_path)
    if args.check:
        print(json.dumps({"mode": "check", "inputs": len(inputs), "smoke": len(smoke),
                          "api_calls": 0, "live_execution_authorized": False}, indent=2)); return 0
    if not args.execute:
        raw_path = ROOT / config["artifacts"]["raw_calls"]
        cached = len({row["call_id"] for row in jsonl(raw_path) if row.get("status") == "completed"})
        print(json.dumps({"mode": "preflight", "inputs": len(inputs), "smoke": len(smoke),
                          "cached_calls": cached, "planned_api_calls": 0}, indent=2)); return 0
    if args.authorization is None:
        raise RuntimeError("--execute requires a separately frozen --authorization artifact")
    auth_path = args.authorization if args.authorization.is_absolute() else ROOT / args.authorization
    require_live_authorization(auth_path, config, mode=args.mode)
    result = run_live(config, inputs, mode=args.mode, call_limit=args.call_limit)
    print(json.dumps(result, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
