# CausalArena expanded tranche: offline identity and budget freeze

Checkpoint `P1_V4_CAUSALARENA_EXPANDED_TRANCHE12_OFFLINE_FREEZE` is **PASS for design/identity freeze, NOT authorized for execution**. It does not run discovery, baseline methods, semantic API or scoring. Reference graphs and P1V4 validation/holdout remain sealed.

## Exact tranche

The [manifest](../data/manifests/p1_v4_causalarena_expanded_tranche12_exact_inputs.jsonl) pins **12 new files** from **12 distinct scenarios** across all **10 public semantic-operational domains**. None of the three predecessor smoke scenarios appears. Selection is deterministic: within each of four node-size bins, take three hash-ranked scenarios, preferring domains not already selected; assign replicates `001,002,003,004` cyclically, yielding three files from each replicate. This selection uses only the 250-file identity manifest, node count and domain metadata—not reference graphs or benchmark scores.

| Node bin | Files | Replicates in selection order |
|---|---:|---|
| 18–21 nodes | 3 | 001, 002, 003 |
| 22–23 nodes | 3 | 004, 001, 002 |
| 24 nodes | 3 | 003, 004, 001 |
| 25 nodes | 3 | 002, 003, 004 |

All 12 source NPZ hashes, file lengths, exported `X` projections, node-order hashes, 1,000-row observation-only shapes, finite values and nonconstant columns were verified. The adapter reads only allowlisted observation-table members, not `g.npy` or mechanism text. Exact source IDs, paths and SHA-256 values are in the manifest; manifest SHA-256 is `4317C2AC567638DE5AB0A65EAB56BB9EE76428C4575AE8D543B6AC684BB404E2`.

## Statistical scope and resource stop

The unchanged three-file smoke contract implies **206 fits per file**: 200 Bootstrap-BOSS plus Single-BOSS, PC, MMPC, FGES, constrained-BOSS and constrained-FGES. The 12-file tranche therefore plans **2,472 statistical identities**, concurrency 1, no automatic retry and no threshold/parameter tuning. Worker timeout remains 600 seconds and Windows Job Object memory cap 6,144 MiB; require at least 2,048 MiB free physical RAM and 2,048 MiB free disk before each fit. Total tranche wall ceiling is 10,800 seconds (3 hours). Worker error, timeout, memory/disk guard or wall ceiling stops execution and records an incident. `INVALID_NO_VOTE` is retained under the frozen 3/5→3/4 rule; two invalid method votes fail closed for that file and stop the tranche after recording it. No graph is repaired.

The preceding three-file smoke measured 1,112.0 seconds of worker time and 4,474,262 bytes of artifacts. Linear planning estimates for this tranche are **4,448 seconds (1.24 hours) of worker time** and **17,897,048 bytes (~17.9 MB) of artifacts**, excluding orchestration overhead and difficult cases. These are not guarantees; the 3-hour ceiling and 2-GiB free-disk guard are the operational bounds.

## Matched baseline parity

PC, DAGMA, FoundCause and TabCausal must run on these **same 12 hashed files**, using the same full released `X` column set/order and the same reference-node projection at scoring time. Input preprocessing must be recorded per method; no extra variables or graph-derived information may enter any fit. Predictions must be frozen before separate reference-graph access. Report native skeleton precision/recall/F1, graph validity, runtime and failures; if directed scores are later reported, apply one registered per-file seeded consistent-DAG-extension conversion to every partial-graph method and keep arbitrary scoring orientations separate from directions actually published by P1V4. Internal PC at alpha 0.01 is **not** the external PC baseline at alpha 0.05. Published aggregate CausalArena scores are not a head-to-head comparator unless per-file prediction equivalence is independently demonstrated. With only one replicate per selected scenario, tranche scores would be descriptive rather than the full 50-scenario × five-replicate benchmark estimate.

Baseline code versions/checkpoints and execution environments remain **PENDING_SEPARATE_BASELINE_READINESS**; this checkpoint does not authorize baseline fits or claim official leaderboard equivalence.

## Readiness boundary and next step

The exact selection and budget audit is [here](../data/manifests/p1_v4_causalarena_expanded_tranche12_offline_audit.json), SHA-256 `64793A398F1DCB683858F441E4C05D258AA7389C3B60E39CF5AB856EF31395D6`. Config SHA-256 is `6A2B6C0A124D612BCCCE3DBFA58A31C0B9B9936D72B1D13A6802977BFABECAEB`. Byte-for-byte replay and offline tests pass. New tranche fits: **0**; baseline fits: **0**; reference graph reads/API/validation Oracle/holdout access: **0**.

The existing three-file smoke runner reads only the `rep000` cache directory. This tranche intentionally uses `rep001–004`; therefore **live statistical readiness is not yet PASS**. Before asking for authorization, implement and test a tranche-specific runner/source resolver for these exact hashes, dry-run 2,472 identities, and verify resource/incident controls. Separately pin baseline code/checkpoint/environment hashes before any baseline execution. After those gates, request a distinct live authorization for this tranche only. No automatic expansion to all 250 files follows from this design freeze.
