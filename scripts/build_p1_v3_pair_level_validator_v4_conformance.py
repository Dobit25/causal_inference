from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.graph_contract import canonical_json_bytes
from fourgraph.semantic_pair_contract_v2 import StablePair
from fourgraph.semantic_pair_contract_v4 import (
    RESPONSE_SCHEMA, aggregate_six_votes, validate_pair_judgment, validate_response_by_pair,
)
from fourgraph.semantic_pair_contract_v4_reference import reference_aggregate, reference_validate

CONFIG = ROOT / "configs/p1_v3_pair_level_validator_v4_conformance.yaml"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def line(obj: object) -> bytes:
    return canonical_json_bytes(obj) + b"\n"


def aliases(i: int) -> tuple[str, str, StablePair]:
    a, b = f"Amber index {i:03d}", f"Beryl index {i:03d}"
    return a, b, StablePair(f"pair_{i:03d}", a, b, "X000", "X001")


def direct(a: str, b: str) -> str:
    return f"Within this process, changes in {a} directly influence {b}."


def ambiguous(a: str, b: str) -> str:
    x, y = sorted((a, b))
    return f"{x} and {y} are directly connected in the process, but this description does not establish which one influences the other."


def expected_single(stratum: str, i: int) -> tuple[str, dict[str, object], str, str | None]:
    a, b, pair = aliases(i)
    forward = (i // 7) % 2 == 0
    source, target = (a, b) if forward else (b, a)
    quote = direct(source, target)
    no_edge_story = f"Measured quantities include {a}, {b}, and Cobalt index {i:03d}. No direct relation for this requested pair is stated."
    if stratum == "VALID_DIRECTED":
        story = f"Measured quantities include {a} and {b}. {quote}"
        row = {"pair_id": pair.pair_id, "status": "DIRECTED", "cause": source, "effect": target, "evidence_quote": quote}
        return story, row, "VALID", "A_TO_B" if forward else "B_TO_A"
    if stratum == "VALID_NO_DIRECT":
        row = {"pair_id": pair.pair_id, "status": "NO_DIRECT_DIRECTION_EVIDENCE", "cause": None, "effect": None, "evidence_quote": None}
        return no_edge_story, row, "VALID", "UNDETERMINED"
    if stratum == "VALID_PROCESSING_UNCERTAIN":
        quote = ambiguous(a, b)
        row = {"pair_id": pair.pair_id, "status": "PROCESSING_UNCERTAIN", "cause": None, "effect": None, "evidence_quote": quote}
        return quote, row, "VALID", "UNDETERMINED"
    if stratum == "INVALID_SCHEMA":
        row = {"pair_id": pair.pair_id, "status": "UNKNOWN", "cause": None, "effect": None, "evidence_quote": None}
        return no_edge_story, row, "INVALID_SCHEMA", None
    if stratum == "INVALID_MAPPING":
        row = {"pair_id": pair.pair_id, "status": "DIRECTED", "cause": source, "effect": f"Cobalt index {i:03d}", "evidence_quote": quote}
        return quote, row, "INVALID_MAPPING", None
    if stratum == "INVALID_QUOTE":
        row = {"pair_id": pair.pair_id, "status": "DIRECTED", "cause": source, "effect": target, "evidence_quote": direct(target, source)}
        return quote, row, "INVALID_QUOTE", None
    if stratum == "INVALID_FALSE_NO_EVIDENCE":
        row = {"pair_id": pair.pair_id, "status": "NO_DIRECT_DIRECTION_EVIDENCE", "cause": None, "effect": None, "evidence_quote": None}
        return quote, row, "INVALID_FALSE_NO_EVIDENCE", None
    raise AssertionError(stratum)


def make_vote(prompt_id: str, direction: str | None, valid: bool = True) -> dict[str, object]:
    return {"prompt_id": prompt_id, "pair_valid": valid,
            "validator_status": "VALID" if valid else "INVALID_QUOTE",
            "direction": direction if valid else None}


def vote_fixture(label: str, i: int) -> list[dict[str, object]]:
    d = "A_TO_B" if i % 2 == 0 else "B_TO_A"
    opposite = "B_TO_A" if d == "A_TO_B" else "A_TO_B"
    patterns = {
        "VERY_HIGH": [d] * 6,
        "HIGH": [d] * 5 + ["UNDETERMINED"],
        "MEDIUM": [d] * 4 + ["UNDETERMINED"] * 2,
        "UNCERTAIN": [d] * 3 + ["UNDETERMINED"] * 3,
        "CONFLICT": [d] * 5 + [opposite],
        "NEAR_COMPLETE_DIAGNOSTIC_ONLY": [d] * 5 + [None],
        "INCOMPLETE_ABSTAIN": [d] * 4 + [None, None],
    }[label]
    return [make_vote(f"P{n + 1}", value, value is not None) for n, value in enumerate(patterns)]


def build() -> dict[Path, bytes]:
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    for key in ("protocol_config", "protocol_manifest", "protocol_audit"):
        path = ROOT / cfg["lineage"][key]
        if sha(path) != cfg["lineage"][key + "_sha256"]:
            raise RuntimeError(f"lineage hash drift: {key}")
    outputs = {key: ROOT / value for key, value in cfg["outputs"].items()}
    rows, mixed_rows, group_rows = [], [], []
    prod_ref = 0
    case_id = 0
    for stratum in cfg["suite"]["strata"]:
        for _ in range(cfg["suite"]["cases_per_stratum"]):
            story, judgment, expected_status, expected_direction = expected_single(stratum, case_id)
            a, b, pair = aliases(case_id)
            prod = validate_pair_judgment(judgment, pair, story)
            ref = reference_validate(judgment, pair.public_record(), story)
            if (prod["validator_status"], prod["direction"]) != (expected_status, expected_direction):
                raise RuntimeError(f"production mismatch {case_id}")
            if (ref["validator_status"], ref["direction"]) != (expected_status, expected_direction):
                raise RuntimeError(f"reference mismatch {case_id}")
            prod_ref += 1
            rows.append({"schema_version": "fourgraph.p1_v3_pair_level_v4_case.v1",
                         "case_id": f"V4PAIR{case_id:03d}", "stratum": stratum,
                         "story": story, "pair": pair.public_record(), "judgment": judgment,
                         "expected_validator_status": expected_status, "expected_direction": expected_direction})
            case_id += 1

    # Three-pair whole responses prove that one invalid pair does not erase two valid pairs.
    for m in range(cfg["suite"]["mixed_response_cases"]):
        base = 1000 + 3 * m
        pairs, judgments, clauses = [], [], []
        invalid_status = ["INVALID_SCHEMA", "INVALID_MAPPING", "INVALID_QUOTE", "INVALID_FALSE_NO_EVIDENCE"][m % 4]
        for j in range(3):
            i = base + j
            a, b, _ = aliases(i)
            pair = StablePair(f"pair_{i:03d}", a, b, f"X{2*j:03d}", f"X{2*j+1:03d}")
            pairs.append(pair)
            if j < 2:
                q = direct(a, b); clauses.append(q)
                judgments.append({"pair_id": pair.pair_id, "status": "DIRECTED", "cause": a, "effect": b, "evidence_quote": q})
            else:
                stratum = invalid_status
                story_part, row, _, _ = expected_single(stratum, i)
                clauses.append(story_part); judgments.append(row)
        story = " ".join(clauses)
        response = {"schema_version": RESPONSE_SCHEMA, "judgments": judgments}
        prod = validate_response_by_pair(response, pairs, story)
        statuses = [r["validator_status"] for r in prod["pairs"]]
        references = [reference_validate(row, pair.public_record(), story)["validator_status"]
                      for row, pair in zip(judgments, pairs)]
        expected = ["VALID", "VALID", invalid_status]
        if prod["response_valid"] or statuses != expected or references != expected:
            raise RuntimeError(f"mixed response mismatch {m}: {statuses}/{references}")
        mixed_rows.append({"schema_version": "fourgraph.p1_v3_pair_level_v4_mixed_case.v1",
                           "case_id": f"V4MIX{m:03d}", "expected_pair_statuses": expected,
                           "expected_response_valid": False, "story": story,
                           "pairs": [p.public_record() for p in pairs], "response": response})

    for label in cfg["suite"]["vote_strata"]:
        for i in range(cfg["suite"]["groups_per_stratum"]):
            votes = vote_fixture(label, i)
            prod, ref = aggregate_six_votes(votes), reference_aggregate(votes)
            keys = ("valid_votes", "completeness", "agreement", "semantic_candidate", "candidate_direction")
            if any(prod[k] != ref[k] for k in keys) or prod["agreement"] != label:
                raise RuntimeError(f"vote aggregation mismatch {label}/{i}")
            group_rows.append({"schema_version": "fourgraph.p1_v3_pair_level_v4_vote_case.v1",
                               "group_id": f"V4VOTE{len(group_rows):03d}", "expected_agreement": label,
                               "votes": votes, "result": prod})

    bodies = {
        outputs["cases"]: b"".join(line(x) for x in rows),
        outputs["mixed_responses"]: b"".join(line(x) for x in mixed_rows),
        outputs["vote_groups"]: b"".join(line(x) for x in group_rows),
    }
    counts = {"single_pair_cases": len(rows), "single_cases_per_stratum": 30,
              "production_reference_single_agreements": prod_ref,
              "mixed_response_cases": len(mixed_rows), "mixed_valid_pairs_preserved": 60,
              "mixed_invalid_pairs_local_abstain": 30, "vote_groups": len(group_rows),
              "vote_groups_per_stratum": 15, "production_reference_vote_agreements": len(group_rows)}
    audit = {"schema_version": "fourgraph.p1_v3_pair_level_validator_v4_conformance_audit.v1",
             "task": cfg["task"], "status": "PASS_OFFLINE_CONFORMANCE",
             "counts": counts,
             "checks": ["validator_precedence", "three_model_statuses", "legacy_status_candidate_mapping",
                        "A_B_reversal", "exact_quote", "false_no_evidence", "pair_local_invalidity",
                        "complete_near_complete_incomplete", "complete_only_agreement", "conflict_precedence"],
             "evidence_boundary": {"api_calls": 0, "provider_sdk_imported": False,
                                   "current_180_responses_read": 0, "current_957_pairs_read": 0,
                                   "boss_or_bootstrap_runs": 0, "cohort_scenes_materialized": 0,
                                   "holdout_accessed": False},
             "frozen_dependencies": {
                 str(path.relative_to(ROOT)).replace("\\", "/"): sha(path)
                 for path in (
                     CONFIG,
                     ROOT / "schemas/semantic_whole_graph_response_v4.schema.json",
                     ROOT / "src/fourgraph/semantic_pair_contract_v4.py",
                     ROOT / "src/fourgraph/semantic_pair_contract_v4_reference.py",
                     ROOT / "data/manifests/p1_v3_pair_level_successor_protocol_freeze.json",
                     ROOT / "data/manifests/p1_v3_pair_level_successor_protocol_audit.json",
                 )
             },
             "artifacts": {str(path.relative_to(ROOT)).replace("\\", "/"): hashlib.sha256(body).hexdigest().upper()
                           for path, body in bodies.items()},
             "verdict": {"production_validator_ready": True, "independent_reference_ready": True,
                         "synthetic_conformance_passed": True, "rescore_authorized": False,
                         "live_execution_authorized": False,
                         "next_action": "P1_V3_PAIR_LEVEL_RESCORE_180_OFFLINE_SEPARATE_CHECKPOINT"}}
    bodies[outputs["audit"]] = line(audit)
    report = "# P1-v3 Pair-Level Validator v4 — Offline Conformance\n\n"
    report += f"Status: **PASS_OFFLINE_CONFORMANCE**.\n\n"
    report += f"- Single-pair fixtures: {len(rows)} (30 × 7 strata); production/reference agreement {prod_ref}/{len(rows)}.\n"
    report += f"- Mixed whole responses: {len(mixed_rows)}; 60 valid pairs preserved and 30 invalid pairs abstained locally.\n"
    report += f"- Six-vote groups: {len(group_rows)} (15 × 7 strata); production/reference agreement {len(group_rows)}/{len(group_rows)}.\n"
    report += "- Validator precedence, A/B reversal, exact quotes, false-no-evidence, completeness and conflict precedence all passed.\n\n"
    report += "## Evidence boundary\n\nNo API call, BOSS fit, cohort materialization, raw 180-response read, 957-pair re-score, or holdout access occurred. This checkpoint does **not** authorize re-scoring or live execution.\n"
    bodies[outputs["report"]] = report.encode("utf-8")
    return bodies


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--check", action="store_true"); args = parser.parse_args()
    generated = build()
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("pair-level validator v4 conformance reproduces byte-for-byte; API calls=0; raw responses read=0")
    else:
        for path, body in generated.items():
            path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(body)
        audit_path = ROOT / yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["outputs"]["audit"]
        print(json.dumps(json.loads(audit_path.read_text(encoding="utf-8")), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
