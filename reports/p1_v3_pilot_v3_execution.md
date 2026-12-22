# P1-v3 runtime/cost pilot v3 execution

## Verdict

**COMPLETE_MEASUREMENT_AVAILABLE**. All 108 frozen logical inputs now have exactly one observed response: 98 VALID and 10 INVALID. INVALID responses were not repaired, retried or used for direction evidence, but remain in every registered denominator.

## Reliability and coverage

- Valid-response rate / call coverage: 98/108 = 90.74%.
- Self-contradiction rate: 9/108 = 8.33%.
- Overall INVALID rate: 10/108 = 9.26%.
- Pair coverage: 1488/1656 = 89.86%; 168 pair opportunities (10.14%) were lost because their whole-graph responses were INVALID.

Diagnostics: INVALID responses occurred in {'full': 2, 'partial': 8} by story variant and {'P1': 2, 'P2': 1, 'P5': 3, 'P6': 4} by prompt variant. These are descriptive diagnostics, not post-hoc selection gates.

## Runtime, tokens and cost

- Provider responses: 108 total, including 20 reused parent responses and 88 successor calls; transport retries: 0.
- Tokens: 83418 input, 0 cached input, 39255 output, 0 reasoning.
- Latency: median 3127.0 ms; maximum 8056 ms.
- Cost: USD 0.05349630 incremental and USD 0.06575235 cumulative, below the shared USD 1.50 cap.

## Boundary

This completes the engineering/reliability pilot but does not automatically authorize the 840-scene scale-up because no scale-up threshold for the observed INVALID rate was preregistered. BOSS/bootstrap, successor cohorts, historical cohorts and final holdout remained untouched. The next step is a separately frozen scale-up GO/NO-GO decision.
