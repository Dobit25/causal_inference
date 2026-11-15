# P1V4 contribution gap and decisive ablation protocol

Checkpoint: P1_V4_PAPER_CONTRIBUTION_GAP_AND_DECISIVE_ABLATION_PROTOCOL_FREEZE

Status: DESIGN FROZEN; experiment execution and new API calls NOT authorized.

## Claim and nearest work

Primary question: does selective evidence publication improve the risk–coverage operating point over simpler matched-input alternatives, and which components are necessary?

Do not claim novel statistical discovery, universal superiority, external semantic validation, or statistical certification from the existing descriptive validation. An immutable parent and publication overlay are design contributions, not by themselves evidence of performance improvement.

Closest work to audit before submission:
- Darvariu et al., Large Language Models are Effective Priors for Causal Graph Discovery: https://arxiv.org/abs/2405.13551
- Takayama et al., Integrating Large Language Models in Causal Discovery: A Statistical Causal Approach: https://arxiv.org/abs/2402.01454
- Li and Russo, ABAPC-LLM, UAI 2026: https://proceedings.mlr.press/v337/li26e.html

These motivate comparisons; exact implementation compatibility must be checked before any head-to-head claim. Bibliographic/source audit remains required; links are not claims of identical tasks.

## Existing-evidence study

Use exactly the frozen validation-look160 identities and Full/Partial variants; the existing 120-scene Ambiguous subset stays diagnostic. No pooling with calibration or supplemental cohorts. All analyses below are post-validation exploratory ablations, not fresh confirmatory tests. Preserve existing outputs and scorer incidents.

Freeze these conditions before computing outcomes:

| Condition | Exact intervention |
|---|---|
| P1V4 reference | Constrained-BOSS, frozen VERY_HIGH/HIGH policy, compelled confirmation, no closure |
| Parser-only | Parse public sentences using the existing directional/symmetric grammar; emit unique noncontradictory explicit directions; no LLM, no hidden truth; apply the same parent filter and compatibility checks |
| Single-BOSS hybrid | Use its frozen CPDAG, otherwise identical semantic and publication policy |
| Bootstrap hybrid | Skeleton at adjacency stability >=0.80; no invented compelled directions; identical semantic acceptance and global compatibility checks |
| One-prompt hybrid | P1 fixed in advance; valid DIRECTED response is the semantic candidate, otherwise abstain; compare with P1–P6 policy |
| Naive hybrid | Frozen Constrained-BOSS; retain all parent compelled arrows without semantic confirmation; orient parent-undirected edges using P1 schema/mapping-valid direction even without evidence/agreement acceptance; enforce no-cycle/extension safety and log rejected conflicts |
| Confirmation-off | Same six-vote reference policy on undirected edges; publish all parent compelled arrows, including unconfirmed ones |

Parser-only is evaluated both as a text extractor and with the matched parent overlay. Parent-free extraction must report false adjacencies, not just orientation among supplied correct pairs. Naive hybrid still requires exact pair identity and syntactically valid direction; never manufacture missing output. Include Constrained-FGES as frozen robustness comparator, not a selectable winner.

## Cache admissibility gate

Before any replay, hash-pin raw/effective responses, pair votes, six-vote groups, public aliases/stories and each condition's frozen parent artifacts. For every scene/variant/condition enumerate required unordered canonical pairs and require P1–P6 logical IDs exactly once, including invalid responses as observed outcomes. A group inventory alone does NOT prove parent coverage or raw-cache integrity.

Report required/cached/missing pairs and votes by condition and variant, identity mismatches, duplicates and extra pairs. Compare required pairs with the shared pool using exact set difference. Missing is NOT abstention. Full-parent comparisons require 100% required cache coverage; otherwise BLOCKED_FULL_SCOPE. An intersection-only paired analysis may be reported separately with explicit restricted denominator, never as the full-method comparison. New calls require a separate plan/authorization; no automatic cache completion. No rerun discovery here.

## Independent semantic stress-test specification

