from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from fourgraph.graph_contract import canonical_json_bytes, sha256_hex
from fourgraph.p1_generation import scene_scm_record
from fourgraph.semantic_pair_contract_v2 import StablePair
from fourgraph.semantic_pair_rescoring import classify_six_votes, validate_response_by_pair
from fourgraph.successor_generation import allocate_role, generate_blueprint


INPUTS = ROOT / "data/manifests/p1_v3_pilot_v2_input_manifest.jsonl"
PARENT_RAW = ROOT / "results/raw/p1_v3_runtime_cost_pilot_v2/openai_calls.jsonl"
SUCCESSOR_RAW = ROOT / "results/raw/p1_v3_runtime_cost_pilot_v3/openai_calls.jsonl"
IDENTITY_CONFIG = ROOT / "configs/p1_v3_runtime_cost_pilot_preflight.yaml"
INVENTORY = ROOT / "data/manifests/p1_v3_runtime_cost_pilot_inventory.jsonl"
PAIR_SCORES = ROOT / "data/manifests/p1_v3_pilot_pair_level_judgments.jsonl"
AGREEMENT_SCORES = ROOT / "data/manifests/p1_v3_pilot_pair_agreement_oracle_scores.jsonl"
AUDIT = ROOT / "data/manifests/p1_v3_pilot_pair_level_rescore_audit.json"
REPORT = ROOT / "reports/p1_v3_pilot_pair_level_rescore.md"


def jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def encoded(value: object) -> bytes:
    return canonical_json_bytes(value) + b"\n"


def encoded_jsonl(values: list[dict]) -> bytes:
    return b"".join(encoded(value) for value in values)


def stable_pairs(input_row: dict) -> tuple[StablePair, ...]:
    return tuple(StablePair(pair["pair_id"], pair["A"], pair["B"], pair["node_A_id"], pair["node_B_id"])
                 for pair in input_row["pairs"])


def oracle_edges(selected_ids: set[str]) -> dict[str, set[tuple[str, str]]]:
    identity = yaml.safe_load(IDENTITY_CONFIG.read_text(encoding="utf-8"))["pilot_identity"]
    inventory = {row["pilot_id"]: row for row in jsonl(INVENTORY)}
    marginals = {
        "node_count": {int(key): int(value) for key, value in identity["node_count"].items()},
        "primary_motif": identity["primary_motif"],
        "noise_family": identity["noise_family"],
        "query_stratum": identity["query_stratum"],
    }
    plans = allocate_role(
        role=identity["role"], namespace=identity["namespace"], scene_count=identity["scene_count"],
        scene_number_start=identity["scene_number_start"], master_seed=identity["master_seed"], marginals=marginals,
    )
    output: dict[str, set[tuple[str, str]]] = {}
    for plan in plans:
        if plan.synthetic_id not in selected_ids:
            continue
        blueprint, agreements = generate_blueprint(
            plan, master_seed=identity["master_seed"],
            edge_count_ranges={int(key): tuple(value) for key, value in identity["edge_count_range"].items()},
            minimum_unresolved_edges=identity["minimum_oracle_cpdag_unresolved_edges"],
            maximum_attempts=identity["maximum_attempts_per_scene"],
        )
        blueprint_hash = sha256_hex(canonical_json_bytes(scene_scm_record(blueprint)))
        expected = inventory[plan.synthetic_id]
        if blueprint_hash != expected["blueprint_sha256"] or agreements != expected["task_solver_agreements"]:
            raise RuntimeError(f"oracle blueprint identity drift: {plan.synthetic_id}")
        output[plan.synthetic_id] = set(blueprint.dag.directed)
    if set(output) != selected_ids:
        raise RuntimeError("oracle reconstruction did not cover selected pilot scenes")
    return output


