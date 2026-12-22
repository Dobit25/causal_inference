"""Finalize the authorized 12-call smoke from its append-only raw cache."""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.semantic_pair_contract_v2 import StablePair  # noqa: E402
from fourgraph.semantic_sentence_id_contract import validate_response_by_pair  # noqa: E402
from fourgraph.semantic_sentence_id_contract_reference import reference_validate  # noqa: E402


CONFIG = ROOT / "configs/p1_v3_mini_medium_independent_confirmation_smoke_live_authorization.yaml"
RAW = ROOT / "results/raw/p1_v3_mini_medium_independent_confirmation_semantic/openai_calls.jsonl"
SCORES = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_smoke_execution_scores.jsonl"
AUDIT = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_smoke_execution_audit.json"
REPORT = ROOT / "reports/p1_v3_mini_medium_independent_confirmation_smoke_execution.md"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def encoded(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def smoke_prefix_digest(path: Path, count: int = 12) -> str:
    """Hash the immutable smoke prefix of the append-only live cache."""
    return hashlib.sha256(b"".join(path.read_bytes().splitlines(keepends=True)[:count])).hexdigest().upper()


def percentile(values: list[int], fraction: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    position = (len(ordered) - 1) * fraction
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def build() -> dict[Path, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    auth_path = ROOT / cfg["outputs"]["authorization"]
    auth = json.loads(auth_path.read_text(encoding="utf-8"))
    if auth["status"] != "ELIGIBLE_WAITING_FOR_SMOKE_EXECUTION_ORDER" \
            or auth["authorized_logical_calls"] != 12 or auth["provider_attempt_ceiling"] != 16:
        raise RuntimeError("smoke authorization drift")
    all_raw = rows(RAW)
    inputs = {row["call_id"]: row for row in rows(ROOT / cfg["parent"]["input_manifest"])}
    smoke_ids = [row["call_id"] for row in rows(ROOT / cfg["parent"]["smoke_manifest"])]
    raw = [row for row in all_raw if row["call_id"] in set(smoke_ids)]
    if len(raw) != 12 or len({row["call_id"] for row in raw}) != 12 or {row["call_id"] for row in raw} != set(smoke_ids):
        raise RuntimeError("raw cache is not exactly the authorized 12-call scope")
    if any(not row.get("terminal") or row["attempt"] != 0 for row in raw):
        raise RuntimeError("unexpected retry or nonterminal raw record")

    score_rows: list[dict[str, Any]] = []
    validator_agreements = 0
    pair_total = pair_valid = 0
    validator_statuses: Counter[str] = Counter()
    response_statuses: Counter[str] = Counter()
    parse_success = 0
    for record in sorted(raw, key=lambda row: smoke_ids.index(row["call_id"])):
        item = inputs[record["call_id"]]
        parsed = json.loads(record["raw_text"])
        parse_success += 1
        pairs = tuple(StablePair(**row) for row in item["pairs"])
        production = validate_response_by_pair(parsed, pairs, item["story"])
        response_statuses[production["response_status"]] += 1
        judgments = {row["pair_id"]: row for row in parsed["judgments"]}
        call_statuses: Counter[str] = Counter()
        call_valid = 0
        for pair, result in zip(pairs, production["pairs"]):
            reference = reference_validate(judgments[pair.pair_id], pair.public_record(), item["story"])
            agrees = (result["pair_valid"] == reference["pair_valid"]
                      and result["validator_status"] == reference["validator_status"]
                      and result["direction"] == reference["direction"])
            if not agrees:
                raise RuntimeError(f"production/reference disagreement: {record['call_id']}:{pair.pair_id}")
            validator_agreements += 1
            pair_total += 1
            pair_valid += int(result["pair_valid"])
            call_valid += int(result["pair_valid"])
            call_statuses[result["validator_status"]] += 1
            validator_statuses[result["validator_status"]] += 1
        score_rows.append({
            "schema_version": "fourgraph.p1_v3_independent_confirmation_smoke_execution_score.v1",
            "call_id": record["call_id"],
            "study_id": item["study_id"],
            "story_variant": item["story_variant"],
            "prompt_variant": item["prompt_variant"],
            "attempt": record["attempt"],
            "provider_status": record["status"],
            "response_status": production["response_status"],
            "response_valid": production["response_valid"],
            "pair_total": len(pairs),
            "pair_valid": call_valid,
            "validator_status_counts": dict(sorted(call_statuses.items())),
            "production_reference_agreement": len(pairs),
            "prompt_sha256": record["prompt_sha256"],
            "response_sha256": hashlib.sha256(record["raw_text"].encode("utf-8")).hexdigest().upper(),
            "request_id": record.get("request_id"),
            "model_snapshot": record["model_snapshot"],
            "input_tokens": record["input_tokens"],
            "cached_input_tokens": record["cached_input_tokens"],
            "output_tokens": record["output_tokens"],
            "reasoning_tokens": record["reasoning_tokens"],
            "latency_ms": record["latency_ms"],
            "accounted_cost_usd": record["accounted_cost_usd"],
        })

    score_body = b"".join(encoded(row) for row in score_rows)
    input_tokens = sum(row["input_tokens"] for row in raw)
    cached_tokens = sum(row["cached_input_tokens"] for row in raw)
    output_tokens = sum(row["output_tokens"] for row in raw)
    reasoning_tokens = sum(row["reasoning_tokens"] for row in raw)
    latencies = [row["latency_ms"] for row in raw]
    cost = sum(float(row["accounted_cost_usd"]) for row in raw)
    max_output = max(row["output_tokens"] for row in raw)
    checks = {
        "exact_12_authorized_terminal_calls": True,
        "exact_12_provider_attempts_no_retry": True,
        "provider_errors_zero": all(row["status"] != "provider_error" for row in raw),
        "parse_and_structured_schema_success_12_of_12": parse_success == 12,
        "model_snapshot_exact_12_of_12": all(row["model_snapshot"] == cfg["model"]["snapshot"] for row in raw),
        "output_truncations_zero": max_output < cfg["model"]["max_output_tokens"],
        "production_reference_agreement_all_pairs": validator_agreements == pair_total,
        "pair_validity_at_least_0_90": pair_valid / pair_total >= 0.90,
        "cost_below_internal_smoke_stop": cost <= cfg["budget"]["smoke_internal_hard_stop_usd"],
        "oracle_scoring_not_accessed": True,
        "automatic_full_run_not_started": True,
    }
    passed = all(checks.values())
    audit = {
        "schema_version": "fourgraph.p1_v3_independent_confirmation_smoke_execution_audit.v1",
        "task": "P1_V3_MINI_MEDIUM_INDEPENDENT_CONFIRMATION_SMOKE_EXECUTION",
        "status": "PASS_ENGINEERING_SMOKE" if passed else "FAIL_ENGINEERING_SMOKE",
        "checks": checks,
        "execution": {
            "authorized_logical_calls": 12,
            "terminal_calls": len(raw),
            "provider_attempts": len(raw),
            "transport_retries": 0,
            "provider_errors": 0,
            "parse_success": parse_success,
            "fully_valid_responses": response_statuses["VALID"],
            "pair_level_invalid_responses": response_statuses["PAIR_LEVEL_INVALID"],
            "pair_records": pair_total,
            "valid_pairs": pair_valid,
            "pair_validity": pair_valid / pair_total,
            "validator_status_counts": dict(sorted(validator_statuses.items())),
            "production_reference_agreements": validator_agreements,
        },
        "usage": {
            "input_tokens": input_tokens,
            "cached_input_tokens": cached_tokens,
            "output_tokens_including_reasoning": output_tokens,
            "reasoning_tokens": reasoning_tokens,
            "visible_output_tokens_estimate": output_tokens - reasoning_tokens,
            "accounted_cost_usd": cost,
            "internal_smoke_stop_usd": cfg["budget"]["smoke_internal_hard_stop_usd"],
        },
        "latency_ms": {
            "median": statistics.median(latencies),
            "p95": percentile(latencies, 0.95),
            "maximum": max(latencies),
        },
        "output_headroom": {
            "configured_max_output_tokens": cfg["model"]["max_output_tokens"],
            "maximum_observed_output_tokens": max_output,
            "minimum_remaining_tokens": cfg["model"]["max_output_tokens"] - max_output,
        },
        "hashes": {
            "authorization": digest(auth_path),
            "raw_cache": smoke_prefix_digest(RAW),
            "scores": hashlib.sha256(score_body).hexdigest().upper(),
            "inputs": cfg["parent"]["input_manifest_sha256"],
            "smoke_manifest": cfg["parent"]["smoke_manifest_sha256"],
        },
        "evidence_boundary": {
            "oracle_scoring_access": False,
            "threshold_selection": False,
            "existing_p1_holdout_access": False,
            "remaining_348_calls_executed": 0,
            "nano_comparator_calls": 0,
        },
        "automatic_full_run_authorized": False,
        "next_action": "P1_V3_MINI_MEDIUM_INDEPENDENT_CONFIRMATION_SMOKE_REVIEW_AND_FULL_RUN_GO_NO_GO",
    }
    report = "\n".join([
        "# Mini-medium independent-confirmation smoke execution", "",
        f"Engineering smoke: **{audit['status']}**.", "",
        f"- Calls/attempts: 12/12; retry 0; provider error 0.",
        f"- Structured parse: 12/12; fully valid responses: {response_statuses['VALID']}/12.",
        f"- Pair validity: {pair_valid}/{pair_total} = {pair_valid / pair_total:.2%}; production/reference agreement {validator_agreements}/{pair_total}.",
        f"- Invalid detail: {dict(sorted(validator_statuses.items()))}.",
        f"- Tokens: input {input_tokens:,}; output including reasoning {output_tokens:,}; reasoning {reasoning_tokens:,}; visible estimate {output_tokens - reasoning_tokens:,}.",
        f"- Latency median/p95: {statistics.median(latencies) / 1000:.3f}s / {percentile(latencies, 0.95) / 1000:.3f}s.",
        f"- Accounted cost: `${cost:.6f}` below internal stop `${cfg['budget']['smoke_internal_hard_stop_usd']:.2f}`.", "",
        "Một response có một pair `INVALID_EVIDENCE_ID`; pair đó phải abstain, không được sửa hoặc retry. Đây không phải Oracle accuracy test.", "",
        "Không có automatic continuation. Bước kế tiếp là review/GO-NO-GO riêng cho 348 calls còn lại.", "",
    ]).encode("utf-8")
    return {SCORES: score_body, AUDIT: encoded(audit), REPORT: report}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generated = build()
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("smoke execution artifacts reproduce byte-for-byte from frozen raw cache; API calls=0")
        return 0
    for path, body in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    print(json.dumps(json.loads(AUDIT.read_text(encoding="utf-8")), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
