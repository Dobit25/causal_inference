from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import run_p1_v3_runtime_cost_pilot_v3 as runner


CONFIG = ROOT / "configs/p1_v3_runtime_cost_pilot_v3_successor.yaml"
AUTH = ROOT / "data/manifests/p1_v3_pilot_v3_live_authorization.json"
PARENT_RAW = ROOT / "results/raw/p1_v3_runtime_cost_pilot_v2/openai_calls.jsonl"
SUCCESSOR_RAW = ROOT / "results/raw/p1_v3_runtime_cost_pilot_v3/openai_calls.jsonl"
SCORES = ROOT / "data/manifests/p1_v3_pilot_v3_execution_scores.jsonl"
AUDIT = ROOT / "data/manifests/p1_v3_pilot_v3_execution_audit.json"
REPORT = ROOT / "reports/p1_v3_pilot_v3_execution.md"


def jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest().upper()


def sha256(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def encoded(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def encoded_jsonl(values: list[dict]) -> bytes:
    return b"".join(encoded(value) for value in values)


def build() -> dict[Path, bytes]:
    config, _, inputs, parent = runner.validate_successor(CONFIG)
    successor = jsonl(SUCCESSOR_RAW)
    if len(parent) != 20 or len(successor) != 88:
        raise RuntimeError("execution must contain exact 20 parent plus 88 successor responses")
    all_rows = parent + successor
    if len({row["call_id"] for row in all_rows}) != 108:
        raise RuntimeError("each frozen logical input must have exactly one completed observation")
    input_map = {row["call_id"]: row for row in inputs}
    if set(input_map) != {row["call_id"] for row in all_rows}:
        raise RuntimeError("completed calls do not cover the exact frozen input universe")

    scores = []
    valid_count = invalid_count = self_contradiction_count = 0
    pair_total = pair_usable = 0
    invalid_by_story = Counter()
    invalid_by_prompt = Counter()
    invalid_reasons = Counter()
    for row in all_rows:
        source = input_map[row["call_id"]]
        classification, error = runner.classify_response(row["raw_text"], source)
        expected_valid_status = row["status"] in {"completed", "completed_valid"}
        if (classification == "VALID") != expected_valid_status:
            raise RuntimeError(f"stored status and deterministic classifier disagree: {row['call_id']}")
        pair_count = len(source["pairs"])
        pair_total += pair_count
        if classification == "VALID":
            valid_count += 1
            pair_usable += pair_count
        else:
            invalid_count += 1
            invalid_by_story[source["story_variant"]] += 1
            invalid_by_prompt[source["prompt_variant"]] += 1
            reason = error or "unknown"
            invalid_reasons[reason] += 1
            if "direction conflicts with evidence_quote" in reason:
                self_contradiction_count += 1
        scores.append({
            "schema_version": "fourgraph.p1_v3_runtime_cost_pilot_v3_execution_score.v1",
            "call_id": row["call_id"],
            "pilot_id": source["pilot_id"],
            "story_variant": source["story_variant"],
            "prompt_variant": source["prompt_variant"],
            "source": "v2_parent" if row in parent else "v3_successor",
            "classification": classification,
            "invalid_reason": error,
            "directions_usable": classification == "VALID",
            "pair_opportunities": pair_count,
            "usable_pair_judgments": pair_count if classification == "VALID" else 0,
            "attempt": int(row["attempt"]),
            "model_snapshot": row["model_snapshot"],
            "request_id_sha256": sha256_bytes(str(row.get("request_id", "")).encode("utf-8")),
            "response_sha256": sha256_bytes(row["raw_text"].encode("utf-8")),
            "input_tokens": int(row["input_tokens"]),
            "cached_input_tokens": int(row["cached_input_tokens"]),
            "output_tokens": int(row["output_tokens"]),
            "reasoning_tokens": int(row["reasoning_tokens"]),
            "latency_ms": int(row["latency_ms"]),
            "accounted_cost_usd": float(row["accounted_cost_usd"]),
        })
    scores.sort(key=lambda row: next(i for i, value in enumerate(inputs) if value["call_id"] == row["call_id"]))

    total_cost = sum(row["accounted_cost_usd"] for row in scores)
    successor_cost = sum(row["accounted_cost_usd"] for row in scores if row["source"] == "v3_successor")
    call_coverage = valid_count / len(inputs)
    pair_coverage = pair_usable / pair_total
    audit = {
        "schema_version": "fourgraph.p1_v3_runtime_cost_pilot_v3_execution_audit.v1",
        "task": "P1_V3_RUNTIME_COST_PILOT_V3_REMAINING_88_EXECUTION",
        "status": "COMPLETE_MEASUREMENT_AVAILABLE",
        "counts": {
            "frozen_logical_inputs": 108,
            "parent_responses_reused": len(parent),
            "successor_responses_new": len(successor),
            "valid_responses": valid_count,
            "invalid_responses": invalid_count,
            "self_contradictory_responses": self_contradiction_count,
            "provider_attempts_total": len(all_rows),
            "transport_retries": sum(int(row["attempt"]) > 0 for row in all_rows),
            "pair_opportunities": pair_total,
            "usable_pair_judgments": pair_usable,
            "pair_opportunities_lost": pair_total - pair_usable,
        },
        "registered_metrics": {
            "valid_response_rate": valid_count / len(inputs),
            "self_contradiction_rate": self_contradiction_count / len(inputs),
            "invalid_response_rate": invalid_count / len(inputs),
            "call_coverage": call_coverage,
            "pair_coverage": pair_coverage,
            "call_coverage_lost": invalid_count / len(inputs),
            "pair_coverage_lost": (pair_total - pair_usable) / pair_total,
        },
        "diagnostics_not_selection_gates": {
            "invalid_by_story_variant": dict(sorted(invalid_by_story.items())),
            "invalid_by_prompt_variant": dict(sorted(invalid_by_prompt.items())),
            "invalid_reason_counts": dict(sorted(invalid_reasons.items())),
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
        "cost": {
            "parent_v2_usd": total_cost - successor_cost,
            "successor_incremental_usd": successor_cost,
            "total_usd": total_cost,
            "shared_hard_cap_usd": 1.50,
        },
        "execution_checks": {
            "all_108_inputs_observed_once": len(all_rows) == 108 and len({row["call_id"] for row in all_rows}) == 108,
            "all_invalid_responses_excluded_from_direction_use": all(not row["directions_usable"] for row in scores if row["classification"] == "INVALID"),
            "invalid_responses_retained_in_denominators": valid_count + invalid_count == 108,
            "no_semantic_corrective_retry": all(row["attempt"] == 0 for row in scores),
            "shared_cost_cap_respected": total_cost <= 1.50,
            "exact_model_snapshot": len({row["model_snapshot"] for row in scores}) == 1,
        },
        "dependencies": [
            {"path": str(CONFIG.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(CONFIG)},
            {"path": str(AUTH.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(AUTH)},
            {"path": str(PARENT_RAW.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(PARENT_RAW), "git_tracked": False},
            {"path": str(SUCCESSOR_RAW.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(SUCCESSOR_RAW), "git_tracked": False},
        ],
        "evidence_boundary": {
            "boss_or_bootstrap_runs": 0,
            "successor_scenes_generated": 0,
            "historical_cohorts_accessed": False,
            "final_holdout_accessed": False,
            "model_prompt_schema_or_inputs_changed": False,
        },
        "verdict": {
            "runtime_cost_measurement_complete": True,
            "semantic_reliability_measurement_complete": True,
            "automatic_scaleup_authorized": False,
            "reason": "no_preregistered_scaleup_gate_for_observed_INVALID_rate",
            "next_action": "review_pilot_measurements_and_register_a_scaleup_GO_NO_GO_decision",
        },
    }
    report = f"""# P1-v3 runtime/cost pilot v3 execution

## Verdict

**COMPLETE_MEASUREMENT_AVAILABLE**. All 108 frozen logical inputs now have exactly one observed response: 98 VALID and 10 INVALID. INVALID responses were not repaired, retried or used for direction evidence, but remain in every registered denominator.

## Reliability and coverage

- Valid-response rate / call coverage: {valid_count}/108 = {call_coverage:.2%}.
- Self-contradiction rate: {self_contradiction_count}/108 = {self_contradiction_count / 108:.2%}.
- Overall INVALID rate: {invalid_count}/108 = {invalid_count / 108:.2%}.
- Pair coverage: {pair_usable}/{pair_total} = {pair_coverage:.2%}; {pair_total - pair_usable} pair opportunities ({(pair_total - pair_usable) / pair_total:.2%}) were lost because their whole-graph responses were INVALID.

Diagnostics: INVALID responses occurred in {dict(sorted(invalid_by_story.items()))} by story variant and {dict(sorted(invalid_by_prompt.items()))} by prompt variant. These are descriptive diagnostics, not post-hoc selection gates.

## Runtime, tokens and cost

- Provider responses: 108 total, including 20 reused parent responses and 88 successor calls; transport retries: 0.
- Tokens: {audit['tokens']['input']} input, {audit['tokens']['cached_input']} cached input, {audit['tokens']['output_including_reasoning']} output, {audit['tokens']['reasoning']} reasoning.
- Latency: median {audit['runtime']['latency_median_ms']:.1f} ms; maximum {audit['runtime']['latency_max_ms']} ms.
- Cost: USD {successor_cost:.8f} incremental and USD {total_cost:.8f} cumulative, below the shared USD 1.50 cap.

## Boundary

This completes the engineering/reliability pilot but does not automatically authorize the 840-scene scale-up because no scale-up threshold for the observed INVALID rate was preregistered. BOSS/bootstrap, successor cohorts, historical cohorts and final holdout remained untouched. The next step is a separately frozen scale-up GO/NO-GO decision.
""".encode("utf-8")
    return {SCORES: encoded_jsonl(scores), AUDIT: encoded(audit), REPORT: report}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generated = build()
    if args.check:
        for path, content in generated.items():
            if path.read_bytes() != content:
                raise SystemExit(f"artifact does not reproduce byte-for-byte: {path.relative_to(ROOT)}")
        print("P1-v3 pilot v3 execution artifacts reproduce byte-for-byte; no API call made")
        return 0
    for path, content in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    print("P1-v3 pilot v3 complete: 98 VALID, 10 INVALID across 108 responses")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
