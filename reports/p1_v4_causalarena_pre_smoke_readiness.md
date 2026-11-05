# CausalArena pre-smoke source, target, and graph-conversion review

Checkpoint: `P1_V4_CAUSALARENA_PRE_SMOKE_SOURCE_TARGET_AND_CONVERSION_REVIEW`.
Status: **source/conformance PASS; live statistical smoke still locked**.

This is an offline preparation checkpoint, not a benchmark result. No statistical fit, semantic API call, P1V4 Oracle/holdout access, or reference-graph decoding occurred.

## 1. Exact source inventory

The frozen public semantic, observation-only slice has 50 scenarios and five released repeats per scenario (`rep000`–`rep004`). The 200 missing `rep001`–`rep004` files were acquired at the pinned Hugging Face revision `130d89da6eaac2b0763fff7495721c4b399b776d`. All 250 source files were re-hashed and projected offline, with 1,000 unperturbed rows per file and identical node order within each five-repeat group. The new raw source cache is Git-ignored; the hash manifests are versioned.

| Artifact | SHA-256 |
|---|---|
| Remaining 200 source-hash manifest | `E9C29933303A44D688EC934590E8DAF9451B114AF1188E28468E51DEE1069ED1` |
| Verified 250 input manifest | `5D0001B305A8CDB1C36E0710C9D3B59819E537F8445D1388809E2026BBA9B7EB` |
| Pre-smoke amendment config | `2AD792CCCC182D5A5BBC350CB5711E6866B631314C7CA97660707768C19ED5FE` |

The 250 files total 22,634,361 bytes. The source/input audit replays byte-for-byte. No graph-answer member (`g.npy`) or mechanism text is read by the input adapter.

## 2. Input and scoring-target comparability

The release's exported `x` tables have **17–25 columns** (136–300 possible unordered pairs). An earlier project adapter would have selected only the node-table rows marked `observed=True`, producing 10–25 columns. That is a different projection: in these 50 scenarios, 217 of 1,145 node-table entries are marked `observed=False`, affecting 36 scenarios, while the exported tables still contain those columns. The official paper describes an observation-only 1,000-row split, five repeats, and a shared directed adjacency target, but the exact leaderboard wrapper's node projection and per-file orientation implementation could not be verified from the public dataset release. Thus **we cannot assert that either local projection or its directed score reproduces the published leaderboard**.

For a *matched exported-table study*, the amendment freezes all columns of the released `x` channel 0 as the candidate input and the corresponding full-node graph as the eventual scoring target. This is a transparent new comparison scope, not a retroactive interpretation of the paper's published scores. It could include variables that the semantic node table describes as not observable in practice; that limitation must be disclosed. The reference graph remains sealed until predictions are frozen.

**Required baseline rule:** run PC, DAGMA, FoundCause, and TabCausal on this *same* 250-file input projection and same target/scoring convention, or provide independently verified row-level evidence that their existing predictions used exactly that projection. Do not compare a local score directly with CausalArena's published aggregate numbers. In particular, the project's frozen PC configuration is not the paper's PC wrapper (the paper specifies stable PC/Fisher-Z with α=0.05), so a project PC fit cannot silently stand in for the paper baseline.

The paper averages five repeats within each scenario before aggregating scenarios. We retain that 50-scenario nesting and will not treat 250 repeats as 250 independent scenarios. Failed or timed-out rows must remain visible in the denominator/status audit.

## 3. Twenty-five-node resources and CPDAG scoring

At the largest file, an `1000 × 25` float64 working table is about **0.191 MiB**, but that is only the raw table, not Tetrad/R working memory. A machine inventory on this checkpoint showed 16 logical processors, 15.78 GiB RAM, and 3.68 GiB free at the instant checked. Full statistical execution is estimated at **51,500 method fits** across 250 files under the current 206-conditions/file plan; it has **not** been run or timed at 25 nodes. A bounded statistical-only smoke must measure peak resident memory, runtime, timeout/failure status, and 25-node graph validity before a full run is considered.

The legacy project's exact CPDAG validator stops at eight nodes. The new *benchmark-only* validator uses a consistent DAG extension and the existing hash-pinned Tetrad JAR's `dagToCpdag` result, then requires exact equality with the input CPDAG. It passed a 25-node valid fixture, rejected an extendable but non-completed PDAG, and agreed with the legacy exact validator on three small fixtures. The JAR SHA-256 is `5A3BA56ADECE35DA8A209B39DB8B8BF29D4037FB79ED56C4B63F8D3B4C1A7051`; Java 21.0.10 was checked. This does not change P1V4 production validation.

The paper converts remaining PC/GIES undirected CPDAG edges into directed edges using a fixed per-file random seed before directed F1/SHD. Our frozen **matched-comparison** conversion instead constructs a deterministic, seeded *consistent DAG extension*, preserving skeleton and compelled arrows. It labels every newly chosen orientation `arbitrary_scoring_only`; these are **never** counted as directions actually published by P1V4. This local rule is reproducible and applicable to every partial-graph method, but is **not claimed to be byte-identical to the unreleased official conversion**. Native skeleton/CPDAG and P1V4 published-direction metrics remain separate from converted directed-graph diagnostics.

## Gate and next action

Offline audit: 250/250 source hashes and projections PASS; 50/50 five-repeat node-order checks PASS; conversion and 25-node CPDAG fixtures PASS; targeted tests 12/12 PASS; replay byte-for-byte PASS. `statistical_fits=0`, `semantic_api_calls=0`, `reference_graphs_decoded=0`, and `P1V4 holdout access=0`.

**Not yet authorized for smoke.** Before a live statistical-only smoke, freeze a benchmark-specific runner that uses the exported-table adapter and 25-node validator, fixes the exact smoke identities, timeout/memory limits, and matched baseline policy, then obtain a separate execution authorization. If the goal is literal comparison with *published* leaderboard numbers rather than matched reruns, obtain and verify the exact official input-projection and orientation wrapper first. No semantic stage is authorized by this checkpoint.

Sources: [CausalArena paper](https://arxiv.org/pdf/2609.11897), [public dataset release](https://huggingface.co/datasets/LAMDA-Tabular/CausalArena).
