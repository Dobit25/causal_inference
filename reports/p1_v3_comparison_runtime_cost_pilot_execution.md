# P1-v3 comparison runtime/cost pilot execution

## Verdict

`COMPLETE_ENGINEERING_MEASUREMENT`. The exact pilot completed 9 Single-BOSS fits, 270 pilot Bootstrap-BOSS fits and 180 semantic calls with 180 provider attempts, no retries and no provider errors. This remains engineering evidence only.

## Runtime and cost

- Single-BOSS fit median/p95: 0.0111s / 0.7898s.
- Bootstrap-BOSS fit median/p95: 0.0124s / 0.0287s.
- Semantic latency median/p95: 2000.5ms / 3430.4ms.
- Tokens: 122927 input, 42920 output, 0 reasoning.
- Accounted API cost: USD 0.07823540, 50.21% of the pre-registered projection and below the USD 0.339965 reserve.
- End-to-end wall time is not reported because three fail-closed technical resumptions would make it misleading.

Planning-only scale-up to 840 scenes projects 10,325,868 input tokens, 3,605,280 output tokens and USD 6.5718 for 15,120 semantic calls. At 15 RPM, semantic execution has a lower bound of 16.8 hours. For 168,000 Bootstrap fits, observed pure-fit time projects about 0.58 hours at the median or 1.34 hours at p95, excluding orchestration/JVM/validation overhead.

## Semantic contract diagnostics

- Response-level validity: 80/180 = 44.44%.
- Pair-level validity: 684/957 = 71.47%.
- Invalid pair judgments: 273; these are retained in denominators and not used as directions.
- Response breakdown by kind: {'A1': {'completed_valid': 18}, 'BC': {'completed_pair_invalid': 90, 'completed_valid': 18}, 'NONEDGE': {'completed_valid': 44, 'completed_pair_invalid': 10}}.
- Response breakdown by story: {'ambiguous': {'completed_valid': 25, 'completed_pair_invalid': 35}, 'full': {'completed_valid': 24, 'completed_pair_invalid': 36}, 'partial': {'completed_valid': 31, 'completed_pair_invalid': 29}}.

## Incidents and boundary

Three wiring/availability defects were corrected before the first API call: the frozen T19 story config pointer, a deterministic same-size semantic-role swap needed to retain exactly three non-edge pairs without Oracle, and rate-limit key aliases preserving 45k TPM/15 RPM. The 279 statistical fits were cached and never rerun during resumes.

No 840-scene successor cohort or existing 80-scene holdout was accessed. No scientific threshold was selected. Automatic scale-up is not authorized; a separate review/GO-NO-GO checkpoint is required.
