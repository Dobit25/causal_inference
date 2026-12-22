"""Freeze and re-score the completed look-120 semantic cache without Oracle access."""

from __future__ import annotations

import argparse
import hashlib
import json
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
from run_p1_v3_nano_medium_calibration_look120_live import build_jobs  # noqa: E402

CONFIG = ROOT / "configs/p1_v3_nano_medium_calibration_look120_response_freeze.yaml"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def render(cfg: dict[str, Any]) -> dict[Path, bytes]:
    root = ROOT
    inputs = {name: root / value for name, value in cfg["inputs"].items()}
    out = {name: root / value for name, value in cfg["outputs"].items()}
    if any(not path.is_file() for path in inputs.values()):
        raise RuntimeError("response-freeze input artifact missing")
    audit = json.loads(inputs["live_execution_audit"].read_text(encoding="utf-8"))
    if audit.get("completed") != cfg["contract"]["logical_calls"] or audit.get("planned") != cfg["contract"]["logical_calls"]:
        raise RuntimeError("look-120 semantic execution is incomplete")
    jobs = build_jobs()
    if len(jobs) != cfg["contract"]["logical_calls"] or len({row["logical_id"] for row in jobs}) != len(jobs):
        raise RuntimeError("frozen logical job universe drift")
    jobs_by_id = {row["logical_id"]: row for row in jobs}
    raw_rows = read_jsonl(inputs["raw_semantic_cache"])
    if len({(row["logical_id"], int(row["attempt"])) for row in raw_rows}) != len(raw_rows):
        raise RuntimeError("raw cache has duplicate execution identity")
    terminal = {"completed_valid", "completed_pair_invalid", "completed_schema_invalid"}
    by_id: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in raw_rows:
        if row.get("logical_id") not in jobs_by_id:
            raise RuntimeError("raw cache contains unregistered logical call")
        by_id[row["logical_id"]].append(row)
    latest = {logical_id: max(rows, key=lambda row: int(row["attempt"])) for logical_id, rows in by_id.items()}
    if set(latest) != set(jobs_by_id) or any(row.get("status") not in terminal for row in latest.values()):
        raise RuntimeError("exactly 2640 terminal responses required")
    if any(row.get("model_snapshot") != cfg["contract"]["model_snapshot"] for row in latest.values()):
        raise RuntimeError("model snapshot drift in raw semantic cache")

    incident_paths = sorted(root.glob("configs/p1_v3_nano_medium_calibration_*transport_retry_amendment.json"))
    incident_audits = sorted(root.glob("data/manifests/p1_v3_nano_medium_calibration_*transport_retry_amendment_audit.json"))
    frozen_inputs = {
        "schema_version": "fourgraph.p1_v3_nano_medium_calibration_look120_response_freeze_inputs.v1",
        "task": cfg["task"],
        "status": "FROZEN_RAW_SEMANTIC_INPUTS",
        "hashes": {name: sha(path) for name, path in sorted(inputs.items())},
        "transport_retry_amendments": [{"path": str(path.relative_to(root)).replace("\\", "/"), "sha256": sha(path)} for path in incident_paths],
        "transport_retry_audits": [{"path": str(path.relative_to(root)).replace("\\", "/"), "sha256": sha(path)} for path in incident_audits],
        "raw_records": len(raw_rows),
        "logical_calls": len(latest),
        "terminal_responses": len(latest),
        "historical_provider_error_attempts": sum(row.get("status") == "provider_error" for row in raw_rows),
        "oracle_access": False,
        "holdout_access": False,
    }

    call_scores: list[dict[str, Any]] = []
    pair_rows: list[dict[str, Any]] = []
    grouped: dict[tuple[str, str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    production_reference_pair_agreements = 0
    validator_counts: Counter[str] = Counter()
    response_counts: Counter[str] = Counter()
    for job in jobs:
        raw = latest[job["logical_id"]]
        if raw.get("story_sha256") != job["story_sha256"] or raw.get("prompt_render_sha256") != job["prompt_render_sha256"]:
            raise RuntimeError("story or rendered prompt hash drift")
        pairs = tuple(StablePair(**row) for row in job["pairs"])
        try:
            parsed = json.loads(raw.get("raw_text") or "")
        except json.JSONDecodeError:
            parsed = None
        production = validate_response_by_pair(parsed, pairs, job["story"])
        judgments = {row.get("pair_id"): row for row in parsed.get("judgments", [])} if isinstance(parsed, dict) else {}
        response_counts[production["response_status"]] += 1
        valid_count = 0
        per_call: Counter[str] = Counter()
        for pair, result in zip(pairs, production["pairs"]):
            reference = reference_validate(judgments.get(pair.pair_id), pair.public_record(), job["story"])
            comparable = ("pair_valid", "validator_status", "direction")
            if any(result[field] != reference[field] for field in comparable):
                raise RuntimeError(f"production/reference pair disagreement: {job['logical_id']}:{pair.pair_id}")
            production_reference_pair_agreements += 1
            valid_count += int(result["pair_valid"])
            validator_counts[result["validator_status"]] += 1
            per_call[result["validator_status"]] += 1
            pair_row = {
                "schema_version": "fourgraph.p1_v3_nano_medium_calibration_pair_record.v1",
                "logical_id": job["logical_id"], "scene_id": job["scene_id"],
                "story_variant": job["story_variant"], "role": job["role"],
                "prompt_id": job["prompt_variant"], "pair_id": pair.pair_id,
                "node_a_id": pair.node_a_id, "node_b_id": pair.node_b_id,
                "node_a_alias": pair.node_a_alias, "node_b_alias": pair.node_b_alias,
                "model_status": result["model_status"], "validator_status": result["validator_status"],
                "pair_valid": result["pair_valid"], "direction": result["direction"],
                "evidence_sentence_ids": result["evidence_sentence_ids"],
                "response_sha256": hashlib.sha256((raw.get("raw_text") or "").encode()).hexdigest().upper(),
            }
            pair_rows.append(pair_row)
            grouped[(job["scene_id"], job["story_variant"], pair.node_a_id, pair.node_b_id, pair.pair_id)].append(pair_row)
        call_scores.append({
            "schema_version": "fourgraph.p1_v3_nano_medium_calibration_call_score.v1",
            "logical_id": job["logical_id"], "scene_id": job["scene_id"],
            "story_variant": job["story_variant"], "role": job["role"], "prompt_id": job["prompt_variant"],
            "response_valid": production["response_valid"], "response_status": production["response_status"],
            "pair_total": len(pairs), "pair_valid": valid_count,
            "validator_status_counts": dict(sorted(per_call.items())),
            "request_id": raw.get("request_id"), "response_sha256": hashlib.sha256((raw.get("raw_text") or "").encode()).hexdigest().upper(),
            "input_tokens": raw.get("input_tokens"), "output_tokens": raw.get("output_tokens"),
            "reasoning_tokens": raw.get("reasoning_tokens"), "total_tokens": raw.get("total_tokens"),
        })

    group_rows: list[dict[str, Any]] = []
    production_reference_group_agreements = 0
    for key, votes in sorted(grouped.items()):
        production = aggregate_six_votes(votes, balanced=False)
        reference = reference_aggregate(votes, balanced=False)
        comparable = ("valid_votes", "completeness", "agreement", "automatic_candidate", "review_candidate", "candidate_direction")
        if len(votes) != 6 or any(production[field] != reference[field] for field in comparable):
            raise RuntimeError(f"six-vote aggregation disagreement: {key}")
        production_reference_group_agreements += 1
        group_rows.append({
            "schema_version": "fourgraph.p1_v3_nano_medium_calibration_six_vote_group.v1",
            "scene_id": key[0], "story_variant": key[1], "node_a_id": key[2], "node_b_id": key[3], "pair_id": key[4],
            "valid_votes": production["valid_votes"], "invalid_votes": production["invalid_votes"],
            "completeness": production["completeness"], "agreement": production["agreement"],
            "vote_counts": production["vote_counts"], "automatic_candidate": production["automatic_candidate"],
            "review_candidate": production["review_candidate"], "candidate_direction": production["candidate_direction"],
            "oracle_scored": False, "threshold_selected": False,
        })

    call_body = b"".join(canonical(row) for row in call_scores)
    pair_body = b"".join(canonical(row) for row in pair_rows)
    group_body = b"".join(canonical(row) for row in group_rows)
    by_variant: dict[str, dict[str, Any]] = {}
    for variant in ("full", "partial", "ambiguous", "nonedge"):
        prs, grs = [r for r in pair_rows if r["story_variant"] == variant], [r for r in group_rows if r["story_variant"] == variant]
        if not grs:
            continue
        automatic = sum(bool(row["automatic_candidate"]) for row in grs)
        by_variant[variant] = {"pair_records": len(prs), "valid_pairs": sum(bool(row["pair_valid"]) for row in prs),
                               "groups": len(grs), "complete": sum(row["completeness"] == "COMPLETE" for row in grs),
                               "near_complete": sum(row["completeness"] == "NEAR_COMPLETE" for row in grs),
                               "incomplete": sum(row["completeness"] == "INCOMPLETE" for row in grs),
                               "automatic_candidates": automatic, "preliminary_automatic_coverage": automatic / len(grs)}
    total_pair_valid = sum(bool(row["pair_valid"]) for row in pair_rows)
    checks = {
        "exact_2640_terminal_logical_responses": len(latest) == 2640,
        "all_expected_logical_ids_present_once": set(latest) == set(jobs_by_id),
        "model_prompt_story_hashes_unchanged": True,
        "production_reference_pair_agreement": production_reference_pair_agreements == len(pair_rows),
        "production_reference_group_agreement": production_reference_group_agreements == len(group_rows),
        "six_votes_per_group": all(len(votes) == 6 for votes in grouped.values()),
        "oracle_not_accessed": True,
        "threshold_not_selected": True,
        "look_160_not_run": True,
    }
    result = {
        "schema_version": "fourgraph.p1_v3_nano_medium_calibration_look120_response_freeze_audit.v1",
        "task": cfg["task"], "status": "PASS_RESPONSE_FREEZE" if all(checks.values()) else "FAIL_RESPONSE_FREEZE",
        "checks": checks,
        "counts": {"logical_calls": len(latest), "raw_attempt_records": len(raw_rows), "historical_provider_error_attempts": frozen_inputs["historical_provider_error_attempts"],
                   "call_scores": len(call_scores), "pair_records": len(pair_rows), "valid_pairs": total_pair_valid,
                   "six_vote_groups": len(group_rows), "response_status_counts": dict(sorted(response_counts.items())),
                   "validator_status_counts": dict(sorted(validator_counts.items())),
                   "agreement_counts": dict(sorted(Counter(row["agreement"] for row in group_rows).items())),
                   "completeness_counts": dict(sorted(Counter(row["completeness"] for row in group_rows).items()))},
        "preliminary_coverage_by_story_variant": by_variant,
        "hashes": {"config": sha(CONFIG), "frozen_inputs": hashlib.sha256(canonical(frozen_inputs)).hexdigest().upper(),
                   "call_scores": hashlib.sha256(call_body).hexdigest().upper(), "pair_records": hashlib.sha256(pair_body).hexdigest().upper(),
                   "six_vote_groups": hashlib.sha256(group_body).hexdigest().upper()},
        "oracle_access": False, "holdout_access": False, "semantic_api_calls": 0, "threshold_selection": False,
        "next_action": "separate_oracle_scoring_authorization_for_calibration_look_120",
    }
    report = "\n".join([
        "# Nano-medium calibration look 120: response freeze", "",
        f"Status: **{result['status']}**.", "",
        f"- Frozen terminal semantic responses: {len(latest):,}/2,640; raw attempt records: {len(raw_rows):,}, including {frozen_inputs['historical_provider_error_attempts']} historical transport-error attempts.",
        f"- Pair replay: {total_pair_valid:,}/{len(pair_rows):,} valid; production/reference agreement: {production_reference_pair_agreements:,}/{len(pair_rows):,} pairs and {production_reference_group_agreements:,}/{len(group_rows):,} six-vote groups.",
        f"- Preliminary automatic-candidate coverage is reported by story variant only; no Oracle scoring, precision, threshold selection, or candidate selection occurred.",
        "- Oracle/holdout/API access during this checkpoint: 0/0/0.", "",
        "Next action requires a separate authorization to access development Oracle directions for the registered look-120 calibration gates.", "",
    ]).encode("utf-8")
    return {out["input_freeze"]: canonical(frozen_inputs), out["call_scores"]: call_body, out["pair_records"]: pair_body,
            out["six_vote_groups"]: group_body, out["audit"]: canonical(result), out["report"]: report}


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--check", action="store_true")
    args = parser.parse_args(); cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8")); generated = render(cfg)
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("response-freeze artifacts reproduce byte-for-byte; API calls=0; Oracle access=0")
        return 0
    for path, body in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(body)
    print(json.dumps(json.loads((ROOT / cfg["outputs"]["audit"]).read_text(encoding="utf-8")), indent=2))


if __name__ == "__main__":
    main()
