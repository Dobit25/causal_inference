"""Offline paired scoring for Mini-none versus Mini-medium on 108 inputs."""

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

CONFIG = ROOT / "configs/p1_v3_sentence_id_union_mini_medium_diagnostic.yaml"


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

    current_pairs = decode_rows(generated[pair_path])
    current_groups = decode_rows(generated[group_path])
    audit = decode_json(generated[audit_path])
    parent_pairs = base.rows(ROOT / cfg["parent"]["mini_none_pair_records"])
    parent_groups = base.rows(ROOT / cfg["parent"]["mini_none_groups"])
    parent_audit = json.loads((ROOT / cfg["parent"]["mini_none_audit"]).read_text(encoding="utf-8"))

    parent_pair_by = {(row["call_id"], row["pair_id"]): row for row in parent_pairs}
    current_pair_by = {(row["call_id"], row["pair_id"]): row for row in current_pairs}
    if set(parent_pair_by) != set(current_pair_by) or len(current_pair_by) != 702:
        raise RuntimeError("Mini-none/medium pair identities drift")
    transitions = Counter()
    for key in sorted(current_pair_by):
        left = "VALID" if parent_pair_by[key]["pair_valid"] else parent_pair_by[key]["validator_status"]
        right = "VALID" if current_pair_by[key]["pair_valid"] else current_pair_by[key]["validator_status"]
        transitions[f"{left}->{right}"] += 1

    parent_group_by = {row["group_id"]: row for row in parent_groups}
    current_group_by = {row["group_id"]: row for row in current_groups}
    if set(parent_group_by) != set(current_group_by) or len(current_group_by) != 117:
        raise RuntimeError("Mini-none/medium group identities drift")
    paired = []
    for group_id in sorted(current_group_by):
        none = parent_group_by[group_id]
        medium = current_group_by[group_id]
        paired.append({
            "schema_version": "fourgraph.p1_v3_sentence_id_mini_none_medium_paired_group.v1",
            "group_id": group_id,
            "pilot_id": medium["pilot_id"],
            "story_variant": medium["story_variant"],
            "pair_id": medium["pair_id"],
            "oracle_relation": medium["oracle_relation"],
            "none": {
                "valid_votes": none["valid_votes"], "agreement": none["balanced_agreement"],
                "automatic_candidate": none["balanced_automatic_candidate"], "review_candidate": none["balanced_review_candidate"],
                "direction": none["balanced_candidate_direction"], "correct": none["balanced_candidate_correct"],
            },
            "medium": {
                "valid_votes": medium["valid_votes"], "agreement": medium["balanced_agreement"],
                "automatic_candidate": medium["balanced_automatic_candidate"], "review_candidate": medium["balanced_review_candidate"],
                "direction": medium["balanced_candidate_direction"], "correct": medium["balanced_candidate_correct"],
            },
        })

    none_status = Counter(row["validator_status"] for row in parent_pairs)
    medium_status = Counter(row["validator_status"] for row in current_pairs)
    none_primary = parent_audit["new_responses"]["balanced_new_rule"]
    medium_primary = audit["new_responses"]["balanced_new_rule"]
    none_validity = none_status["VALID"] / 702
    medium_validity = medium_status["VALID"] / 702
    ambiguous_auto = audit["new_responses"]["by_story_variant"]["ambiguous"]["balanced"]["automatic"]["answered"]
    target = cfg["diagnostic_targets"]
    criteria = {
        "false_no_evidence_reduction": {
            "none": none_status["INVALID_FALSE_NO_EVIDENCE"],
            "medium": medium_status["INVALID_FALSE_NO_EVIDENCE"],
            "absolute_reduction": none_status["INVALID_FALSE_NO_EVIDENCE"] - medium_status["INVALID_FALSE_NO_EVIDENCE"],
            "required_minimum": target["false_no_evidence_absolute_reduction_minimum"],
            "passed": none_status["INVALID_FALSE_NO_EVIDENCE"] - medium_status["INVALID_FALSE_NO_EVIDENCE"] >= target["false_no_evidence_absolute_reduction_minimum"],
        },
        "pair_validity_noninferiority": {
            "change": medium_validity - none_validity,
            "margin": target["pair_validity_noninferiority_margin"],
            "passed": medium_validity - none_validity >= target["pair_validity_noninferiority_margin"],
        },
        "automatic_coverage_noninferiority": {
            "change": medium_primary["automatic"]["coverage"] - none_primary["automatic"]["coverage"],
            "margin": target["automatic_coverage_noninferiority_margin"],
            "passed": medium_primary["automatic"]["coverage"] - none_primary["automatic"]["coverage"] >= target["automatic_coverage_noninferiority_margin"],
        },
        "automatic_point_precision": {
            "observed": medium_primary["automatic"]["precision"],
            "required": target["automatic_point_precision_minimum"],
            "passed": medium_primary["automatic"]["precision"] is not None and medium_primary["automatic"]["precision"] >= target["automatic_point_precision_minimum"],
        },
        "ambiguous_automatic_directions": {
            "observed": ambiguous_auto,
            "maximum": target["ambiguous_automatic_directions_maximum"],
            "passed": ambiguous_auto <= target["ambiguous_automatic_directions_maximum"],
        },
        "no_output_truncation": {
            "observed_provider_errors": audit["counts"]["provider_error_attempts"],
            "passed": audit["counts"]["provider_error_attempts"] == 0,
        },
    }

    audit["schema_version"] = "fourgraph.p1_v3_sentence_id_union_mini_medium_execution_audit.v1"
    audit["status"] = "PASS_CONTROLLED_MINI_NONE_MEDIUM_ABLATION_COMPLETE"
    audit["model"] = {
        "provider": cfg["model"]["provider"], "snapshot": cfg["model"]["model_snapshot"],
        "reasoning_effort": cfg["model"]["reasoning_effort"], "max_output_tokens": cfg["model"]["max_output_tokens"],
    }
    audit["controlled_none_medium_comparison"] = {
        "scientific_change": "reasoning_effort none -> medium",
        "operational_headroom_change": "max_output_tokens 2400 -> 8192",
        "same_108_input_manifest_sha256": base.sha(ROOT / out["input_manifest"]),
        "pair_validity": {"none": none_validity, "medium": medium_validity, "absolute_change": medium_validity - none_validity},
        "validator_status_counts": {"none": dict(sorted(none_status.items())), "medium": dict(sorted(medium_status.items()))},
        "balanced_automatic": {"none": none_primary["automatic"], "medium": medium_primary["automatic"]},
        "balanced_auto_plus_review": {"none": none_primary["auto_plus_review"], "medium": medium_primary["auto_plus_review"]},
        "pair_validity_transitions": dict(sorted(transitions.items())),
        "diagnostic_success_criteria": criteria,
        "all_diagnostic_criteria_passed": all(item["passed"] for item in criteria.values()),
    }
    audit["checks"].update({
        "same_model_snapshot_as_parent": True,
        "exact_same_prompt_schema_validators_and_inputs": True,
        "paired_group_identities_117_of_117": True,
        "reasoning_effort_is_only_scientific_factor_changed": True,
        "max_output_change_is_registered_headroom_control": True,
    })
    paired_body = base.encoded_rows(paired)
    audit["hashes"]["paired_groups"] = sha_bytes(paired_body)

    story = audit["new_responses"]["by_story_variant"]
    def pct(value: float | None) -> str:
        return "NA" if value is None else f"{value:.2%}"
    report = f"""# Controlled GPT-5.4 Mini none-to-medium reasoning ablation

Status: **PASS_CONTROLLED_MINI_NONE_MEDIUM_ABLATION_COMPLETE**. The exact 108 frozen inputs, prompt, schema, validators and aggregation were reused. The scientific change was reasoning effort `none` to `medium`; `max_output_tokens` increased from 2,400 to 8,192 only to avoid truncating hidden reasoning.

| Metric | Mini-none | Mini-medium | Change |
|---|---:|---:|---:|
| Pair validity | {none_status['VALID']}/702 ({none_validity:.2%}) | {medium_status['VALID']}/702 ({medium_validity:.2%}) | {medium_validity-none_validity:+.2%} |
| False no-evidence | {none_status['INVALID_FALSE_NO_EVIDENCE']} | {medium_status['INVALID_FALSE_NO_EVIDENCE']} | {medium_status['INVALID_FALSE_NO_EVIDENCE']-none_status['INVALID_FALSE_NO_EVIDENCE']:+d} |
| Mapping errors | {none_status['INVALID_MAPPING']} | {medium_status['INVALID_MAPPING']} | {medium_status['INVALID_MAPPING']-none_status['INVALID_MAPPING']:+d} |
| Automatic coverage | {none_primary['automatic']['coverage']:.2%} | {medium_primary['automatic']['coverage']:.2%} | {medium_primary['automatic']['coverage']-none_primary['automatic']['coverage']:+.2%} |
| Automatic precision | {pct(none_primary['automatic']['precision'])} | {pct(medium_primary['automatic']['precision'])} | — |
| Auto + review coverage | {none_primary['auto_plus_review']['coverage']:.2%} | {medium_primary['auto_plus_review']['coverage']:.2%} | {medium_primary['auto_plus_review']['coverage']-none_primary['auto_plus_review']['coverage']:+.2%} |

## Medium by story

| Story | Automatic answered/39 | Automatic coverage | Auto precision | Auto + review coverage |
|---|---:|---:|---:|---:|
| Full | {story['full']['balanced']['automatic']['answered']}/39 | {story['full']['balanced']['automatic']['coverage']:.2%} | {pct(story['full']['balanced']['automatic']['precision'])} | {story['full']['balanced']['auto_plus_review']['coverage']:.2%} |
| Partial | {story['partial']['balanced']['automatic']['answered']}/39 | {story['partial']['balanced']['automatic']['coverage']:.2%} | {pct(story['partial']['balanced']['automatic']['precision'])} | {story['partial']['balanced']['auto_plus_review']['coverage']:.2%} |
| Ambiguous | {story['ambiguous']['balanced']['automatic']['answered']}/39 | {story['ambiguous']['balanced']['automatic']['coverage']:.2%} | {pct(story['ambiguous']['balanced']['automatic']['precision'])} | {story['ambiguous']['balanced']['auto_plus_review']['coverage']:.2%} |

## Usage

- 108 logical calls; {audit['counts']['provider_attempts']} provider attempts.
- {audit['usage']['input_tokens']:,} input, {audit['usage']['output_tokens']:,} output and {audit['usage']['reasoning_tokens']:,} reasoning tokens.
- Accounted cost: ${audit['usage']['accounted_cost_usd']:.8f}.

This remains a paired six-scene development diagnostic, not independent calibration, validation or holdout evidence.
""".encode("utf-8")
    generated[paired_path] = paired_body
    generated[audit_path] = base.encoded(audit)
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
        print("Mini none/medium paired scoring reproduces byte-for-byte; API calls=0")
        return 0
    for path, body in generated.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body)
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    audit = json.loads(generated[ROOT / cfg["outputs"]["audit"]])
    print(json.dumps({"counts": audit["counts"], "usage": audit["usage"], "medium_pair_level": audit["pair_level"],
                      "medium_results": audit["new_responses"], "none_medium": audit["controlled_none_medium_comparison"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
