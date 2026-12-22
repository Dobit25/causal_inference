"""Finalize the completed A1/B/C engineering runtime/cost pilot offline."""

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
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "src"))

import run_p1_v3_comparison_runtime_cost_pilot as runner
from fourgraph.p1_t21 import parse_preference_response
from fourgraph.partial_graph import PartialGraph
from fourgraph.semantic_pair_contract_v2 import StablePair
from fourgraph.semantic_pair_contract_v3 import validate_response_by_pair


CONFIG = ROOT / "configs/p1_v3_comparison_runtime_cost_pilot_live_preflight.yaml"
AUTH = ROOT / "data/manifests/p1_v3_comparison_runtime_cost_pilot_live_authorization.json"
RAW_ROOT = ROOT / "results/raw/p1_v3_comparison_runtime_cost_pilot"
SCORES = ROOT / "data/manifests/p1_v3_comparison_runtime_cost_pilot_execution_scores.jsonl"
AUDIT = ROOT / "data/manifests/p1_v3_comparison_runtime_cost_pilot_execution_audit.json"
REPORT = ROOT / "reports/p1_v3_comparison_runtime_cost_pilot_execution.md"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def encoded(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * q
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def build_inputs() -> list[dict[str, Any]]:
    cfg, plans = runner.validate_frozen(CONFIG)
    blueprints = runner.build_blueprints(cfg, plans)
    _, bundles, _ = runner.materialize(cfg, blueprints)
    statistical = jsonl(RAW_ROOT / "statistical_fits.jsonl")
    by_key = {(row["pilot_id"], row["kind"], int(row["repetition"])): row for row in statistical}
    if len(statistical) != 279 or len(by_key) != 279:
        raise RuntimeError("statistical cache must contain exactly 279 unique fits")
    single: dict[str, Any] = {}
    bootstrap: dict[str, Any] = {}
    for pilot_id, blueprint in blueprints.items():
        single[pilot_id] = PartialGraph.build(**by_key[(pilot_id, "single", -1)]["graph"])
        graphs = [PartialGraph.build(**by_key[(pilot_id, "bootstrap", index)]["graph"]) for index in range(30)]
        bootstrap[pilot_id] = runner.build_pilot_stability_candidates(
            blueprint.contract_scene_id, blueprint.dag.nodes, graphs
        )
    return runner.build_semantic_inputs(cfg, blueprints, bundles, single, bootstrap)


def build() -> dict[Path, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    raw_calls = jsonl(RAW_ROOT / "openai_calls.jsonl")
    if len(raw_calls) != 180 or len({row["call_id"] for row in raw_calls}) != 180:
        raise RuntimeError("semantic cache must contain exactly 180 unique attempts/calls")
    if any(row["attempt"] != 0 or not row["status"].startswith("completed_") for row in raw_calls):
        raise RuntimeError("pilot unexpectedly contains retry or incomplete provider records")
    inputs = build_inputs()
    input_map = {row["call_id"]: row for row in inputs}
    if len(inputs) != 180 or set(input_map) != {row["call_id"] for row in raw_calls}:
        raise RuntimeError("raw calls do not cover the exact rebuilt input universe")

    response_counts = Counter()
    pair_counts = Counter()
    invalid_reasons = Counter()
    by_kind: dict[str, Counter] = defaultdict(Counter)
    by_story: dict[str, Counter] = defaultdict(Counter)
    scores: list[dict[str, Any]] = []
    for observation in raw_calls:
        source = input_map[observation["call_id"]]
        kind = source["kind"]
        response_counts[observation["status"]] += 1
        by_kind[kind][observation["status"]] += 1
        by_story[source["story_variant"]][observation["status"]] += 1
        parsed = json.loads(observation["raw_text"])
        pair_total = pair_valid = 0
        status_counts: Counter = Counter()
        reasons: Counter = Counter()
        if kind == "A1":
            parent = PartialGraph.build(**source["parent_graph"])
            _, preferences = parse_preference_response(
                observation["raw_text"], source["alias_by_node"], parent
            )
            pair_total = pair_valid = len(preferences)
            status_counts["PREFERENCE_VALID"] = pair_valid
        else:
            pairs = tuple(StablePair(**row) for row in source["pairs"])
            validation = validate_response_by_pair(parsed, pairs, source["story"])
            pair_total = len(validation["pairs"])
            for pair in validation["pairs"]:
                if pair["pair_valid"]:
                    pair_valid += 1
                    status_counts[str(pair["status"])] += 1
                else:
                    reason = str(pair["invalid_reason"])
                    reasons[reason] += 1
                    invalid_reasons[reason] += 1
            stored_valid = observation["status"] == "completed_valid"
            if stored_valid != bool(validation["response_valid"]):
                raise RuntimeError(f"stored/independent response validity mismatch: {observation['call_id']}")
        pair_counts["total"] += pair_total
        pair_counts["valid"] += pair_valid
        pair_counts["invalid"] += pair_total - pair_valid
        scores.append({
            "schema_version": "fourgraph.p1_v3_comparison_runtime_cost_pilot_execution_score.v1",
            "call_id": observation["call_id"], "pilot_id": source["pilot_id"],
            "kind": kind, "story_variant": source["story_variant"],
            "prompt_variant": source["prompt_variant"], "response_status": observation["status"],
            "response_valid": observation["status"] == "completed_valid",
            "pair_total": pair_total, "pair_valid": pair_valid, "pair_invalid": pair_total - pair_valid,
            "pair_status_counts": dict(sorted(status_counts.items())),
            "invalid_reason_counts": dict(sorted(reasons.items())),
            "input_tokens": observation["input_tokens"], "cached_input_tokens": observation["cached_input_tokens"],
            "output_tokens": observation["output_tokens"], "reasoning_tokens": observation["reasoning_tokens"],
            "latency_ms": observation["latency_ms"], "accounted_cost_usd": observation["accounted_cost_usd"],
            "request_id_sha256": hashlib.sha256(str(observation.get("request_id", "")).encode()).hexdigest().upper(),
            "response_sha256": hashlib.sha256(observation["raw_text"].encode()).hexdigest().upper(),
        })
    order = {row["call_id"]: i for i, row in enumerate(inputs)}
    scores.sort(key=lambda row: order[row["call_id"]])

    statistical = jsonl(RAW_ROOT / "statistical_fits.jsonl")
    single_times = [float(row["fit_seconds"]) for row in statistical if row["kind"] == "single"]
    bootstrap_times = [float(row["fit_seconds"]) for row in statistical if row["kind"] == "bootstrap"]
    latencies = [float(row["latency_ms"]) for row in raw_calls]
    token_metrics = {
        "input": sum(int(row["input_tokens"]) for row in raw_calls),
        "cached_input": sum(int(row["cached_input_tokens"]) for row in raw_calls),
        "output_including_reasoning": sum(int(row["output_tokens"]) for row in raw_calls),
        "reasoning": sum(int(row["reasoning_tokens"]) for row in raw_calls),
    }
    cost = sum(float(row["accounted_cost_usd"]) for row in raw_calls)
    scaleup_calls = 15120
    scaleup_fits = 168000
    scaleup_factor = scaleup_calls / 180
    raw_files = sorted(path for path in RAW_ROOT.rglob("*") if path.is_file())
    score_bytes = b"".join(encoded(row) for row in scores)
    audit = {
        "schema_version": "fourgraph.p1_v3_comparison_runtime_cost_pilot_execution_audit.v1",
        "task": "P1_V3_COMPARISON_RUNTIME_COST_PILOT_EXECUTION",
        "status": "COMPLETE_ENGINEERING_MEASUREMENT",
        "counts": {
            "pilot_scenes": 9, "single_boss_fits": 9, "bootstrap_boss_fits": 270,
            "semantic_logical_calls": 180, "provider_attempts": 180, "provider_errors": 0,
            "transport_retries": 0, "response_valid": response_counts["completed_valid"],
            "response_invalid": response_counts["completed_pair_invalid"],
            "pair_total": pair_counts["total"], "pair_valid": pair_counts["valid"],
            "pair_invalid": pair_counts["invalid"],
        },
        "rates": {
            "response_validity": response_counts["completed_valid"] / 180,
            "pair_validity": pair_counts["valid"] / pair_counts["total"],
            "pair_coverage_lost": pair_counts["invalid"] / pair_counts["total"],
        },
        "response_by_kind": {key: dict(sorted(value.items())) for key, value in sorted(by_kind.items())},
        "response_by_story_variant": {key: dict(sorted(value.items())) for key, value in sorted(by_story.items())},
        "pair_invalid_reasons": dict(sorted(invalid_reasons.items())),
        "runtime": {
            "single_boss_fit_seconds_median": statistics.median(single_times),
            "single_boss_fit_seconds_p95": percentile(single_times, 0.95),
            "bootstrap_boss_fit_seconds_median": statistics.median(bootstrap_times),
            "bootstrap_boss_fit_seconds_p95": percentile(bootstrap_times, 0.95),
            "semantic_latency_ms_median": statistics.median(latencies),
            "semantic_latency_ms_p95": percentile(latencies, 0.95),
            "end_to_end_wall_time": "not_estimable_due_to_fail_closed_resumes",
        },
        "tokens": token_metrics,
        "cost": {
            "accounted_usd": cost,
            "projected_180_calls_usd": 0.1558175,
            "actual_to_projection_ratio": cost / 0.1558175,
            "conservative_reserve_usd": 0.3399654545,
            "reserve_respected": cost <= 0.3399654545,
        },
        "storage": {"raw_files": len(raw_files), "raw_bytes": sum(path.stat().st_size for path in raw_files)},
        "scaleup_projection_planning_only": {
            "successor_scenes": 840,
            "bootstrap_boss_fits": scaleup_fits,
            "semantic_logical_calls": scaleup_calls,
            "projected_input_tokens": round(token_metrics["input"] * scaleup_factor),
            "projected_output_tokens": round(token_metrics["output_including_reasoning"] * scaleup_factor),
            "projected_api_cost_usd": cost * scaleup_factor,
            "semantic_rate_limit_lower_bound_hours_at_15_rpm": scaleup_calls / 15 / 60,
            "bootstrap_pure_fit_hours_at_observed_median": statistics.median(bootstrap_times) * scaleup_fits / 3600,
            "bootstrap_pure_fit_hours_at_observed_p95": percentile(bootstrap_times, 0.95) * scaleup_fits / 3600,
            "excludes": ["candidate_validation_overhead", "JVM_startup", "provider_queue_variation", "retries", "failed_fits"],
            "authorization_or_scientific_claim": False,
        },
        "technical_incidents": [
            "story_config_pointer_corrected_to_frozen_T19_story_config_before_statistical_or_API_execution",
            "five_node_semantic_roles_CMPILOT001_and_CMPILOT002_swapped_without_oracle_to_preserve_three_nonedge_pairs",
            "rate_limit_aliases_added_without_changing_45000_TPM_or_15_RPM_policy",
        ],
        "execution_checks": {
            "exact_279_statistical_fits": len(statistical) == 279,
            "exact_180_calls_once": len(raw_calls) == 180 and len({row["call_id"] for row in raw_calls}) == 180,
            "no_provider_retry": all(row["attempt"] == 0 for row in raw_calls),
            "exact_model_snapshot": {row["model_snapshot"] for row in raw_calls} == {"gpt-5.4-nano-2026-03-17"},
            "pair_level_rescore_complete": pair_counts["valid"] + pair_counts["invalid"] == pair_counts["total"],
            "cost_reserve_respected": cost <= 0.3399654545,
        },
        "dependencies": [
            {"path": CONFIG.relative_to(ROOT).as_posix(), "sha256": sha256(CONFIG)},
            {"path": AUTH.relative_to(ROOT).as_posix(), "sha256": sha256(AUTH)},
            {"path": (RAW_ROOT / "statistical_fits.jsonl").relative_to(ROOT).as_posix(),
             "sha256": sha256(RAW_ROOT / "statistical_fits.jsonl"), "git_tracked": False},
            {"path": (RAW_ROOT / "openai_calls.jsonl").relative_to(ROOT).as_posix(),
             "sha256": sha256(RAW_ROOT / "openai_calls.jsonl"), "git_tracked": False},
        ],
        "evidence_boundary": {
            "scientific_claims_authorized": False, "materialized_840_scenes": 0,
            "final_holdout_accessed": False, "scientific_bootstrap_repetitions_per_scene": 0,
        },
        "verdict": {
            "runtime_cost_pilot_complete": True,
            "automatic_scientific_scaleup_authorized": False,
            "reason": "engineering_measurement_requires_review_before_successor_cohort_execution",
            "next_action": "P1_V3_COMPARISON_RUNTIME_COST_PILOT_REVIEW_AND_SCALEUP_GO_NO_GO",
        },
        "outputs": [{"path": SCORES.relative_to(ROOT).as_posix(),
                     "sha256": hashlib.sha256(score_bytes).hexdigest().upper(), "bytes": len(score_bytes)}],
    }
    audit_bytes = encoded(audit)
    report = f"""# P1-v3 comparison runtime/cost pilot execution

## Verdict

`COMPLETE_ENGINEERING_MEASUREMENT`. The exact pilot completed 9 Single-BOSS fits, 270 pilot Bootstrap-BOSS fits and 180 semantic calls with 180 provider attempts, no retries and no provider errors. This remains engineering evidence only.

## Runtime and cost

- Single-BOSS fit median/p95: {audit['runtime']['single_boss_fit_seconds_median']:.4f}s / {audit['runtime']['single_boss_fit_seconds_p95']:.4f}s.
- Bootstrap-BOSS fit median/p95: {audit['runtime']['bootstrap_boss_fit_seconds_median']:.4f}s / {audit['runtime']['bootstrap_boss_fit_seconds_p95']:.4f}s.
- Semantic latency median/p95: {audit['runtime']['semantic_latency_ms_median']:.1f}ms / {audit['runtime']['semantic_latency_ms_p95']:.1f}ms.
- Tokens: {token_metrics['input']} input, {token_metrics['output_including_reasoning']} output, {token_metrics['reasoning']} reasoning.
- Accounted API cost: USD {cost:.8f}, {audit['cost']['actual_to_projection_ratio']:.2%} of the pre-registered projection and below the USD {audit['cost']['conservative_reserve_usd']:.6f} reserve.
- End-to-end wall time is not reported because three fail-closed technical resumptions would make it misleading.

Planning-only scale-up to 840 scenes projects {round(token_metrics['input'] * scaleup_factor):,} input tokens, {round(token_metrics['output_including_reasoning'] * scaleup_factor):,} output tokens and USD {cost * scaleup_factor:.4f} for 15,120 semantic calls. At 15 RPM, semantic execution has a lower bound of {scaleup_calls / 15 / 60:.1f} hours. For 168,000 Bootstrap fits, observed pure-fit time projects about {statistics.median(bootstrap_times) * scaleup_fits / 3600:.2f} hours at the median or {percentile(bootstrap_times, 0.95) * scaleup_fits / 3600:.2f} hours at p95, excluding orchestration/JVM/validation overhead.

## Semantic contract diagnostics

- Response-level validity: {response_counts['completed_valid']}/180 = {response_counts['completed_valid']/180:.2%}.
- Pair-level validity: {pair_counts['valid']}/{pair_counts['total']} = {pair_counts['valid']/pair_counts['total']:.2%}.
- Invalid pair judgments: {pair_counts['invalid']}; these are retained in denominators and not used as directions.
- Response breakdown by kind: {dict((key, dict(value)) for key, value in sorted(by_kind.items()))}.
- Response breakdown by story: {dict((key, dict(value)) for key, value in sorted(by_story.items()))}.

## Incidents and boundary

Three wiring/availability defects were corrected before the first API call: the frozen T19 story config pointer, a deterministic same-size semantic-role swap needed to retain exactly three non-edge pairs without Oracle, and rate-limit key aliases preserving 45k TPM/15 RPM. The 279 statistical fits were cached and never rerun during resumes.

No 840-scene successor cohort or existing 80-scene holdout was accessed. No scientific threshold was selected. Automatic scale-up is not authorized; a separate review/GO-NO-GO checkpoint is required.
""".encode("utf-8")
    audit["outputs"].append({"path": REPORT.relative_to(ROOT).as_posix(),
                             "sha256": hashlib.sha256(report).hexdigest().upper(), "bytes": len(report)})
    audit_bytes = encoded(audit)
    return {SCORES: score_bytes, AUDIT: audit_bytes, REPORT: report}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generated = build()
    if args.check:
        for path, body in generated.items():
            if not path.exists() or path.read_bytes() != body:
                raise SystemExit(f"artifact mismatch: {path.relative_to(ROOT)}")
        print("comparison pilot execution artifacts reproduce byte-for-byte; no API call made")
        return 0
    for path, body in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    print("comparison runtime/cost pilot execution finalized offline")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
