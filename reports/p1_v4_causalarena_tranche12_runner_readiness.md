# CausalArena tranche-12 runner and baseline readiness

## Statistical runner

Status: **PASS_DRY_RUN_STATISTICAL_RUNNER_LIVE_LOCKED**. The production runner now resolves the 12 exact `rep001–004` source paths pinned in the tranche manifest; it no longer assumes the predecessor `rep000` directory. Dry-run creates exactly **2,472 unique execution identities**: 2,400 Bootstrap-BOSS and 12 each of Single-BOSS, PC, MMPC, FGES, constrained-BOSS and constrained-FGES. Every job pins source bytes, projected table, node order, algorithm/repetition, canonical nodes and config hash. No reference graph or mechanism text is in a job.

The runner and worker independently require the exact plan and a future hash-matched authorization artifact. Runtime is absent, so dry-run executed **0 fits**. Resume accepts completed normalized identities only; an existing attempt/error without completion requires explicit incident disposition. Concurrency is 1; limits are 600 seconds and 6,144 MiB per worker, >=2,048 MiB free RAM and >=2,048 MiB free disk before each fit, and a 10,800-second tranche ceiling. There is no automatic retry. A worker/resource/disk/timeout failure stops the tranche. Two invalid method votes fail the scene closed and stop after recording the aggregate; graphs are not repaired.

Plan SHA-256: `B42F4E921279A0AACA1B0DBBB1AD66CC52B5435D9CF4E401032144982A0C7872`. Readiness audit SHA-256: `B5A5A40A8AA67BA3B18E2174C91F0601C7ADE1027A7AF0716E424AA2EC0EF393`. Config SHA-256: `AA2EABCF8A3FAFD05FA4B7DA51F01EAECA284C2994D6E21B95CE941AEBBE4028`. Offline byte replay and related tests pass. Statistical live authorization, baseline execution, API, reference-graph access and P1V4 holdout access remain false.

## Baseline version/environment freeze

Version targets are pinned in [the baseline manifest](../configs/p1_v4_causalarena_baseline_environment_freeze.yaml), SHA-256 `6084A2193F35B091DECBE881467A64EBD3165087CE901164179BA66495697915`. TabCausal and its PC/DAGMA wrapper are pinned to commit `6ca71944c8d2f9ff55f2c4c25e3210949c8049c1`; upstream DAGMA is recorded at commit `088616885d71b56c0573cd4902c1fcbac02e649f`; FoundCause is pinned to `d937cbfcb1db7af64251dbc20424836a457e6f46`. PC is the external stable Fisher-Z alpha=0.05 comparator—not the P1V4 internal alpha=0.01 method. Every baseline must receive the same 12 observation-only tables and node order; predictions are frozen before reference access.

Baseline execution readiness is deliberately **FAIL_CLOSED**. The source archives have not yet been locally acquired/hash-pinned, exact dependency locks/environments do not exist, TabCausal/FoundCause checkpoints have not been acquired/hash-pinned, and per-method fixtures have not run. Therefore no baseline fit is authorized. This is not hidden by the statistical-runner PASS.

## Decision

The P1V4 statistical tranche runner itself is ready for an authorization checkpoint, but the complete head-to-head benchmark package is not ready. Under the registered requirement that baseline versions/environments be pinned before tranche execution, the next action is a separate offline baseline acquisition/environment checkpoint: acquire the three exact source revisions and required checkpoints, hash all artifacts, create isolated dependency locks, and run one input-only fixture per method without reference scoring. Only after that audit passes should a tranche live authorization be created. Nothing here authorizes all 250 files.
