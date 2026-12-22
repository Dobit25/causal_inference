# Review: S2a compact pair-context diagnostic

S2a completed 108/108 calls over the same six pilot scenes, three story variants and six prompt variants used by S1. It retained whole-scene batching, the v3 output schema, v4 validators and exact Single-BOSS undirected pairs. Unlike S1, it omitted the full CPDAG and used a compact instruction plus a direction-neutral statement that requested pairs were unresolved BOSS adjacencies.

## Main results

| Metric | S0 scored subset | S1 full CPDAG | S2a compact pair context |
|---|---:|---:|---:|
| Pair validity | 390/558 (69.89%) | 367/558 (65.77%) | 375/558 (67.20%) |
| COMPLETE groups | 56/93 | 48/93 | 46/93 |
| NEAR_COMPLETE groups | 5/93 | 5/93 | 13/93 |
| INCOMPLETE groups | 32/93 | 40/93 | 34/93 |
| Semantic candidates | 11/93 (11.83%) | 7/93 (7.53%) | 7/93 (7.53%) |

S2a improved pair validity by 1.43 percentage points and reduced INCOMPLETE groups by six relative to S1, but did not increase semantic-candidate coverage. Relative to S1, invalid quotes fell from 66 to 33, while invalid mappings rose from 0 to 20 and false no-evidence judgments rose from 125 to 130.

| Story | S0 validity | S1 validity | S2a validity | S0/S1/S2a candidates |
|---|---:|---:|---:|---:|
| Full | 80/186 (43.01%) | 105/186 (56.45%) | 77/186 (41.40%) | 7 / 6 / 5 |
| Partial | 141/186 (75.81%) | 118/186 (63.44%) | 121/186 (65.05%) | 4 / 1 / 2 |
| Ambiguous | 169/186 (90.86%) | 144/186 (77.42%) | 177/186 (95.16%) | 0 / 0 / 0 |

The compact prompt was particularly effective at preserving abstention on ambiguous stories, but it weakened full-story extraction and did not recover candidate coverage.

## Comparability caveat

S1 and S2a form the clean controlled comparison: both exposed exactly 93 Single-BOSS edge-story groups (558 pair judgments) to the model. The cached S0 calls exposed the shared B/C union workload—117 groups and 702 judgments—to the model; the reported S0 numbers retain only the same 93 Single-BOSS groups after response generation. S0 is therefore a useful descriptive reference but not a clean causal prompt ablation. A story-only rerun on exactly 93 groups is required before making an S0-versus-S2a causal claim.

## Runtime and evidence boundary

S2a used 65,190 input and 23,901 output tokens for USD 0.04291425, with no retry or provider error. Compared with S1, input tokens fell 29.71%. No Oracle directions were read, no direction was published, no graph was modified, no BOSS/Bootstrap fit was run, and no cohort or holdout was accessed.
