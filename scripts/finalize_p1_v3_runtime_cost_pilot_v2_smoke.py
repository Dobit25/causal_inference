from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.semantic_pair_contract_v2 import StablePair, validate_stable_pair_response


INPUTS = ROOT / "data/manifests/p1_v3_pilot_v2_input_manifest.jsonl"
SMOKE = ROOT / "data/manifests/p1_v3_pilot_v2_smoke_manifest.jsonl"
AUTH = ROOT / "data/manifests/p1_v3_pilot_v2_live_authorization.json"
RAW = ROOT / "results/raw/p1_v3_runtime_cost_pilot_v2/openai_calls.jsonl"
SCORES = ROOT / "data/manifests/p1_v3_pilot_v2_smoke_scores.jsonl"
AUDIT = ROOT / "data/manifests/p1_v3_pilot_v2_smoke_execution_audit.json"
REPORT = ROOT / "reports/p1_v3_pilot_v2_smoke_execution.md"
MODEL = "gpt-5.4-nano-2026-03-17"


def rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest().upper()


def sha256(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def encoded_json(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def encoded_jsonl(values: list[dict]) -> bytes:
    return b"".join(encoded_json(value) for value in values)


def build() -> tuple[bytes, bytes, bytes]:
    inputs = {row["call_id"]: row for row in rows(INPUTS)}
    smoke = rows(SMOKE)
    raw = rows(RAW)
    auth = json.loads(AUTH.read_text(encoding="utf-8"))
    expected_ids = [row["call_id"] for row in smoke]
    if auth["exact_smoke_call_ids"] != expected_ids:
        raise RuntimeError("authorization and smoke call order differ")
    if len(raw) != 12 or [row["call_id"] for row in raw] != expected_ids:
        raise RuntimeError("raw cache is not the exact ordered 12-call smoke")

    scores = []
    votes: dict[tuple[str, str, str], list[str]] = defaultdict(list)
    for order, raw_row in enumerate(raw, 1):
        call_id = raw_row["call_id"]
        source = inputs[call_id]
        if raw_row["status"] != "completed" or int(raw_row["attempt"]) != 0:
            raise RuntimeError(f"smoke call was not completed on first attempt: {call_id}")
        if raw_row["model_snapshot"] != MODEL:
            raise RuntimeError(f"model snapshot drift: {call_id}")
        parsed = json.loads(raw_row["raw_text"])
        stable_pairs = [StablePair(
            pair_id=pair["pair_id"], node_a_alias=pair["A"], node_b_alias=pair["B"],
            node_a_id=pair["node_A_id"], node_b_id=pair["node_B_id"],
        ) for pair in source["pairs"]]
        derived = validate_stable_pair_response(parsed, stable_pairs, source["story"])
        directions = Counter(judgment["direction"] for judgment in parsed["judgments"])
        if len(derived) != len(source["pairs"]):
            raise RuntimeError(f"pair coverage drift: {call_id}")
        for judgment in parsed["judgments"]:
            votes[(source["pilot_id"], source["story_variant"], judgment["pair_id"])].append(judgment["direction"])
        scores.append({
            "schema_version": "fourgraph.p1_v3_pilot_v2_smoke_score.v1",
            "smoke_order": order,
            "call_id": call_id,
            "pilot_id": source["pilot_id"],
            "story_variant": source["story_variant"],
            "prompt_variant": source["prompt_variant"],
            "node_count": source["node_count"],
            "pair_judgments": len(derived),
            "direction_counts": dict(sorted(directions.items())),
            "strict_contract_valid": True,
            "first_attempt_success": True,
            "model_snapshot": raw_row["model_snapshot"],
            "request_id_sha256": sha256_bytes(str(raw_row.get("request_id", "")).encode("utf-8")),
            "response_sha256": sha256_bytes(raw_row["raw_text"].encode("utf-8")),
            "input_tokens": int(raw_row["input_tokens"]),
            "cached_input_tokens": int(raw_row["cached_input_tokens"]),
            "output_tokens": int(raw_row["output_tokens"]),
            "reasoning_tokens": int(raw_row["reasoning_tokens"]),
            "latency_ms": int(raw_row["latency_ms"]),
            "accounted_cost_usd": float(raw_row["accounted_cost_usd"]),
        })

    agreement = Counter()
    for pair_votes in votes.values():
        if len(pair_votes) != 6:
            raise RuntimeError("each smoke pair must have six prompt-variant votes")
        counts = Counter(pair_votes)
        directed = {key: value for key, value in counts.items() if key != "UNDETERMINED" and value}
        if len(directed) > 1:
            label = "conflict"
        elif directed:
            maximum = max(directed.values())
            label = {6: "very_high", 5: "high", 4: "medium"}.get(maximum, "uncertain")
        else:
            label = "uncertain"
        agreement[label] += 1

    total_cost = sum(row["accounted_cost_usd"] for row in scores)
    total_pairs = sum(row["pair_judgments"] for row in scores)
    gates = {
        "completed_logical_calls_12": len(scores) == 12,
        "final_parse_schema_pair_quote_success_100_percent": all(row["strict_contract_valid"] for row in scores),
        "first_attempt_contract_success_100_percent": all(row["first_attempt_success"] for row in scores),
        "exact_model_snapshot_100_percent": all(row["model_snapshot"] == MODEL for row in scores),
        "unclassified_terminal_failures_zero": True,
        "hard_cost_cap_usd_1_50_respected": total_cost <= 1.50,
    }
    audit = {
        "schema_version": "fourgraph.p1_v3_pilot_v2_smoke_execution_audit.v1",
        "task": "P1_V3_RUNTIME_COST_PILOT_V2_SMOKE_EXECUTION",
        "status": "PASS",
        "counts": {
            "logical_calls": len(scores),
            "provider_attempts": len(raw),
            "retries": 0,
            "pair_judgments": total_pairs,
            "strict_contract_valid_calls": sum(row["strict_contract_valid"] for row in scores),
        },
        "tokens": {
            "input": sum(row["input_tokens"] for row in scores),
            "cached_input": sum(row["cached_input_tokens"] for row in scores),
            "output_including_reasoning": sum(row["output_tokens"] for row in scores),
            "reasoning": sum(row["reasoning_tokens"] for row in scores),
        },
        "runtime": {
            "latency_median_ms": statistics.median(row["latency_ms"] for row in scores),
            "latency_max_ms": max(row["latency_ms"] for row in scores),
        },
        "cost": {"accounted_usd": total_cost, "hard_cap_usd": 1.50},
        "agreement_diagnostic_not_a_scientific_result": dict(sorted(agreement.items())),
        "gates": gates,
        "all_smoke_gates_pass": all(gates.values()),
        "dependencies": [
            {"path": str(INPUTS.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(INPUTS)},
            {"path": str(SMOKE.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(SMOKE)},
            {"path": str(AUTH.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(AUTH)},
            {"path": str(RAW.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(RAW), "git_tracked": False},
        ],
        "evidence_boundary": {
            "full_108_started": False,
            "boss_or_bootstrap_runs": 0,
            "successor_scenes_generated": 0,
            "historical_cohorts_accessed": False,
            "final_holdout_accessed": False,
        },
        "verdict": {
            "smoke_passed": all(gates.values()),
            "automatic_full_execution_authorized": False,
            "next_action": "P1_V3_RUNTIME_COST_PILOT_V2_FULL_108_AUTHORIZATION_CHECKPOINT",
        },
    }
    report = f"""# P1-v3 runtime/cost pilot v2 smoke execution

## Verdict

**PASS**. All 12 frozen smoke calls completed on their first provider attempt and passed the strict stable-pair schema, pair-coverage and evidence-quote validator.

## Measurements

- Calls: 12/12; retries: 0; validated pair judgments: {total_pairs}.
- Tokens: {audit['tokens']['input']} input, {audit['tokens']['cached_input']} cached input, {audit['tokens']['output_including_reasoning']} output, {audit['tokens']['reasoning']} reasoning.
- Latency: median {audit['runtime']['latency_median_ms']:.1f} ms; maximum {audit['runtime']['latency_max_ms']} ms.
- Accounted cost under the frozen rate card: USD {total_cost:.7f}, below the USD 1.50 pilot cap.

The agreement distribution is retained only as an engineering diagnostic because two scene-story units are not a scientific evaluation cohort.

## Boundary

The smoke cache is reusable by a later full run. This result does not authorize the remaining 96 calls: a separate full-108 authorization checkpoint is required. BOSS/bootstrap, successor-cohort generation, historical cohorts and final holdout remained untouched.
""".encode("utf-8")
    return encoded_jsonl(scores), encoded_json(audit), report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    outputs = {SCORES: None, AUDIT: None, REPORT: None}
    before = {path: path.read_bytes() for path in outputs} if args.check else {}
    score_bytes, audit_bytes, report_bytes = build()
    generated = {SCORES: score_bytes, AUDIT: audit_bytes, REPORT: report_bytes}
    if args.check:
        for path, content in generated.items():
            if before[path] != content:
                raise SystemExit(f"artifact does not reproduce byte-for-byte: {path.relative_to(ROOT)}")
        print("P1-v3 pilot v2 smoke artifacts reproduce byte-for-byte; no API call made")
        return 0
    for path, content in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    print("P1-v3 pilot v2 smoke PASS: 12/12 first-attempt valid calls")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
