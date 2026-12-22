# Review: story-only versus story + Single-BOSS CPDAG

The deterministic successor completed 108/108 S1 calls over six pilot scenes, three story variants, and six frozen query phrasings. It evaluated 558 pair judgments grouped into 93 six-vote edge-story units. S0 and S1 used the same scenes, stories, requested Single-BOSS undirected edges, model snapshot, output contract, and validators; S1 alone received the public-alias Single-BOSS CPDAG.

| Metric | S0 story only | S1 story + CPDAG | Change |
|---|---:|---:|---:|
| Valid pair judgments | 390/558 (69.89%) | 367/558 (65.77%) | -4.12 pp |
| COMPLETE six-vote groups | 56/93 | 48/93 | -8 |
| INCOMPLETE groups | 32/93 | 40/93 | +8 |
| Very-high semantic candidates | 11/93 (11.83%) | 7/93 (7.53%) | -4.30 pp |
| False no-evidence judgments | 126 | 125 | -1 |
| Invalid quote judgments | 34 | 66 | +32 |
| Invalid mapping judgments | 8 | 0 | -8 |

S1 retained four S0 candidates, lost seven, and gained three. Its seven candidates came from full stories (six) and partial stories (one); ambiguous stories produced none. Adding the CPDAG therefore did not solve evidence retrieval and increased quote/processing failures under the current whole-scene prompt. It should not replace S0 in the next scientific phase.

The aggregate result hides a useful interaction with story evidence:

| Story | S0 pair validity | S1 pair validity | S0 candidates | S1 candidates |
|---|---:|---:|---:|---:|
| Full | 80/186 (43.01%) | 105/186 (56.45%) | 7/31 | 6/31 |
| Partial | 141/186 (75.81%) | 118/186 (63.44%) | 4/31 | 1/31 |
| Ambiguous | 169/186 (90.86%) | 144/186 (77.42%) | 0/31 | 0/31 |

CPDAG context helped individual-pair validity in full stories, but it did not increase publishable six-vote agreement. It harmed partial and ambiguous conditions, principally through more invalid evidence quotes. This is compatible with context interference: the model must distinguish the observational CPDAG from the exact story text used as semantic evidence.

This diagnostic did not read Oracle directions, publish directions, fit BOSS again, access a cohort/holdout, or estimate direction accuracy. It establishes a controlled usability result, not graph superiority. A separate preregistered Oracle-scored analysis would be required to decide whether the seven remaining S1 directions are more accurate.

The predecessor v1 execution is invalid because pair identifiers and prompt hashes changed across Python processes before edge sorting was fixed. Its raw logs are preserved only as incident evidence and its numerical output must not be cited.
