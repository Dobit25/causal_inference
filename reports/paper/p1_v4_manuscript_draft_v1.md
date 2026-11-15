# Selective Evidence-Annotated Causal Orientation from Observational Data and Public Stories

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

For each unordered pair {i,j}, five method-level adjacency votes are obtained from Single-BOSS, Bootstrap-BOSS at adjacency stability 0.80, PC, MMPC, and FGES. With five valid methods, the ensemble includes an adjacency when at least three vote for it. If exactly one method returns an invalid graph, that method contributes `INVALID_NO_VOTE` and the threshold becomes three of four. Two or more invalid methods fail the scene closed. Invalid graphs are never repaired.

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

The response freeze contains 2,640 effective responses, 18,252 pair votes, and 3,042 six-vote groups. Pair validity was 93.43%. Production and reference validators agreed on every pair. Full stories yielded 889/889 correct published directions at 80.70% scene-mean coverage and 19.30% abstention. Partial stories yielded 513/513 correct at 46.96% coverage and 53.04% abstention. Both overlays were valid in 160/160 scenes, and no oriented false adjacency was observed under the corrected scoring contract.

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
