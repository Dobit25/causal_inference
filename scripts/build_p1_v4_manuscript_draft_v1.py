#!/usr/bin/env python3
"""Build manuscript v1 and core paper artifacts from frozen evidence only."""
from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import yaml

ROOT = Path(__file__).resolve().parents[1]
CFG = ROOT / "configs/p1_v4_manuscript_draft_v1_build.yaml"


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


def pct(value: float) -> str:
    return f"{100 * value:.2f}"


def make_figure1(path: Path, png_path: Path) -> None:
    matplotlib.rcParams["svg.hashsalt"] = "p1v4-figure1-v1"
    fig, ax = plt.subplots(figsize=(14.2, 7.4))
    ax.set_xlim(0, 14.2); ax.set_ylim(0, 7.4); ax.axis("off")

    def box(x, y, w, h, text, color, subtitle=""):
        patch = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.03,rounding_size=0.08", facecolor=color, edgecolor="#263238", linewidth=1.2)
        ax.add_patch(patch)
        ax.text(x + w / 2, y + h * 0.63, text, ha="center", va="center", fontsize=10.0, fontweight="bold", color="#102027")
        if subtitle:
            ax.text(x + w / 2, y + h * 0.27, subtitle, ha="center", va="center", fontsize=7.7, color="#37474F", linespacing=1.25)

    def arrow(x1, y1, x2, y2):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=13, linewidth=1.25, color="#455A64"))

    box(0.35, 5.35, 2.05, 1.05, "Observational data", "#E3F2FD", "Public table\nreference graph hidden")
    box(0.35, 3.45, 2.05, 1.05, "Public story", "#FFF3E0", "Full / Partial / Ambiguous")
    box(2.9, 5.15, 2.55, 1.45, "Heterogeneous discovery", "#DCEFE3", "BOSS | Bootstrap-BOSS\nPC | MMPC | FGES")
    box(5.95, 5.15, 2.15, 1.45, "Ensemble skeleton", "#C8E6C9", "3/5 vote\n3/4 with one invalid method")
    box(8.6, 5.15, 2.15, 1.45, "Constrained parents", "#A5D6A7", "BOSS primary\nFGES robustness")
    box(2.9, 3.25, 2.55, 1.45, "Mini-medium x 6", "#FFE0B2", "Sentence-ID evidence\npair-level output")
    box(5.95, 3.25, 2.15, 1.45, "Validators + votes", "#FFCC80", "VERY_HIGH / HIGH\nMEDIUM / UNCERTAIN / CONFLICT")
    box(8.6, 3.25, 2.15, 1.45, "Condition filter", "#FFB74D", "Keep evidence only for edges\nin each parent graph")
    box(11.35, 3.7, 2.45, 2.25, "Publication overlay", "#D1C4E9", "Certified direction\nor unresolved adjacency\n\nNo Meek closure")

    # Publication rules are a compact legend rather than another processing stage.
    rule = FancyBboxPatch((2.9, 0.75), 7.85, 1.65, boxstyle="round,pad=0.04,rounding_size=0.08", facecolor="#F3F0F8", edgecolor="#455A64", linewidth=1.1)
    ax.add_patch(rule)
    ax.text(6.825, 2.12, "Deterministic publication rules", ha="center", va="center", fontsize=10.2, fontweight="bold")
    ax.text(3.25, 1.58, "Parent directed", fontsize=9.2, fontweight="bold", color="#4527A0")
    ax.text(3.25, 1.15, "Publish only if Mini confirms\nthe same direction", fontsize=7.8, color="#37474F")
    ax.text(5.95, 1.58, "Parent undirected", fontsize=9.2, fontweight="bold", color="#4527A0")
    ax.text(5.95, 1.15, "Publish only at\nVERY_HIGH / HIGH", fontsize=7.8, color="#37474F")
    ax.text(8.55, 1.58, "All other cases", fontsize=9.2, fontweight="bold", color="#455A64")
    ax.text(8.55, 1.15, "Keep the adjacency\nunresolved", fontsize=7.8, color="#37474F")

    arrow(2.4, 5.87, 2.9, 5.87); arrow(5.45, 5.87, 5.95, 5.87); arrow(8.1, 5.87, 8.6, 5.87)
    arrow(2.4, 3.97, 2.9, 3.97); arrow(5.45, 3.97, 5.95, 3.97); arrow(8.1, 3.97, 8.6, 3.97)
    arrow(9.68, 5.15, 9.68, 4.70)
    arrow(10.75, 5.87, 11.35, 5.25); arrow(10.75, 3.97, 11.35, 4.42)
    ax.text(7.1, 7.05, "P1V4 selective evidence-annotated causal orientation", ha="center", va="center", fontsize=16, fontweight="bold")
    ax.text(7.1, 0.30, "Parent CPDAG remains immutable; the published object is an evidence-annotated partial-graph overlay.", ha="center", fontsize=9.5, color="#37474F")
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, format="svg", metadata={"Date": None, "Creator": "fourgraph deterministic manuscript build"})
    fig.savefig(png_path, format="png", dpi=180, metadata={"Software": "fourgraph deterministic manuscript build"})
    plt.close(fig)


