# P1-v3 runtime/cost pilot v2 smoke execution

## Verdict

**PASS**. All 12 frozen smoke calls completed on their first provider attempt and passed the strict stable-pair schema, pair-coverage and evidence-quote validator.

## Measurements

- Calls: 12/12; retries: 0; validated pair judgments: 186.
- Tokens: 9212 input, 0 cached input, 4520 output, 0 reasoning.
- Latency: median 3533.5 ms; maximum 8056 ms.
- Accounted cost under the frozen rate card: USD 0.0074924, below the USD 1.50 pilot cap.

The agreement distribution is retained only as an engineering diagnostic because two scene-story units are not a scientific evaluation cohort.

## Boundary

The smoke cache is reusable by a later full run. This result does not authorize the remaining 96 calls: a separate full-108 authorization checkpoint is required. BOSS/bootstrap, successor-cohort generation, historical cohorts and final holdout remained untouched.
