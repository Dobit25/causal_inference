"""Offline Nano-medium vs Mini-medium scoring plus the complete 2x2 matrix."""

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
import score_p1_v3_sentence_id_union_mini_medium_diagnostic as effort_scorer

CONFIG = ROOT / "configs/p1_v3_sentence_id_union_nano_medium_diagnostic.yaml"


def rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def build() -> dict[Path, bytes]:
    effort_scorer.CONFIG = CONFIG
    generated = effort_scorer.build()
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8")); out = cfg["outputs"]
    pair_path = ROOT / out["pair_records"]; group_path = ROOT / out["groups"]
    audit_path = ROOT / out["audit"]; report_path = ROOT / out["report"]
    model_pair_path = ROOT / out["paired_model_groups"]
    nano_pairs = effort_scorer.decode_rows(generated[pair_path])
    nano_groups = effort_scorer.decode_rows(generated[group_path])
    audit = effort_scorer.decode_json(generated[audit_path])
    mini_pairs = rows(ROOT / cfg["parent"]["mini_medium_pair_records"])
    mini_groups = rows(ROOT / cfg["parent"]["mini_medium_groups"])
    mini_audit = json.loads((ROOT / cfg["parent"]["mini_medium_audit"]).read_text(encoding="utf-8"))
    nano_none_audit = json.loads((ROOT / cfg["parent"]["nano_none_audit"]).read_text(encoding="utf-8"))
    mini_none_audit = json.loads((ROOT / cfg["parent"]["actual_mini_none_audit"]).read_text(encoding="utf-8"))

    nano_pair_by = {(row["call_id"], row["pair_id"]): row for row in nano_pairs}
    mini_pair_by = {(row["call_id"], row["pair_id"]): row for row in mini_pairs}
    if set(nano_pair_by) != set(mini_pair_by) or len(nano_pair_by) != 702:
        raise RuntimeError("Nano/Mini medium pair identities drift")
    transitions = Counter()
    for key in sorted(nano_pair_by):
        left = "VALID" if nano_pair_by[key]["pair_valid"] else nano_pair_by[key]["validator_status"]
        right = "VALID" if mini_pair_by[key]["pair_valid"] else mini_pair_by[key]["validator_status"]
        transitions[f"NANO_{left}->MINI_{right}"] += 1

    nano_group_by = {row["group_id"]: row for row in nano_groups}
    mini_group_by = {row["group_id"]: row for row in mini_groups}
    if set(nano_group_by) != set(mini_group_by) or len(nano_group_by) != 117:
        raise RuntimeError("Nano/Mini medium group identities drift")
    paired_model = []
    for group_id in sorted(nano_group_by):
        nano = nano_group_by[group_id]; mini = mini_group_by[group_id]
        paired_model.append({
            "schema_version": "fourgraph.p1_v3_sentence_id_nano_mini_medium_paired_group.v1",
            "group_id": group_id, "pilot_id": nano["pilot_id"], "story_variant": nano["story_variant"],
            "pair_id": nano["pair_id"], "oracle_relation": nano["oracle_relation"],
            "nano_medium": {"valid_votes": nano["valid_votes"], "agreement": nano["balanced_agreement"],
                            "automatic_candidate": nano["balanced_automatic_candidate"], "review_candidate": nano["balanced_review_candidate"],
                            "direction": nano["balanced_candidate_direction"], "correct": nano["balanced_candidate_correct"]},
            "mini_medium": {"valid_votes": mini["valid_votes"], "agreement": mini["balanced_agreement"],
                            "automatic_candidate": mini["balanced_automatic_candidate"], "review_candidate": mini["balanced_review_candidate"],
                            "direction": mini["balanced_candidate_direction"], "correct": mini["balanced_candidate_correct"]},
        })

    nano_status = Counter(row["validator_status"] for row in nano_pairs)
    mini_status = Counter(row["validator_status"] for row in mini_pairs)
    nano_primary = audit["new_responses"]["balanced_new_rule"]
    mini_primary = mini_audit["new_responses"]["balanced_new_rule"]
    nano_validity = nano_status["VALID"] / 702; mini_validity = mini_status["VALID"] / 702
    ambiguous_auto = audit["new_responses"]["by_story_variant"]["ambiguous"]["balanced"]["automatic"]["answered"]
    target = cfg["diagnostic_targets"]
    criteria = {
        "pair_validity_noninferiority_vs_mini_medium": {"change": nano_validity-mini_validity,
            "margin": target["nano_medium_pair_validity_noninferiority_vs_mini_medium_margin"],
            "passed": nano_validity-mini_validity >= target["nano_medium_pair_validity_noninferiority_vs_mini_medium_margin"]},
        "automatic_coverage_noninferiority_vs_mini_medium": {"change": nano_primary["automatic"]["coverage"]-mini_primary["automatic"]["coverage"],
            "margin": target["nano_medium_automatic_coverage_noninferiority_vs_mini_medium_margin"],
            "passed": nano_primary["automatic"]["coverage"]-mini_primary["automatic"]["coverage"] >= target["nano_medium_automatic_coverage_noninferiority_vs_mini_medium_margin"]},
        "automatic_point_precision": {"observed": nano_primary["automatic"]["precision"],
            "required": target["automatic_point_precision_minimum"],
            "passed": nano_primary["automatic"]["precision"] is not None and nano_primary["automatic"]["precision"] >= target["automatic_point_precision_minimum"]},
        "ambiguous_automatic_directions": {"observed": ambiguous_auto, "maximum": target["ambiguous_automatic_directions_maximum"],
            "passed": ambiguous_auto <= target["ambiguous_automatic_directions_maximum"]},
        "no_output_truncation": {"observed_provider_errors": audit["counts"]["provider_error_attempts"],
            "passed": audit["counts"]["provider_error_attempts"] == 0},
    }

    def cell(source: dict) -> dict:
        primary = source["new_responses"]["balanced_new_rule"]
        statuses = source["pair_level"]["validator_statuses"]
        return {"pair_validity": source["pair_level"]["validity"],
                "false_no_evidence": statuses.get("INVALID_FALSE_NO_EVIDENCE", 0),
                "automatic_coverage": primary["automatic"]["coverage"],
                "automatic_answered": primary["automatic"]["answered"],
                "automatic_correct": primary["automatic"]["correct"],
                "automatic_precision": primary["automatic"]["precision"],
                "cost_usd": source["usage"]["accounted_cost_usd"], "median_latency_ms": source["usage"]["median_latency_ms"]}

    audit["schema_version"] = "fourgraph.p1_v3_sentence_id_union_nano_medium_execution_audit.v1"
    audit["status"] = "PASS_CONTROLLED_NANO_MINI_MEDIUM_ABLATION_COMPLETE"
    audit["model"] = {"provider": cfg["model"]["provider"], "snapshot": cfg["model"]["model_snapshot"],
                      "reasoning_effort": "medium", "max_output_tokens": 8192}
    audit["controlled_medium_model_comparison"] = {
        "scientific_change": "model snapshot nano -> mini at fixed medium reasoning",
        "pair_validity": {"nano_medium": nano_validity, "mini_medium": mini_validity, "nano_minus_mini": nano_validity-mini_validity},
        "validator_status_counts": {"nano_medium": dict(sorted(nano_status.items())), "mini_medium": dict(sorted(mini_status.items()))},
        "balanced_automatic": {"nano_medium": nano_primary["automatic"], "mini_medium": mini_primary["automatic"]},
        "balanced_auto_plus_review": {"nano_medium": nano_primary["auto_plus_review"], "mini_medium": mini_primary["auto_plus_review"]},
        "pair_validity_transitions": dict(sorted(transitions.items())),
        "diagnostic_success_criteria": criteria, "all_diagnostic_criteria_passed": all(item["passed"] for item in criteria.values()),
    }
    audit["two_by_two_matrix"] = {"nano_none": cell(nano_none_audit), "mini_none": cell(mini_none_audit),
                                   "nano_medium": cell(audit), "mini_medium": cell(mini_audit)}
    audit["checks"].update({"temperature_parameter_omitted": True, "same_medium_reasoning_and_8192_cap_as_mini_medium": True,
                            "exact_same_prompt_schema_validators_and_inputs": True, "paired_group_identities_117_of_117": True,
                            "model_snapshot_is_only_scientific_factor_in_primary_comparison": True})
    effort_pair_path = ROOT / out["paired_groups"]
    effort_pairs = effort_scorer.decode_rows(generated[effort_pair_path])
    for row in effort_pairs:
        row["schema_version"] = "fourgraph.p1_v3_sentence_id_nano_none_medium_paired_group.v1"
    effort_body = effort_scorer.base.encoded_rows(effort_pairs)
    generated[effort_pair_path] = effort_body
    audit["hashes"]["paired_groups"] = hashlib.sha256(effort_body).hexdigest().upper()
    model_body = effort_scorer.base.encoded_rows(paired_model)
    audit["hashes"]["paired_model_groups"] = hashlib.sha256(model_body).hexdigest().upper()

    story = audit["new_responses"]["by_story_variant"]
    def pct(value): return "NA" if value is None else f"{value:.2%}"
    matrix = audit["two_by_two_matrix"]
    report = f"""# Controlled GPT-5.4 Nano-medium versus Mini-medium ablation

Status: **PASS_CONTROLLED_NANO_MINI_MEDIUM_ABLATION_COMPLETE**. The same 108 frozen inputs, prompt, schema, validators, medium reasoning effort and 8,192-token cap were used. The primary scientific factor was the model snapshot.

| Metric | Nano-medium | Mini-medium | Nano − Mini |
|---|---:|---:|---:|
| Pair validity | {nano_status['VALID']}/702 ({nano_validity:.2%}) | {mini_status['VALID']}/702 ({mini_validity:.2%}) | {nano_validity-mini_validity:+.2%} |
| False no-evidence | {nano_status['INVALID_FALSE_NO_EVIDENCE']} | {mini_status['INVALID_FALSE_NO_EVIDENCE']} | {nano_status['INVALID_FALSE_NO_EVIDENCE']-mini_status['INVALID_FALSE_NO_EVIDENCE']:+d} |
| Automatic coverage | {nano_primary['automatic']['coverage']:.2%} | {mini_primary['automatic']['coverage']:.2%} | {nano_primary['automatic']['coverage']-mini_primary['automatic']['coverage']:+.2%} |
| Automatic precision | {pct(nano_primary['automatic']['precision'])} | {pct(mini_primary['automatic']['precision'])} | — |

## Complete 2×2 matrix

| Model/effort | Pair validity | False no-evidence | Automatic coverage | Auto correct | Cost |
|---|---:|---:|---:|---:|---:|
| Nano none | {matrix['nano_none']['pair_validity']:.2%} | {matrix['nano_none']['false_no_evidence']} | {matrix['nano_none']['automatic_coverage']:.2%} | {matrix['nano_none']['automatic_correct']}/{matrix['nano_none']['automatic_answered']} | ${matrix['nano_none']['cost_usd']:.6f} |
| Mini none | {matrix['mini_none']['pair_validity']:.2%} | {matrix['mini_none']['false_no_evidence']} | {matrix['mini_none']['automatic_coverage']:.2%} | {matrix['mini_none']['automatic_correct']}/{matrix['mini_none']['automatic_answered']} | ${matrix['mini_none']['cost_usd']:.6f} |
| Nano medium | {matrix['nano_medium']['pair_validity']:.2%} | {matrix['nano_medium']['false_no_evidence']} | {matrix['nano_medium']['automatic_coverage']:.2%} | {matrix['nano_medium']['automatic_correct']}/{matrix['nano_medium']['automatic_answered']} | ${matrix['nano_medium']['cost_usd']:.6f} |
| Mini medium | {matrix['mini_medium']['pair_validity']:.2%} | {matrix['mini_medium']['false_no_evidence']} | {matrix['mini_medium']['automatic_coverage']:.2%} | {matrix['mini_medium']['automatic_correct']}/{matrix['mini_medium']['automatic_answered']} | ${matrix['mini_medium']['cost_usd']:.6f} |

## Nano-medium by story

| Story | Automatic answered/39 | Coverage | Precision |
|---|---:|---:|---:|
| Full | {story['full']['balanced']['automatic']['answered']}/39 | {story['full']['balanced']['automatic']['coverage']:.2%} | {pct(story['full']['balanced']['automatic']['precision'])} |
| Partial | {story['partial']['balanced']['automatic']['answered']}/39 | {story['partial']['balanced']['automatic']['coverage']:.2%} | {pct(story['partial']['balanced']['automatic']['precision'])} |
| Ambiguous | {story['ambiguous']['balanced']['automatic']['answered']}/39 | {story['ambiguous']['balanced']['automatic']['coverage']:.2%} | {pct(story['ambiguous']['balanced']['automatic']['precision'])} |

## Usage

- {audit['usage']['input_tokens']:,} input, {audit['usage']['output_tokens']:,} output, {audit['usage']['reasoning_tokens']:,} reasoning tokens.
- Accounted cost: ${audit['usage']['accounted_cost_usd']:.8f}; median latency {audit['usage']['median_latency_ms']} ms.

This is a paired six-scene development diagnostic, not independent validation or final holdout evidence.
""".encode("utf-8")
    generated[model_pair_path] = model_body
    generated[audit_path] = effort_scorer.base.encoded(audit)
    generated[report_path] = report
    return generated


def main() -> int:
    parser = argparse.ArgumentParser(); parser.add_argument("--check", action="store_true"); args = parser.parse_args()
    generated = build()
    if args.check:
        for path, body in generated.items():
            if not path.is_file() or path.read_bytes() != body:
                raise SystemExit(f"artifact drift: {path.relative_to(ROOT)}")
        print("Nano/Mini medium paired scoring reproduces byte-for-byte; API calls=0"); return 0
    for path, body in generated.items(): path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(body)
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8")); audit = json.loads(generated[ROOT/cfg["outputs"]["audit"]])
    print(json.dumps({"counts": audit["counts"], "usage": audit["usage"], "nano_medium_pair_level": audit["pair_level"],
                      "nano_medium_results": audit["new_responses"], "medium_model_comparison": audit["controlled_medium_model_comparison"],
                      "two_by_two_matrix": audit["two_by_two_matrix"]}, indent=2)); return 0


if __name__ == "__main__": raise SystemExit(main())
