# Four-Graph Causal Reasoning

This repository studies how causal-graph provenance and uncertainty affect downstream LLM causal adjustment/control reasoning.

For each causal scene it compares:

- `G_LLM`: story semantics only;
- `G_SCD`: observational data only;
- `G_HYBRID`: SCD skeleton plus semantic orientation;
- `G_ORACLE`: grading-only ground truth.

## Frozen direction

1. Released CausalDS P0: exploratory nested cohorts with 33 clean, causally sufficient graph scenes, a primary `27 x 5` downstream panel, and 6 separately reported supplementary scenes.
2. Fresh homogeneous CausalDS P1: controlled Hybrid study on 100 linear non-Gaussian SCMs, with global CPDAG-consistent semantic orientation and selective uncertainty preservation.
3. Optional nonlinear robustness and CLadder external replication.

The detailed source of truth is [CausalDS.md](CausalDS.md). Compact protocols are [00_CONTEXT.md](00_CONTEXT.md) through [06_PILOT_CONFIG_SPEC.md](06_PILOT_CONFIG_SPEC.md).

## Environment

The project uses the existing conda environment `cau` with Python 3.10. T05 additionally pins OpenJDK 21 for the direct JPype/Tetrad adapter; `environment.yml` records the complete environment contract.

```powershell
conda run -n cau python -m pytest
conda run -n cau python -m fourgraph --help
conda run -n cau python -m fourgraph validate-config configs/p0_released.yaml
conda run -n cau python scripts/freeze_t17_p1_hybrid_protocol.py --check
```

Reproduce the T02 release/cohort audit against the extracted pinned source archive:

```powershell
conda run -n cau python scripts/audit_causalds_release.py <extracted-causalds-source-root>
```

Reproduce and byte-check the T03 scene inventory and provisional nested split:

```powershell
conda run -n cau python scripts/build_causalds_t03.py <extracted-causalds-source-root> --check
```

Reproduce and byte-check the T04 integrity audit and frozen manifests:

```powershell
conda run -n cau python scripts/audit_causalds_t04.py <extracted-causalds-source-root> --check
```

Verify the frozen T05 method, jar/config hashes, and exact selected graphs on all eight development scenes:

```powershell
conda run -n cau python scripts/fetch_tetrad_t05.py
conda run -n cau python scripts/evaluate_causalds_t05.py <extracted-causalds-source-root> --jar data/raw/t05/py-tetrad/pytetrad/resources/tetrad-current.jar --check
```

Regenerate or byte-check the T06 canonical graph-contract fixtures and manifest:

```powershell
conda run -n cau python scripts/build_graph_contract_t06.py
conda run -n cau python scripts/build_graph_contract_t06.py --check
conda run -n cau python -m fourgraph validate-variable-map data/manifests/t06_variable_map_example.json
```

All future LLM, SCD, Hybrid, and Oracle builders emit `fourgraph.graph.v1`. Its full specification is [docs/graph_contract.md](docs/graph_contract.md).

Generate or byte-check the T07 development-only Oracle loader audit:

```powershell
conda run -n cau python scripts/audit_causalds_t07.py <extracted-causalds-source-root>
conda run -n cau python scripts/audit_causalds_t07.py <extracted-causalds-source-root> --check
```

Replay or byte-check the completed T08 development graph set (this does not make another model call):

```powershell
conda run -n cau python scripts/audit_causalds_t08.py <extracted-causalds-source-root> --replay-log results/raw/t08_llm_graph/gpt-5.4-nano-2026-03-17_dev.jsonl
conda run -n cau python scripts/audit_causalds_t08.py <extracted-causalds-source-root> --replay-log results/raw/t08_llm_graph/gpt-5.4-nano-2026-03-17_dev.jsonl --check
```

T08 is complete on the frozen development split: OpenAI snapshot `gpt-5.4-nano-2026-03-17` generated 8/8 valid canonical `G_LLM` DAGs in one attempt each. Raw calls remain ignored under `results/raw/`; the versioned audit and graph manifest reproduce byte-for-byte from that log. Holdout remains unopened.

Generate or byte-check the completed T09 development SCD graph set:

```powershell
conda run -n cau python scripts/build_causalds_t09.py <extracted-causalds-source-root>
conda run -n cau python scripts/build_causalds_t09.py <extracted-causalds-source-root> --check
```

T09 emits eight primary raw CPDAGs and eight deterministic projected-DAG sensitivity artifacts from anonymized same-scene observational data only. It does not call an LLM or access story, Oracle, tasks, or holdout.

Replay or byte-check the completed T10 development Hybrid H1 graph set (this does not make another model call):

```powershell
conda run -n cau python scripts/audit_causalds_t10.py <extracted-causalds-source-root> --replay-log results/raw/t10_hybrid/gpt-5.4-nano-2026-03-17_dev.jsonl
conda run -n cau python scripts/audit_causalds_t10.py <extracted-causalds-source-root> --replay-log results/raw/t10_hybrid/gpt-5.4-nano-2026-03-17_dev.jsonl --check
```

T10 reuses the frozen T08 semantic model/configuration to orient only the unresolved edges of each raw T09 CPDAG. It generated 8/8 parent-linked Hybrid DAGs and audited 27/27 orientations without changing skeletons, compelled directions, or equivalence classes. It does not read the T08 graph artifacts, projected DAGs, tasks, Oracle, or holdout.

Generate or byte-check the completed T11 development graph metrics:

```powershell
conda run -n cau python scripts/evaluate_causalds_t11.py <extracted-causalds-source-root>
conda run -n cau python scripts/evaluate_causalds_t11.py <extracted-causalds-source-root> --check
```