def make_figure2(path: Path, png_path: Path, full: dict, partial: dict) -> None:
    matplotlib.rcParams["svg.hashsalt"] = "p1v4-figure2-v1"
    labels = ["Full", "Partial"]
    coverage = [100 * full["coverage"]["mean_coverage"], 100 * partial["coverage"]["mean_coverage"]]
    abstain = [100 * full["abstention_rate_scene_mean"], 100 * partial["abstention_rate_scene_mean"]]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.7), gridspec_kw={"width_ratios": [1.35, 1]})
    y = [1, 0]
    ax1.barh(y, coverage, color="#2E7D32", label="Published direction coverage")
    ax1.barh(y, abstain, left=coverage, color="#CFD8DC", label="Abstention")
    for i, ypos in enumerate(y):
        ax1.text(coverage[i] / 2, ypos, f"{coverage[i]:.2f}%", ha="center", va="center", color="white", fontweight="bold")
        ax1.text(coverage[i] + abstain[i] / 2, ypos, f"{abstain[i]:.2f}%", ha="center", va="center", color="#263238", fontweight="bold")
    ax1.set_yticks(y, labels); ax1.set_xlim(0, 100); ax1.set_xlabel("Scene-mean percentage")
    ax1.set_title("Selective publication")
    ax1.legend(loc="lower center", bbox_to_anchor=(0.5, -0.30), ncol=1, frameon=False)

    published = [full["end_to_end_overlay"]["published"], partial["end_to_end_overlay"]["published"]]
    correct = [full["end_to_end_overlay"]["correct"], partial["end_to_end_overlay"]["correct"]]
    ax2.bar(labels, published, color=["#1565C0", "#42A5F5"], width=0.62)
    for i, (p, c) in enumerate(zip(published, correct)):
        ax2.text(i, p + 20, f"{c}/{p} correct\n100% point precision", ha="center", va="bottom", fontsize=9, fontweight="bold")
    ax2.set_ylim(0, max(published) * 1.22); ax2.set_ylabel("Published directions")
    ax2.set_title("Observed correctness")
    fig.suptitle("Independent validation look 160 (descriptive, not certified)", fontsize=14, fontweight="bold")
    fig.text(0.5, 0.01, "High guardrail minimum was not met (37 Full; 18 Partial contributing scenes). No Meek closure.", ha="center", fontsize=9, color="#B71C1C")
    fig.tight_layout(rect=[0, 0.08, 1, 0.93])
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, format="svg", metadata={"Date": None, "Creator": "fourgraph deterministic manuscript build"})
    fig.savefig(png_path, format="png", dpi=180, metadata={"Software": "fourgraph deterministic manuscript build"})
    plt.close(fig)


