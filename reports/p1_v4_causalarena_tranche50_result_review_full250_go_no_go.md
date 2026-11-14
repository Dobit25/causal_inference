# P1V4 CausalArena tranche-50 result review and full-250 GO/NO-GO

Decision: **STOP_AT_50_FOR_PAPER**

This is an offline review of one pre-registered file from each of 50 scenarios. It adds no fit, prediction, reference decode, API call, or P1V4 holdout access.

## Paired scenario-level evidence

| Comparison | Skeleton P diff [95% CI] | Skeleton R diff [95% CI] | Skeleton F1 diff [95% CI] | Directed F1 diff [95% CI] | Validity diff [95% CI] |
|---|---:|---:|---:|---:|---:|
| Bootstrap-BOSS_vs_FoundCause | 10.04% [6.29%, 14.09%] | 7.40% [4.41%, 10.33%] | 8.57% [6.45%, 10.63%] | NA | 4.00% [0.00%, 10.00%] |
| Single-BOSS_vs_FoundCause | 7.34% [3.30%, 11.53%] | 8.56% [5.75%, 11.29%] | 8.06% [5.86%, 10.23%] | 4.89% [1.87%, 7.85%] | 4.00% [0.00%, 10.00%] |
| Ensemble-3-of-5_vs_PC | -1.82% [-4.03%, 0.32%] | 15.23% [12.99%, 17.46%] | 10.71% [9.00%, 12.41%] | NA | 8.00% [2.00%, 16.00%] |
| Ensemble-3-of-5_vs_DAGMA | 13.53% [11.23%, 15.99%] | 18.81% [16.63%, 20.99%] | 17.73% [15.96%, 19.54%] | NA | 0.00% [0.00%, 0.00%] |
| Ensemble-3-of-5_vs_TabCausal | 8.68% [5.46%, 11.92%] | 20.36% [17.16%, 23.51%] | 17.62% [14.92%, 20.47%] | NA | 12.00% [4.00%, 22.00%] |
| Constrained-BOSS_vs_PC | 0.57% [-2.00%, 3.28%] | 13.30% [10.98%, 15.66%] | 10.25% [8.32%, 12.21%] | 18.71% [15.45%, 22.16%] | 8.00% [2.00%, 16.00%] |
| Constrained-BOSS_vs_DAGMA | 15.92% [13.49%, 18.37%] | 16.88% [14.72%, 19.02%] | 17.27% [15.50%, 19.11%] | 40.55% [36.27%, 44.71%] | 0.00% [0.00%, 0.00%] |
| Constrained-BOSS_vs_TabCausal | 11.06% [7.87%, 14.18%] | 18.42% [15.33%, 21.50%] | 17.16% [14.63%, 19.79%] | 21.52% [18.08%, 24.87%] | 12.00% [4.00%, 22.00%] |

Bootstrap-BOSS has the strongest registered skeleton-F1 contrast against FoundCause, while Single-BOSS has a positive directed-F1 contrast. Ensemble and Constrained-BOSS trade recall for precision and retain positive skeleton-F1 contrasts against PC, DAGMA, and TabCausal. Direction comparisons are not applicable to skeleton-only Bootstrap/Ensemble outputs.

## Failure analysis

- Invalid graph records: **23/600**; by condition: `{"External-PC-alpha-0.05": 11, "FoundCause": 2, "PC": 4, "TabCausal": 6}`.
- Three External-PC executions failed because the sample correlation matrix was singular. They remain in the denominator and are not repaired.
- FP/FN totals stratified by node count and domain are frozen in the decision artifact; no adverse scene was removed.

## Resource projection

- Observed 50-scenario work: 10,300 internal fits + 200 external predictions; 7.56 internal and 10.45 external worker-hours.
- Expanding from 50 to 250 would add 41,200 internal fits + 800 external predictions; linear projection **72.1 worker-hours**, before incident overhead.
- Peak observed internal RAM: 1054 MiB. Tracked outputs used 69.6 MiB; projected additional storage 278.2 MiB.

## Decision

The 50-scenario result is sufficiently clear for the paper's descriptive statistical benchmark. Full 250 is not authorized: it would primarily quantify within-scenario replicate stability rather than change the current cross-scenario conclusion. It can be preregistered later if reviewers specifically require replicate-level robustness.

Semantic API and the P1V4 holdout remain locked.