T11 emits 40 type-aware per-scene records for five graph views. Oracle DAGs are grading-only and remain in memory; raw CPDAGs are never silently projected. No LLM calls, task access, builder tuning, or holdout access occurs.

Run, resume, or byte-check the T12 fixed development reasoner:

```powershell
conda run -n cau python scripts/run_causalds_t12_live.py <extracted-causalds-source-root> --resume
conda run -n cau python scripts/run_causalds_t12_live.py <extracted-causalds-source-root> --check
```

T12 produced 175/175 development records from one provenance-blind Gemma reasoner and two independent scorers. Its contract/replay gate passes, but the Oracle-graph sanity accuracy is 19/35, so the current reasoner is not approved for holdout.

Build or byte-check the T12 v2 model-independent conformance and construct-validity artifacts:

```powershell
conda run -n cau python scripts/build_t12_v2_conformance.py
conda run -n cau python scripts/build_t12_v2_conformance.py --check
conda run -n cau python scripts/audit_t12_construct_validity.py <extracted-causalds-source-root>
conda run -n cau python scripts/audit_t12_construct_validity.py <extracted-causalds-source-root> --check
```

This amendment does not replace T12 v1 or select a new model. It adds 150 synthetic conformance cases, task-specific schemas, canonical response caching, and an official-versus-Pearl scoring sensitivity before prospective model gating.

Run or replay the prospectively gated Gemma conformance retest (raw calls/cache remain ignored):

```powershell
conda run -n cau python scripts/run_t12_v2_gemma_conformance.py --resume
conda run -n cau python scripts/run_t12_v2_gemma_conformance.py --check
```

Gemma completed 150/150 cases but scored 0.133 overall and failed six of seven prospective gates, so it was not advanced to the Oracle-development or holdout stages.

Audit or replay the separately frozen GPT-5.4 Mini candidate smoke (live raw calls/cache remain ignored):

```powershell
conda run -n cau python scripts/audit_t12_v2_measurement.py --check
conda run -n cau python scripts/run_t12_v2_openai_mini.py --smoke --resume
conda run -n cau python scripts/run_t12_v2_openai_mini.py --smoke --check
```

The `high`/4096-token Mini candidate stopped at the engineering gate: one case completed correctly, while another exhausted all 4096 reasoning tokens on three attempts without visible JSON. Therefore the 150-case conformance, Oracle-development, full development matrix, and holdout stages were not run. Changing effort or token budget requires a new candidate config.

Run or replay the separately frozen 8192-token Mini-B diagnostic smoke:

```powershell
conda run -n cau python scripts/run_t12_v2_openai_mini.py --config configs/t12_v2_openai_mini_b.yaml --smoke --resume
conda run -n cau python scripts/run_t12_v2_openai_mini.py --config configs/t12_v2_openai_mini_b.yaml --smoke --check
```

Mini-B changed only `max_output_tokens` and passed 10/10 technical smoke cases without retries. Its 9/10 strict accuracy is diagnostic only; the 150-case prospective gate still requires a separate GO decision.

Run or byte-check the 10240-token Mini-C headroom diagnostic:

```powershell
conda run -n cau python scripts/run_t12_v2_openai_mini.py --config configs/t12_v2_openai_mini_c.yaml --smoke --resume
conda run -n cau python scripts/run_t12_v2_openai_mini.py --config configs/t12_v2_openai_mini_c.yaml --smoke --check
```

Mini-C eventually parsed 10/10 cases but failed its pre-registered headroom gate: one attempt exhausted all 10240 reasoning tokens and required retry. It was not advanced to the 150-case gate.

Run or byte-check the Mini-D controlled reasoning-effort diagnostic:

```powershell
conda run -n cau python scripts/run_t12_v2_openai_mini.py --config configs/t12_v2_openai_mini_d.yaml --smoke --resume
conda run -n cau python scripts/run_t12_v2_openai_mini.py --config configs/t12_v2_openai_mini_d.yaml --smoke --check
```

Mini-D kept prompt v2 and the 10240-token ceiling fixed and changed only `high` to `medium`. It passed the engineering smoke, then completed all 150 conformance cases on the first attempt with no retries and maximum utilization 0.5047. Strict accuracy was 105/150 = 0.700, so it failed the prospective scientific gates and was not advanced to Oracle-development or holdout.

Build or byte-check the T12 v3 task-specific prompt contract and sealed conformance suite:

```powershell
conda run -n cau python scripts/build_t12_v3_prompt.py
conda run -n cau python scripts/build_t12_v3_prompt.py --check
conda run -n cau python scripts/build_t12_v3_conformance.py
conda run -n cau python scripts/build_t12_v3_conformance.py --check
```

V3 keeps Mini-D and canonical JSON fixed, uses a shared base plus one task-specific module, and maps internal `no_valid_adjustment_set` to official `no_backdoor`. The seed-1203 suite contains 150 new cases, 30 per task, and two independent solvers agree on all 150 expected targets without using CausalDS story, answers, or holdout data.

Replay the completed T12 v3 smoke or full conformance run without making new API calls:

```powershell
conda run -n cau python scripts/run_t12_v3_openai_mini.py --config configs/t12_v3_openai_mini.yaml --smoke --check
conda run -n cau python scripts/run_t12_v3_openai_mini.py --config configs/t12_v3_openai_mini_full.yaml --check
```

The frozen GPT-5.4 Mini v3 candidate passed every prospective scientific conformance gate: 146/150 overall, 87/90 DAG, 29/30 invariant CPDAG, 30/30 undetermined CPDAG, and at least 28/30 for each task. Five attempts exhausted the 10240-token ceiling and succeeded on registered retry, so the headroom diagnostic remains failed.

