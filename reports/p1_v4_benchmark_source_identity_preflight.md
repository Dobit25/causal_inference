# P1V4 benchmark source and identity preflight

Checkpoint: `P1_V4_BENCHMARK_SOURCE_AND_EXACT_IDENTITY_PREFLIGHT`.

**Audit PASS for source acquisition and candidate identity freeze; benchmark execution remains blocked.** This successor checkpoint uses the user's explicit source-download authorization. It does not change the earlier [offline portfolio classification](p1_v4_benchmark_portfolio_feasibility.md), the P1V4 scientific contract, validation look160 or the sealed holdout. No new CausalDS scene, statistical fit, semantic call or reference scoring occurred.

## What was acquired and pinned

| Source | Exact version / content | Candidate identity set | Decision |
| --- | --- | --- | --- |
| [CausalDS](https://github.com/andleb/causalds) | Previously cached official source commit `c74671d0a0924efc5bb021fc8966f856d5b80a4f`, release manifest and source archive verified. | **0 fresh compatible released scenes**: all 33 clean/no-latent/≤7-node released scenes are in the historical P0 graph cohort. Fresh generator scene IDs/seeds have **not** been registered or generated. | `BLOCKED`: a new generator/identity protocol is needed. |
| [CausalArena](https://huggingface.co/datasets/LAMDA-Tabular/CausalArena) | Hugging Face revision `130d89da6eaac2b0763fff7495721c4b399b776d`; README, release split, node table and 50 selected `.npz` files downloaded and SHA-256 pinned. | Exactly **50** public semantic-operational scenarios, one `semantic_obs_only/rep000` input per scenario; all exact paths and hashes are in the [identity manifest](../data/manifests/p1_v4_benchmark_source_candidate_identities.jsonl). | `BLOCKED_SCOPE`: **10–25 observed nodes** (at least 45 pairs), none within P1V4's tested 7 nodes/21 pairs. |
| [Causal Chambers light tunnel](https://github.com/juangamella/causal-chamber/tree/main/datasets/lt_interventions_standard_v1) | Repository commit `0c8a77ea14bd4437b1fdd79adc1aa91ac2342569`; dataset zip SHA-256 `8781960B5FFF5D752F57566393D4B0F8706CAC9B2CD2A3D3226442F17C7BAB60`, matching published MD5 `476664d024f88e8b7640998bb5e9ee33`. | Exactly **one candidate experiment**, `lt_interventions_standard_v1/uniform_reference.csv`: **10,000 rows × 46 raw columns**; CSV member SHA-256 `DABFABF99E7919941A761335C813063B243F35E0302EB53CFDF69D7C9368719F`. The other 58 experiment CSVs are not candidate inputs. | `BLOCKED_SCOPE`: no pre-registered valid causal variable subset or P1V4 story. |

The identity manifest freezes **candidate source identities**, not executable benchmark scenes. The 50 CausalArena replicates are drawn from 50 different scenarios; the other four replicates per scenario were deliberately excluded to avoid treating repeated samples of one graph as independent scenes. Their 50 source files total **4,527,038 bytes** and are kept in ignored raw cache, not Git.

## Input-contract findings

- **CausalDS:** the pinned source's actual `generate_single_scene` path invokes an LLM client for variable mapping and story generation. A new numeric seed alone would not freeze exact public story bytes. A released story fixture describes a direct Rotor Diameter → Low Frequency Noise Emission relation in natural prose, but P1V4's frozen sentence-ID validator returns `INVALID_DIRECTION_EVIDENCE` for that evidence. A future new-scene protocol must pin generator/LLM provenance, exact IDs/seeds and public stories and pass a separate real-prose conformance suite. It cannot silently reuse P0 scenes or rewrite P1V4's validator.
- **CausalArena:** even the obs-only `.npz` contains a `g` reference-graph array beside `x`. Input construction must allowlist observational values and observed node IDs while keeping `g` and graph-derived mechanism summaries out of the semantic input. The public node table includes mechanism descriptions that disclose dependencies; it is **not** an independent story corpus. A representative file contains 1,000 observational rows and zero interventional rows, but has 24 total nodes. The existing ≤7-node contract is exceeded across all 50 scenarios.
- **Causal Chambers:** `uniform_reference` uses independently randomized actuator settings and measurements; call it a **reference experimental regime**, not a naturally passive observational population. It is separated from the named shifted/interventional experiments. The 46 columns include metadata and controls; 24 numeric columns vary, including timestamp/counter. A causal node list cannot be inferred merely by choosing seven convenient columns after inspecting results. No independent text source is bundled for the P1V4 semantic task.

The pre-registered comparison set remains parent-only, Mini-only, naïve hybrid and selective hybrid where a full-pipeline benchmark becomes possible; the exact naïve-hybrid rule is still pending and has not been improvised here. For CausalArena or Chambers, a statistical-only scope amendment could be studied first. Neither external corpus can be presented as a 1:1 validation of the unchanged seven-node P1V4 pipeline.

## Next decision, not automatic execution

1. If prioritizing **full framework** evaluation, register a fresh CausalDS generation amendment specifying scene count/IDs/seeds, LLM-assisted story provenance, public story bytes, validator adaptation and overlap safeguards. Generation and any provider use need separate authorization.
2. If prioritizing **external statistical generalization**, register a scope amendment for CausalArena's 10–25 observed nodes or a physically justified, pre-specified Causal Chambers variable set. Test reference-graph isolation and adapter fixtures before any fit.
3. Do **not** use an automatic post-hoc seven-node reduction, graph-derived text, or old P0 scenes as independent confirmation.

The [config](../configs/p1_v4_benchmark_source_identity_preflight.yaml), [audit](../data/manifests/p1_v4_benchmark_source_identity_preflight_audit.json) and read-only replay script preserve all hashes and the `BLOCKED` execution gates. Replay with `D:\Coding\Anaconda\envs\cau\python.exe scripts\check_p1_v4_benchmark_source_identity_preflight.py --check` after acquiring the ignored raw files. P1V4 validation look160 remains descriptive and its holdout remains sealed.