def main() -> int:
    cfg = yaml.safe_load(CFG.read_text(encoding="utf-8"))
    parents = {key: ROOT / value for key, value in cfg["parents"].items()}
    outputs = {key: ROOT / value for key, value in cfg["outputs"].items()}
    evidence = json.loads(parents["evidence_snapshot"].read_text(encoding="utf-8"))
    evidence_audit = json.loads(parents["evidence_audit"].read_text(encoding="utf-8"))
    architecture = json.loads(parents["architecture"].read_text(encoding="utf-8"))
    response = json.loads(parents["validation_response_freeze"].read_text(encoding="utf-8"))
    validation = json.loads(parents["validation_results"].read_text(encoding="utf-8"))
    disposition = json.loads(parents["validation_disposition"].read_text(encoding="utf-8"))
    arena_review = json.loads(parents["causalarena_review"].read_text(encoding="utf-8"))
    arena_package = json.loads(parents["causalarena_package"].read_text(encoding="utf-8"))
    full = validation["conditions"]["Constrained-BOSS"]["variants"]["full"]
    partial = validation["conditions"]["Constrained-BOSS"]["variants"]["partial"]
    checks = {
        "evidence_freeze_pass": evidence["status"] == "PASS_FROZEN" and evidence_audit["status"] == "PASS_MANUSCRIPT_PLAN_FROZEN",
        "controlled_descriptive": disposition["scientific_status"] == "DESCRIPTIVE_NOT_CERTIFIED",
        "validation_counts": full["end_to_end_overlay"]["published"] == 889 and partial["end_to_end_overlay"]["published"] == 513,
        "response_denominators": response["pair_records"] == 18252 and response["valid_pair_records"] == 17053,
        "arena_stop50": arena_package["decision"] == "STOP_AT_50_FOR_PAPER" and arena_review["full250_authorized"] is False,
        "parent_immutable": architecture["architecture"]["parent_mutation"] == "forbidden",
        "no_closure": architecture["architecture"]["closure"] == "forbidden",
        "figure3_pinned": sha(parents["figure3"]) == arena_package["artifact_hashes"]["forest_plot_svg"],
        "table3_pinned": sha(parents["table3"]) == arena_package["artifact_hashes"]["main_table_tex"],
        "holdout_sealed": disposition["holdout_authorized"] is False,
    }
    if not all(checks.values()):
        raise RuntimeError(checks)

    make_figure1(outputs["figure1"], outputs["figure1_png"])
    make_figure2(outputs["figure2"], outputs["figure2_png"], full, partial)

    table1_rows = [
        ["certified_compelled", "Parent directed", "Mini automatic direction matches parent direction", "Publish parent direction", "Statistical parent + semantic confirmation"],
        ["certified_semantic_orientation", "Parent undirected", "Mini VERY_HIGH or HIGH direction", "Publish semantic direction", "Semantic evidence"],
        ["parent_compelled_unconfirmed", "Parent directed", "No matching automatic confirmation or conflict", "Keep adjacency unresolved", "Framework abstention"],
        ["unresolved_parent_undirected", "Parent undirected", "MEDIUM, UNCERTAIN, CONFLICT, or invalid pair", "Keep adjacency unresolved", "Framework abstention"],
    ]
    table1_header = ["publication_state", "parent_edge", "semantic_rule", "published_output", "provenance"]
    write(outputs["table1_csv"], csv_bytes(table1_header, table1_rows))
    tex1 = ["\\begin{tabular}{p{0.21\\linewidth}p{0.13\\linewidth}p{0.28\\linewidth}p{0.18\\linewidth}p{0.14\\linewidth}}", "\\toprule", "State & Parent & Semantic rule & Output & Provenance \\\\", "\\midrule"]
    for row in table1_rows:
        escaped = [str(x).replace("_", "\\_") for x in row]
        tex1.append(" & ".join(escaped) + " \\\\")
    tex1 += ["\\bottomrule", "\\end{tabular}"]
    write(outputs["table1_tex"], ("\n".join(tex1) + "\n").encode())

    table2_rows = []
    for variant, item in (("Full", full), ("Partial", partial)):
        table2_rows.append([
            variant, 160, item["end_to_end_overlay"]["correct"], item["end_to_end_overlay"]["published"],
            pct(item["end_to_end_overlay"]["precision"]), pct(item["coverage"]["mean_coverage"]),
            pct(item["abstention_rate_scene_mean"]), item["semantic_selected"]["published"], item["certified_compelled"]["published"],
            item["High_guardrail"]["contributing_scenes"], "NO", "160/160",
        ])
    table2_header = ["variant", "scenes", "correct", "published", "point_precision_pct", "scene_mean_coverage_pct", "scene_mean_abstention_pct", "semantic_selected", "certified_compelled", "high_contributing_scenes", "overall_certified", "valid_overlays"]
    write(outputs["table2_csv"], csv_bytes(table2_header, table2_rows))
    tex2 = ["\\begin{tabular}{lrrrrrrrrl}", "\\toprule", "Story & Correct/published & Precision & Coverage & Abstain & Semantic & Compelled & High scenes & Valid & Certified \\\\", "\\midrule"]
    for row in table2_rows:
        tex2.append(f"{row[0]} & {row[2]}/{row[3]} & {row[4]} & {row[5]} & {row[6]} & {row[7]} & {row[8]} & {row[9]} & {row[11]} & {row[10]} \\\\")
    tex2 += ["\\bottomrule", "\\end{tabular}", "% Precision/coverage/abstention are percentages. Results are descriptive; High minimum was not met."]
    write(outputs["table2_tex"], ("\n".join(tex2) + "\n").encode())

    manuscript = f"""# Selective Evidence-Annotated Causal Orientation from Observational Data and Public Stories

## Abstract

Causal discovery from observational data often leaves directions unidentified, while forcing a complete directed graph can convert statistical ambiguity or semantic hallucination into unsupported causal claims. We present P1V4, a selective framework that combines a heterogeneous statistical discovery layer with sentence-grounded semantic evidence. The statistical layer forms an ensemble skeleton from BOSS, Bootstrap-BOSS, PC, MMPC, and FGES, then estimates Constrained-BOSS as the primary parent and Constrained-FGES as a robustness comparator. GPT-5.4 Mini with medium reasoning evaluates only parent adjacencies under six balanced prompts and a sentence-ID contract. Pair-level validators and deterministic vote aggregation publish a direction only at VERY_HIGH or HIGH agreement; otherwise the adjacency remains unresolved. The statistical parent CPDAG is immutable and the reported object is an evidence-annotated partial-graph overlay, not a replacement CPDAG.

On a frozen independent 160-scene controlled validation cohort, 17,053/18,252 pair votes were valid. The primary overlay published 889/889 correct directions for Full stories at 80.70% scene-mean coverage and 513/513 for Partial stories at 46.96% coverage; Ambiguous stories produced zero automatic-direction scenes in a fixed 120-scene diagnostic subset. These are descriptive point results rather than a certified validation claim because the preregistered High minimum was not met (37 Full and 18 Partial contributing scenes). In a separate statistical-only benchmark using one preregistered file from each of 50 CausalArena scenarios, Bootstrap-BOSS exceeded rerun FoundCause skeleton F1 by 8.57 percentage points (95% paired bootstrap interval 6.45-10.63), and Single-BOSS exceeded FoundCause directed F1 by 4.89 points (1.87-7.85). The evidence supports a promising selective architecture and competitive statistical layer, but not external validation of the semantic stage, full-replicate stability, or universal method superiority.

## 1. Introduction

Observational causal discovery is fundamentally a partial-identification problem. Markov-equivalent DAGs may imply the same conditional independences, and finite samples, model misspecification, or search failures add further ambiguity. A CPDAG represents this uncertainty explicitly, but many downstream workflows prefer directed hypotheses. Large language models can extract directional statements from text, yet unconstrained use risks importing world knowledge, mistaking association for causation, or inventing evidence.

P1V4 treats causal orientation as selective publication rather than forced completion. Statistical procedures decide which variables are adjacent. A semantic model examines only those adjacencies using a numbered public story and must cite sentence IDs. The framework can confirm a statistically compelled direction, orient a statistically undirected edge, or abstain. Crucially, abstention does not mutate the parent CPDAG: the publication layer may show an adjacency without endorsing its direction.

This study asks whether such a framework can preserve high observed precision while maintaining useful coverage and transparent uncertainty. Its contributions are: (1) a heterogeneous, fail-closed statistical parent construction; (2) a pair-level evidence contract with six balanced prompts; (3) separate rules for confirming compelled directions and selecting directions on undirected edges; (4) an evidence-annotated overlay with edge-level provenance; and (5) evaluation that reports precision, coverage, abstention, validity, incidents, and resource use. These are methodological contributions; historical priority claims require a separate audited literature review.

## 2. Related work

Constraint-based and score-based causal discovery provide complementary routes to equivalence-class learning [Spirtes et al., 2000; Chickering, 2002]. Modern continuous-optimization approaches such as NOTEARS and DAGMA directly estimate DAGs, whereas CPDAG-oriented procedures preserve equivalence uncertainty. Selective prediction studies when a model should abstain rather than make a forced prediction [Geifman and El-Yaniv, 2017]. Recent work has explored causal reasoning with language models and benchmarked associational, interventional, and counterfactual reasoning, but reliable graph discovery additionally requires controlling adjacency, evidence provenance, and within-graph dependence.

P1V4 does not ask a language model to generate an entire graph. It constrains semantic processing to a statistical candidate pool and validates literal story evidence at pair level. The closest conceptual intersection is evidence-grounded information extraction plus selective prediction applied to causal graph orientation. This draft uses provisional citations; bibliographic metadata and novelty wording must be audited before submission.

## 3. Framework

### 3.1 Statistical parent

For each unordered pair {{i,j}}, five method-level adjacency votes are obtained from Single-BOSS, Bootstrap-BOSS at adjacency stability 0.80, PC, MMPC, and FGES. With five valid methods, the ensemble includes an adjacency when at least three vote for it. If exactly one method returns an invalid graph, that method contributes `INVALID_NO_VOTE` and the threshold becomes three of four. Two or more invalid methods fail the scene closed. Invalid graphs are never repaired.

The ensemble skeleton constrains two estimators: Constrained-BOSS is primary and Constrained-FGES is a robustness comparator. Both must return valid parent CPDAGs. The shared semantic pool is the union of their adjacencies, but evidence is filtered separately back to each condition before publication.

### 3.2 Semantic evidence

Each Full, Partial, or Ambiguous story is split into numbered sentences. GPT-5.4 Mini (snapshot `gpt-5.4-mini-2026-03-17`, medium reasoning) receives a set of requested pairs and returns `DIRECTED`, `NO_DIRECT_DIRECTION_EVIDENCE`, or `PROCESSING_UNCERTAIN`, together with cause, effect, and up to three sentence IDs. Six fixed prompts vary pair order or wording without changing semantics.

Production and independently structured reference validators verify pair identity, evidence IDs, variable mentions, direction mapping, and evidence-direction consistency. An invalid judgment abstains only its pair. Six votes are aggregated into VERY_HIGH, HIGH, MEDIUM, UNCERTAIN, or CONFLICT. VERY_HIGH and HIGH are automatic, MEDIUM is review-only, and UNCERTAIN/CONFLICT abstain.

### 3.3 Publication overlay

For a parent-compelled edge, the direction is published only when the semantic candidate matches the parent. For a parent-undirected edge, an automatic semantic candidate may be published if compatible with the parent. All other adjacencies remain unresolved. No Meek closure is used in the primary output. Figure 1 summarizes the pipeline; Table 1 defines the four publication states.

![Figure 1. P1V4 framework pipeline.](p1_v4_figure1_framework_pipeline.svg)

| Publication state | Parent edge | Semantic requirement | Published output |
|---|---|---|---|
| `certified_compelled` | Directed | Automatic direction matches parent | Parent direction |
| `certified_semantic_orientation` | Undirected | VERY_HIGH or HIGH direction | Semantic direction |
| `parent_compelled_unconfirmed` | Directed | Missing, uncertain, or conflicting confirmation | Unresolved adjacency |
| `unresolved_parent_undirected` | Undirected | Below automatic threshold or invalid pair | Unresolved adjacency |

## 4. Experimental design

The research record separates method development, sequential calibration, supplemental analysis, independent validation, and external benchmarking. Development results were used to freeze Mini-medium and the architecture. Calibration stopped at its registered maximum of 440 scenes: Full met its gates, but Partial supplied 53 High-contributing scenes versus the registered minimum of 60, producing a negative/inconclusive calibration disposition. A separate 80-scene supplemental study was not relabeled as validation.

Independent validation used 160 frozen scenes. Full and Partial were certification variants; Ambiguous was a fixed 120-scene abstention diagnostic. The corrected scorer applies the frozen evidence-overlay contract and preserves the earlier incorrect CPDAG-style scorer as incident evidence. Metrics are published-direction precision, scene-mean coverage, abstention, pair validity, graph validity, and component counts. Calibration, supplemental, and validation denominators are never pooled.

CausalArena evaluates only the statistical layer. One file was preregistered from each of 50 scenarios. All internal methods and External PC, DAGMA, FoundCause, and TabCausal were rerun on matched inputs. Reference graphs were isolated until predictions were frozen. Uncertainty uses 10,000 paired scenario-cluster bootstrap replicates. This design measures scenario breadth, not stability over all five replicates.

## 5. Controlled validation results

The response freeze contains 2,640 effective responses, 18,252 pair votes, and 3,042 six-vote groups. Pair validity was {100 * evidence['controlled_validation']['pair_validity']:.2f}%. Production and reference validators agreed on every pair. Full stories yielded 889/889 correct published directions at 80.70% scene-mean coverage and 19.30% abstention. Partial stories yielded 513/513 correct at 46.96% coverage and 53.04% abstention. Both overlays were valid in 160/160 scenes, and no oriented false adjacency was observed under the corrected scoring contract.

These point results are strong but not a certification claim. The scene-level precision and coverage processes passed, while the High guardrail lacked its registered minimum: 37 Full and 18 Partial contributing scenes. Ambiguous stories produced zero automatic-direction scenes among 120 diagnostic scenes. Figure 2 and Table 2 report these results without combining them with calibration or supplemental data.

![Figure 2. Descriptive validation precision, coverage, and abstention.](p1_v4_figure2_validation_selective_performance.svg)

| Story | Correct/published | Point precision | Scene-mean coverage | Abstention | Semantic-selected | Certified-compelled | High scenes | Certified? |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Full | 889/889 | 100% | 80.70% | 19.30% | 413 | 476 | 37 | No |
| Partial | 513/513 | 100% | 46.96% | 53.04% | 253 | 260 | 18 | No |

## 6. External statistical benchmark

Across 50 CausalArena scenarios, Bootstrap-BOSS achieved 72.88% pooled skeleton F1 and Single-BOSS 72.37%; FoundCause achieved 64.31%. The paired Bootstrap-BOSS minus FoundCause skeleton-F1 difference was +8.57 percentage points (95% CI 6.45-10.63). The Single-BOSS minus FoundCause directed-F1 difference was +4.89 points (1.87-7.85). Ensemble 3/5 and Constrained-BOSS also exceeded PC, DAGMA, and TabCausal in skeleton F1, with paired intervals excluding zero.

The methods express different operating points. Constrained-BOSS had the highest pooled skeleton precision (85.26%) but lower recall (59.86%); Bootstrap-BOSS provided the highest F1. All internal constrained/ensemble conditions were graph-valid on 50/50 files. Failures and invalid graphs for comparison methods remained in the denominator. Figure 3 shows paired effects and Table 3 reports all conditions.

![Figure 3. Paired CausalArena F1 differences across 50 scenarios.](p1_v4_causalarena_tranche50_forest_plot.svg)

The complete 12-condition machine-readable and LaTeX versions of Table 3 are provided in `p1_v4_causalarena_tranche50_main_table.csv` and `.tex`.

## 7. Ablations and failure analysis

On 30 development scenes, Mini-medium selected 239 automatic semantic directions with zero observed errors, compared with 191 for Nano-medium on the same frozen inputs. This is a model-development ablation, not independent proof of Mini superiority. Raw compelled directions were materially less accurate in development (76.11% for Constrained-BOSS and 73.21% for Constrained-FGES), motivating semantic confirmation before publication.

The no-closure primary analysis isolates the provenance of each direction. Earlier Meek-closure diagnostics increased coverage but propagated parent or semantic mistakes, especially under Partial stories; closure therefore remains outside the primary contract.

Technical incidents were handled append-only and fail-closed. The most consequential scientific implementation incident applied a CPDAG validator to the publication overlay, suppressing directions when a compelled arrow was withheld. A preregistered amendment and offline replay corrected the scorer without new API calls or scenes. Provider transport errors were replaced only through hash-pinned overlays. CausalArena retained singular-matrix PC failures and invalid returned graphs in denominators. Appendix A lists incidents and dispositions.

## 8. Efficiency and reproducibility

The controlled validation issued 2,640 Mini-medium calls, all reconciled to effective responses before scoring. Exact token/cost totals are reported only from frozen provider ledgers in the supplement; this draft does not reconstruct missing totals from partial batch summaries. The 50-scenario CausalArena run required 10,300 internal fits and 200 external predictions, consuming 7.56 internal and 10.45 external worker-hours. Peak internal job memory was approximately 1,054 MiB. Expanding to 250 files was projected to add 41,200 fits, 800 baseline predictions, and about 72.1 worker-hours, so the registered review stopped at 50 scenarios for the paper.

All plans, predictions, metrics, retry overlays, environment identities, and paper artifacts are hash-pinned. The release manifest is an explicit whitelist rather than a bulk snapshot of the historical development worktree.

## 9. Discussion and limitations

The controlled results suggest that selective semantic publication can maintain high observed point precision while retaining useful coverage. Full evidence supports substantially more publication than Partial evidence, and Ambiguous inputs trigger abstention. The statistical benchmark independently indicates that the parent layer is competitive across heterogeneous synthetic scenarios. Together these findings support the architecture, but the evidence tiers are complementary rather than interchangeable.

Several limitations constrain the claims. First, validation did not meet the registered High sample minimum, so the overall policy is not certified. Second, CausalArena evaluates only the statistical layer and one replicate per scenario. Third, controlled stories are generated under a known data-generation protocol and do not establish robustness to natural scientific prose. Fourth, reference graphs in benchmarks are evaluation targets rather than guarantees of real-world causal truth. Fifth, the final P1V4 holdout remains sealed. Finally, the literature review and novelty language require an independent citation audit before submission.

## 10. Conclusion

P1V4 demonstrates a reproducible approach to combining statistical causal discovery with sentence-grounded semantic evidence while preserving unresolved uncertainty. Its central design choice is to publish an evidence-annotated overlay rather than rewrite or force-complete the statistical parent CPDAG. Descriptive independent validation shows high observed precision with meaningful Full/Partial coverage, and an external 50-scenario benchmark supports the competitiveness of the statistical layer. Future work should independently validate the semantic stage on natural text, test replicate stability where needed, and evaluate downstream decisions without relaxing the frozen abstention policy.

## Provisional references requiring audit

- Pearl, J. *Causality*, second edition, 2009.
- Spirtes, P., Glymour, C., and Scheines, R. *Causation, Prediction, and Search*, second edition, 2000.
- Chickering, D. M. Optimal structure identification with greedy search, 2002.
- Zheng, X. et al. DAGs with NO TEARS, 2018.
- Bello, K. et al. DAGMA: Learning DAGs via M-matrices and a log-determinant acyclicity characterization, 2022.
- Geifman, Y. and El-Yaniv, R. Selective classification for deep neural networks, 2017.
- CausalArena benchmark paper and baseline implementations: bibliographic metadata to be verified against the frozen benchmark source before submission.
"""
    write(outputs["manuscript"], manuscript.encode())

    supplement = """# P1V4 supplementary material outline

## S1. Protocol chronology and preregistration
- A0/A1/B/C through P1V4; exact decision points and amendments.

## S2. Statistical algorithms and environments
- BOSS, Bootstrap-BOSS, PC, MMPC, FGES, ensemble and constrained estimators.
- Java/Tetrad, R/bnlearn, Python and `cau` environment hashes.

## S3. Semantic contract
- Prompt, schema, sentence-ID rules, six prompt variants and model snapshot.
- Production/reference validator conformance.

## S4. Development ablations
- Nano-medium versus Mini-medium.
- Story-only, CPDAG-context, compact prompt and batch-size diagnostics.
- Compelled confirmation and no-closure decision.

## S5. Calibration and supplemental studies
- Registered looks 120-440, confidence processes, futility and final disposition.
- Supplemental-80 kept separate from validation.

## S6. Independent validation
- Response freeze, pair validity, six-vote aggregation, corrected overlay replay.
- Full/Partial/Ambiguous tables and exact denominators.

## S7. CausalArena benchmark
- Exact 50 identities, matched baseline environments, all metric rows and paired intervals.
- Node-count/domain failure breakdown and resource projections.

## S8. Incidents and amendments
- Append-only incident table with cause, scope, disposition and affected hashes.

## S9. Runtime, usage and cost
- Provider-reported usage ledgers by phase; fit/runtime/RAM/storage summaries.

## S10. Reproducibility
- Commands, release manifest, artifact hashes, deterministic replay and test results.
"""
    write(outputs["supplementary_outline"], supplement.encode())

    incidents = """# Appendix A - incident and disposition summary

| Incident family | Scientific impact | Disposition |
|---|---|---|
| Whole-response rejection in early P1V3 | Underestimated usable pair evidence | Replaced by pair-level validation; historical outputs retained |
| Story/graph wiring and alias incidents | Risk of mismatched semantic identities | Hash-pinned alias mapping and deterministic replay |
| Shared-union directions outside parent | Created closure implementation defects | Condition-specific filtering amendment; replayed offline |
| Global direction conflicts | Could force arbitrary cycle breaking | Fail closed and keep involved adjacencies unresolved |
| Invalid method graph in ensemble | Runner crash or asymmetric treatment | `INVALID_NO_VOTE`; 3/4 fallback for exactly one invalid method |
| Provider connection/timeout errors | Missing raw semantic responses | Separately authorized retry overlays; originals preserved |
| Validation overlay scored as CPDAG | Suppressed publication, especially Partial | Corrected overlay scorer amendment; historical result retained as incident evidence |
| CausalArena Single-BOSS dispatch mismatch | First smoke fit rejected before algorithm run | Exact `Single-BOSS -> BOSS` adapter mapping and replacement plan |
| Sleep/RAM/output-directory interruptions | Incomplete statistical execution | Resume from execution identity cache; no duplicate fit |
| FoundCause post-output cleanup hang | Process timed out after writing prediction | Quarantine schema/hash audit accepted only complete output |
| Windows `conda run` parallel collision | One parallel worker failed before model | Direct pinned environment executable; concurrency-2 smoke against serial output |
| External PC singular correlation matrices | Three prediction failures | Retained in denominator; no ridge/pseudoinverse post-hoc repair |
| Invalid returned graphs in benchmark | Reduced graph-validity rate | Retained in denominator; no adverse scene exclusion |

This appendix is a structured summary. Exact request IDs, run IDs, hashes and counts remain in the phase-specific frozen audits.
"""
    write(outputs["incident_appendix"], incidents.encode())

    checklist = f"""# P1V4 reproducibility checklist

## Data and identity
- [x] Development, calibration, supplemental and validation namespaces are disjoint.
- [x] Validation scope is exactly 160 scenes; holdout remains sealed.
- [x] CausalArena scope is one preregistered file from each of 50 scenarios.
- [x] Reference graphs were isolated until predictions were frozen.

## Methods
- [x] Primary parent: Constrained-BOSS; robustness: Constrained-FGES.
- [x] Mini snapshot and medium reasoning are pinned.
- [x] Prompt SHA: `{sha(parents['prompt'])}`.
- [x] Schema SHA: `{sha(parents['schema'])}`.
- [x] VERY_HIGH/HIGH automatic; MEDIUM review-only; UNCERTAIN/CONFLICT abstain.
- [x] No primary Meek closure.

## Evaluation
- [x] Pair-level validation and six-vote aggregation replay deterministically.
- [x] Failures and invalid graphs remain in denominators.
- [x] Validation is labeled descriptive, not certified.
- [x] CausalArena is labeled statistical-only.
- [x] No calibration/supplemental/validation denominator pooling.

## Artifacts
- [x] Evidence snapshot SHA: `{sha(parents['evidence_snapshot'])}`.
- [x] Figure 3 SHA: `{sha(parents['figure3'])}`.
- [x] Table 3 SHA: `{sha(parents['table3'])}`.
- [x] Machine-readable Table 1 and Table 2 included.
- [x] Incident appendix included.
- [x] Release manifest uses a whitelist; no bulk add of historical worktree files.

## Before submission
- [ ] Audit every bibliography entry and add DOI/URL metadata.
- [ ] Render manuscript to the target venue template.
- [ ] Verify figure fonts and accessibility in final PDF.
- [ ] Mechanically consolidate provider token/cost ledgers for the supplement.
- [ ] Run a clean-clone reproduction using the release whitelist.
"""
    write(outputs["reproducibility_checklist"], checklist.encode())

    release_files = [
        "configs/p1_v4_manuscript_draft_v1_build.yaml",
        "scripts/build_p1_v4_manuscript_draft_v1.py",
        "tests/test_p1_v4_manuscript_draft_v1_build.py",
        "data/manifests/p1_v4_paper_evidence_snapshot.json",
        "data/manifests/p1_v4_paper_evidence_synthesis_manuscript_plan_audit.json",
        "reports/paper/p1_v4_claim_evidence_matrix.csv",
        "reports/paper/p1_v4_manuscript_plan.md",
        "reports/paper/p1_v4_causalarena_tranche50_main_table.csv",
        "reports/paper/p1_v4_causalarena_tranche50_main_table.tex",
        "reports/paper/p1_v4_causalarena_tranche50_forest_plot.svg",
        "prompts/p1_semantic_sentence_ids_v1.md",
        "schemas/semantic_sentence_id_response_v1.schema.json",
        *[cfg["outputs"][key] for key in ("manuscript", "figure1", "figure1_png", "figure2", "figure2_png", "table1_csv", "table1_tex", "table2_csv", "table2_tex", "supplementary_outline", "incident_appendix", "reproducibility_checklist")],
    ]
    release_files = sorted(set(release_files))
    release_manifest = {
        "schema_version": "fourgraph.p1_v4_manuscript_v1_clean_release_manifest.v1",
        "status": "PASS_WHITELIST_FROZEN",
        "release_candidate": "p1v4-manuscript-v1",
        "source_commit_before_build": "dc8f4a61",
        "files": [{"path": rel, "sha256": sha(ROOT / rel), "bytes": (ROOT / rel).stat().st_size} for rel in release_files],
        "policy": {"whitelist_only": True, "bulk_add_forbidden": True, "historical_dirty_worktree_not_part_of_release": True, "clean_clone_test_pending": True},
        "scientific_boundaries": cfg["boundaries"],
    }
    write(outputs["release_manifest"], canonical(release_manifest))

    generated_keys = ["manuscript", "figure1", "figure1_png", "figure2", "figure2_png", "table1_csv", "table1_tex", "table2_csv", "table2_tex", "supplementary_outline", "incident_appendix", "reproducibility_checklist", "release_manifest"]
    audit = {
        "schema_version": "fourgraph.p1_v4_manuscript_draft_v1_build_audit.v1",
        "status": "PASS_MANUSCRIPT_V1_BUILT",
        "checks": checks | {"table1_rows_4": len(table1_rows) == 4, "table2_rows_2": len(table2_rows) == 2, "release_whitelist_nonempty": len(release_files) >= 20, "manuscript_has_10_sections": all(f"## {i}." in manuscript for i in range(1, 11))},
        "config_sha256": sha(CFG),
        "parent_hashes": {key: sha(path) for key, path in parents.items()},
        "output_hashes": {key: sha(outputs[key]) for key in generated_keys},
        **cfg["boundaries"],
    }
    write(outputs["audit"], canonical(audit))
    report = f"""# P1V4 manuscript draft v1 build

Status: **PASS_MANUSCRIPT_V1_BUILT**

The build created a full Markdown manuscript draft, two deterministic SVG figures, two machine-readable/LaTeX tables, a supplementary outline, incident appendix, reproducibility checklist, and a whitelist-only release manifest. Figure 3 and Table 3 are reused byte-for-byte from the frozen CausalArena paper package.

No new metric, fit, semantic API call, Oracle access or holdout access occurred. Bibliography metadata remains provisional and must be audited before submission. The next step is scientific/editorial review of manuscript v1, followed by venue formatting and a clean-clone reproducibility test.
"""
    write(outputs["report"], report.encode())
    print(json.dumps(audit, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
