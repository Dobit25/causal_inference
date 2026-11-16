# Decisive ablation review — 160 existing validation scenes

This is exploratory post-validation analysis, not a replacement certification.
All five policies and both parents were retained. Single-BOSS/Bootstrap full-parent,
intersection-only studies and external semantic claims remain blocked.

## What the primary Constrained-BOSS results establish

- Parser-only: Full 895/895, scene-mean coverage 81.18%; Partial 515/515,
  coverage 47.13%. Reference: 889/889 at 80.70%; 513/513 at 46.96%.
  The template-controlled evaluation does not demonstrate the necessity of an LLM.
  Small observed parser gains are not universal superiority or proof of population equivalence.
- Six prompts versus P1-only add 54 correct Full directions and 19 correct Partial
  directions, with no observed errors for either. Micro coverage gains are 4.90 pp
  (pointwise 95% CI 2.39–7.54) and 1.72 pp (0.73–2.90). Scene-mean coverage gains
  are 4.65 and 2.02 pp; do not label the micro CIs as intervals for these macro gains.
- Confirmation-off publishes 893/991 Full (90.11%) and 733/831 Partial (88.21%).
  Raw compelled directions are 480/578 correct. Confirmation with six prompts
  retains 476/476 Full and 260/260 Partial. It withholds the same 98 incorrect
  parent directions in both variants, while also withholding 4 correct Full and
  220 correct Partial directions. Those 98 errors are not two independent samples
  merely because two story variants were evaluated.
- Naive P1 publishes 870/968 Full (89.88%) and 724/822 Partial (88.08%). In this
  dataset, its erroneous published directions all lie in the retained parent-
  compelled component; its published undirected-edge orientations have no observed
  errors. Thus this study cannot attribute a measured precision gain specifically
  to six-vote aggregation rather than compelled confirmation/evidence filtering.
- The gold-direction denominator is 1,125 reference adjacencies, not 1,103 parent
  adjacencies. Reference micro direction recall is 79.02% Full and 45.60% Partial.
  This is distinct from scene-mean parent-edge coverage.

## Cost interpretation

For Full/Partial combined, the six-prompt conditions reuse 1,920 effective calls
and 2,832,914 provider-reported total tokens. P1-only uses the 320-call subset and
528,097 tokens. These are historical counterfactual usage requirements under the
same shared-pool prompt context, not newly incurred calls or a fresh timing trial.
Parser-only uses no model calls. CPU time was not benchmarked by policy.
Usage and historical rate-card estimate bounds are in the machine-readable cost
summary; invoices, unknown-usage failed attempts and current prices are not inferred.

## Limits and next decision

Zero observed errors, and degenerate zero-error bootstrap intervals, are not
population-risk guarantees. Multiplicity adjustment is per metric family, not a
joint guarantee over every reported metric. FGES remains descriptive robustness.

The useful supported finding is conservative publication/compelled confirmation
under trusted template evidence, with an explicit coverage cost. LLM-specific value
on diverse, independently labeled text is still unproven. No historical gate,
model, prompt, parent or policy is retuned here. A next study should address that
evidence gap before expanding a statistical benchmark simply to increase volume.
