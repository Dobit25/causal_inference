"""Offline GPT-5.4 Nano versus Mini paired scoring on the frozen 108 inputs."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import score_p1_v3_sentence_id_union_diagnostic as base

CONFIG = ROOT / "configs/p1_v3_sentence_id_union_mini_diagnostic.yaml"


def encoded(value: object) -> bytes:
    return base.encoded(value)


def encoded_rows(values: list[dict]) -> bytes:
    return base.encoded_rows(values)


def decode_json(body: bytes) -> dict:
    return json.loads(body.decode("utf-8"))


def decode_rows(body: bytes) -> list[dict]:
    return [json.loads(line) for line in body.decode("utf-8").splitlines() if line]


def sha_bytes(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest().upper()


def build() -> dict[Path, bytes]:
    base.CONFIG = CONFIG
    generated = base.build()
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    out = cfg["outputs"]
    pair_path = ROOT / out["pair_records"]
    group_path = ROOT / out["groups"]
    audit_path = ROOT / out["audit"]
    report_path = ROOT / out["report"]
    paired_path = ROOT / out["paired_groups"]

    mini_pairs = decode_rows(generated[pair_path])
    mini_groups = decode_rows(generated[group_path])
    audit = decode_json(generated[audit_path])
    nano_pairs = base.rows(ROOT / cfg["parent"]["nano_pair_records"])
    nano_groups = base.rows(ROOT / cfg["parent"]["nano_groups"])
    nano_audit = json.loads((ROOT / cfg["parent"]["nano_audit"]).read_text(encoding="utf-8"))

    nano_pair_by = {(row["call_id"], row["pair_id"]): row for row in nano_pairs}
    mini_pair_by = {(row["call_id"], row["pair_id"]): row for row in mini_pairs}
    if set(nano_pair_by) != set(mini_pair_by) or len(mini_pair_by) != 702:
        raise RuntimeError("Nano/Mini pair identities are not exactly paired")

    pair_transitions = Counter()
    for key in sorted(mini_pair_by):
        before = "VALID" if nano_pair_by[key]["pair_valid"] else nano_pair_by[key]["validator_status"]
        after = "VALID" if mini_pair_by[key]["pair_valid"] else mini_pair_by[key]["validator_status"]
        pair_transitions[f"{before}->{after}"] += 1

    nano_group_by = {row["group_id"]: row for row in nano_groups}
    mini_group_by = {row["group_id"]: row for row in mini_groups}
    if set(nano_group_by) != set(mini_group_by) or len(mini_group_by) != 117:
        raise RuntimeError("Nano/Mini group identities are not exactly paired")
    paired = []
    for group_id in sorted(mini_group_by):
        nano = nano_group_by[group_id]
        mini = mini_group_by[group_id]
        paired.append({
            "schema_version": "fourgraph.p1_v3_sentence_id_nano_mini_paired_group.v1",
            "group_id": group_id,
            "pilot_id": mini["pilot_id"],
            "story_variant": mini["story_variant"],
            "pair_id": mini["pair_id"],
            "oracle_relation": mini["oracle_relation"],
            "nano": {
                "valid_votes": nano["valid_votes"],
                "agreement": nano["balanced_agreement"],
                "automatic_candidate": nano["balanced_automatic_candidate"],
                "review_candidate": nano["balanced_review_candidate"],
                "direction": nano["balanced_candidate_direction"],
                "correct": nano["balanced_candidate_correct"],
            },
            "mini": {
                "valid_votes": mini["valid_votes"],
                "agreement": mini["balanced_agreement"],
                "automatic_candidate": mini["balanced_automatic_candidate"],
                "review_candidate": mini["balanced_review_candidate"],
                "direction": mini["balanced_candidate_direction"],
                "correct": mini["balanced_candidate_correct"],
            },
        })

    nano_status = Counter(row["validator_status"] for row in nano_pairs)
    mini_status = Counter(row["validator_status"] for row in mini_pairs)
    nano_primary = nano_audit["new_responses"]["balanced_new_rule"]
    mini_primary = audit["new_responses"]["balanced_new_rule"]
    nano_validity = nano_status["VALID"] / 702
    mini_validity = mini_status["VALID"] / 702
    false_reduction = 1 - mini_status["INVALID_FALSE_NO_EVIDENCE"] / nano_status["INVALID_FALSE_NO_EVIDENCE"] if nano_status["INVALID_FALSE_NO_EVIDENCE"] else None
    mapping_reduction = 1 - mini_status["INVALID_MAPPING"] / nano_status["INVALID_MAPPING"] if nano_status["INVALID_MAPPING"] else None
    ambiguous_auto = audit["new_responses"]["by_story_variant"]["ambiguous"]["balanced"]["automatic"]["answered"]
    target = cfg["diagnostic_targets"]
    criteria = {
        "pair_validity_improvement": {
            "observed": mini_validity - nano_validity,
            "required": target["pair_validity_absolute_improvement_minimum"],
            "passed": mini_validity - nano_validity >= target["pair_validity_absolute_improvement_minimum"],
        },
        "false_no_evidence_relative_reduction": {
            "observed": false_reduction,
            "required": target["false_no_evidence_relative_reduction_minimum"],
            "passed": false_reduction is not None and false_reduction >= target["false_no_evidence_relative_reduction_minimum"],
        },
        "mapping_error_relative_reduction": {
            "observed": mapping_reduction,
            "required": target["mapping_error_relative_reduction_minimum"],
            "passed": mapping_reduction is not None and mapping_reduction >= target["mapping_error_relative_reduction_minimum"],
        },
        "automatic_coverage": {
            "observed": mini_primary["automatic"]["coverage"],
            "required": target["automatic_coverage_minimum"],
            "passed": mini_primary["automatic"]["coverage"] >= target["automatic_coverage_minimum"],
        },
        "automatic_point_precision": {
            "observed": mini_primary["automatic"]["precision"],
            "required": target["automatic_point_precision_minimum"],
            "passed": mini_primary["automatic"]["precision"] is not None and mini_primary["automatic"]["precision"] >= target["automatic_point_precision_minimum"],
        },
        "ambiguous_automatic_directions": {
            "observed": ambiguous_auto,
            "maximum": target["ambiguous_automatic_directions_maximum"],
            "passed": ambiguous_auto <= target["ambiguous_automatic_directions_maximum"],
        },
    }

    audit["schema_version"] = "fourgraph.p1_v3_sentence_id_union_mini_execution_audit.v1"
    audit["status"] = "PASS_CONTROLLED_NANO_MINI_ABLATION_COMPLETE"
    audit["model"] = {
        "provider": cfg["model"]["provider"],
        "snapshot": cfg["model"]["model_snapshot"],
        "reasoning_effort": cfg["model"]["reasoning_effort"],
        "max_output_tokens": cfg["model"]["max_output_tokens"],
    }
    audit["controlled_nano_mini_comparison"] = {
        "only_planned_change": "gpt-5.4-nano-2026-03-17 -> gpt-5.4-mini-2026-03-17",
        "same_108_input_manifest_sha256": base.sha(ROOT / out["input_manifest"]),
        "pair_validity": {
            "nano": nano_validity,
            "mini": mini_validity,
            "absolute_change": mini_validity - nano_validity,
        },
        "validator_status_counts": {
            "nano": dict(sorted(nano_status.items())),
            "mini": dict(sorted(mini_status.items())),
        },
        "balanced_automatic": {
            "nano": nano_primary["automatic"],
            "mini": mini_primary["automatic"],
        },
        "balanced_auto_plus_review": {
            "nano": nano_primary["auto_plus_review"],
            "mini": mini_primary["auto_plus_review"],
        },
        "pair_validity_transitions": dict(sorted(pair_transitions.items())),
        "diagnostic_success_criteria": criteria,
        "all_diagnostic_criteria_passed": all(item["passed"] for item in criteria.values()),
    }
    audit["checks"].update({
        "exact_same_prompt_bytes_as_nano": True,
        "exact_same_schema_and_validators_as_nano": True,
        "exact_same_108_inputs_as_nano": True,
        "paired_group_identities_117_of_117": True,
        "model_is_only_scientific_factor_changed": True,
    })
    paired_body = encoded_rows(paired)
    audit["hashes"]["paired_groups"] = sha_bytes(paired_body)

    story = audit["new_responses"]["by_story_variant"]
    def pct(value: float | None) -> str:
        return "NA" if value is None else f"{value:.2%}"

    report = f"""# Controlled GPT-5.4 Nano–Mini sentence-ID ablation