def build() -> dict[Path, bytes]:
    inputs = jsonl(INPUTS)
    raw = jsonl(PARENT_RAW) + jsonl(SUCCESSOR_RAW)
    if len(inputs) != 108 or len(raw) != 108:
        raise RuntimeError("exactly 108 inputs and responses are required")
    input_map = {row["call_id"]: row for row in inputs}
    raw_map = {row["call_id"]: row for row in raw}
    if set(input_map) != set(raw_map):
        raise RuntimeError("raw response universe does not match frozen inputs")
    truth = oracle_edges({row["pilot_id"] for row in inputs})

    pair_rows: list[dict] = []
    grouped: dict[tuple[str, str, str], list[dict]] = defaultdict(list)
    response_clean = 0
    pair_invalid_reasons = Counter()
    for input_row in inputs:
        raw_row = raw_map[input_row["call_id"]]
        parsed = json.loads(raw_row["raw_text"])
        result = validate_response_by_pair(parsed, stable_pairs(input_row), input_row["story"])
        response_clean += int(result["response_valid"])
        pair_by_id = {pair["pair_id"]: pair for pair in input_row["pairs"]}
        for pair_result in result["pairs"]:
            pair = pair_by_id[pair_result["pair_id"]]
            if not pair_result["pair_valid"]:
                pair_invalid_reasons[str(pair_result["invalid_reason"])] += 1
            record = {
                "schema_version": "fourgraph.p1_v3_pilot_pair_level_judgment.v1",
                "call_id": input_row["call_id"],
                "pilot_id": input_row["pilot_id"],
                "story_variant": input_row["story_variant"],
                "prompt_variant": input_row["prompt_variant"],
                "pair_id": pair_result["pair_id"],
                "node_A_id": pair["node_A_id"],
                "node_B_id": pair["node_B_id"],
                "pair_valid": pair_result["pair_valid"],
                "invalid_reason": pair_result["invalid_reason"],
                "direction": pair_result["direction"],
                "evidence_quote_sha256": (
                    hashlib.sha256(str(pair_result["evidence_quote"]).encode("utf-8")).hexdigest().upper()
                    if pair_result["evidence_quote"] is not None else None
                ),
            }
            pair_rows.append(record)
            grouped[(input_row["pilot_id"], input_row["story_variant"], str(pair_result["pair_id"]))].append(record)

    agreement_rows: list[dict] = []
    agreement_counts = Counter()
    reliability: dict[tuple[str, str], list[bool]] = defaultdict(list)
    for (pilot_id, story_variant, pair_id), votes in sorted(grouped.items()):
        votes.sort(key=lambda row: row["prompt_variant"])
        agreement = classify_six_votes(votes)
        exemplar = votes[0]
        left, right = exemplar["node_A_id"], exemplar["node_B_id"]
        edges = truth[pilot_id]
        oracle_relation = "A_TO_B" if (left, right) in edges else "B_TO_A" if (right, left) in edges else "nonedge"
        published = agreement["published_direction"]
        correct = None if published is None else published == oracle_relation
        if published is not None:
            reliability[(story_variant, str(agreement["agreement_class"]))].append(bool(correct))
        agreement_counts[str(agreement["agreement_class"])] += 1
        agreement_rows.append({
            "schema_version": "fourgraph.p1_v3_pilot_pair_agreement_oracle_score.v1",
            "pilot_id": pilot_id,
            "story_variant": story_variant,
            "pair_id": pair_id,
            "node_A_id": left,
            "node_B_id": right,
            "valid_vote_count": agreement["valid_vote_count"],
            "invalid_vote_count": agreement["invalid_vote_count"],
            "vote_counts": agreement["vote_counts"],
            "agreement_class": agreement["agreement_class"],
            "published_direction": published,
            "oracle_relation": oracle_relation,
            "published_direction_correct": correct,
        })

    pair_valid = sum(row["pair_valid"] for row in pair_rows)
    published = [row for row in agreement_rows if row["published_direction"] is not None]
    correct = sum(row["published_direction_correct"] is True for row in published)
    reliability_rows = [
        {
            "story_variant": variant,
            "agreement_class": agreement,
            "correct": sum(values),
            "total": len(values),
            "direction_accuracy": sum(values) / len(values),
        }
        for (variant, agreement), values in sorted(reliability.items())
    ]
    audit = {
        "schema_version": "fourgraph.p1_v3_pilot_pair_level_rescore_audit.v1",
        "task": "P1_V3_PILOT_PAIR_LEVEL_OFFLINE_RESCORE",
        "status": "COMPLETE_OFFLINE",
        "response_level": {
            "total_responses": len(raw),
            "fully_clean_responses": response_clean,
            "invalid_responses": len(raw) - response_clean,
            "validity_rate": response_clean / len(raw),
        },
        "pair_level": {
            "total_judgments": len(pair_rows),
            "valid_judgments": pair_valid,
            "invalid_judgments": len(pair_rows) - pair_valid,
            "validity_coverage": pair_valid / len(pair_rows),
            "coverage_lost": (len(pair_rows) - pair_valid) / len(pair_rows),
            "invalid_reason_counts": dict(sorted(pair_invalid_reasons.items())),
        },
        "agreement_level": {
            "scene_story_pair_groups": len(agreement_rows),
            "agreement_class_counts": dict(sorted(agreement_counts.items())),
            "complete_six_vote_groups": sum(row["invalid_vote_count"] == 0 for row in agreement_rows),
            "incomplete_invalid_groups": sum(row["agreement_class"] == "incomplete_invalid" for row in agreement_rows),
            "automatic_orientation_classes": ["very_high", "high"],
            "published_directions": len(published),
            "correct_published_directions": correct,
            "published_direction_accuracy": correct / len(published) if published else None,
            "published_direction_coverage_over_all_pairs": len(published) / len(agreement_rows),
            "reliability_by_story_and_class": reliability_rows,
        },
        "interpretation_boundary": {
            "response_validity_is_not_direction_accuracy": True,
            "invalid_pair_vote_is_not_converted_to_UNDETERMINED": True,
            "incomplete_six_vote_group_is_not_published": True,
            "oracle_used_only_for_offline_pilot_grading": True,
            "pilot_scenes_excluded_from_scientific_cohorts": True,
        },
        "dependencies": [
            {"path": str(INPUTS.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(INPUTS)},
            {"path": str(PARENT_RAW.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(PARENT_RAW), "git_tracked": False},
            {"path": str(SUCCESSOR_RAW.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(SUCCESSOR_RAW), "git_tracked": False},
            {"path": str(IDENTITY_CONFIG.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(IDENTITY_CONFIG)},
            {"path": str(INVENTORY.relative_to(ROOT)).replace("\\", "/"), "sha256": sha256(INVENTORY)},
        ],
        "evidence_boundary": {
            "api_or_model_calls": 0,
            "raw_responses_modified": False,
            "boss_or_bootstrap_runs": 0,
            "successor_scenes_generated": 0,
            "historical_cohorts_accessed": False,
            "final_holdout_accessed": False,
        },
        "verdict": {
            "pair_level_rescore_complete": True,
            "automatic_scaleup_authorized": False,
            "next_action": "review_pair_level_reliability_before_scaleup_GO_NO_GO",
        },
    }
    report = f"""# P1-v3 pilot pair-level offline re-score

## Validity at two levels

- Response level: {response_clean}/108 fully clean responses ({response_clean / 108:.2%}); 10 responses contain at least one invalid judgment.
- Pair level: {pair_valid}/{len(pair_rows)} judgments valid ({pair_valid / len(pair_rows):.2%}); only {len(pair_rows) - pair_valid} individual votes are invalid. This is the appropriate usable-vote coverage for the six-prompt method.

The prior 89.86% pair coverage discarded every judgment inside an invalid whole-graph response. This offline re-score is more granular: it discards only the invalid pair vote and retains other independently valid votes. Raw responses were not changed or recalled.

## Agreement and Oracle direction accuracy

- Scene–story–pair groups: {len(agreement_rows)}; complete six-vote groups: {audit['agreement_level']['complete_six_vote_groups']}; incomplete groups containing at least one INVALID vote: {audit['agreement_level']['incomplete_invalid_groups']}.
- Agreement distribution: {dict(sorted(agreement_counts.items()))}.
- Published classes remain preregistered `very_high` and `high`; incomplete groups are not published and INVALID is never converted to UNDETERMINED.
- Published directions: {len(published)}/{len(agreement_rows)} ({len(published) / len(agreement_rows):.2%} coverage); Oracle-correct: {correct}/{len(published)} ({correct / len(published):.2%} accuracy).

These are engineering-pilot estimates on six synthetic scenes excluded from scientific cohorts. They do not authorize scale-up or establish calibrated reliability for development/calibration/validation cohorts.

## Boundary

The re-score was completely offline: zero API calls, no raw-response modification, no BOSS/bootstrap execution, no cohort generation and no holdout access.
""".encode("utf-8")
    return {
        PAIR_SCORES: encoded_jsonl(pair_rows),
        AGREEMENT_SCORES: encoded_jsonl(agreement_rows),
        AUDIT: encoded(audit),
        REPORT: report,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generated = build()
    if args.check:
        for path, content in generated.items():
            if path.read_bytes() != content:
                raise SystemExit(f"artifact does not reproduce byte-for-byte: {path.relative_to(ROOT)}")
        print("P1-v3 pair-level re-score reproduces byte-for-byte; no API call made")
        return 0
    for path, content in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    audit = json.loads(generated[AUDIT])
    print(json.dumps({"response_level": audit["response_level"], "pair_level": audit["pair_level"],
                      "agreement_level": audit["agreement_level"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
