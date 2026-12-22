# P1V4 semantic stress: DEV v2 pair readiness

Disposition: **PASS_DEV_PAIR_READINESS**. Provider preflight and live execution
are separate and **not authorized**. The prior DEV v1 freeze is unchanged.

## Comparator and DEV split

There are 12 authored calibration scenarios and 12 separate authored check
scenarios, each rendered twice (48 inputs total). These are synthetic fixtures,
not disjoint real-world domains, and the renderings are not independent units.
No FINAL evaluation text or human gold was read. The small extractor retains the
v1 built-in training counts, vocabulary and role masking. V2 adds sentence-local
veto for negation/hypothesis/indirect cues and passage-level conflict abstention.
It remains a sentence-local Naive Bayes baseline with these fixed safeguards,
not an independent large language model or a general entailment verifier.

Calibration grid (posterior, margin): (0.45,0.05), (0.55,0.10), (0.65,0.15),
(0.80,0.20). Among points with no observed errors and nonzero correct
publication, maximize correct publication and break ties with higher thresholds.
The selected threshold is **(0.55,0.10)**. It was selected on calibration only.

Separate check gate: at least 4 correct directions, at least 10 of 12 negative
inputs abstained, and at most 2 wrong directions. Observed: 8/12 positive
directions correct, 2/12 reversed, 2/12 abstained; 12/12 negative inputs
abstained. Precision 8/10 on published check directions, not a certification.
No threshold selection using the check results or evaluation gold.

## Pair runner and scorer

The frozen module constructs stable request IDs and hashes over rendered
prompt, model/effort and schema; P1 is reused within P1–P6. Replay is offline:
missing/extra/duplicate requests, request hash drift and unresolved transport
failures block the run instead of being imputed as abstention. Schema-invalid
completed responses remain observable. Keep the raw cache separately from the
replay outputs. Tier-2 uses the frozen v1 rule-based witness gate and shares the
general-rule recognizer, so primary comparisons use Tier-1-valid directions
before Tier-2; post-Tier-2 estimates are separate conservative-policy results.

The scorer does not feed labels into request generation or verification. It
requires an exact identity join including both renderings and matching text
hashes. It reports precision, coverage, abstention, supported-direction recall
and unsupported-direction rate. Quarantined annotations are counted separately;
zero-denominator ratios are NA. Three registered contrasts use 10,000 paired
bootstrap draws with seed 2026111601, resampling scenarios with both renderings
together; pointwise and Bonferroni-3 intervals are per metric, not simultaneous
across all metrics. Defined bootstrap draws are counted explicitly.

Smoke: 144 DEV requests, 120 replay rows over five policies, 12 paired clusters.
The cached responses were made by a rule stub. No Mini prediction, performance
estimate for Mini, or provider capability test is implied. Provider transport,
budget and authorization are not part of this offline module. Secondary
evidence-span/latency reporting is not implemented by this primary-metric scorer.
This is not an end-to-end graph experiment; matched parents are still absent.

## Next gate

Review the audit and separately authorize a provider preflight on a synthetic
request. Use the preflight to verify provider schema acceptance and establish
the token/budget envelope. Then freeze the exact live request plan and obtain
explicit live authorization; zero live calls or evaluation scoring now.
