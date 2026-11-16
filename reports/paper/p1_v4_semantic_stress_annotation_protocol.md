# Semantic stress-test: protocol and annotation contract

Status: design/schema freeze only. No corpus or independently annotated gold has
been provided; GOLD FREEZE IS BLOCKED. Empty annotation forms are not labels.

## Scope amendment and claim

This prospectively specifies 120 evaluation scenarios, 20 in each of the six
strata in the latest user request. It supersedes the earlier proposed stratum
mix in the decisive-ablation design: multi-sentence evidence is now a primary
stratum; intentionally wrong sources relative to an SCM are not silently
assumed to be a separate 20-scenario group. Such a causal-truth control requires
its own source/SCM commitments before generation. Historical P1V4 studies do not
change. This stress-test is not a natural-document or graph-discovery benchmark.

Question: under diverse text, does Mini add useful supported directions beyond
strong simpler extractors at comparable risk and cost? Negative results are
retained. Do not conclude that understanding an assertion proves causality.

## Corpus production before annotation

Reserve IDs/seeds now, not scene data or labels. Next freeze actual text, source
provenance, author identity, authoring instructions, dates/licenses where relevant,
public aliases, entity spans and deterministic sentence segmentation. No public
story is written from benchmark answers and then called independent natural text.
Controlled text generated from a known mechanism is explicitly labeled controlled.
Exclude the old exact grammar, not just replace its nouns. Avoid identical
syntactic templates within strata; include passive voice, anaphora, distractors,
separated evidence and noncausal statements. Domains are simple engineering,
production and elementary physics, not assumed specialist biology.

Two matched renderings per scenario preserve asserted relations: neutral aliases
and meaningful names. Review that no relation is added by the name mapping.
Cross-render agreement is measured, never imposed as a gold label. Evaluation
texts cannot be used for debugging baselines; a separately identified development
set must precede implementation/threshold freeze, without entering the 120.

## Independent human annotation

Two humans, neither the text author nor the prediction model, independently label
each rendering. Forms hide design stratum, intended direction, SCM truth, other
annotations and predictions. Annotators receive public A/B identity only.

Label asserted textual support, not world knowledge. Direction A_TO_B/B_TO_A is
allowed only when direct causal support is established. Association and indirect
paths do not establish a direct edge. A hypothesis or a negated causal claim does
not establish the positive causal direction. Equally admissible opposite claims
yield CONFLICT. Insufficient evidence yields NO_SUPPORTED_DIRECT_DIRECTION.
UNRESOLVED_ANNOTATION means the annotation itself cannot be resolved; it is not
a model abstention. Preserve the case and report its count, with a separately
specified scoring-eligible denominator; never drop it after viewing predictions.

For every label record sentence IDs, exact character spans, quoted text, epistemic
status and rationale. Negative cases may cite negation/indirect evidence or cite
no sentence when evidence is absent. Gold evidence is not capped at three IDs
merely because the historical model contract has that limit. If a supported case
needs more than the model's cap, report that contract limitation, not a false gold.
Span end must exceed start and equal the quoted substring; IDs must exist. These
are semantic/dataset validation checks in addition to JSON Schema checks.

Report raw agreement and Cohen's kappa on direction before adjudication, plus
disagreements by stratum. Preserve the two original exports. A third human
adjudicates unresolved disagreement while blind to model predictions; do not
manufacture agreement with an LLM judge. Freeze signatures, exact text hashes,
annotation version, resolution rationale and final gold hashes before inference.
If an SCM is available, its causal-truth labels live separately, never in the text
annotator's input. Evaluate text faithfulness and causal correctness separately.

## Comparators and validation boundary

Historical parser is a comparator, not semantic gold. Also require a general-rule
extractor and a smaller language extractor, with exact source/model/environment,
training data, thresholds and no test-set tuning. These implementations have not
yet been selected or frozen; readiness cannot claim they are runnable.

Mini snapshot stays gpt-5.4-mini-2026-03-17, medium. P1 is a subset of P1–P6:
240 inputs times six = at most 1,440 calls, not 1,680. No calls now.
Tier 1 checks schema/IDs/mapping and literal evidence existence, not semantic truth.
Tier 2 needs its own frozen automatic verifier, separately evaluated against human
gold. Predictors/verifiers must not read gold or stratum intent. Report LLM output
before filtering and output after each tier, to attribute effects correctly.
Do not reuse the old regex as semantic acceptance for diverse text.

Statistical-only and end-to-end graph claims require matched observational data,
public stories and frozen parent graphs. This text-only reservation does not
authorize discovery or supply those missing graph inputs.

## Metrics, uncertainty and decision

Per policy, report correct supported published directions / all published
directions, publication / all eligible requested pairs, abstention, and correct
supported directions / all gold-supported direct pairs. An unsupported or
conflicting publication is an error. Report entity mapping, evidence validity,
span precision/recall, status confusion and performance by stratum/rendering.
Keep text-support precision distinct from truth of a causal mechanism.

Paired bootstrap clusters all renderings and prompts by the 120 scenario IDs:
10,000 repetitions, seed 2026111601, 95% pointwise CIs and Bonferroni adjustment
for the three primary contrasts within each metric family. This does not give
joint control over all metrics. Zero-publication precision is NA; record counts.
Twenty scenarios per stratum are diagnostic, not a guarantee of power or 95%
precision certification. Resample no prompt or rendering as an independent scene.

Prespecify precision tolerance 1 percentage point and useful coverage gain 2 points;
report intervals and cost rather than declare significance from point differences.
Fix risk–coverage operating points on separate development data, never the test.
If the stronger simple extractor matches the LLM, narrow the claim. If six prompts
add little useful gain relative to cost, report that. If only text extraction wins,
do not claim end-to-end graph utility. No changing P1V4 certification gates.

## Remaining gates

No actual corpus, human labels, trained baseline or Tier-2 verifier is frozen by
this document. Require corpus freeze; two independent annotation exports plus
adjudication; exact baseline/verifier/prompt/schema freeze; conformance; token and
dollar preflight; and separate explicit API authorization. Validation, full250,
and holdout remain unchanged/locked. No statistical or semantic experiment runs here.
