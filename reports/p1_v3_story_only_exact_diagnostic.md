# S0-exact story-only diagnostic

Status: **PASS_CONTROLLED_DIAGNOSTIC_COMPLETE**. S0-exact uses the original story-only v3 prompt with exactly the 93 Single-BOSS groups exposed by S1 and S2a.

| Metric | Cached S0 subset | S0-exact | S1 full CPDAG | S2a compact context |
|---|---:|---:|---:|---:|
| Pair validity | 390/558 (69.89%) | 396/558 (70.97%) | 367/558 (65.77%) | 375/558 (67.20%) |
| COMPLETE groups | 56/93 | 56/93 | 48/93 | 46/93 |
| INCOMPLETE groups | 32/93 | 32/93 | 40/93 | 34/93 |
| Semantic candidates | 11/93 (11.83%) | 10/93 (10.75%) | 7/93 (7.53%) | 7/93 (7.53%) |

No Oracle scoring, direction publication, graph modification, new BOSS fit, cohort or holdout access occurred.