Replay the completed 35-task `G_ORACLE` development gate without making API calls:

```powershell
conda run -n cau python scripts/run_t12_v3_oracle_development.py data/raw/causalds/source-c74671d0/causalds-c74671d0a0924efc5bb021fc8966f856d5b80a4f --check
```

The Oracle-development gate passed at 34/35 = 0.9714: 35/35 outputs were schema-valid on the first attempt, every task reached at least 6/7, and all 12 required empty-sentinel outputs were correct.

Replay the completed five-condition full development matrix without making API calls:

```powershell
conda run -n cau python scripts/run_t12_v3_full_development.py data/raw/causalds/source-c74671d0/causalds-c74671d0a0924efc5bb021fc8966f856d5b80a4f --check
```

The development matrix produced 175 records from 105 unique canonical inputs, inheriting 35 calls and making 70 new calls. Oracle-answer accuracy was 34/35 Oracle, 33/35 LLM, 31/35 Hybrid, 6/35 projected SCD, and 4/35 raw SCD. Uncertainty-aware correctness was respectively 34/35, 34/35, 32/35, 33/35, and 35/35. All integrity gates passed and the reasoner was frozen before T13/T14.

## Provenance

- Active CausalDS audit: `reports/causalds_release_audit.md`.
- T03 inventory/split report: `reports/t03_scene_inventory_split.md`.
- T04 integrity/freeze report: `reports/t04_data_integrity.md`.
- T05 SCD/CPDAG selection report: `reports/t05_scd_method_selection.md`.
- T06 canonical graph-contract report: `reports/t06_graph_contract.md`.
- T07 grading-only Oracle loader report: `reports/t07_oracle_loader.md`.
- T08 public-story-only LLM builder report: `reports/t08_llm_graph_builder.md`.
- T09 development SCD graph-builder report: `reports/t09_scd_graph_builder.md`.
- T10 Hybrid H1 graph-builder report: `reports/t10_hybrid_graph_builder.md`.
- T11 development graph-metrics report: `reports/t11_graph_metrics.md`.
- T12 fixed-reasoner report: `reports/t12_fixed_reasoner.md`.
- T12 v3 Oracle-development report: `reports/t12_v3_oracle_development.md`.
- T12 v3 full-development report: `reports/t12_v3_full_development.md`.
- T12 v2 design-amendment report: `reports/t12_v2_design_amendment.md`.
- T12 v2 GPT-5.4 Mini candidate report: `reports/t12_v2_openai_mini.md`.
- T12 v2 GPT-5.4 Mini-B diagnostic report: `reports/t12_v2_openai_mini_b.md`.
- T12 v2 GPT-5.4 Mini-C headroom report: `reports/t12_v2_openai_mini_c.md`.
- T12 v2 GPT-5.4 Mini-D effort report: `reports/t12_v2_openai_mini_d.md`.
- T12 v3 task-specific prompt design: `reports/t12_v3_prompt_design.md`.
- T17 frozen P1 Hybrid protocol: `reports/t17_p1_hybrid_protocol.md`.
- Source manifest index: `data/MANIFEST.json`.
- Historical NoisyCausal negative audit: `docs/data_audit.md`.

Raw benchmark artifacts, generated scenes, and raw experiment outputs remain outside Git and are tracked through immutable manifests and hashes.

T13 froze the P0 holdout execution before access; T14 completed every scheduled unit with pre-registered failure handling. T15 has now completed the paired scene-clustered/BH analysis offline. See `reports/t15_p0_holdout_analysis.md` and replay it with `python scripts/analyze_t15.py --check`.

T16 closes P0 with decision `REFINE`; the claim boundary and P1 redesign requirements are in `reports/p0_findings.md`. Replay the decision audit with `python scripts/finalize_t16_p0.py --check`.

T17 freezes the prospective P1 Hybrid protocol without generating data or calling a model. Replay its dependency/hash audit with `python scripts/freeze_t17_p1_hybrid_protocol.py --check`.

T18 materializes the deterministic P1 substrate: 100 fresh linear non-Gaussian SCMs, 500 task fixtures, exact 20/80 split, `N=2000` observations and nested sensitivity samples. Its report is `reports/t18_p1_generation.md`; replay every versioned and ignored raw artifact byte-for-byte with `python scripts/build_p1_t18.py --check`.

T19 freezes 300 deterministic full/partial/ambiguous semantic-story stimuli, adapter-only alias maps and a development-only blinded QA panel. Read `reports/t19_p1_semantic_stories.md` and replay all versioned plus ignored artifacts with `python scripts/build_p1_t19.py --check`.

T20 implements H2-Forced and H2-Selective as a global consistent-extension optimizer with auditable abstention. Its 150 valid cases, 30 invalid cases and 3,000 threshold-grid decisions replay with `python scripts/build_t20_h2_conformance.py --check`; see `reports/t20_h2_conformance.md`. Only T21 development execution is authorized next. P1 holdout remains sealed.

T21 Amendment v2 is complete and remains development-only. A separate 120-case semantic-direction suite passed 120/120, but the rerun on the same 20 development scenes still found no H2-Selective candidate meeting the frozen 0.95 orientation-precision gate. Standalone partial/ambiguous comparators and an Oracle-CPDAG diagnostic were evaluated only as diagnostics and did not enter threshold selection. T22 is not authorized. Replay with `python scripts/run_t21_v2_semantic_conformance.py --candidate configs/t21_v2_openai_full.yaml --check`, `python scripts/run_p1_t21.py --config configs/t21_v2_p1_development.yaml --check`, and `python scripts/run_t21_v2_comparators.py --check`; see `reports/t21_v2_amendment.md`.

