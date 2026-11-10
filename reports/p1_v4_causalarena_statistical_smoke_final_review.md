# CausalArena successor statistical-only smoke: final review

Status: **PASS_STATISTICAL_ONLY_SMOKE**. This is an engineering/resource smoke, **not** a CausalArena accuracy comparison. The reference graph remained outside the fit and audit input, so no skeleton precision, recall, directed score, or leaderboard comparison is reported.

The successor executed exactly the three preselected observation-only `rep000` files (17, 23 and 25 variables) under the hash-frozen plan `C9AAD2402197CE3DCEB313588B6FFB16B6AB5CDC19C61C0C77D3233B7230225E`. It completed **618/618 planned execution identities**: 600 bootstrap-BOSS fits and 3 each of Single-BOSS, PC, MMPC, FGES, constrained-BOSS and constrained-FGES. Each identity has one attempt, one worker output, one raw artifact, one normalized graph and one resource log. All **618/618** outputs were labeled `VALID` after worker graph validation; structural replay and all artifact/hash checks pass. Execution errors: **0**. Retries: **0**. The predecessor's one failed naming-dispatch attempt remains separately retained as incident evidence and is not counted as a valid fit.

| Method | Fits | Median wall/fit | p95 wall/fit | Maximum observed RAM |
|---|---:|---:|---:|---:|
| Bootstrap-BOSS | 600 | 1.796 s | 1.974 s | 1,023.9 MiB |
| Single-BOSS | 3 | 1.739 s | 1.744 s | 916.1 MiB |
| PC | 3 | 1.330 s | 1.369 s | 876.4 MiB |
| MMPC | 3 | 0.746 s | 3.456 s | 622.1 MiB |
| FGES | 3 | 1.591 s | 1.600 s | 876.3 MiB |
| Constrained-BOSS | 3 | 1.468 s | 1.527 s | 876.4 MiB |
| Constrained-FGES | 3 | 1.489 s | 1.560 s | 876.6 MiB |

All three ensemble masks used **VALID_3_OF_5**, with no invalid method votes. The masks contained 23, 28 and 40 adjacencies for the 17-, 23- and 25-variable inputs respectively. These are adjacency counts, not accuracy results. Per-scene sums of worker wall time were 356.4, 364.9 and 390.7 seconds; total measured worker time was **1,112.0 seconds** (18.5 minutes), excluding orchestration/IO overhead. No fit reached the 600-second or 6,144-MiB per-worker ceiling. Peak RAM was 1,023.9 MiB.

The [final audit](../data/manifests/p1_v4_causalarena_statistical_smoke_dispatch_final_audit.json) is SHA-256 `9D3B733ADB8BBF617D4C5986452AED8460C505ED3D381F39E54EEE80B324D95D`; its byte-for-byte offline replay passes. Reference graph reads, semantic API calls, P1V4 validation Oracle accesses and holdout accesses remain **0**.

## Expansion decision

**Technical smoke PASS; no automatic GO for all 250 files.** The 17–25-variable adapter, graph validator, environment and resource guard worked on these three preselected files. A naive projection of the measured worker time is about 25.7 hours for 250 files × 206 fits/file = 51,500 fits, **before** orchestration overhead and any harder scenarios. This is planning only; three `rep000` files do not establish a reliable runtime tail or graph-validity rate for all 50 scenarios/five replicates. The current 21,600-second smoke wall ceiling cannot be reused for a full run without a registered execution-budget amendment.

The next defensible step is a separate offline full-run readiness checkpoint: pin all 250 exact IDs and a staged first tranche across more scenarios/replicates, set a realistic full-run time/disk/incident budget from measured resources, and finish matched-baseline environment/input equivalence checks. Then seek distinct live authorization for that staged tranche. Only if its audit passes should a subsequent checkpoint consider all 250 files. Do not run semantic API, score against reference graphs, or open P1V4 validation/holdout as part of this decision.
