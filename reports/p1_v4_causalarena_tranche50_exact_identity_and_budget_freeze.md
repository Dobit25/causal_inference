# CausalArena tranche-50 exact identity and budget freeze

Status: **PASS_EXACT_50_SCENARIOS_AND_INCREMENTAL38_FROZEN**

- 12 files from the scored tranche are retained unchanged.
- 38 additional files are frozen deterministically, yielding exactly **50 scenarios / 50 files**.
- Replicate choice for new scenarios is `SHA256(salt|scm_id) mod 5`; no metric or reference graph informed selection.
- Total internal plan: **10,300** identities; incremental plan: **7,828** identities.
- Matched external baselines: **152** incremental predictions (200 total).
- Projected incremental worker time: **11.24 h**; planning ceiling with 1.5x safety: **16.861 h**.
- Concurrency remains 1; per-fit limit 600 s / 6 GiB; no automatic retry.

This checkpoint ran 0 fits, read 0 reference graphs, and does not authorize the full 250-file benchmark.

Next: build/dry-run the incremental-38 runner and freeze a separate live authorization before execution.
