#!/usr/bin/env python3
"""Freeze the evidence/claim map and manuscript plan without new analysis."""
from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "configs/p1_v4_paper_evidence_synthesis_manuscript_plan.yaml"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def write(path: Path, body: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)


def csv_bytes(header: list[str], rows: list[list[object]]) -> bytes:
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return stream.getvalue().encode()


def main() -> int:
    cfg = yaml.safe_load(CFG.read_text(encoding="utf-8"))
    parents = {key: ROOT / value for key, value in cfg["parents"].items()}
    docs = {key: json.loads(path.read_text(encoding="utf-8")) for key, path in parents.items()}
    architecture = docs["architecture"]
    development = docs["development_review"]
    calibration = docs["calibration_final_review"]
    response = docs["validation_response_freeze"]
    validation = docs["validation_corrected_results"]
    validation_audit = docs["validation_corrected_audit"]
    disposition = docs["validation_descriptive_disposition"]
    arena = docs["causalarena_package"]
    arena_audit = docs["causalarena_package_audit"]

    primary = validation["conditions"]["Constrained-BOSS"]
    full, partial = primary["variants"]["full"], primary["variants"]["partial"]
    checks = {
        "architecture_frozen": architecture["status"] == "PASS_FROZEN_READY_FOR_INDEPENDENT_CALIBRATION_PREFLIGHT",
        "mini_medium_primary": architecture["semantic_contract"]["model_snapshot"] == "gpt-5.4-mini-2026-03-17" and architecture["semantic_contract"]["reasoning_effort"] == "medium",
        "no_primary_closure": architecture["architecture"]["closure"] == "forbidden" and validation["meek_closure"] == 0,
        "calibration_negative_inconclusive": calibration["calibration_outcome"] == "NEGATIVE_OR_INCONCLUSIVE_CALIBRATION_STOP" and calibration["gates"]["partial"]["high_contributing_scenes"] == 53,
        "validation_corrected_replay_pass": validation_audit["status"] == "PASS_CORRECTED_ORACLE_REPLAY" and validation_audit["oracle_scenes_accessed"] == 160,
        "validation_descriptive_not_certified": disposition["scientific_status"] == "DESCRIPTIVE_NOT_CERTIFIED" and disposition["validation_look200_authorized"] is False,
        "validation_point_counts": full["end_to_end_overlay"]["correct"] == full["end_to_end_overlay"]["published"] == 889 and partial["end_to_end_overlay"]["correct"] == partial["end_to_end_overlay"]["published"] == 513,
        "validation_coverage": abs(full["coverage"]["mean_coverage"] - 0.807018172799423) < 1e-15 and abs(partial["coverage"]["mean_coverage"] - 0.46955965909090897) < 1e-15,
        "high_guardrail_not_pass": full["High_guardrail"]["contributing_scenes"] == 37 and partial["High_guardrail"]["contributing_scenes"] == 18 and not full["High_guardrail"]["pass"] and not partial["High_guardrail"]["pass"],
        "ambiguous_abstention": primary["ambiguous_abstention_diagnostic"]["automatic_direction_scenes"] == 0 and primary["ambiguous_abstention_diagnostic"]["scenes"] == 120,
        "response_denominators": response["effective_logical_responses"] == 2640 and response["pair_records"] == 18252 and response["valid_pair_records"] == 17053 and response["six_vote_groups"] == 3042,
        "causalarena_package_pass": arena["status"] == "PASS_FROZEN" and arena["decision"] == "STOP_AT_50_FOR_PAPER" and arena_audit["status"] == "PASS_PAPER_PACKAGE_FROZEN",
        "holdout_still_sealed": disposition["holdout_authorized"] is False and validation["holdout_access"] == 0,
    }
    if not all(checks.values()):
        raise RuntimeError(checks)

    snapshot = {
        "schema_version": "fourgraph.p1_v4_paper_evidence_snapshot.v1",
        "status": "PASS_FROZEN",
        "parent_hashes": {key: sha(path) for key, path in parents.items()},
        "architecture": {
            "primary_parent": "Constrained-BOSS",
            "robustness_parent": "Constrained-FGES",
            "semantic_model": "gpt-5.4-mini-2026-03-17",
            "reasoning_effort": "medium",
            "automatic_agreements": ["VERY_HIGH", "HIGH"],
            "review_only": ["MEDIUM"],
            "abstain": ["UNCERTAIN", "CONFLICT"],
            "publication_states": ["certified_compelled", "certified_semantic_orientation", "parent_compelled_unconfirmed", "unresolved_parent_undirected"],
            "meek_closure": False,
        },
        "controlled_validation": {
            "scope": "independent_validation_look160_descriptive_not_certified",
            "raw_responses": 2640,
            "pair_votes": 18252,
            "valid_pair_votes": 17053,
            "pair_validity": 17053 / 18252,
            "six_vote_groups": 3042,
            "primary_full": {"correct": 889, "published": 889, "point_precision": 1.0, "scene_mean_coverage": full["coverage"]["mean_coverage"], "scene_mean_abstention": full["abstention_rate_scene_mean"], "high_scenes": 37},
            "primary_partial": {"correct": 513, "published": 513, "point_precision": 1.0, "scene_mean_coverage": partial["coverage"]["mean_coverage"], "scene_mean_abstention": partial["abstention_rate_scene_mean"], "high_scenes": 18},
            "ambiguous": {"scenes": 120, "automatic_direction_scenes": 0},
            "graph_validity": {"full": "160/160", "partial": "160/160"},
            "certification_status": "NOT_CERTIFIED_HIGH_GUARDRAIL_SAMPLE_MINIMUM_NOT_MET",
        },
        "development_ablation": {
            "scope": development["scope"],
            "mini_semantic_selected": development["semantic_results"]["mini_medium"]["all_variants"],
            "nano_semantic_selected": development["semantic_results"]["nano_medium"]["all_variants"],
            "parent_compelled_precision": development["parent_compelled_precision"],
            "role": "secondary_development_ablation_only",
        },
        "calibration": {"look": 440, "outcome": calibration["calibration_outcome"], "full_high_scenes": 122, "partial_high_scenes": 53, "minimum_high_scenes": 60},
        "external_benchmark": {
            "scope": arena["claim_scope"],
            "scenarios": 50,
            "metric_rows": 600,
            "decision": arena["decision"],
            "main_table_sha256": arena["artifact_hashes"]["main_table_csv"],
            "forest_plot_sha256": arena["artifact_hashes"]["forest_plot_svg"],
            "semantic_stage_evaluated": False,
        },
        "scientific_disposition": {
            "controlled_validation": "report_descriptively",
            "causalarena": "external_statistical_layer_evidence",
            "p1v4_holdout": "sealed_not_opened",
            "full250": "not_authorized",
        },
    }
    outputs = {key: ROOT / value for key, value in cfg["outputs"].items()}
    write(outputs["evidence_snapshot"], canonical(snapshot))

    claim_rows = [
        ["C01", "methodological", "The framework separates an immutable statistical parent CPDAG from an evidence-annotated publication overlay with explicit unresolved states.", "SUPPORTED_DESIGN", "architecture", "Methods; Fig. 1", "Do not call the overlay a CPDAG."],
        ["C02", "controlled", "On the frozen validation look160, the primary overlay published 889/889 correct Full and 513/513 correct Partial directions.", "SUPPORTED_DESCRIPTIVE", "validation_corrected_results", "Results; Table 2", "Point result only; validation not certified."],
        ["C03", "controlled", "Primary scene-mean direction coverage was 80.70% Full and 46.96% Partial, with abstention 19.30% and 53.04%.", "SUPPORTED_DESCRIPTIVE", "validation_corrected_results", "Results; Table 2", "Corrected overlay scorer; no Meek closure."],
        ["C04", "controlled", "Ambiguous stories produced zero automatic-direction scenes among 120 diagnostic scenes.", "SUPPORTED_DIAGNOSTIC", "validation_corrected_results", "Results; Table 2", "Abstention diagnostic, not certification."],
        ["C05", "controlled", "The validation policy met its registered overall certification gate.", "FORBIDDEN", "validation_descriptive_disposition", "Limitations", "High guardrail had only 37 Full and 18 Partial contributing scenes."],
        ["C06", "calibration", "Calibration was fully successful under all preregistered gates.", "FORBIDDEN", "calibration_final_review", "Limitations", "Partial High had 53/60 required scenes; final result negative/inconclusive."],
        ["C07", "external", "Across 50 CausalArena scenarios, Bootstrap-BOSS had higher skeleton F1 than rerun FoundCause by 8.57 percentage points (95% paired CI 6.45-10.63).", "SUPPORTED", "causalarena_package", "Results; Table 3; Fig. 3", "Statistical layer only."],
        ["C08", "external", "Across the same scenarios, Single-BOSS directed F1 exceeded FoundCause by 4.89 points (95% paired CI 1.87-7.85).", "SUPPORTED", "causalarena_package", "Results; Fig. 3", "One file per scenario."],
        ["C09", "external", "Ensemble and Constrained-BOSS achieved higher skeleton F1 than PC, DAGMA and TabCausal on the frozen 50-scenario inputs.", "SUPPORTED", "causalarena_package", "Results; Table 3; Fig. 3", "Use exact paired intervals; do not claim universal dominance."],
        ["C10", "external", "The semantic stage generalizes to CausalArena.", "FORBIDDEN", "causalarena_package", "Limitations", "No semantic input or API was used in CausalArena."],
        ["C11", "external", "Results are stable across all five CausalArena replicates per scenario.", "FORBIDDEN", "causalarena_package", "Limitations", "Only one preregistered file per scenario; full250 not run."],
        ["C12", "overall", "P1V4 is a promising selective causal-orientation framework whose controlled semantic behavior and external statistical layer are supported by complementary, non-interchangeable evidence.", "SUPPORTED_CAUTIOUS_SYNTHESIS", "validation_corrected_results + causalarena_package", "Abstract; Discussion", "Do not merge denominators or call the whole framework externally validated."],
    ]
    write(outputs["claim_matrix"], csv_bytes(["claim_id", "evidence_tier", "claim", "status", "source", "paper_location", "restriction"], claim_rows))

    registry = {
        "schema_version": "fourgraph.p1_v4_paper_table_figure_registry.v1",
        "main_paper": {
            "figures": [
                {"id": "Figure 1", "title": "P1V4 architecture and evidence flow", "status": "TO_CREATE_FROM_FROZEN_ARCHITECTURE", "source": "architecture"},
                {"id": "Figure 2", "title": "Controlled validation precision-coverage-abstention", "status": "TO_CREATE_MECHANICALLY_NO_NEW_METRICS", "source": "validation_corrected_results"},
                {"id": "Figure 3", "title": "CausalArena paired F1 forest plot", "status": "READY", "path": "reports/paper/p1_v4_causalarena_tranche50_forest_plot.svg"},
            ],
            "tables": [
                {"id": "Table 1", "title": "Framework components and publication states", "status": "TO_CREATE_FROM_FROZEN_ARCHITECTURE"},
                {"id": "Table 2", "title": "Independent validation look160 descriptive results", "status": "TO_CREATE_FROM_EVIDENCE_SNAPSHOT"},
                {"id": "Table 3", "title": "CausalArena 50-scenario statistical benchmark", "status": "READY", "path": "reports/paper/p1_v4_causalarena_tranche50_main_table.tex"},
            ],
        },
        "supplement": {
            "items": [
                "Nano-medium versus Mini-medium development ablation",
                "Sequential calibration looks and final negative/inconclusive gate disposition",
                "Supplemental-80 study kept separate from validation",
                "All prompt/schema/validator and algorithm manifests",
                "Pair-validity and invalid-reason table",
                "Incident and retry ledger",
                "CausalArena node-count/domain failure breakdown",
                "Runtime, token and cost accounting from frozen ledgers",
                "Reproducibility and environment hashes",
            ]
        },
    }
    write(outputs["table_figure_registry"], canonical(registry))

    plan = """# P1V4 manuscript plan - frozen evidence synthesis

## Central research question

Can a selective framework combine observational causal discovery with sentence-grounded semantic evidence to publish only supported directions, retain unresolved uncertainty, and expose a useful precision-coverage trade-off?

## Contribution framing

1. An immutable statistical-parent/evidence-overlay separation: the publication graph may abstain without rewriting the parent CPDAG.
2. Pair-level sentence-ID evidence validation and six balanced prompts, with invalid pairs abstaining independently.
3. Separate handling of parent-compelled confirmation and orientation of parent-undirected edges, with explicit provenance states and no primary Meek closure.
4. A heterogeneous statistical parent pipeline and fail-closed graph validity rules.
5. A reproducible evaluation that reports precision, coverage, abstention, failures and resources rather than forced full orientation.

These are methodological contributions; the manuscript must not claim that every component is historically first without a separate literature review.

## Frozen manuscript structure

1. **Introduction:** problem, selective publication objective, contributions, cautious scope.
2. **Related work:** causal discovery, LLM causal reasoning, evidence-grounded extraction, selective prediction/abstention.
3. **Framework:** ensemble skeleton, Constrained-BOSS primary, Constrained-FGES robustness, Mini-medium evidence contract, six-vote aggregation, publication overlay.
4. **Experimental design:** development/calibration/validation separation; corrected overlay contract; CausalArena external statistical benchmark; denominators and uncertainty.
5. **Controlled results:** pair validity; semantic-selected and compelled-confirmed components; Full/Partial precision, coverage and abstention; Ambiguous diagnostic; certification limitation.
6. **External statistical benchmark:** 50 scenarios, matched baselines, paired intervals, graph validity and precision-recall trade-off.
7. **Ablations and failure analysis:** Nano/Mini development ablation; parent compelled versus semantic selection; no-closure choice; invalid graphs, provider/adapter incidents and fail-closed behavior.
8. **Efficiency:** fits, API calls, tokens, latency, RAM and storage, calculated only from frozen ledgers.
9. **Discussion and limitations:** descriptive validation, unmet High minimum, no external semantic benchmark, one replicate/scenario, synthetic-reference limitations, sealed holdout.
10. **Conclusion:** cautious evidence synthesis and future independent replication.

## Statistical and reporting rules

- Never pool calibration, supplemental and validation scenes into one certification denominator.
- Report look160 as descriptive independent validation, not certified validation.
- Keep CausalArena statistical-only; never imply that it validates the semantic stage.
- Report point counts, scene-mean coverage/abstention and the registered confidence evidence with their exact units.
- Preserve all failures in denominators and distinguish graph invalidity from execution failure.
- Main text uses exact frozen values; rounding is presentation-only and source values remain machine-readable.
- No new threshold, method selection or post-hoc subgroup claim may be introduced during writing.

## Next authorized work

Draft the manuscript, mechanically create Figure 1/Figure 2 and Table 1/Table 2 from the frozen snapshot, assemble supplementary material and a reproducibility checklist. Any new experiment requires a separate protocol amendment.
"""
    write(outputs["manuscript_plan"], plan.encode())

    audit = {
        "schema_version": "fourgraph.p1_v4_paper_evidence_synthesis_manuscript_plan_audit.v1",
        "status": "PASS_MANUSCRIPT_PLAN_FROZEN",
        "checks": checks | {"claim_rows_12": len(claim_rows) == 12, "forbidden_claims_explicit": sum(row[3] == "FORBIDDEN" for row in claim_rows) == 4, "registry_main_figures_3": len(registry["main_paper"]["figures"]) == 3, "registry_main_tables_3": len(registry["main_paper"]["tables"]) == 3},
        "config_sha256": sha(CFG),
        "parent_hashes": snapshot["parent_hashes"],
        "evidence_snapshot_sha256": sha(outputs["evidence_snapshot"]),
        "claim_matrix_sha256": sha(outputs["claim_matrix"]),
        "table_figure_registry_sha256": sha(outputs["table_figure_registry"]),
        "manuscript_plan_sha256": sha(outputs["manuscript_plan"]),
        **cfg["boundaries"],
    }
    write(outputs["audit"], canonical(audit))
    report = f"""# P1V4 paper evidence synthesis and manuscript-plan freeze

Status: **PASS_MANUSCRIPT_PLAN_FROZEN**

The checkpoint freezes complementary, non-interchangeable evidence: descriptive controlled validation of the full selective publication overlay, and an external statistical-layer benchmark across 50 CausalArena scenarios. The validation look160 is explicitly not certified because the registered High minimum was not met; CausalArena does not evaluate the semantic stage.

## Frozen outputs

- Evidence snapshot: `{cfg['outputs']['evidence_snapshot']}`
- Claim-evidence matrix: `{cfg['outputs']['claim_matrix']}`
- Table/figure registry: `{cfg['outputs']['table_figure_registry']}`
- Manuscript plan: `{cfg['outputs']['manuscript_plan']}`

No metric, fit, API call, Oracle read or holdout access occurred. Full250 and the P1V4 holdout remain locked. The next permitted activity is manuscript and supplement drafting from these frozen artifacts.
"""
    write(outputs["report"], report.encode())
    print(json.dumps(audit, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
