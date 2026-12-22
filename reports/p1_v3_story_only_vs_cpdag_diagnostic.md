# Story-only versus Story + Single-BOSS CPDAG diagnostic

Status: **PASS_CONTROLLED_DIAGNOSTIC_COMPLETE**. The only experimental change was adding the public-alias Single-BOSS CPDAG context.

| Metric | S0 story-only | S1 story+CPDAG |
|---|---:|---:|
| Pair validity | 390/558 (69.89%) | 121/558 (21.68%) |
| COMPLETE groups | 56/93 | 9/93 |
| INCOMPLETE groups | 32/93 | 83/93 |
| Semantic candidates | 11/93 (11.83%) | 0/93 (0.00%) |

S1 API usage: 92748 input, 26903 output, 0 reasoning tokens; accounted cost USD 0.05217835. No Oracle accuracy, direction publication, new BOSS fit, cohort or holdout access occurred.
