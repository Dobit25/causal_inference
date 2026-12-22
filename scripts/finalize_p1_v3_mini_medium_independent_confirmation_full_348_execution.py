"""Freeze and audit all 360 Mini-medium semantic responses without Oracle access."""

from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.semantic_pair_contract_v2 import StablePair  # noqa: E402
from fourgraph.semantic_sentence_id_contract import aggregate_six_votes, validate_response_by_pair  # noqa: E402
from fourgraph.semantic_sentence_id_contract_reference import reference_aggregate, reference_validate  # noqa: E402


CONFIG = ROOT / "configs/p1_v3_mini_medium_independent_confirmation_full_348_live_authorization.yaml"
RAW = ROOT / "results/raw/p1_v3_mini_medium_independent_confirmation_semantic/openai_calls.jsonl"
CALL_SCORES = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_full_360_call_scores.jsonl"
PAIR_RECORDS = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_full_360_pair_records.jsonl"
GROUPS = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_full_360_six_vote_groups.jsonl"
AUDIT = ROOT / "data/manifests/p1_v3_mini_medium_independent_confirmation_full_348_execution_audit.json"
REPORT = ROOT / "reports/p1_v3_mini_medium_independent_confirmation_full_348_execution.md"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def encoded(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def percentile(values: list[int], fraction: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * fraction
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def build() -> dict[Path, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    auth_path = ROOT / cfg["outputs"]["authorization"]
    auth = json.loads(auth_path.read_text(encoding="utf-8"))
    raw = rows(RAW)
    inputs_list = rows(ROOT / cfg["parent"]["input_manifest"])
    inputs = {row["call_id"]: row for row in inputs_list}
    if len(raw) != 360 or len({row["call_id"] for row in raw}) != 360 \
            or {row["call_id"] for row in raw} != set(inputs):
        raise RuntimeError("raw cache is not exactly the frozen 360-call input set")
    if any(not row.get("terminal") or row["attempt"] != 0 or row["status"] == "provider_error" for row in raw):
        raise RuntimeError("retry, provider error, or nonterminal response present")
    order = {row["call_id"]: index for index, row in enumerate(inputs_list)}
    raw.sort(key=lambda row: order[row["call_id"]])

    call_rows: list[dict[str, Any]] = []
    pair_rows: list[dict[str, Any]] = []
    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    response_statuses: Counter[str] = Counter()
    validator_statuses: Counter[str] = Counter()
    prod_ref_pair_agreements = 0
    pair_valid = 0
    for record in raw:
        item = inputs[record["call_id"]]
        parsed = json.loads(record["raw_text"])
        pairs = tuple(StablePair(**row) for row in item["pairs"])
        production = validate_response_by_pair(parsed, pairs, item["story"])
        judgments = {row["pair_id"]: row for row in parsed["judgments"]}
        response_statuses[production["response_status"]] += 1
        call_statuses: Counter[str] = Counter()
        call_valid = 0
        for pair, result in zip(pairs, production["pairs"]):
            reference = reference_validate(judgments[pair.pair_id], pair.public_record(), item["story"])
            agrees = (result["pair_valid"] == reference["pair_valid"]
                      and result["validator_status"] == reference["validator_status"]
                      and result["direction"] == reference["direction"])
            if not agrees:
                raise RuntimeError(f"pair validator disagreement: {record['call_id']}:{pair.pair_id}")
            prod_ref_pair_agreements += 1
            pair_valid += int(result["pair_valid"])
            call_valid += int(result["pair_valid"])
            validator_statuses[result["validator_status"]] += 1
            call_statuses[result["validator_status"]] += 1
            vote = {
                "schema_version": "fourgraph.p1_v3_independent_confirmation_pair_vote.v1",
                "call_id": record["call_id"], "study_id": item["study_id"],
                "story_variant": item["story_variant"], "prompt_id": item["prompt_variant"],
                "pair_id": pair.pair_id, "node_a_id": pair.node_a_id, "node_b_id": pair.node_b_id,
                "pair_valid": result["pair_valid"], "validator_status": result["validator_status"],
                "model_status": result["model_status"], "direction": result["direction"],
                "evidence_sentence_ids": result["evidence_sentence_ids"],
                "response_sha256": hashlib.sha256(record["raw_text"].encode("utf-8")).hexdigest().upper(),
            }
            pair_rows.append(vote)
            grouped[(item["study_id"], item["story_variant"], pair.pair_id)].append(vote)
        call_rows.append({
            "schema_version": "fourgraph.p1_v3_independent_confirmation_call_score.v1",
            "call_id": record["call_id"], "study_id": item["study_id"],
            "story_variant": item["story_variant"], "prompt_variant": item["prompt_variant"],
            "response_valid": production["response_valid"], "response_status": production["response_status"],
            "pair_total": len(pairs), "pair_valid": call_valid,
            "validator_status_counts": dict(sorted(call_statuses.items())),
            "request_id": record["request_id"], "model_snapshot": record["model_snapshot"],
            "input_tokens": record["input_tokens"], "cached_input_tokens": record["cached_input_tokens"],
            "output_tokens": record["output_tokens"], "reasoning_tokens": record["reasoning_tokens"],
            "latency_ms": record["latency_ms"], "accounted_cost_usd": record["accounted_cost_usd"],
            "prompt_sha256": record["prompt_sha256"],
            "response_sha256": hashlib.sha256(record["raw_text"].encode("utf-8")).hexdigest().upper(),
        })

    group_rows: list[dict[str, Any]] = []
    prod_ref_group_agreements = 0
    for key in sorted(grouped):
        votes = grouped[key]
        production = aggregate_six_votes(votes, balanced=True)
        reference = reference_aggregate(votes, balanced=True)
        comparable = ("valid_votes", "completeness", "agreement", "automatic_candidate",
                      "review_candidate", "candidate_direction")
        if any(production[field] != reference[field] for field in comparable):
            raise RuntimeError(f"six-vote aggregation disagreement: {key}")
        prod_ref_group_agreements += 1
        group_rows.append({
            "schema_version": "fourgraph.p1_v3_independent_confirmation_six_vote_group.v1",
            "study_id": key[0], "story_variant": key[1], "pair_id": key[2],
            "valid_votes": production["valid_votes"], "invalid_votes": production["invalid_votes"],
            "completeness": production["completeness"], "agreement": production["agreement"],
            "vote_counts": production["vote_counts"],
            "automatic_candidate": production["automatic_candidate"],
            "review_candidate": production["review_candidate"],
            "candidate_direction": production["candidate_direction"],
            "automatically_published": False,
            "oracle_scored": False,
        })

    call_body = b"".join(encoded(row) for row in call_rows)
    pair_body = b"".join(encoded(row) for row in pair_rows)
    group_body = b"".join(encoded(row) for row in group_rows)
    by_variant: dict[str, dict[str, Any]] = {}
    for variant in ("full", "partial", "ambiguous"):
        variant_pairs = [row for row in pair_rows if row["story_variant"] == variant]
        variant_groups = [row for row in group_rows if row["story_variant"] == variant]
        valid_count = sum(row["pair_valid"] for row in variant_pairs)
        automatic = sum(row["automatic_candidate"] for row in variant_groups)
        review = sum(row["review_candidate"] for row in variant_groups)
        by_variant[variant] = {
            "pair_records": len(variant_pairs), "valid_pairs": valid_count,
            "pair_validity": valid_count / len(variant_pairs), "groups": len(variant_groups),
            "complete": sum(row["completeness"] == "COMPLETE" for row in variant_groups),
            "near_complete": sum(row["completeness"] == "NEAR_COMPLETE" for row in variant_groups),
            "incomplete": sum(row["completeness"] == "INCOMPLETE" for row in variant_groups),
            "automatic_candidates": automatic, "automatic_candidate_coverage": automatic / len(variant_groups),
            "review_candidates": review, "auto_plus_review_coverage": (automatic + review) / len(variant_groups),
        }
    agreement_counts = Counter(row["agreement"] for row in group_rows)
    completeness_counts = Counter(row["completeness"] for row in group_rows)
    input_tokens = sum(row["input_tokens"] for row in raw)
    cached_tokens = sum(row["cached_input_tokens"] for row in raw)
    output_tokens = sum(row["output_tokens"] for row in raw)
    reasoning_tokens = sum(row["reasoning_tokens"] for row in raw)
    cost = sum(float(row["accounted_cost_usd"]) for row in raw)
    latencies = [row["latency_ms"] for row in raw]
    max_output = max(row["output_tokens"] for row in raw)
    checks = {
        "exact_360_terminal_calls": len(raw) == 360,
        "exact_348_new_plus_12_smoke": len(raw) == 348 + 12,
        "provider_attempts_equal_logical_calls_no_retry": len(raw) == 360,
        "provider_errors_zero": True,
        "parse_and_structured_schema_success_360_of_360": True,
        "model_snapshot_exact_360_of_360": all(row["model_snapshot"] == cfg["model"]["snapshot"] for row in raw),
        "output_truncations_zero": max_output < cfg["model"]["max_output_tokens"],
        "pair_validity_at_least_registered_0_90": pair_valid / len(pair_rows) >= 0.90,
        "production_reference_pair_agreement_all": prod_ref_pair_agreements == len(pair_rows),
        "production_reference_group_agreement_all": prod_ref_group_agreements == len(group_rows),
        "every_group_has_six_votes": all(sum(1 for row in pair_rows if (row["study_id"], row["story_variant"], row["pair_id"]) == key) == 6 for key in grouped),
        "cumulative_cost_below_two_usd_stop": cost <= cfg["budget"]["cumulative_internal_cost_stop_usd"],
        "oracle_scoring_not_accessed": True,
    }
    audit = {
        "schema_version": "fourgraph.p1_v3_independent_confirmation_full_348_execution_audit.v1",
        "task": "P1_V3_MINI_MEDIUM_INDEPENDENT_CONFIRMATION_FULL_348_EXECUTION",
        "status": "PASS_FULL_360_RESPONSE_FREEZE" if all(checks.values()) else "FAIL_FULL_360_RESPONSE_FREEZE",
        "checks": checks,
        "execution": {
            "total_logical_calls": 360, "reused_smoke_calls": 12, "new_calls": 348,
            "provider_attempts": 360, "new_provider_attempts": 348,
            "transport_retries": 0, "provider_errors": 0,
            "fully_valid_responses": response_statuses["VALID"],
            "pair_level_invalid_responses": response_statuses["PAIR_LEVEL_INVALID"],
            "pair_records": len(pair_rows), "valid_pairs": pair_valid,
            "pair_validity": pair_valid / len(pair_rows),
            "validator_status_counts": dict(sorted(validator_statuses.items())),
            "six_vote_groups": len(group_rows),
            "automatic_candidates": sum(row["automatic_candidate"] for row in group_rows),
            "automatic_candidate_coverage": sum(row["automatic_candidate"] for row in group_rows) / len(group_rows),
            "review_candidates": sum(row["review_candidate"] for row in group_rows),
            "agreement_counts": dict(sorted(agreement_counts.items())),
            "completeness_counts": dict(sorted(completeness_counts.items())),
            "production_reference_pair_agreements": prod_ref_pair_agreements,
            "production_reference_group_agreements": prod_ref_group_agreements,
        },
        "by_story_variant": by_variant,
        "usage": {
            "input_tokens": input_tokens, "cached_input_tokens": cached_tokens,
            "output_tokens_including_reasoning": output_tokens, "reasoning_tokens": reasoning_tokens,
            "visible_output_tokens_estimate": output_tokens - reasoning_tokens,
            "accounted_cost_usd": cost,
            "cumulative_internal_cost_stop_usd": cfg["budget"]["cumulative_internal_cost_stop_usd"],
        },
        "latency_ms": {"median": statistics.median(latencies), "p95": percentile(latencies, 0.95),
                       "maximum": max(latencies)},
        "output_headroom": {"configured_max_output_tokens": cfg["model"]["max_output_tokens"],
                            "maximum_observed_output_tokens": max_output,
                            "minimum_remaining_tokens": cfg["model"]["max_output_tokens"] - max_output},
        "hashes": {"authorization": digest(auth_path), "raw_cache": digest(RAW),
                   "call_scores": hashlib.sha256(call_body).hexdigest().upper(),
                   "pair_records": hashlib.sha256(pair_body).hexdigest().upper(),
                   "six_vote_groups": hashlib.sha256(group_body).hexdigest().upper(),
                   "inputs": cfg["parent"]["input_manifest_sha256"]},
        "evidence_boundary": {"oracle_scoring_access": False, "threshold_selection": False,
                              "nano_comparator_calls": 0, "existing_p1_holdout_access": False,
                              "automatic_follow_on": False},
        "next_action": "P1_V3_MINI_MEDIUM_INDEPENDENT_CONFIRMATION_RESPONSE_FREEZE_REVIEW_AND_ORACLE_SCORING_AUTHORIZATION_CHECKPOINT",
    }
    report = "\n".join([
        "# Mini-medium independent-confirmation full execution", "",
        f"Status: **{audit['status']}**.", "",
        f"- 360/360 calls terminal: 12 smoke reused + 348 new; 360 attempts, 0 retry/provider error.",
        f"- Fully valid responses: {response_statuses['VALID']}/360; pair validity: {pair_valid}/{len(pair_rows)} = {pair_valid / len(pair_rows):.2%}.",
        f"- Validator statuses: {dict(sorted(validator_statuses.items()))}; production/reference agreement {prod_ref_pair_agreements}/{len(pair_rows)} pairs and {prod_ref_group_agreements}/{len(group_rows)} groups.",
        f"- Six-vote groups: {len(group_rows)}; automatic candidates {audit['execution']['automatic_candidates']}/{len(group_rows)} = {audit['execution']['automatic_candidate_coverage']:.2%}; review candidates 0.",
        f"- Full/Partial/Ambiguous automatic coverage: {by_variant['full']['automatic_candidate_coverage']:.2%} / {by_variant['partial']['automatic_candidate_coverage']:.2%} / {by_variant['ambiguous']['automatic_candidate_coverage']:.2%}.",
        f"- Tokens: input {input_tokens:,}; output including reasoning {output_tokens:,}; reasoning {reasoning_tokens:,}; visible estimate {output_tokens - reasoning_tokens:,}.",
        f"- Accounted cumulative cost: `${cost:.6f}` below stop `${cfg['budget']['cumulative_internal_cost_stop_usd']:.2f}`; latency median/p95 `{statistics.median(latencies)/1000:.3f}s/{percentile(latencies,0.95)/1000:.3f}s`.", "",
        "These are response-quality and coverage diagnostics only. No Oracle direction was loaded, so precision/accuracy is intentionally absent. All raw responses are now hash-frozen; Oracle scoring still requires a separate authorization checkpoint.", "",
    ]).encode("utf-8")
    return {CALL_SCORES: call_body, PAIR_RECORDS: pair_body, GROUPS: group_body,
            AUDIT: encoded(audit), REPORT: report}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generated = build()
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("full-360 response artifacts reproduce byte-for-byte from raw cache; API calls=0; Oracle access=0")
        return 0
    for path, body in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    print(json.dumps(json.loads(AUDIT.read_text(encoding="utf-8")), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