T21 Amendment v3-A has now frozen the successor P1-v2 Edge-Selective protocol without implementing it. The method may orient only BOSS-undirected edges, uses exact credible-extension consensus plus deterministic Meek closure, and must pass a new 20-scene validation cohort at 100% graph validity, at least 95% end-to-end precision, at least 20 answered edges and at least 20% coverage. The existing 80 holdout scenes remain unchanged and unopened. Replay the design freeze with `python scripts/freeze_t21_v3a_edge_selective_protocol.py --check`; see `reports/t21_v3a_edge_selective_protocol.md`. Only offline T21 v3-B implementation and synthetic conformance are authorized next.

T21 Amendment v3-B is complete. It implements the Edge-Selective decision/partial-graph contracts, exact production and independently structured reference solvers, deterministic Meek R1–R4 closure, and per-edge provenance. The 180-case synthetic suite produced 3,600/3,600 registered-grid production/reference agreements, six joint-conflict stress-probe agreements and rejected 40/40 invalid fixtures, entirely offline. Replay with `python scripts/build_t21_v3b_edge_selective_conformance.py --check`; see `reports/t21_v3b_edge_selective_conformance.md`. Only offline T21 v3-C generation and freeze of the new 20-scene validation cohort is authorized next; live model calls and the 80-scene holdout remain sealed.

T21 Amendment v3-C is complete. It generated and froze exactly 20 new validation-only SCMs (`P1V000–P1V019`, `scene_110000–scene_110019`) under seed 21301, with balanced node counts, motifs, noise families and query strata. Each scene has N=2000 observations, five tasks and full/partial/ambiguous deterministic story stimuli. Task solvers agreed 100/100 and byte replay passed. No API, SCD, Hybrid or reasoner ran, and no existing development/holdout scene artifact was accessed. Replay with `python scripts/build_t21_v3c_validation.py --check`; see `reports/t21_v3c_validation_generation.md`. T21 v3-D semantic calls and the frozen twenty-candidate validation gate are authorized next; the final 80-scene holdout remains sealed.

T21 Amendment v3-D is complete and the validation gate failed. BOSS ran on 20/20 validation scenes and GPT-5.4 Nano produced 60/60 semantic-preference artifacts in 60 attempts with no retry. All 20 frozen Edge-Selective candidates were graph-valid, but none met the joint safety/usefulness gate. The best precision-first result was 83/97 correct directions (`0.8557` precision) at `0.4554` coverage, including 13 oriented false adjacencies—well below the required `0.95` precision. No threshold or selected graph was frozen; the final holdout remains sealed. Replay with `python scripts/run_t21_v3d_validation.py --check`; see `reports/t21_v3d_validation.md`. Only T21 v3-E terminal stop/freeze decision is authorized next.

T21 Amendment v3-E is complete. It records the failed gate as a terminal negative result, hash-pins 70 versioned T21 v2/v3 artifacts, forbids threshold selection, retuning on the same validation cohort, T22 and final-holdout execution, and confirms zero API calls during closure. The only authorized successor action is design-only work for P1-v3 Evidence-Selective Hybrid. Its user-frozen starting choices are GPT-5.4 Nano, whole-graph semantic calls and Bootstrap-BOSS as the primary statistical method; the multi-algorithm ensemble is deferred. Replay with `python scripts/finalize_t21_v3e.py --check`; see `reports/t21_v3e_terminal_decision.md`.

The P1-v3 Evidence-Selective Hybrid protocol is now frozen before implementation. It registers 200 size-2,000 Bootstrap-BOSS resamples per scene, a 5×3 adjacency/direction stability grid, statistical veto, six balanced whole-graph semantic prompts, empirical reliability rather than self-reported LLM probability, and Learn-then-Test risk control at `α=0.05`, `δ=0.05`, minimum coverage `0.20`. The ensemble is deferred. This freeze ran zero bootstraps, generated zero scenes, made zero API calls and retained the final-holdout seal. Replay with `python scripts/freeze_p1_evidence_selective_protocol.py --check`; see `reports/p1_evidence_selective_protocol.md`. Only offline Bootstrap-BOSS implementation and synthetic conformance are authorized next.

The Bootstrap-BOSS aggregation layer is now implemented and conformant offline. Deterministic size-N index generation, independent resample standardization, strict 200-CPDAG aggregation, four-state edge evidence and all 15 stability parents were tested on 60 synthetic cases. Production/reference aggregation agreed 60/60 and parent construction 900/900; 30/30 malformed inputs failed closed. No BOSS/Tetrad run or study table was used. Replay with `python scripts/build_p1_v3_bootstrap_boss_conformance.py --check`; see `reports/p1_v3_bootstrap_boss_conformance.md`. Only offline semantic-reliability/statistical-veto conformance is authorized next.

The P1-v3 semantic-reliability and statistical-veto layer is now implemented and conformant offline. It validates exact directional evidence quotes, normalizes six fixed whole-graph responses into five agreement classes, emits empirical-reliability records that cannot self-certify, and applies the frozen statistical-veto table. Production/reference classification agreed on 180/180 synthetic edge records, accepted 810 exact directional quotes plus 270 valid null-evidence abstentions, reproduced nine reliability groups and 36/36 veto decisions, and rejected 48/48 malformed responses. No model/API call, BOSS run, study data, cohort generation or holdout access occurred. Replay with `python scripts/build_p1_v3_semantic_veto_conformance.py --check`; see `reports/p1_v3_semantic_veto_conformance.md`. Only prospective power and cohort design is authorized next; study execution remains blocked.

