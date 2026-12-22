from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.semantic_pair_contract_v2 import (
    StablePair,
    StablePairContractError,
    validate_stable_pair_response,
)


INPUTS = ROOT / "data/manifests/p1_v3_pilot_v2_input_manifest.jsonl"
SMOKE = ROOT / "data/manifests/p1_v3_pilot_v2_smoke_manifest.jsonl"
AUTH = ROOT / "data/manifests/p1_v3_pilot_v2_full_108_authorization.json"
RAW = ROOT / "results/raw/p1_v3_runtime_cost_pilot_v2/openai_calls.jsonl"
SCORES = ROOT / "data/manifests/p1_v3_pilot_v2_full_108_execution_scores.jsonl"
AUDIT = ROOT / "data/manifests/p1_v3_pilot_v2_full_108_execution_audit.json"
REPORT = ROOT / "reports/p1_v3_pilot_v2_full_108_execution.md"
MODEL = "gpt-5.4-nano-2026-03-17"


def rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest().upper()


def sha256(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def encoded(value: object) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def encoded_jsonl(values: list[dict]) -> bytes:
    return b"".join(encoded(value) for value in values)


def stable_pairs(source: dict) -> list[StablePair]:
    return [StablePair(
        pair_id=pair["pair_id"], node_a_alias=pair["A"], node_b_alias=pair["B"],
        node_a_id=pair["node_A_id"], node_b_id=pair["node_B_id"],
    ) for pair in source["pairs"]]


def build() -> tuple[bytes, bytes, bytes]:
    inputs_list = rows(INPUTS)
    inputs = {row["call_id"]: row for row in inputs_list}
    frozen_order = [row["call_id"] for row in inputs_list]
    smoke_order = [row["call_id"] for row in rows(SMOKE)]
    smoke_ids = set(smoke_order)
    raw = rows(RAW)
    auth = json.loads(AUTH.read_text(encoding="utf-8"))
    if len(inputs_list) != 108 or len(smoke_ids) != 12 or auth["maximum_new_logical_calls"] != 96:
        raise RuntimeError("frozen full-run scope mismatch")
    if len(raw) != 20 or len({(row["call_id"], row["attempt"]) for row in raw}) != 20:
        raise RuntimeError("expected exact 20-record append-only stopped cache")
    expected_cache_order = smoke_order + [call_id for call_id in frozen_order if call_id not in smoke_ids]
    if [row["call_id"] for row in raw] != expected_cache_order[:20]:
        raise RuntimeError("execution did not stop at the expected frozen target boundary")
    if any(row["model_snapshot"] != MODEL for row in raw):
        raise RuntimeError("model snapshot drift")

    score_rows = []
    terminal = []
    completed = 0
    validated_pairs = 0
    frozen_position = {call_id: position for position, call_id in enumerate(frozen_order, 1)}
    for row in raw:
        source = inputs[row["call_id"]]
        parsed = json.loads(row["raw_text"])
        valid, error = True, None
        try:
            derived = validate_stable_pair_response(parsed, stable_pairs(source), source["story"])
            validated_pairs += len(derived)
        except StablePairContractError as exc:
            valid, error = False, str(exc)
        if row["status"] == "completed":
            if not valid:
                raise RuntimeError(f"completed cache entry is no longer valid: {row['call_id']}")
            completed += 1
        else:
            terminal.append(row)
            if valid or row["status"] != "terminal_response_contract_error":
                raise RuntimeError("terminal record classification mismatch")
            if row.get("retryable") is not False or int(row["attempt"]) != 0:
                raise RuntimeError("terminal semantic failure must stop without retry")
            if error != row.get("error_message"):
                raise RuntimeError("terminal validator error drift")
        score_rows.append({
            "schema_version": "fourgraph.p1_v3_pilot_v2_full_execution_score.v1",
            "frozen_input_order": frozen_position[row["call_id"]],
            "call_id": row["call_id"],
            "pilot_id": source["pilot_id"],
            "story_variant": source["story_variant"],
            "prompt_variant": source["prompt_variant"],
            "cache_origin": "smoke" if row["call_id"] in smoke_ids else "full_new",
            "attempt": int(row["attempt"]),
            "status": row["status"],
            "strict_contract_valid": valid,
            "validation_error": error,
            "pair_judgments_if_valid": len(source["pairs"]) if valid else 0,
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

    if len(terminal) != 1:
        raise RuntimeError("expected exactly one classified terminal semantic failure")
    failure = terminal[0]
    total_cost = sum(row["accounted_cost_usd"] for row in score_rows)
    new_rows = [row for row in score_rows if row["cache_origin"] == "full_new"]
    new_completed = sum(row["strict_contract_valid"] for row in new_rows)
    gates = {
        "completed_logical_calls_108": completed == 108,
        "final_parse_schema_pair_quote_success_100_percent": completed == 108 and not terminal,
        "first_attempt_contract_success_at_least_95_percent": new_completed / len(new_rows) >= 0.95,
        "retry_rate_at_most_5_percent": sum(row["attempt"] > 0 for row in score_rows) / len(score_rows) <= 0.05,
        "exact_model_snapshot_100_percent": all(row["model_snapshot"] == MODEL for row in score_rows),
        "unclassified_terminal_failures_zero": True,
        "hard_cost_cap_usd_1_50_respected": total_cost <= 1.50,
    }
    audit = {
        "schema_version": "fourgraph.p1_v3_pilot_v2_full_108_execution_audit.v1",
        "task": "P1_V3_RUNTIME_COST_PILOT_V2_FULL_108_EXECUTION",
        "status": "STOPPED_FAIL_CLOSED_REDESIGN_REQUIRED",
        "pilot_completed": False,
        "counts": {
            "frozen_logical_inputs": 108,
            "smoke_cache_reused": 12,
            "new_provider_responses": len(new_rows),
            "new_completed_logical_calls": new_completed,
            "total_completed_logical_calls": completed,
            "terminal_semantic_failures": len(terminal),
            "unstarted_logical_inputs": 108 - len(raw),
            "incomplete_logical_inputs_total": 108 - completed,
            "validated_pair_judgments": validated_pairs,
            "provider_attempts_total_including_smoke": len(raw),
            "retries": sum(row["attempt"] > 0 for row in score_rows),
        },
        "terminal_failure": {
            "call_id": failure["call_id"],
            "attempt": failure["attempt"],
            "error_type": failure["error_type"],
            "error_message": failure["error_message"],
            "retryable": failure["retryable"],
            "response_sha256": sha256_bytes(failure["raw_text"].encode("utf-8")),
        },
        "tokens": {
            "input": sum(row["input_tokens"] for row in score_rows),
            "cached_input": sum(row["cached_input_tokens"] for row in score_rows),
            "output_including_reasoning": sum(row["output_tokens"] for row in score_rows),
            "reasoning": sum(row["reasoning_tokens"] for row in score_rows),
        },
        "runtime": {
            "latency_median_ms": statistics.median(row["latency_ms"] for row in score_rows),
            "latency_max_ms": max(row["latency_ms"] for row in score_rows),
        },
        "cost": {
            "total_observed_usd_including_smoke": total_cost,
            "new_full_execution_usd": sum(row["accounted_cost_usd"] for row in new_rows),
            "shared_hard_cap_usd": 1.50,
            "full_108_projection_usd": None,
            "projection_reason": "not_estimated_from_incomplete_failure_selected_sample",
        },
        "gates": gates,
        "all_full_gates_pass": all(gates.values()),
        "dependencies": [
            {"path": str(INPUTS.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(INPUTS)},
            {"path": str(AUTH.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(AUTH)},
            {"path": str(RAW.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(RAW), "git_tracked": False},
        ],
        "evidence_boundary": {
            "boss_or_bootstrap_runs": 0,
            "successor_scenes_generated": 0,
            "historical_cohorts_accessed": False,
            "final_holdout_accessed": False,
            "prompt_model_or_validator_changed_during_run": False,
        },
        "verdict": {
            "engineering_full_pilot_feasible": False,
            "continue_current_full_execution": False,
            "automatic_retry_terminal_item": False,
            "continue_to_successor_study": False,
            "next_action": "register_successor_pilot_version_or_revise_semantic_output_contract_without_reusing_this_failed_run_as_a_pass",
        },
    }
    report = f"""# P1-v3 runtime/cost pilot v2 full-108 execution

## Verdict

**STOPPED_FAIL_CLOSED_REDESIGN_REQUIRED**. The runner reused all 12 frozen smoke responses, made 8 new provider calls and stopped on the first terminal semantic-contract failure. It did not continue to the remaining inputs.

## Execution result

- Valid completed calls: {completed}/108 total, comprising 12 cached smoke calls and {new_completed} new calls.
- Terminal call: `{failure['call_id']}` on attempt 0. The selected direction contradicted the exact evidence quote, so the registered validator classified the response as non-retryable.
- Unstarted inputs: {audit['counts']['unstarted_logical_inputs']}; total inputs still lacking a valid response: {audit['counts']['incomplete_logical_inputs_total']}.
- Validated pair judgments before stop: {validated_pairs}.
- Tokens including smoke: {audit['tokens']['input']} input and {audit['tokens']['output_including_reasoning']} output; reasoning tokens: {audit['tokens']['reasoning']}.
- Observed cumulative cost: USD {total_cost:.8f}; the 8 new responses cost USD {audit['cost']['new_full_execution_usd']:.8f}, below the shared USD 1.50 cap.

This is not an API transport incident and must not be retried under the frozen policy. No full-study cost projection is reported from the incomplete, failure-selected sample.

## Boundary

No BOSS/bootstrap job, successor cohort, historical cohort or final holdout was opened. Prompt, model, validator and gates were not changed during execution. Continuing requires a separately registered successor pilot design; this stopped run cannot be relabeled as a pass.
""".encode("utf-8")
    return encoded_jsonl(score_rows), encoded(audit), report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generated = dict(zip((SCORES, AUDIT, REPORT), build()))
    if args.check:
        for path, content in generated.items():
            if path.read_bytes() != content:
                raise SystemExit(f"artifact does not reproduce byte-for-byte: {path.relative_to(ROOT)}")
        print("P1-v3 pilot v2 stopped-full artifacts reproduce byte-for-byte; no API call made")
        return 0
    for path, content in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    print("P1-v3 pilot v2 full execution stopped fail-closed: 19/108 valid, one terminal semantic failure")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
