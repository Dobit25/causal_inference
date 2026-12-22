# Story-only versus Story + Single-BOSS CPDAG diagnostic

Status: **PASS_CONTROLLED_DIAGNOSTIC_COMPLETE**. The only experimental change was adding the public-alias Single-BOSS CPDAG context.

| Metric | S0 story-only | S1 story+CPDAG |
|---|---:|---:|
| Pair validity | 390/558 (69.89%) | 367/558 (65.77%) |
| COMPLETE groups | 56/93 | 48/93 |
| INCOMPLETE groups | 32/93 | 40/93 |
| Semantic candidates | 11/93 (11.83%) | 7/93 (7.53%) |

S1 API usage: 92748 input, 26116 output, 0 reasoning tokens; accounted cost USD 0.05119460. No Oracle accuracy, direction publication, new BOSS fit, cohort or holdout access occurred.
