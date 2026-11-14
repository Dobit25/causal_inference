# Claim boundary — CausalArena tranche 50

## Supported

- On one preregistered file from each of 50 CausalArena scenarios, Bootstrap-BOSS achieved higher skeleton F1 than rerun FoundCause; the paired 95% bootstrap interval excluded zero.
- Single-BOSS achieved higher directed F1 than rerun FoundCause on the same files; the paired 95% bootstrap interval excluded zero.
- Ensemble 3/5 and Constrained-BOSS achieved higher skeleton F1 than PC, DAGMA and TabCausal on the same inputs, with paired intervals excluding zero.
- The ensemble/constrained conditions exhibit the intended precision–recall trade-off: higher skeleton precision and lower recall than less selective alternatives.
- All failures and invalid graphs remain in the registered denominator.

## Not supported

- This package does not evaluate the semantic/LLM stage or the complete P1V4 hybrid framework.
- It does not establish performance across all five replicates per scenario; only one preregistered file per scenario was scored.
- It does not establish superiority on real-world causal discovery, universal algorithm dominance, or calibrated causal probabilities.
- The paired percentile intervals describe uncertainty across the 50 selected scenarios; they are not a multiplicity-adjusted confirmatory family of hypothesis tests.
- CausalArena reference graphs are benchmark references. They do not replace the still-sealed P1V4 holdout.

## Reporting language

Use “competitive statistical-layer performance across 50 heterogeneous CausalArena scenarios” and report exact paired differences and intervals. Do not write “the full P1V4 framework beats all baselines” or claim full-250 replicate stability.
