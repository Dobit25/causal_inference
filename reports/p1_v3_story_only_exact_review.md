# Review: S0-exact story-only diagnostic

S0-exact completed 108/108 calls over the exact six scenes, three story variants, six prompt variants and 93 Single-BOSS edge–story groups used by S1 and S2a. It used the original v3 story-only prompt, exposed no graph context, and retained the same model, schema and validators.

## Controlled comparison

| Metric | S0-exact story-only | S1 full CPDAG | S2a compact pair context |
|---|---:|---:|---:|
| Pair validity | 396/558 (70.97%) | 367/558 (65.77%) | 375/558 (67.20%) |
| COMPLETE groups | 56/93 | 48/93 | 46/93 |
| NEAR_COMPLETE groups | 5/93 | 5/93 | 13/93 |
| INCOMPLETE groups | 32/93 | 40/93 | 34/93 |
| Semantic candidates | 10/93 (10.75%) | 7/93 (7.53%) | 7/93 (7.53%) |
| False no-evidence | 122 | 125 | 130 |
| Invalid mapping | 9 | 0 | 20 |
| Invalid quote | 31 | 66 | 33 |

S0-exact has the highest overall pair validity and candidate coverage. S1 eliminated mapping errors and improved full-story pair validity, but doubled quote failures and harmed partial/ambiguous conditions. S2a reduced quote failures and preserved ambiguous abstention, but introduced more mapping failures and did not increase six-vote candidates.

| Story | S0-exact validity | S1 validity | S2a validity | Candidates S0-exact/S1/S2a |
|---|---:|---:|---:|---:|
| Full | 82/186 (44.09%) | 105/186 (56.45%) | 77/186 (41.40%) | 7 / 6 / 5 |
| Partial | 139/186 (74.73%) | 118/186 (63.44%) | 121/186 (65.05%) | 3 / 1 / 2 |
| Ambiguous | 175/186 (94.09%) | 144/186 (77.42%) | 177/186 (95.16%) | 0 / 0 / 0 |

The controlled result does not support adding full-graph or compact BOSS context to the current Nano whole-scene semantic prompt. It suggests that context length alone is not the principal bottleneck; the remaining candidate loss is more consistent with multi-pair extraction and agreement burden. S2b (maximum three pairs per call) is therefore a distinct and justified next diagnostic, not a continuation chosen because S2a looked favorable.

## Cached predecessor check

The prior cached S0 subset scored 390/558 valid pairs and 11/93 candidates, while S0-exact scored 396/558 and 10/93. Their similar results support the earlier descriptive signal, but only S0-exact is workload-matched to S1/S2a.

## Runtime and evidence boundary

S0-exact used 70,032 input and 26,497 output tokens for USD 0.04712765, with no retry or provider error. No Oracle directions were read, no direction was published, no graph was modified, no BOSS/Bootstrap fit was run, and no cohort or holdout was accessed. Candidate coverage is not direction accuracy.