The P1-v3 prospective power and cohort design is now frozen. Scene-level bounded losses and familywise Hoeffding–Bentkus tests avoid treating edges within one SCM as independent. The successor plan contains 40 method-development, 400 semantic-calibration and 400 one-time threshold-validation scenes, all disjoint by namespace and seed. At the registered minima, prospective power is 0.849 for semantic calibration and 0.872 for threshold validation when true error is 1%; these are design assumptions, not findings. No scenes or IDs were materialized, and no BOSS/API/study/holdout execution occurred. Replay with `python scripts/design_p1_v3_power_cohorts.py --check`; see `reports/p1_v3_power_cohort_design.md`. Only offline generator/split implementation and synthetic conformance are authorized next.

The P1-v3 successor generator and split allocator are now conformant offline. Reserved study namespaces remain hard-blocked; conformance used only 24 `SYN*` blueprints and generated no observation rows. Exact allocation margins passed 12/12 checks, deterministic generation replayed 24/24, seed perturbation changed 3/3 role fixtures, task solvers agreed 120/120 and 30/30 malformed allocation/range fixtures failed closed. Replay with `python scripts/build_p1_v3_successor_generator_conformance.py --check`; see `reports/p1_v3_successor_generator_conformance.md`. Only offline runtime/cost-pilot design is authorized next; cohort materialization, Bootstrap-BOSS and semantic calls remain forbidden.

The P1-v3 runtime/cost pilot is now designed and hash-frozen without being run. A future synthetic-only pilot would measure 9 generator scenes, 270 measured Bootstrap-BOSS fits after 3 excluded warm-ups, and 108 whole-graph semantic calls, then project median/p95/leave-one-scene-out runtime, token cost and storage to the registered 840-scene envelope. Engineering gates, a USD 1.50 pilot cap and scientific non-use boundaries are preregistered. Current provider pricing is intentionally deferred to a hash-pinned preflight. Replay with `python scripts/freeze_p1_v3_runtime_cost_pilot_design.py --check`; see `reports/p1_v3_runtime_cost_pilot_design.md`. No pilot ID/data, BOSS fit or API call exists; only an offline executable-preflight freeze is authorized next.

The P1-v3 runtime/cost preflight is now frozen offline. It pins nine exact `SYNPILOT` identities/blueprint hashes, six semantic timing-sample IDs, runner/dependency hashes, CPython/JVM/Tetrad versions, CPU/memory/disk capture, API-key presence only, a conservative accounting ceiling and a dedicated USD 1.50 pilot budget. Java is not on PATH, so the pinned JVM DLL is mandatory. Official current Nano pricing and the platform balance were not verifiable offline and remain explicit execution blockers. Replay with `python scripts/freeze_p1_v3_runtime_cost_pilot_preflight.py --check`; see `reports/p1_v3_runtime_cost_pilot_preflight.md`. Observations, stories, BOSS runs and API calls remain zero; a separate authorization checkpoint is required before any live pilot.

The P1-v3 execution-authorization checkpoint is frozen as a DENY decision. OpenAI's official Standard rates for GPT-5.4 Nano are pinned at USD 0.20/M input, 0.02/M cached input and 1.25/M output, and the snapshot remains `gpt-5.4-nano-2026-03-17`. A read-only organization-cost request with the project key returned 403 because that endpoint requires an Admin key; no model call or token was consumed. The budget-guarded live semantic adapter is hash-pinned, but current balance remains unknown, so pilot execution is still forbidden. Replay with `python scripts/freeze_p1_v3_runtime_cost_pilot_execution_checkpoint.py --check`; see `reports/p1_v3_runtime_cost_pilot_execution_checkpoint.md`.

The user-attested balance amendment now records USD 5.52 current spend against a USD 15.00 project limit, leaving USD 9.48 headroom—6.32 times the USD 1.50 pilot cap. The technical budget gate passes, but the platform hard limit is off, so the internal budget controller is mandatory and spend must be rechecked after 24 hours or after the expected 2026-09-30 reset. This attestation does not authorize execution. Replay with `python scripts/freeze_p1_v3_runtime_cost_pilot_balance_attestation.py --check`; see `reports/p1_v3_runtime_cost_pilot_balance_attestation.md`.

The final pilot GO/NO-GO is frozen as `GO_READY`: all blocking gates passed at freeze time and the exact 9-scene/270-fit/108-call pilot is eligible to receive a separate run order. This checkpoint does not itself authorize or start execution; the live authorization remains false, all workload counts remain zero, and 840-scene generation remains forbidden. The spend attestation must be refreshed after 24 hours or reset. Replay with `python scripts/freeze_p1_v3_runtime_cost_pilot_final_go_no_go.py --check`; see `reports/p1_v3_runtime_cost_pilot_final_go_no_go.md`.

The frozen A1/B/C successor comparison is now implemented and conformant on synthetic inputs only. A1 preserves historical H2 thresholds; A1–B shares a Single-BOSS parent to isolate the semantic-pipeline change; B–C reuses one union-edge semantic cache to isolate the Single-BOSS versus Bootstrap-BOSS parent change. Production/reference solvers agreed on 30 A1, 30 B and 420 valid C branches, all 450 coverage checks passed and 36/36 malformed contracts failed closed. Replay with `python scripts/build_p1_v3_A1_B_C_conformance.py --check`; see `reports/p1_v3_A1_B_C_conformance.md`. No cohort, observation, BOSS/Bootstrap fit, API call or holdout access occurred.

