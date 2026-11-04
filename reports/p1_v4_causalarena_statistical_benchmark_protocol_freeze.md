# P1V4 CausalArena statistical benchmark: protocol and scope conformance freeze

Checkpoint: `P1_V4_CAUSALARENA_BENCHMARK_PROTOCOL_AND_SCOPE_CONFORMANCE_FREEZE`.

**Protocol/identity/adapter conformance: PASS. Benchmark execution readiness: BLOCKED.**
This checkpoint uses only the already-pinned CausalArena release and 50 locally cached observation-only files. It performs no discovery fit, API request, reference-graph scoring, P1V4 validation change, or holdout access. The published [CausalArena paper](https://arxiv.org/pdf/2609.11897) specifies five repeats per SCM, 1,000 observational rows in the observation-only main regime, and directed-edge F1/SHD as primary graph scores. The [public release](https://huggingface.co/datasets/LAMDA-Tabular/CausalArena/blob/main/README.md) contains 50 semantic-operational scenarios.

## Exact benchmark slice and interpretation

- Hugging Face revision: `130d89da6eaac2b0763fff7495721c4b399b776d`.
- Primary external slice: **all 50 public semantic-operational scenarios**, observation-only, **repeats 000–004**: **250 exact source identities**. The [identity manifest](../data/manifests/p1_v4_causalarena_semantic_obs_only_250_identities.jsonl) fixes every source-relative path and repetition. Existing rep000 files: **50/50 content hashes verified**. Reps 001–004: **200 exact paths pinned, bytes and individual hashes not yet acquired**. The immutable revision does not substitute for verifying those bytes.
- No synthetic/formula SCMs or mixed-intervention data enter this initial comparison. Results from this 50-scenario slice must not be compared to CausalArena's all-family pooled leaderboard score or presented as a full-public-release result.
- Five repeats of one SCM are **not five independent scenes**. Average repeat-level scores within scenario, then across 50 scenarios; uncertainty and paired contrasts cluster at scenario level.

## Input and reference separation

The observation-only NPZ contains `g.npy` next to `x.npy`. The [allowlist adapter](../src/fourgraph/causalarena_observational_adapter.py) opens only `x`, `node_ids`, `n_obs`, `n_int`, and `mask`; it never opens `g`, `metadata_json`, graph files, edge tables or mechanism summaries. It projects `x[:, observed_node_ids, 0]` using only `scm_id`, `node_id` and `observed` from the pinned node table. Non-observed nodes are excluded; 1,000 rows, zero intervention channel, finite measurements, unique node IDs and matching dimensions are required. The adapter returns an immutable data matrix and IDs, not labels or reference metadata.

All 50 cached rep000 inputs passed this projection audit. Observed-node counts are **10–25** and possible unordered pairs are **45–300**; this exceeds P1V4's previously tested 7 nodes/21 pairs. Synthetic conformance covers both 10 and 25 observed nodes, malformed masks/intervention indicators, hidden-column exclusion and a deliberately corrupted reference-graph member. **This is an input-adapter conformance check, not proof that BOSS/bootstrap/ensemble complete within time and memory at 25 nodes.**

Important comparability blocker: the node table marks some NPZ columns `observed=False` even though numeric values occur in `x`. We deliberately exclude them. Before claiming equivalence to published CausalArena method scores, verify the official wrapper's input-node projection and scoring target. If its wrapper uses a different node set, rerun external baselines on *our exact projection* and label this a matched-subset study; do not compare against published aggregate scores as if identical. Reference graph access is permitted only to a separately authorized scorer after predictions are frozen. Simple graph induction may not be an adequate scoring target if hidden nodes create confounding; the official target definition must be verified first.

## Comparison and output rules

Internal statistical conditions: Single-BOSS, Bootstrap-BOSS, 3/5 ensemble skeleton, Constrained-BOSS primary parent, and Constrained-FGES robustness parent. Primary external competitors predeclared for the same 50 scenarios × 5 repeats: **PC, DAGMA, FoundCause, TabCausal**; secondary: LiNGAM and AVICI. The paper's wrapper settings are recorded in the config, but exact wrapper code/checkpoint hashes still need a baseline-readiness freeze. Our internal PC remains at its frozen settings; the CausalArena PC comparator uses the paper's α=0.05, so this is not an isolated PC-parameter comparison. Published family summaries are insufficient for paired claims; use official per-identity results when identical or rerun on the identical input projection. Failed/invalid/timed-out runs remain in the denominator and are reported.

Native results retain the CPDAG and undirected edges. Report skeleton precision/recall/F1, graph validity, failures and runtime separately. The benchmark's [submitted result schema](https://huggingface.co/datasets/LAMDA-Tabular/CausalArena/blob/main/schemas/summary_columns.md) uses **directed** precision/recall/F1 and SHD. Its [paper](https://arxiv.org/pdf/2609.11897) randomly orients unresolved PC/GIES CPDAG edges with a fixed per-file seed for DAG scores. Therefore, directed scoring of our partially oriented graph requires a separate, exact output-conversion conformance freeze; never use Oracle labels to orient it, and never call such conversion a direction actually published by P1V4. A native selective precision–coverage analysis would be a separate metric, not a leaderboard score.

There is **no independent textual story** suitable for the frozen P1V4 sentence-ID contract. CausalArena's mechanism descriptions and edge reasons were prepared with the SCM graph and are prohibited as semantic evidence here. GPT-5.4 Mini, naïve hybrid, selective hybrid, semantic API calls and story generation are outside this checkpoint. The corrected P1V4 validation look160 remains descriptive and the holdout remains sealed.

## Gate before statistical-only smoke

1. Acquire and hash-check the remaining 200 exact files; do not select/reduce scenarios after viewing scores.
2. Verify official observed-node projection and reference target, or preregister a same-projection baseline rerun with honest comparability labeling.
3. Freeze/test the official CPDAG-to-directed scoring conversion separately; keep native CPDAG metrics.
4. Run offline 25-node graph-shape/resource preflight. Only after these checks PASS seek **separate statistical-only smoke authorization**. This checkpoint itself authorizes **zero fits**.

Replay: `D:/Coding/Anaconda/envs/cau/python.exe scripts/freeze_p1_v4_causalarena_statistical_benchmark.py --check`. The [audit](../data/manifests/p1_v4_causalarena_statistical_benchmark_protocol_audit.json) hash-pins config, adapter and 250-identity manifest.
