# CausalArena tranche-12 result review and full-250 GO/NO-GO

Decision: **GO_INTERMEDIATE_50_FILES_DO_NOT_AUTHORIZE_FULL250**

The 12-file tranche is technically successful and scientifically promising, but it is too small to justify the full 250-file cost. The next registered step is a total 50-file, one-file-per-scenario tranche; this checkpoint does not authorize it.

## Evidence

| Condition | Skeleton F1 (95% CI) | Directed F1 (95% CI) | Valid graphs |
|---|---:|---:|---:|
| Single-BOSS | 70.82% [66.80%, 75.02%] | 62.98% [57.93%, 67.95%] | 12/12 |
| Bootstrap-BOSS | 72.19% [68.53%, 76.08%] | 0.00% [0.00%, 0.00%] | 12/12 |
| Ensemble-3-of-5 | 70.09% [66.27%, 73.94%] | 0.00% [0.00%, 0.00%] | 12/12 |
| Constrained-BOSS | 68.92% [65.35%, 72.68%] | 58.44% [52.27%, 63.92%] | 12/12 |
| Constrained-FGES | 69.42% [65.68%, 73.41%] | 47.45% [40.04%, 55.12%] | 12/12 |
| FoundCause | 63.30% [58.04%, 68.43%] | 55.31% [49.61%, 60.25%] | 12/12 |
| External-PC-alpha-0.05 | 56.77% [45.19%, 65.68%] | 24.83% [18.64%, 30.84%] | 6/12 |
| DAGMA | 51.97% [48.87%, 55.36%] | 17.49% [14.00%, 21.19%] | 12/12 |
| TabCausal | 52.04% [46.88%, 57.52%] | 37.89% [32.37%, 43.98%] | 11/12 |

## Paired differences on the same 12 files

| Comparison | Point difference | Paired 95% CI |
|---|---:|---:|
| Bootstrap-BOSS_vs_FoundCause_skeleton_f1 | 8.89% | [5.47%, 11.95%] |
| Ensemble-3-of-5_vs_FoundCause_skeleton_f1 | 6.79% | [3.75%, 9.57%] |
| Constrained-BOSS_vs_FoundCause_skeleton_f1 | 5.62% | [1.74%, 9.00%] |
| Single-BOSS_vs_FoundCause_directed_f1 | 7.67% | [2.69%, 11.52%] |
| Constrained-BOSS_vs_FoundCause_directed_f1 | 3.13% | [-2.32%, 8.01%] |

Most paired skeleton comparisons and Single-BOSS directed F1 favour the framework on this tranche. Constrained-BOSS directed F1 versus FoundCause still crosses zero. These estimates cover only 12 selected scenarios/files, so they justify broader scenario coverage, not a full-benchmark superiority claim.

## Resource decision

- Full 250: 51,500 internal fits; projected 74.0 combined worker-hours.
- Intermediate total 50: 10,300 internal fits; add 7,828 fits and 152 baseline predictions; projected 11.2 incremental worker-hours.
- Full 250 remains locked. No API, new fit, reference decode or holdout access occurred.