The successor exact split is now frozen at the identity-plan level: 40 development, 400 semantic-calibration and 400 threshold-validation IDs with exact marginal assignments, unique story-instance IDs and deterministic component seeds. The manifest contains 840 plans but zero materialized scenes, graphs, observations or stories; the generation entry point remains fail-closed. All 12 marginal checks, 12 independent-reference allocation checks, 840 deterministic replays and 40/40 invalid fixtures passed. Replay with `python scripts/freeze_p1_v3_successor_exact_split.py --check`; see `reports/p1_v3_successor_exact_split.md`. BOSS/Bootstrap, semantic API and final holdout remain unauthorized.

The comparison-specific runtime/cost pilot checkpoint is registered and fail-closed. It pins nine `CMPILOT` identity plans outside all scientific cohorts, 270 measured pilot Bootstrap-BOSS fits, 180 semantic logical calls, a 200-attempt ceiling, official GPT-5.4 Nano Standard rates, and observed-usage cost projections. The inherited spend attestation is stale and no live comparison runner/preflight is frozen, so execution remains ineligible. Replay with `python scripts/freeze_p1_v3_comparison_runtime_cost_pilot_checkpoint.py --check`; see `reports/p1_v3_comparison_runtime_cost_pilot_checkpoint.md`. No scene materialization, BOSS/Bootstrap execution, API call or holdout access occurred.

The comparison-specific live runner and offline preflight are now hash-frozen. The refreshed project attestation records USD 5.68 spend / USD 15.00 limit, while the runner enforces 45k TPM, 15 RPM, 180 logical calls and 200 provider attempts. An execution-guard test fails before side effects because no live authorization artifact exists. Replay with `python scripts/freeze_p1_v3_comparison_runtime_cost_pilot_live_preflight.py --check`; see `reports/p1_v3_comparison_runtime_cost_pilot_live_preflight.md`. Status is `READY_FOR_SEPARATE_FINAL_GO_NO_GO_NOT_AUTHORIZED`.

The separate comparison-pilot final GO/NO-GO is frozen as `GO_READY_NOT_AUTHORIZED`. All preflight, hash, environment, model-allowlist, attestation-freshness and budget-headroom gates passed at the registered decision time. This checkpoint creates no live authorization and performs no scene generation, BOSS/Bootstrap execution, API call or holdout access. Replay with `python scripts/freeze_p1_v3_comparison_runtime_cost_pilot_final_go_no_go.py --check`.

The comparison engineering pilot now has a separate expiry-guarded live authorization, but execution has not started. It authorizes only 9 pilot scenes, 9 Single-BOSS fits, 270 pilot Bootstrap fits and up to 180 semantic calls/200 attempts; the 840-scene successor cohort, existing 80-scene holdout and scientific threshold selection remain forbidden. A separate execution order must use `scripts/execute_p1_v3_comparison_runtime_cost_pilot_authorized.py` before the authorization expires.

The comparison engineering pilot is complete: 9 Single-BOSS fits, 270 pilot Bootstrap fits and 180/180 semantic calls with no retry/provider error. It used 122,927 input and 42,920 output tokens for USD 0.0782354. Strict response validity was 80/180, while pair-level validity was 684/957; invalid judgments remain in denominators and are not direction evidence. This does not authorize scientific scale-up. Replay the offline finalization with `python scripts/finalize_p1_v3_comparison_runtime_cost_pilot_execution.py --check`.

The pair-level successor protocol is now frozen offline. It fixes three model statuses, pair-local validator outcomes, 6/6–5/6–≤4/6 completeness, COMPLETE-only agreement, Hybrid abstention/provenance and all registered denominators. GPT-5.4 Nano and whole-graph six-prompt calls remain fixed; evidence packets are forbidden. The existing 180 responses/957 pairs are development diagnostics only and were not rescored. Replay with `python scripts/freeze_p1_v3_pair_level_successor_protocol.py --check`.