Separate proposed study: 120 new scenario identities, 20 per evidence stratum: direct causal paraphrase; correlation/indirect-only; negation/reversed assertion; missing direction; mutually contradictory sources; source assertion intentionally inconsistent with underlying SCM. Each scenario has two matched renderings (neutral aliases and meaningful names), six prompts, one fixed requested pair: maximum 1,440 calls per semantic model. Mini-medium only. Text must not use the synthetic clause grammar. This is a proposed budget, NOT execution permission.

Before materialization freeze exact seeds/IDs, source/provenance and text-authoring instructions in a separate identity checkpoint. Two independent annotators, blinded to model predictions, label entity spans, asserted direction, directness, negation, evidence spans, conflict and uncertainty; adjudicate disagreements and report agreement. Annotators do not label from model outputs or regex. Freeze labels before predictions; quarantine ambiguous annotations under a predefined review label, do not remove them after scoring. Record text-support truth separately from SCM causal truth, especially for intentionally wrong sources. Synthetic adversarial text is a stress test, NOT evidence of natural-document generalization. A natural-text claim additionally needs independently sourced documents and expert-appropriate labels.

Tier 1 checks schema/IDs/mapping only. Tier 2 semantic verification needs its own frozen implementation and independently labeled evaluation; the old template validator is a comparator, not the semantic gold standard. Until this separate implementation/identity/annotation gate passes, stress-test execution is BLOCKED. No assumed human-review cost or provider spend authorization.

## Metrics and uncertainty

For each condition/variant record eligible parent edges E, published directions P, correct directions T, and all reference adjacencies G. Report publication coverage |P|/|E|, abstention 1-coverage, precision |T|/|P| (NA for no publication), and reference-direction recall |T|/|G|. False adjacency with a published direction is an error. Report compelled and semantic-selected strata separately; skeleton precision/recall/F1 and compatibility separately. Reference recall denominator must include edges absent from the parent.

Report micro counts and equal-weight scene-macro metrics; never replace one with the other. Scene-level bootstrap: 10,000 paired repetitions, fixed seed 2026111501; resample scenes with all variants and edges together. Six prompts are dependent repeated queries, NOT six independent samples. Bootstrap CIs are exploratory, not substitutes for the old sequential certification gates. For the six ablation-vs-reference contrasts, Full and Partial are separate (12 comparisons); use Bonferroni 1-0.05/12 intervals for familywise directional conclusions, alongside labeled pointwise 95% intervals. Ratios with zero denominators stay NA; report the count. Do not infer proven zero population error from zero observed errors.

Primary utility comparison: paired difference in reference-direction recall and publication coverage, with precision differences reported jointly. A descriptive comparable-precision tolerance of 1 percentage point and practically relevant coverage/recall difference of 2 points are frozen for this exploratory study; these are NOT revised certification gates. Equivalence requires the whole adjusted difference interval inside the prespecified tolerance, not merely p>0.05. Inconclusive precision evidence stays inconclusive. Report supported-error rate, unsupported directions and text/SCM disagreement separately in the stress study. No smooth risk–coverage curve from a single operating point; any threshold sweep is exploratory with all fixed policies reported.

## Cost and decision

This checkpoint budget: zero new fits, zero new API calls, zero new Oracle/reference decodes, zero new scenes. Existing-evidence replay is a separate authorization. Consolidate provider-reported input/output/reasoning tokens without double-counting reasoning already included in output; report model calls, latency and compute per condition. Stress-test maximum is 1,440 logical calls; reserve one separately authorized synthetic preflight. Pricing/spend/token ceiling and retry identities must be frozen later before live execution; no dollar budget is invented here.

If parser-only matches or dominates: report that template evidence does not demonstrate LLM necessity. If simple-parent hybrid matches or dominates: do not claim ensemble is necessary; retain architecture historically and propose simplification for a future cohort, not retune this one. If six prompts do not improve the operating point enough to justify cost: report the cost finding. If confirmation reduces errors at large coverage loss: quantify both. If intervals cannot distinguish methods: report inconclusive, not equivalence. Negative outcomes remain publishable evidence. No cherry-picking methods, variants, thresholds or scenes.

Validation look160 remains descriptive; no look200, full250 or holdout opening. Current manuscript/evidence snapshot remain immutable until an explicitly versioned paper update.
