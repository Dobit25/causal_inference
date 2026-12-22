# P1V4 semantic stress — DEV contract freeze

Checkpoint: `P1_V4_SEMANTIC_STRESS_BASELINES_TIER2_AND_CONTRACT_DEV_FREEZE`.
Disposition: **PASS_DEV_CONFORMANCE_NOT_LIVE_READINESS**.

This is a successor DEV specification, not a change to the evaluation corpus,
gold freeze, original protocol or registered P1V4 results. No evaluation corpus
or gold was loaded. The only labeled inputs used were synthetic DEV fixtures and
the standalone synthetic training strings embedded in the model source.

| Component | Exact DEV v1 choice |
|---|---|
| Historical comparator | Original `DIRECTIONAL_CLAUSE` regex; no broadened grammar |
| General rule comparator | Alias-masked active/passive/nominal patterns, limited adjacent anaphora, local negation/hypothesis/indirect vetoes and conflict checks |
| Small comparator | Sentence-local multinomial Naive Bayes, 20 authored examples expanded to 40 by A/B swap, uniform priors, Laplace 1, unigram/bigram features, 0.80 posterior and 0.20 margin |
| Tier 1 | Existing mechanical validation of IDs, aliases, output fields, cited sentences and order |
| Tier 2 | Require a direction-matching rule witness entirely contained in cited IDs; reject explicit conflicts/opposite recognized claims; never emit new directions |
| Mini draft contract | gpt-5.4-mini-2026-03-17, medium, six fixed prompt variants and one single-pair JSON object per response |
| Six-prompt policy | Any opposite valid vote blocks; at least five agreeing valid votes required. Earliest agreeing prompt supplies evidence; do not replace rejected evidence post hoc |

The rule recognizer is a restricted implementation, not a general entailment
engine. It may miss paraphrases, nested negation and claims spanning sentences,
or misread verbs when indirectness is not explicit. Tier 2 shares the general-rule
recognizer and is **not independent of it**: the filtered policy cannot publish
a direction that the recognizer did not recognize. Do not use filtered output
alone to measure additional semantic reach. Preserve the frozen primary contrasts
and report Tier-1-valid outputs before Tier 2 separately; treat post-Tier-2
publication as a conservative policy analysis, not a test of unconstrained Mini.
Tier-1 failures, missing calls and Tier-2 rejections must remain distinct.

## DEV evidence only

12 frozen DEV fixtures, four positive directions; 72 prompts rendered offline.
38 tests passed, including prior tooling tests and targeted fixture checks for
negation, conflict, span/citation coverage, vote identity and prompt isolation.
Deterministic audit replay passed. No provider schema acceptance or live latency
was tested.

| Comparator | Correct / published before Tier 2 | Supported-direction recall |
|---|---:|---:|
| Historical template | 0 / 0 (precision NA) | 0 / 4 |
| General rule | 3 / 3 | 3 / 4 |
| Small Naive Bayes | 0 / 0 (precision NA) | 0 / 4 |

These figures are plumbing/diagnostic results, not estimates of evaluation
performance. In particular, the small extractor is currently degenerate on
this DEV set, not a defensible strong comparator as-is.

## Remaining gates

1. Expand a separate development/calibration split with varied positives and
   hard negatives; implement or calibrate a nondegenerate small comparator and
   document its practical operating point without exposing evaluation text or labels.
   Record any successor as a new version; preserve this freeze.
2. Confirm Tier-2 role, cost/risk operating points and reporting; if claiming a
   verifier beyond the rule extractor, implement and validate that separately.
3. Freeze the actual prediction runner, paired scorer/uncertainty and request
   plan before live preflight. Current schema is locally checked only.
4. Separately authorize provider preflight and then pin the token/dollar envelope
   and exact live authorization. P1 reuse keeps the planned study ceiling at 1,440
   logical calls, not an allocation or authorization.

No statistical-only/end-to-end comparison is unlocked: no matched statistical
parents in this study. No API, evaluation predictions, Oracle or holdout access.