- Pair-level successor: validator v4 + independent reference + synthetic conformance đã PASS offline; chưa re-score 180 pilot responses và chưa cấp quyền live execution.
- Offline re-score checkpoint: đã cấp eligibility có điều kiện cho cache 180 responses; 864/957 pairs áp dụng validator v4, còn 93 A1 pairs giữ nhãn legacy và không được coercion. Execution chưa chạy.
- Pair-level v4 offline re-score hoàn tất: `957` records; production/reference khớp `864/864`; v4-valid `652/864`, còn `93` A1 legacy records nằm ngoài denominator. Chưa aggregate votes hoặc dùng Oracle.
- Six-vote diagnostic aggregation checkpoint đã được cấp eligibility cho đúng `144` nhóm P1–P6 (`117` B/C, `27` non-edge); aggregation vẫn chưa chạy và Oracle/direction publication vẫn bị khóa.
- Six-vote diagnostic aggregation hoàn tất: `93/144` COMPLETE; complete-only gồm `20` VERY_HIGH và `73` UNCERTAIN. B/C candidate coverage `18/117`; non-edge candidate rate `2/27`. Chưa dùng Oracle hoặc áp dụng direction.
- Controlled S0/S1 diagnostic hoàn tất trên đúng 108 S1 calls: thêm full Single-BOSS CPDAG context làm pair validity giảm `69,89% → 65,77%` và semantic-candidate coverage giảm `11,83% → 7,53%`. Successor v2 tái sinh byte-for-byte; predecessor v1 bị vô hiệu hóa vì pair-order drift. Chưa dùng Oracle hoặc công bố direction; xem `reports/p1_v3_story_only_vs_cpdag_v2_review.md`.
- S2a compact pair-context hoàn tất `108/108` calls: validity `67,20%`, COMPLETE `46/93`, candidates `7/93`; input tokens giảm `29,71%` và invalid quote giảm `66→33` so S1, nhưng candidate coverage không tăng. S1–S2a là controlled comparison; S0 chỉ descriptive vì cached S0 calls từng nhìn thấy union 117 groups trước khi lọc 93 Single-BOSS groups. Xem `reports/p1_v3_compact_pair_context_review.md`.
- S0-exact đã đóng comparability gap bằng `108/108` story-only calls trên đúng 93 Single-BOSS groups: validity `70,97%`, COMPLETE `56/93`, candidates `10/93`, dẫn S1 full-CPDAG và S2a compact-context trên cùng workload. Chưa dùng Oracle/direction accuracy; kết quả chỉ ra graph context không cải thiện current whole-scene Nano pipeline. Xem `reports/p1_v3_story_only_exact_review.md`.
- S2b batch-3 hoàn tất `216/216` calls trên cùng 93 groups: validity `73,84%`, COMPLETE `57/93`, candidates `13/93`, cải thiện false no-evidence mà vẫn giữ ambiguous abstention. Trade-off là input tokens tăng `84,21%` và cost tăng `34,92%` so S0-exact. Chưa dùng Oracle nên chưa có direction accuracy; xem `reports/p1_v3_story_only_batch3_review.md`.
- Sentence-ID shared-union diagnostic hoàn tất `108/108` calls trên 6 pilot scenes (`702` pair votes, `117` groups). Balanced aggregation tạo `23/117` automatic candidates, đúng `23/23`, với coverage full/partial/ambiguous lần lượt `35,90% / 23,08% / 0%`; nhưng diagnostic lower bound `89,47%` và coverage `19,66%` vẫn chưa đạt target đã khóa. Đây chưa phải B/C end-to-end hay validation độc lập; xem `reports/p1_v3_sentence_id_union_diagnostic.md`.