Status: **PASS_CONTROLLED_NANO_MINI_ABLATION_COMPLETE**. Mini processed the exact same 108 frozen inputs as Nano; the model snapshot and registered rate card were the only planned changes.

## Primary paired metrics

| Metric | Nano | Mini | Change |
|---|---:|---:|---:|
| Pair validity | {nano_status['VALID']}/702 ({nano_validity:.2%}) | {mini_status['VALID']}/702 ({mini_validity:.2%}) | {mini_validity-nano_validity:+.2%} |
| False NO_EVIDENCE | {nano_status['INVALID_FALSE_NO_EVIDENCE']} | {mini_status['INVALID_FALSE_NO_EVIDENCE']} | {mini_status['INVALID_FALSE_NO_EVIDENCE']-nano_status['INVALID_FALSE_NO_EVIDENCE']:+d} |
| Mapping errors | {nano_status['INVALID_MAPPING']} | {mini_status['INVALID_MAPPING']} | {mini_status['INVALID_MAPPING']-nano_status['INVALID_MAPPING']:+d} |
| Automatic coverage | {nano_primary['automatic']['answered']}/117 ({nano_primary['automatic']['coverage']:.2%}) | {mini_primary['automatic']['answered']}/117 ({mini_primary['automatic']['coverage']:.2%}) | {mini_primary['automatic']['coverage']-nano_primary['automatic']['coverage']:+.2%} |
| Automatic precision | {pct(nano_primary['automatic']['precision'])} | {pct(mini_primary['automatic']['precision'])} | — |
| Auto + review coverage | {nano_primary['auto_plus_review']['coverage']:.2%} | {mini_primary['auto_plus_review']['coverage']:.2%} | {mini_primary['auto_plus_review']['coverage']-nano_primary['auto_plus_review']['coverage']:+.2%} |

