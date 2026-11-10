# P1V4 CausalArena statistical-only smoke readiness

Status: **PASS_DRY_RUN_READY_LIVE_LOCKED**. This checkpoint plans a statistical-only smoke; it does not authorize or execute discovery. A separate, hash-matched live authorization is required. The P1V4 validation look 160 remains descriptive and not certified; look 200 and holdout remain closed.

## Frozen inputs and scope

The source is the previously verified CausalArena semantic-operational, observation-only slice: 50 public scenarios with five replicates each (250 files). The input projection uses every exported column of `X` in original order. `g.npy`, mechanism text, and any reference graph are excluded from the fit path. The exact 250-source manifest is SHA-256 `5D0001B305A8CDB1C36E0710C9D3B59819E537F8445D1388809E2026BBA9B7EB`.

The smoke chooses replicate 000 at positions 0, 24 and 49 after sorting the 50 replicate-000 entries by `(exported_nodes, source_relative_path)`. This rule was frozen without looking at benchmark scores:

| Frozen scenario | Observed nodes | Source SHA-256 |
|---|---:|---|
| `semantic_housing_and_real_estate_apartment_heat_exposure_shading_ac` | 17 | `B261DDDA703205E8679AB3AFFEFE5A7E2CB937A73C090E75B8668B80C7D4DD2D` |
| `semantic_urban_transportation_bike_share_rebalancing_spatial_demand` | 23 | `BEFDC249F9D33AE82BB18842B53A1F9A38C2197A588AD6A4EA163C4CCDB716D3` |
| `semantic_water_and_sanitation_reservoir_algae_light_nutrient_mixing` | 25 | `A32F5571B7B22251F79AA9FCEF4740748118B1EC3068D853D9D3877A27306D7D` |

Each source has 1,000 observational rows. The 200 bootstrap-BOSS repetitions inherit the frozen 2,000-row resample size; this is sampling with replacement from the 1,000-row source, not 2,000 distinct observations. No method setting is tuned for this benchmark.

## Frozen execution plan

Per scenario: one Single-BOSS, 200 Bootstrap-BOSS, one PC, one MMPC, one FGES, one constrained-BOSS and one constrained-FGES fit. Total: **618 unique jobs** = 600 bootstrap plus 18 other fits. The method-level bootstrap adjacency vote uses stability >= 0.80; the five-method ensemble uses 3/5, or 3/4 with exactly one `INVALID_NO_VOTE`; two invalid methods fail closed. Constrained fits use the frozen ensemble mask. Invalid raw graphs are retained and never repaired. The 17–25-node CPDAG validator is the separately tested CausalArena validator, not the P1V4 <=7-node validator.

The pinned `cau` execution environment checks Python 3.10.21, Java 21.0.10, R 4.4.3, bnlearn 5.3-20260901 and Tetrad JAR SHA-256 `5A3BA56ADECE35DA8A209B39DB8B8BF29D4037FB79ED56C4B63F8D3B4C1A7051`. Worker concurrency is 1; each Windows process tree is limited to 6,144 MiB and 600 seconds, with >=2,048 MiB free physical RAM required before launch and a 21,600-second total smoke ceiling. A failed or incomplete identity cannot be automatically retried or duplicated. Both runner and fit worker require a separate authorization whose hashes match the frozen plan and readiness audit.

Dry-run generated [plan](../data/manifests/p1_v4_causalarena_statistical_smoke_plan.json) (SHA-256 `9E00262DAC1865DB4824CE8B4162ACF9F2A88060A4996BF9E9678C3B2BDCF522`) and [audit](../data/manifests/p1_v4_causalarena_statistical_smoke_readiness_audit.json) (SHA-256 `6A0063790B36D02CE42BD149DB734127000CC9A1EBCE11E9511D86B02DEE7C8B`). Byte-for-byte `--check` replay and targeted offline conformance tests pass. Actual discovery fits: **0**. Semantic API calls: **0**. Reference graph decodes: **0**. P1V4 validation Oracle and holdout accesses: **0**.

## Matched benchmark comparison

The [baseline plan](../configs/p1_v4_causalarena_matched_baseline_plan.yaml) pins PC, DAGMA, FoundCause and TabCausal to the same 250 files and exported-node projection. It requires matched reruns, or independent proof of exact per-file prediction equivalence, before a head-to-head comparison. Internal P1V4 PC at alpha 0.01 is not substituted for the external PC baseline at alpha 0.05. Published aggregate CausalArena scores cannot be compared directly with our different projection and scoring conversion. Arbitrary completion of undirected edges for a benchmark directed score is scoring-only; it is not counted as a P1V4 published direction. Baseline execution is **not** authorized by this smoke readiness checkpoint.

## Decision boundary

Readiness PASS supports requesting a **separate authorization for these exact 618 statistical smoke jobs only**. The smoke must then measure runtime, peak memory, graph validity, invalid/no-vote frequency and timeout/failure counts. Only after its audit can the team decide whether a 250-file statistical run is feasible; 250 files would imply approximately 51,500 planned fits under this unchanged 206-fits-per-file contract. No semantic calls, new validation scenes, benchmark reference scoring, or P1V4 holdout access follow from this readiness PASS.