- Semantic matrix checkpoint đã đóng băng byte-for-byte bốn cells `Nano/Mini × none/medium`. Mini-medium là primary semantic candidate; Nano-medium là cost-sensitive comparator. Prompt, schema, validators, six-vote rules, raw caches, incidents và usage đều được pin; sáu pilot scenes không còn được dùng để tuning. Replay: `python scripts/freeze_p1_v3_semantic_matrix_pilot_checkpoint.py --check`.
- Independent-confirmation protocol đã khóa offline 20 fresh identities `P1IC000–P1IC019`, 180 component seeds và 60 exact stories. Oracle chỉ tồn tại dưới dạng hash commitment trong versioned artifacts và scoring bị embargo cho tới khi responses được đóng băng. Chưa materialize observation, chạy BOSS/Bootstrap, gọi API hay mở holdout. Replay: `python scripts/freeze_p1_v3_mini_medium_independent_confirmation_protocol.py --check`.
- Independent-confirmation statistical-parent preflight đã hoàn tất offline: 20 observations N=2.000, 20 Single-BOSS fits, 4.000 Bootstrap-BOSS fits, 200/300 valid completed-PDAG candidates, 119 Oracle-blind pair groups và 360 exact semantic inputs/model. API calls và Oracle scoring đều bằng 0; live execution vẫn khóa. Replay: `python scripts/freeze_p1_v3_mini_medium_independent_confirmation_statistical_parent_preflight.py --check`.
- Semantic live-authorization checkpoint ban đầu vẫn được giữ ở trạng thái DENY. Amendment kế nhiệm đã hash-freeze attestation `$5.87/$18.00` hard limit và cấp quyền đúng 12 Mini-medium smoke calls, tối đa 16 attempts; execution vẫn cần lệnh riêng. 348 calls còn lại, Nano comparator, Oracle và holdout chưa được phép. Replay: `python scripts/freeze_p1_v3_mini_medium_independent_confirmation_fresh_spend_attestation.py --check` rồi `python scripts/freeze_p1_v3_mini_medium_independent_confirmation_smoke_live_authorization.py --check`.
- Independent-confirmation smoke đã đạt: 12/12 calls qua 12 attempts, 12/12 structured parse, 62/63 valid pairs và 63/63 production/reference agreements. Chi phí `$0.037656`, không truncation; một invalid evidence-ID pair được abstain. Đây là engineering smoke, không dùng Oracle. 348 calls còn lại vẫn khóa. Replay offline: `python scripts/finalize_p1_v3_mini_medium_independent_confirmation_smoke_execution.py --check`.
- Post-smoke GO/NO-GO là `GO_READY_NOT_AUTHORIZED`: tất cả smoke gates đạt và conservative remaining-cost projection `$1.370946` nằm dưới internal cap còn lại `$1.962344`. Đây chưa phải live permission; 348 calls cần checkpoint authorization riêng, còn Oracle/threshold/holdout tiếp tục khóa. Replay: `python scripts/freeze_p1_v3_mini_medium_independent_confirmation_smoke_review_go_no_go.py --check`.
- Full-348 authorization đã pin exact `360−12=348` call IDs, attempt ceiling 464, transport retry/resume/cache guards và cumulative `$2.00` stop. Trạng thái là `ELIGIBLE_WAITING_FOR_FULL_348_EXECUTION_ORDER`; checkpoint gọi 0 API và authorization hết hạn cùng spend attestation. Replay: `python scripts/freeze_p1_v3_mini_medium_independent_confirmation_full_348_live_authorization.py --check`.
- Full-348 execution đã hoàn tất và đóng băng toàn bộ 360 responses: 348 calls mới cộng 12 smoke cache, đúng 360 provider attempts, không retry/error/truncation. Pair validity là `2.004/2.142 = 93,56%`; six-vote tạo `153/357 = 42,86%` automatic candidates (Full `83,19%`, Partial `45,38%`, Ambiguous `0%`). Tổng accounted cost `$1,3779135`. Đây chỉ là response-quality/coverage freeze; Oracle accuracy, threshold selection và holdout vẫn chưa được mở. Replay offline: `python scripts/finalize_p1_v3_mini_medium_independent_confirmation_full_348_execution.py --check`.
- Response-freeze review đã PASS và cấp quyền cho một bước Oracle-scoring riêng trên đúng 153 frozen automatic candidates. Checkpoint không mở Oracle, không tính precision, không chọn threshold và không gọi API; Oracle seal vẫn nguyên vẹn. Runner mặc định chỉ preflight, còn thực thi cần lệnh riêng. Replay: `python scripts/freeze_p1_v3_mini_medium_independent_confirmation_oracle_scoring_authorization.py --check`.
- Authorized Oracle scoring đã hoàn tất: xác minh 20/20 commitments và chấm đúng 153 frozen automatic candidates. Kết quả `153/153 = 100%` selective precision, one-sided 95% Wilson lower `98,26%`, coverage `153/357 = 42,86%`; Full `99/99`, Partial `54/54`, Ambiguous công bố 0 direction. Tất cả gate đăng ký đều đạt. Đây không phải whole-graph accuracy hay bằng chứng khái quát hóa ngoài synthetic stories. Replay: `python scripts/finalize_p1_v3_mini_medium_independent_confirmation_oracle_scoring_execution.py --check`.
- Result-review GO/NO-GO là `GO_SUCCESSOR_PROTOCOL_AMENDMENT_ONLY_NOT_EXECUTION`: semantic component được xác nhận, nhưng A0/A1/B/C successor protocol cũ vẫn pin Nano và contract cũ. Exact 40/400/400 identity split được giữ lại nhưng chưa materialize. Cần amend/re-freeze sang Mini-medium sentence-ID contract và dự toán lại chi phí trước khi có thể xin quyền chạy 40 development scenes; calibration, validation và holdout vẫn khóa. Replay: `python scripts/freeze_p1_v3_mini_medium_independent_confirmation_result_review_go_no_go.py --check`.
- Successor amendment đã được đóng băng offline: A0 là historical baseline bất biến; A1 dùng Mini-medium nhưng giữ legacy probability contract; B/C dùng chung Mini-medium sentence-ID six-vote contract và chỉ khác statistical parent. Gate certified-auto vẫn là precision lower bound `95%`; split 40/400/400 chưa materialize và mọi live count bằng 0. Replay: `python scripts/freeze_p1_v3_mini_medium_successor_protocol_amendment.py --check`.
- Sequential power amendment đã bác bỏ maxima `240/280` vì power chỉ `16,39%/32,90%`. Không hạ gate, extension nhỏ nhất đạt target là calibration `440` (joint power `82,78%`) và validation `480` (power `86,55%`); observed-like expected envelope khoảng 411 scenes nhờ stopping sớm. Status `PASS_WITH_REVISED_MAXIMA`; chưa tạo identity plan hoặc chạy live. Replay: `python scripts/design_p1_v3_successor_sequential_power_amendment.py --check`.
- Successor sequential protocol đã được re-freeze với maxima `30/440/480`, six-candidate grid, registered success/futility looks, hai Full/Partial policies và High/Ambiguous/non-edge/A1 guards. Status `PASS_OFFLINE_PROTOCOL_REFREEZE`; không có live side effect và chỉ exact sequential identity-plan freeze offline được phép tiếp theo. Replay: `python scripts/freeze_p1_v3_mini_medium_successor_sequential_protocol.py --check`.
- Successor exact identity plan đã khóa `950` IDs/seeds và batch membership cho `30/440/480`, cùng A1/Ambiguous/non-edge subsets tại mọi registered look. Status `PASS_OFFLINE_EXACT_IDENTITY_FREEZE`; chưa có SCM/data/BOSS/API/Oracle/holdout access. Replay: `python scripts/freeze_p1_v3_successor_sequential_exact_identity_plan.py --check`.
- Successor generator/sequential-split conformance đã PASS trên 24 synthetic-only fixtures: replay `24/24`, task-solvers `120/120`, malformed fixtures `36/36` bị chặn. Không materialize study scene hoặc chạy live. Replay: `python scripts/build_p1_v3_successor_sequential_generator_split_conformance.py --check`.
- Successor runtime/cost preflight dự báo development `630 calls/$2,41`, expected sequential `7.969/$30,50`, worst case `14.430/$55,23` trước reserve. Status `PASS_OFFLINE_PREFLIGHT`; không cấp quyền live và yêu cầu fresh budget checkpoint theo từng phase/look. Replay: `python scripts/build_p1_v3_successor_runtime_cost_budget_preflight.py --check`.
- Successor method-development preflight freeze đã khóa offline đúng `P1V3SD000–029`, linear non-Gaussian `N=2000`, 200 Bootstrap-BOSS repetitions/scene, 6 threshold candidates, GPT-5.4 Nano và envelope `630` calls/`6.000` fits. A1 và Full/Partial được bật; Ambiguous/non-edge không có trong identity plan development. Không sinh study scene, chạy BOSS hay gọi API. Replay: `python scripts/freeze_p1_v3_successor_method_development_preflight.py --check`.