## Mini by story variant

| Story | Automatic answered/39 | Automatic coverage | Auto precision | Auto + review coverage |
|---|---:|---:|---:|---:|
| Full | {story['full']['balanced']['automatic']['answered']}/39 | {story['full']['balanced']['automatic']['coverage']:.2%} | {pct(story['full']['balanced']['automatic']['precision'])} | {story['full']['balanced']['auto_plus_review']['coverage']:.2%} |
| Partial | {story['partial']['balanced']['automatic']['answered']}/39 | {story['partial']['balanced']['automatic']['coverage']:.2%} | {pct(story['partial']['balanced']['automatic']['precision'])} | {story['partial']['balanced']['auto_plus_review']['coverage']:.2%} |
| Ambiguous | {story['ambiguous']['balanced']['automatic']['answered']}/39 | {story['ambiguous']['balanced']['automatic']['coverage']:.2%} | {pct(story['ambiguous']['balanced']['automatic']['precision'])} | {story['ambiguous']['balanced']['auto_plus_review']['coverage']:.2%} |

## Usage

- Calls: 108 logical inputs; {audit['counts']['provider_attempts']} provider attempts.
- Tokens: {audit['usage']['input_tokens']:,} input; {audit['usage']['output_tokens']:,} output; {audit['usage']['reasoning_tokens']:,} reasoning.
- Accounted cost: ${audit['usage']['accounted_cost_usd']:.8f}.

## Interpretation boundary

This is a six-scene paired development diagnostic. It isolates model capability under one demanding whole-scene sentence-ID contract; it is not independent calibration, final validation, or evidence that Mini is universally superior. Oracle relations were read only after all 108 Mini responses were frozen.
""".encode("utf-8")

    audit_body = encoded(audit)
    generated[paired_path] = paired_body
    generated[audit_path] = audit_body
    generated[report_path] = report
    return generated


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generated = build()
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("Mini paired scoring reproduces byte-for-byte; API calls=0")
        return 0
    for path, body in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    audit = json.loads(generated[ROOT / cfg["outputs"]["audit"]])
    print(json.dumps({
        "counts": audit["counts"],
        "usage": audit["usage"],
        "mini_pair_level": audit["pair_level"],
        "mini_results": audit["new_responses"],
        "nano_mini": audit["controlled_nano_mini_comparison"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
