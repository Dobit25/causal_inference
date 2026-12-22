# Coding Log

## T00 — Bootstrap
- Status: Complete
- Started: 2026-08-27
- Finished: 2026-08-27
- Commit: Not committed
- Config: `configs/pilot.yaml`
- Files changed: `.gitignore`, `pyproject.toml`, `configs/pilot.yaml`, `src/fourgraph/`, `tests/test_bootstrap.py`, `codinglog.md`
- Summary: Created the minimal Python package, CLI, YAML config loader, deterministic seed utility, and tests.
- Tests: `conda run -n cau pytest` — 4 passed
- Results: Package imports as version 0.1.0; `fourgraph --help` and config validation succeed in `cau`.
- Risks: Causal-discovery and model dependencies intentionally deferred until the T01 artifact audit.
- Next: T01 — audit the official NoisyCausal artifact and record `scd_ready`.

## T01 — NoisyCausal artifact audit
- Status: Complete
- Started: 2026-08-27
- Finished: 2026-08-27
- Commit: Not committed
- Config: Not applicable; read-only artifact audit
- Files changed: `.gitignore`, `data/MANIFEST.json`, `docs/data_audit.md`, `codinglog.md`
- Summary: Audited ACL, arXiv, OpenReview, author GitHub, GitHub repository search, Hugging Face, and Zenodo; inspected and hashed all downloaded first-party publication artifacts and the arXiv source archive.
- Tests: Manifest JSON valid; 3/3 cached artifacts match recorded SHA-256 and byte size; `conda run -n cau pytest` — 4 passed; `git diff --check` clean; raw cache confirmed ignored by Git.
- Results: `scd_ready: false`; no public dataset records, complete per-system SCM/CPDs, executable sampler, or repeated same-SCM observational samples were verified.
- Risks: The benchmark may exist privately or under an unindexed future release. Paper descriptions cannot substitute for a downloadable, licensed, versioned data artifact.
- Next: Request the official records/generator from the authors, then re-run T01; otherwise define a separately named regenerated study or select a resampleable benchmark.

## T02 — CausalDS design freeze and release audit
- Status: Complete
- Started: 2026-08-30
- Finished: 2026-08-30
- Commit: Not committed
- Config: `configs/p0_released.yaml`, `configs/p1_fresh.yaml`
- Files changed: `.gitignore`, `README.md`, `CausalDS.md`, `00_CONTEXT.md`–`06_PILOT_CONFIG_SPEC.md`, `configs/`, `data/MANIFEST.json`, `data/manifests/`, `docs/data_audit.md`, `reports/causalds_release_audit.md`, `scripts/audit_causalds_release.py`, `tests/test_bootstrap.py`, `codinglog.md`
- Summary: Froze the released-P0 to fresh-homogeneous-P1 design; pinned the official CausalDS GitHub/Hugging Face/paper revisions; separated graph-builder and reasoner evidence; specified raw CPDAG reasoning, deterministic projected-DAG sensitivity, skeleton-preserving Hybrid H1, the five-task panel, scene-clustered analysis, and phase-scoped co-equal outcomes.
- Tests: Official source archive and public/grading catalogs hashed; reproducible audit script verified 100 scenes, 2,589 tasks, 1,223 Rung-2 tasks, 48 clean scenes, and the nested P0 cohorts (33 graph, 27 primary, 6 supplementary); manifest JSON and both YAML configs valid; `conda run -n cau python -m pytest` — 6 passed.
- Results: `p0_artifact_ready: true`; all 33 graph scenes contain 16,000 public observational rows and 3–7 graph nodes. The 27 primary scenes contain all five frozen tasks; the other 6 are supplementary exploratory cases. GitHub commit `c74671d0a0924efc5bb021fc8966f856d5b80a4f` and Hugging Face revision `2880dfa710d08e076055cb0248ef0c534a93b0fa` are frozen.
- Risks: Released P0 remains heterogeneous, so the exact CPDAG-producing SCD method must be selected only after T04. Conservative CPDAG scoring and deterministic consistent extension still require implementation and formal tests.
- Next: T03 — build the complete scene inventory and provisional nested 8/25, 7/20, and 1/5 stratification; T04 freezes exact IDs/task manifests after integrity checks.

### T02 amendment — Nested P0 cohorts

- Date: 2026-08-30
- Status: Complete
- Scope: Replaced the former single 27-scene P0 view with a nested graph cohort (33), primary downstream cohort (27 x 5 tasks), and supplementary exploratory cohort (6). Recorded provisional splits 8/25, 7/20, and 1/5 with one consistent split role per scene.
- Files changed: `README.md`, `CausalDS.md`, `00_CONTEXT.md`–`06_PILOT_CONFIG_SPEC.md`, `configs/p0_released.yaml`, `data/manifests/causalds.json`, `reports/causalds_release_audit.md`, `scripts/audit_causalds_release.py`, `tests/test_bootstrap.py`, `codinglog.md`.
- Validation: The pinned-source audit reproduced the exact 33 = 27 + 6 partition and all scene IDs; JSON/YAML invariants and package tests pass; `git diff --check` reports no whitespace errors.
- P1: Unchanged.

## T03 — Scene inventory and provisional nested split

- Status: Complete
- Started: 2026-08-30
- Finished: 2026-08-30
- Commit: Not committed
- Config: `configs/p0_released.yaml`
- Files changed: `README.md`, `CausalDS.md`, `05_CODING_AGENT_PLAN.md`, `06_PILOT_CONFIG_SPEC.md`, `configs/p0_released.yaml`, `data/MANIFEST.json`, `data/manifests/causalds.json`, `data/manifests/causalds_scene_inventory.jsonl`, `data/manifests/p0_provisional_split.json`, `reports/t03_scene_inventory_split.md`, `scripts/build_causalds_t03.py`, `src/fourgraph/causalds_inventory.py`, `tests/test_causalds_t03.py`, `codinglog.md`.
- Summary: Built a metadata inventory for all 100 pinned CausalDS scenes, reproduced the nested 33 graph / 27 primary / 6 supplementary eligibility sets, and generated a seeded deterministic provisional split. Stratification balances graph size, density, conceptual data types, structural labels, and broad special-mechanism prevalence without using task answers.
- Tests: `scripts/build_causalds_t03.py --check` reproduces both artifacts byte-for-byte; SHA-256 and byte-size checks pass; `conda run -n cau python -m pytest` — 11 passed; nesting, coverage, one-role, and balance invariants pass.
- Results: Provisional graph dev IDs are `scene_000098`, `scene_000172`, `scene_000402`, `scene_000415`, `scene_000511`, `scene_000719`, `scene_000792`, and `scene_000814`. Primary dev excludes supplementary `scene_000402`. Maximum numeric absolute standardized mean difference is 0.079 for graph and 0.029 for primary; selected loss 0.329 is below the seeded-start median 2.683.
- Risks: T03 verifies released metadata and file presence, not parquet values, empirical missingness/dtypes, or row-level mappings. A one-scene supplementary development subset cannot represent every supplementary motif; supplementary downstream results remain exploratory. All IDs remain provisional.
- Next: T04 — audit parquet/schema integrity and grading isolation for all 33 graph scenes, then freeze exact nested IDs and primary/supplementary task manifests if every gate passes.

## T04 — Data integrity and final cohort freeze

- Status: Complete
- Started: 2026-08-30
- Finished: 2026-08-30
- Commit: Not committed
- Config: `configs/p0_released.yaml`
- Environment: Added PyArrow 23.0.1 to conda environment `cau` and declared `pyarrow>=15,<24` in `pyproject.toml`.
- Files changed: `README.md`, `CausalDS.md`, `00_CONTEXT.md`, `02_DATA_PROTOCOL.md`, `03_EXPERIMENT_PLAN.md`, `05_CODING_AGENT_PLAN.md`, `06_PILOT_CONFIG_SPEC.md`, `pyproject.toml`, `configs/p0_released.yaml`, `data/MANIFEST.json`, `data/manifests/causalds.json`, `data/manifests/p0_data_integrity.json`, `data/manifests/p0_primary_task_manifest.jsonl`, `data/manifests/p0_supplementary_task_manifest.jsonl`, `data/manifests/p0_frozen_split.json`, `reports/t03_scene_inventory_split.md`, `reports/t04_data_integrity.md`, `scripts/audit_causalds_t04.py`, `src/fourgraph/causalds_access.py`, `src/fourgraph/causalds_integrity.py`, `src/fourgraph/causalds_inventory.py`, `tests/test_causalds_t03.py`, `tests/test_causalds_t04.py`, `codinglog.md`.
- Summary: Read actual public observational and test-feature parquet values for all 33 graph scenes; verified schema, dtype, support, missingness, constants, mappings, DAGs, tasks, and public/grading separation; generated separate primary/supplementary task manifests and froze the unchanged T03 nested split.
- Tests: `scripts/audit_causalds_t04.py --check` reproduces four artifacts byte-for-byte; JSON/YAML and recorded SHA-256/size checks pass; `conda run -n cau python -m pytest` — 16 passed; public/grading rejection paths and all integrity/nesting/task gates pass.
- Results: `integrity_ready: true`; 33/33 scenes passed. Across 528,000 observational rows and 120 columns there are zero null, NaN, infinite, constant, binary-support-mismatch, or duplicate-row findings. The primary manifest contains 135 records; the six-scene supplementary manifest contains 89 exploratory records. Exact graph 8/25, primary 7/20, and supplementary 1/5 memberships are frozen without exclusions or replacements.
- Risks: Physical parquet dtype is `float64` for all columns even though 34 columns are conceptually binary; later SCD adapters must use schema/mechanism type metadata rather than dtype alone. T04 does not establish that any P0 SCD assumptions hold and does not read grading test values.
- Next: T05 — evaluate candidate mixed-data/heterogeneous-mechanism discovery methods on frozen development scenes, select the CPDAG-producing P0 method, and freeze its assumptions/config plus deterministic DAG projection implementation.

## T05 — P0 SCD/CPDAG method and projection selection

- Status: Complete
- Started: 2026-08-30
- Finished: 2026-08-30
- Commit: Not committed
- Config: `configs/t05_scd_selection.yaml` (pre-oracle preregistration), `configs/t05_scd_frozen.yaml` (selected method)
- Environment: Retained Python 3.10.20 in conda `cau`; added OpenJDK 21.0.10, JPype 1.6.0, and NumPy 1.26.4. The adapter calls a pinned Tetrad Java jar directly and does not import the current Python wrapper.
- Files changed: `environment.yml`, `pyproject.toml`, `README.md`, `CausalDS.md`, `00_CONTEXT.md`, `01_SCIENCE_TECH_MAP.md`, `03_EXPERIMENT_PLAN.md`, `05_CODING_AGENT_PLAN.md`, `06_PILOT_CONFIG_SPEC.md`, `configs/p0_released.yaml`, `configs/t05_scd_selection.yaml`, `configs/t05_scd_frozen.yaml`, `data/MANIFEST.json`, `data/manifests/causalds.json`, `data/manifests/p0_scd_selection.json`, `data/manifests/t05_dev_graphs.jsonl`, `reports/causalds_release_audit.md`, `reports/t05_scd_method_selection.md`, `scripts/fetch_tetrad_t05.py`, `scripts/evaluate_causalds_t05.py`, `src/fourgraph/causalds_scd.py`, `src/fourgraph/partial_graph.py`, `tests/test_causalds_t05.py`, `tests/test_partial_graph.py`, `codinglog.md`.
- Summary: Audited official mixed/nonlinear discovery assumptions; preregistered 18 eligible/stress configurations before development oracle scoring; ran every configuration on the eight frozen graph-development scenes with an exact rerun; evaluated the three registered finalists over 240 fixed half-sample runs; implemented anonymous typed data loading, CPDAG metrics, exact small-DAG oracle CPDAG conversion, and deterministic Dor--Tarsi consistent extension.
- Tests: T05 `--check` verifies config/split/jar/graph hashes and exactly reruns the selected graph on 8/8 development scenes; all registered full runs returned valid consistent-extension CPDAG contracts and exact rerun matches; `conda run -n cau python -m pytest` — 24 passed; both P0/P1 configs validate; `git diff --check` is clean apart from line-ending notices.
- Results: `p0_scd_ready: true`; selected `BOSS + BasisFunctionBicScore` with `penalty_discount=1.0`, `truncation_limit=3`, and one deterministic data-order start. Macro skeleton F1 is 0.9594, macro CPDAG SHD 0.375, compelled direction precision/recall 1.0/1.0, half-sample skeleton Jaccard 0.9972, and endpoint agreement 0.9970. Holdout and downstream reasoner were not accessed.
- Risks: The official jar is a pinned `7.6.11-SNAPSHOT`; exact hash mitigates software drift but does not make it a stable release. Basis functions approximate rather than exactly match all logic-gate/neural/heterogeneous mechanisms. The selected raw CPDAG leaves 90% of estimated adjacencies unresolved, so primary reasoning must retain conservative CPDAG semantics. Eight development scenes make method-selection uncertainty non-negligible.
- Next: T06 — extend the minimal T05 partial-graph/projection utilities into the canonical cross-builder graph contract, serialization, hashes, and validators without reopening T05 method selection.

## T06 — Canonical graph contract

- Status: Complete
- Started: 2026-08-31
- Finished: 2026-08-31
- Commit: Not committed
- Config: `configs/graph_contract_v1.yaml`; shared interface referenced by `configs/p0_released.yaml` and `configs/p1_fresh.yaml`
- Files changed: `.gitattributes`, `README.md`, `CausalDS.md`, `00_CONTEXT.md`, `01_SCIENCE_TECH_MAP.md`, `02_DATA_PROTOCOL.md`, `03_EXPERIMENT_PLAN.md`, `04_METRICS_PROTOCOL.md`, `05_CODING_AGENT_PLAN.md`, `06_PILOT_CONFIG_SPEC.md`, `configs/graph_contract_v1.yaml`, `configs/p0_released.yaml`, `configs/p1_fresh.yaml`, `data/MANIFEST.json`, `data/manifests/causalds.json`, `data/manifests/graph_contract_v1.json`, `data/manifests/t06_variable_map_example.json`, `data/manifests/t06_graph_contract_examples.jsonl`, `docs/graph_contract.md`, `reports/causalds_release_audit.md`, `reports/t06_graph_contract.md`, `schemas/graph_contract_v1.schema.json`, `schemas/variable_map_v1.schema.json`, `schemas/reasoner_graph_v1.schema.json`, `scripts/build_graph_contract_t06.py`, `src/fourgraph/cli.py`, `src/fourgraph/graph_adapters.py`, `src/fourgraph/graph_contract.py`, `src/fourgraph/partial_graph.py`, `tests/test_bootstrap.py`, `tests/test_graph_adapters.py`, `tests/test_graph_contract.py`, `tests/test_graph_contract_t06_artifacts.py`, `codinglog.md`.
- Summary: Froze `fourgraph.graph.v1` and `fourgraph.variable_map.v1`; implemented deterministic canonical JSON, separate structure/full-artifact hashes, evidence-scoped provenance, exact DAG/CPDAG validation, cross-source adapters, projection/Hybrid parent relationship checks, and isolated reasoner/metrics views.
- Tests: `scripts/build_graph_contract_t06.py --check` reproduced the variable map, five graph examples, and manifest byte-for-byte; both P0/P1 configs and the variable-map CLI validated; `conda run -n cau python -m pytest` — 46 passed.
- Results: All LLM/SCD/Hybrid/Oracle examples share one node universe and artifact type. Identical projected/Hybrid structures share `graph_sha256` but differ in `artifact_sha256`, while their provenance-blind reasoner payloads match. All eight T05-selected development CPDAG records upgrade through the v1 adapter. Holdout data were not accessed and the four T05 freeze hashes remain unchanged.
- Risks: JSON Schema checks record shape only; callers must use the Python semantic and parent-child validators. Exact completed-PDAG validation is deliberately bounded to eight nodes, covering P0/P1 but requiring a versioned algorithm change for larger future graphs. Evidence hashes attest inputs but T07–T10 must still enforce loader-level access isolation.
- Next: T07 — implement the grading-only Oracle loader and prove non-oracle views cannot access ground-truth graph data.

## T07 — Grading-only Oracle loader

- Status: Complete
- Started: 2026-08-31
- Finished: 2026-08-31
- Commit: Not committed
- Config: `configs/t07_oracle_loader.yaml`; integrated into `configs/p0_released.yaml`
- Files changed: `README.md`, `CausalDS.md`, `00_CONTEXT.md`, `02_DATA_PROTOCOL.md`, `03_EXPERIMENT_PLAN.md`, `05_CODING_AGENT_PLAN.md`, `06_PILOT_CONFIG_SPEC.md`, `configs/p0_released.yaml`, `configs/t07_oracle_loader.yaml`, `data/MANIFEST.json`, `data/manifests/causalds.json`, `data/manifests/t07_oracle_loader_audit.json`, `docs/graph_contract.md`, `reports/causalds_release_audit.md`, `reports/t06_graph_contract.md`, `reports/t07_oracle_loader.md`, `scripts/audit_causalds_t07.py`, `scripts/evaluate_causalds_t05.py`, `src/fourgraph/causalds_access.py`, `src/fourgraph/causalds_integrity.py`, `src/fourgraph/causalds_oracle.py`, `src/fourgraph/causalds_scd.py`, `tests/test_causalds_t04.py`, `tests/test_causalds_t07.py`, `codinglog.md`.
- Summary: Added a typed, artifact-scoped grading capability; implemented public-schema-to-canonical mapping and a grading-only Oracle DAG loader that emits `fourgraph.graph.v1`; removed grading access from runtime SCD; moved the T05 development-scoring compatibility helper into the Oracle module; and added runtime, malformed-graph, provenance-blinding, and AST dependency-boundary tests.
- Tests: T07 `--check` reproduced its audit byte-for-byte on 8/8 frozen development scenes; T04 `--check` reproduced the 33-scene integrity/frozen artifacts; T05 `--check` reran and matched selected development graphs; P0, P1, and T07 configs validated; `conda run -n cau python -m pytest` — 59 passed; JSON validation and `git diff --check` passed apart from expected Windows line-ending notices.
- Results: `oracle_loader_ready: true`; all eight development Oracle graphs are valid canonical DAGs with 3–7 nodes and 2–7 edges. The versioned audit contains hashes/counts but no edge list or raw grading fields. Holdout, grading test values, graph images, task scoring, and the downstream reasoner were not accessed. All four T05 freeze hashes remain unchanged.
- Risks: Python access control is an enforceable project boundary, not an operating-system security sandbox; filesystem-capable code could bypass it, so typed capabilities, AST dependency tests, and review must remain mandatory. Parsing `ground_truth.json` necessarily reads its bytes, but the loader consumes and exposes only graph/mapping fields. Holdout integration remains intentionally untested until T14.
- Next: T08 — implement the public-story-only LLM graph builder and emit validated canonical DAG artifacts with raw model/audit logs.

## T08 — Public-story-only LLM graph builder

- Status: Complete — live development gate passed 8/8
- Started: 2026-08-31
- Finished: Not finished
- Commit: Not committed
- Config: `configs/t08_llm_graph_builder.yaml`; integrated into `configs/p0_released.yaml`
- Files changed: `.gitattributes`, `README.md`, `CausalDS.md`, `00_CONTEXT.md`, `01_SCIENCE_TECH_MAP.md`, `02_DATA_PROTOCOL.md`, `03_EXPERIMENT_PLAN.md`, `05_CODING_AGENT_PLAN.md`, `06_PILOT_CONFIG_SPEC.md`, `configs/p0_released.yaml`, `configs/t08_llm_graph_builder.yaml`, `data/MANIFEST.json`, `data/manifests/causalds.json`, `data/manifests/t08_llm_graph_builder_audit.json`, `data/manifests/t08_dev_graphs.jsonl`, `environment.yml`, `prompts/llm_graph_v1.md`, `pyproject.toml`, `reports/t08_llm_graph_builder.md`, `schemas/llm_graph_response_v1.schema.json`, `scripts/audit_causalds_t08.py`, `scripts/run_causalds_t08_live.py`, `src/fourgraph/causalds_public.py`, `src/fourgraph/causalds_oracle.py`, `src/fourgraph/llm_backend.py`, `src/fourgraph/llm_graph.py`, `src/fourgraph/openai_backend.py`, `tests/test_causalds_t08.py`, `codinglog.md`.
- Summary: Added a dedicated public-only CausalDS input view; froze a scene-level all-pairs prompt and strict response schema; implemented exact pair coverage, confidence, DAG, provider-identity, bounded validation retry, no-repair/no-fallback behavior, T06 canonical artifact creation, raw-call records, and hash-verified deterministic replay. Refactored the shared public variable-map loader out of the Oracle module so semantic construction has no grading dependency.
- Live process: Verified the user-scoped project key with a smoke request, then froze OpenAI Responses snapshot `gpt-5.4-nano-2026-03-17`, SDK `3.6.0`, strict JSON Schema, `reasoning_effort=none`, `temperature=0`, `service_tier=default`, `store=false`, and `OPENAI_API_KEY`. The first Structured Outputs request exposed a missing JSON-Schema `type` on the constant version field; the schema was corrected before any successful graph response. One-scene gate `scene_000098` passed, then the runner replayed it and called only the seven remaining development scenes.
- Tests: All 8 frozen graph-development public inputs validate from `story.md` plus `schema.json`; poison/AST tests prove observations, tasks, answers, SCD, Oracle, grading, and holdout paths do not enter the builder. Strict response parsing, pinned OpenAI request parameters, versioned raw prompt/provider payloads, exact-scene replay, retry exhaustion, metadata validation, and prompt drift are tested. The final T08 replay write and `--check` reproduce versioned artifacts byte-for-byte; full repository tests pass 78/78. T04 reproduces all 33 integrity records and frozen task/split artifacts, T05 selected-method check passes, and T06/T07 checks retain their frozen outputs.
- Results: `t08_complete: true`, `llm_graph_builder_ready: true`; 8/8 development DAGs valid, 8 API calls, 0 validation retries, 7,005 input + 2,564 output tokens, holdout 0/25. Raw prompts/responses remain ignored under `results/raw/`; the versioned audit stores hashes and non-secret metadata.
- Blocker: None for T08. Graph accuracy and downstream reasoning have intentionally not been evaluated here.
- Next: T09 — build the frozen development `G_SCD` graph artifacts. Reuse this exact semantic model/configuration later for T10 Hybrid orientation; do not run holdout before its planned gate.

## T09 — Development SCD graph builder

- Status: Complete
- Started: 2026-09-01
- Finished: 2026-09-01
- Commit: Not committed
- Config: `configs/t09_scd_graph_builder.yaml`
- Files changed: `README.md`, `CausalDS.md`, `01_SCIENCE_TECH_MAP.md`, `03_EXPERIMENT_PLAN.md`, `05_CODING_AGENT_PLAN.md`, `06_PILOT_CONFIG_SPEC.md`, `configs/p0_released.yaml`, `configs/t09_scd_graph_builder.yaml`, `data/MANIFEST.json`, `data/manifests/causalds.json`, `data/manifests/t09_dev_scd_cpdag.jsonl`, `data/manifests/t09_dev_scd_projected_dag.jsonl`, `data/manifests/t09_scd_graph_builder_audit.json`, `reports/causalds_release_audit.md`, `reports/t09_scd_graph_builder.md`, `scripts/build_causalds_t09.py`, `src/fourgraph/scd_graph.py`, `tests/test_causalds_t09.py`, `codinglog.md`.
- Summary: Kept T05 method selection closed; pinned the actual Python 3.10.21/Java 21.0.10/JPype 1.6.0/NumPy 1.26.4/PyArrow 23.0.1 runtime and the existing Tetrad JAR hash; built a public-data/schema-only SCD path; emitted canonical raw CPDAG artifacts with SCD edge audits and deterministic projected-DAG children with exact parent hashes and arbitrary-orientation traces.
- Process: The one-scene gate ran `scene_000098` twice and reproduced both graph views exactly. The full build then processed exactly the eight frozen graph-development scenes, wrote 8 CPDAGs and 8 projections, and a second full algorithm run reproduced all versioned outputs byte-for-byte. Runtime-only records remain ignored under `results/raw/t09_scd/`.
- Tests: T09 unit/artifact tests pass 12/12; the full repository passes 90/90. Tests prevent reopening the T05 candidate/parameters, validate both graph views and their parent relationship, enforce anonymous node universes and evidence boundaries, verify set hashes, and confirm exact equality with all eight T05-selected graphs. T04, T05, T06, T07, T08, and the full T09 `--check` all pass without holdout access.
- Results: `t09_complete: true`, `scd_graph_builder_ready: true`; raw CPDAG 8/8, projected DAG 8/8, holdout 0/25. The raw graphs contain 31 pooled adjacencies: 4 directed and 27 undirected (87.1% pooled unresolved; T05's 90% is the macro scene-average).
- Risks: The selected Tetrad build remains a hashed `7.6.11-SNAPSHOT`; released P0 mechanisms remain heterogeneous; most edge directions remain unidentified. Python 3.10.21 differs from the historical T05 selection record's 3.10.20 patch version, but the independent selected-method check and exact per-scene graph comparison remain unchanged.
- Next: T10 — Hybrid H1. Preserve every T09 raw CPDAG skeleton and compelled direction, use the T08-frozen semantic model only for unresolved orientations, and audit every arbitration without holdout access.

## T10 — Hybrid H1 development graph builder

- Status: Complete
- Started: 2026-09-02
- Finished: 2026-09-02
- Commit: Not committed
- Config: `configs/t10_hybrid_graph_builder.yaml`; integrated into `configs/p0_released.yaml`
- Files changed: `README.md`, `CausalDS.md`, `00_CONTEXT.md`, `01_SCIENCE_TECH_MAP.md`, `02_DATA_PROTOCOL.md`, `03_EXPERIMENT_PLAN.md`, `05_CODING_AGENT_PLAN.md`, `06_PILOT_CONFIG_SPEC.md`, `configs/p0_released.yaml`, `configs/t10_hybrid_graph_builder.yaml`, `data/MANIFEST.json`, `data/manifests/causalds.json`, `data/manifests/t10_dev_hybrid_graphs.jsonl`, `data/manifests/t10_hybrid_graph_builder_audit.json`, `prompts/hybrid_orientation_v1.md`, `reports/causalds_release_audit.md`, `reports/t10_hybrid_graph_builder.md`, `schemas/hybrid_orientation_response_v1.schema.json`, `scripts/audit_causalds_t10.py`, `scripts/run_causalds_t10_live.py`, `src/fourgraph/hybrid_graph.py`, `src/fourgraph/t10_openai_backend.py`, `tests/test_causalds_t10.py`, `codinglog.md`.
- Summary: Implemented Hybrid H1 as a strict child of each raw T09 CPDAG. The semantic model can orient only the supplied unresolved adjacencies; it cannot add/delete edges, reverse compelled directions, consume `G_LLM`, use the projected DAG, or repair an invalid output. Every accepted decision records its direction, confidence, and public-story rationale in the canonical graph artifact.
- Live process: Froze the prompt/schema and exact T08 OpenAI configuration. Ran the hardest scene `scene_000511` first (nine unresolved edges), then resumed across all eight development scenes. Resume replayed the gate and made only seven new calls. Raw prompts/responses and provider payloads remain ignored under `results/raw/t10_hybrid/`.
- Tests: Stress gate and all eight live calls passed on their first attempt. Deterministic replay write plus `--check` regenerated the audit and graph set byte-for-byte. T06 parent-child validation confirms exact parent hashes, identical skeletons, preserved compelled directions, acyclic DAGs, no incompatible new collider, exact equivalence-class membership, and one semantic audit per unresolved edge. Unit tests cover exact pair coverage, forbidden `no_edge`, invalid-equivalence retry, retry exhaustion without fallback, prompt contents, and exact T08 model-policy reuse. The full repository passes 97/97; T04, T06, T07, T08, T09, and T10 checks pass, with T09 again confirming exact equality to the T05-selected graph set.
- Results: `t10_complete: true`, `hybrid_graph_builder_ready: true`; 8/8 development Hybrid DAGs; 27/27 unresolved edges oriented/audited; 8 API calls; 0 validation retries; 7,350 input + 1,857 output tokens; skeleton changes 0; compelled-direction changes 0; parent/equivalence validation 8/8; holdout 0/25.
- Boundaries: Observational tables, T08 graph artifacts, T09 projected DAGs, tasks/queries, answers, grading/Oracle, and holdout scenes were not accessed. Reusing T08 means the semantic model/configuration only, not the graph output.
- Risks: A valid Hybrid DAG is still one semantic choice inside the statistical equivalence class; T10 does not establish graph accuracy. The nano model may make weak semantic decisions despite structural validity. These questions move to T11 graph metrics and later downstream reasoning.
- Next: T11 — compute development graph metrics for the canonical graph sources without reopening or tuning T08–T10 from the results.

## T11 — Development graph metrics

- Status: Complete
- Started: 2026-09-02
- Finished: 2026-09-02
- Commit: Not committed
- Config: `configs/t11_graph_metrics.yaml`; integrated into `configs/p0_released.yaml`
- Files changed: `README.md`, `CausalDS.md`, `00_CONTEXT.md`, `01_SCIENCE_TECH_MAP.md`, `03_EXPERIMENT_PLAN.md`, `04_METRICS_PROTOCOL.md`, `05_CODING_AGENT_PLAN.md`, `06_PILOT_CONFIG_SPEC.md`, `configs/p0_released.yaml`, `configs/t11_graph_metrics.yaml`, `data/MANIFEST.json`, `data/manifests/causalds.json`, `data/manifests/t11_dev_graph_metrics.jsonl`, `data/manifests/t11_graph_metrics_audit.json`, `reports/causalds_release_audit.md`, `reports/t11_graph_metrics.md`, `schemas/graph_metric_record_v1.schema.json`, `scripts/evaluate_causalds_t11.py`, `src/fourgraph/graph_metrics.py`, `tests/test_causalds_t11.py`, `tests/test_graph_metrics.py`, `codinglog.md`.
- Summary: Froze a type-aware graph metric contract over `GraphArtifact.metrics_view()`: common skeleton metrics; exact Oracle-CPDAG compelled/unresolved/state metrics; DAG directed/orientation/SHD metrics; and H1 attribution that separates inherited SCD errors from semantic orientation decisions. DAG reversals cost one in SHD, normalization uses `n choose 2`, and scene macros weight each scene equally.
- Process: Hashed the existing T07–T10 artifacts before evaluation, loaded exactly eight development Oracle DAGs through the grading-only T07 capability, evaluated five graph views per scene, and persisted 40 metric records plus an edge-free Oracle audit and descriptive summaries. The evaluator imports no builder/API module and made no model call.
- Results: `t11_complete: true`, `structural_graph_metrics_ready: true`; 40/40 records. Development macro skeleton F1: LLM 1.000, raw/projected SCD and Hybrid 0.959, Oracle 1.000. DAG directed F1: LLM 0.975, projected SCD 0.225, Hybrid 0.918, Oracle 1.000. Raw SCD unresolved rate is 0.900. Of 24 evaluable unresolved edges, Hybrid oriented 23 correctly and deterministic projection 5; three unresolved SCD edges were inherited false-positive adjacencies.
- Interpretation boundary: These are descriptive diagnostics on eight development scenes, not significance-tested findings. Near-ceiling semantic performance may reflect easy stories. No result was used to alter T08–T10; holdout inference remains deferred.
- SID/AID: Both are recorded as `unavailable` with null values, never zero, because no standard implementation has yet been pinned and validated. Raw CPDAGs were not silently projected.
- Reproducibility: `scripts/evaluate_causalds_t11.py --check` regenerates both outputs byte-for-byte. Config hash `C49EACA54BBD9F5218C768DCD16F5F0CFDCC8B1514166F12D225D1DC6280A6E2`; records hash `96FC8C99E19EBA11F2F8177DC744769D93F5662A6AAE1E9DE0D3A5C6106F7A9D`; audit hash `B0CEC26D62F37018A6E61839860E44F24E8F6E05D9355DA81F9BC6595291CC10`.
- Boundaries: Holdout 0/25; LLM calls 0; tasks/queries not accessed; Oracle edges not persisted; builder tuning false.

## T12 — Fixed reasoner and scorers

- Status: Engineering complete; holdout gate blocked by Oracle-condition sanity result.
- Started: 2026-09-04
- Finished: 2026-09-04
- Commit: Not committed
- Config: `configs/t12_reasoner.yaml`; integrated into `configs/p0_released.yaml`.
- Summary: Implemented a fixed provenance-blind graph reasoner view, public-query-to-canonical-ID extraction, ID/type-only glossary, exact compatible-DAG enumeration, conservative CPDAG invariance, narrow grading-only official targets, and separate oracle-answer/uncertainty-aware scorers. Added Google AI Studio Gemma backend with quota-only key rotation and raw-call resume/replay.
- Live run: `gemma-4-31b-it`, `google-genai==2.21.0`, temperature 0; 7 primary dev scenes × 5 frozen tasks × 5 graph views = 175 records. Raw calls remain under ignored `results/raw/t12_reasoner/`; holdout was not accessed.
- Reproducibility: `scripts/run_causalds_t12_live.py ... --check` regenerated the 175 records and audit byte-for-byte. Records hash `BF7515CA02A2DC5B97266E34BE7251A8566860577854B27036F8F146B33C7F5B`; raw-log hash `F1A8FE8942EA386AE79956306D73E84F6CFD055243DBDF40CE823501B4E2209B`.
- Results: overall oracle-answer accuracy 78/175 (0.446), uncertainty-aware 74/175 (0.423); 31 CPDAG targets undetermined. `G_ORACLE` achieved only 19/35 (0.543). Thirty-five calls used at least one format-validation retry, totaling 39 retry attempts.
- Verdict: `t12_complete: true` for implementation and development evaluation; `holdout_reasoner_ready: false`. Register a T12 v2 reasoner refinement/replacement before T13/T14; do not tune T08–T10 from downstream results.

## T12 v2 design amendment — model-independent foundation

- Status: Implementation ready; provider/model and prospective sanity thresholds not selected.
- Started: 2026-09-04
- Finished: 2026-09-04
- T12 v1 preservation: Verified unchanged config hash `28DB680E...E4126`, records hash `BF7515CA...C7F5B`, and audit hash `7B53BEA2...F5E9C`; added a separate holdout-ineligible diagnostic-baseline status artifact.
- Construct validity: Implemented Pearl back-door total-effect sensitivity for the four adjustment tasks. On 28 development Oracle targets, official and standard conventions agree 22 and disagree 6; the bespoke forbidden-controls construct remains explicitly not applicable.
- Synthetic calibration: Deterministically generated 150 CausalDS-answer-free cases: 30/task, 75 DAG answered, 40 CPDAG invariant, and 35 CPDAG undetermined, with required structural/adjustment feature coverage.
- Response contract: Added five one-field task-specific schemas and a v2 parser. Added scene-free query payloads and a canonical cache whose key excludes graph-source labels and forbids response overwrite.
- Boundaries: No v2 provider/model selected, no API call, no holdout access, and no T08–T10 changes.
- Next: pre-register model candidates and sanity thresholds; evaluate candidates on the synthetic suite before the 35-call Oracle-development gate.

## T12 v2 Gemma conformance retest

- Status: Complete; candidate rejected by prospective sanity gates.
- Started: 2026-09-04
- Finished: 2026-09-04
- Config: `configs/t12_v2_design.yaml`.
- Candidate: Google AI Studio `gemma-4-31b-it`, `google-genai==2.21.0`, temperature 0; six comma-separated credentials with rotation only on quota errors.
- Pre-registered gates: parse 1.00; first-attempt schema compliance >=0.95; overall, DAG, CPDAG-answered and CPDAG-undetermined accuracy >=0.90; every task >=0.80.
- Process: Ran all 150 answer-free synthetic cases. Fixed a provider-only constrained-decoding incompatibility for nested arrays by relaxing only the schema sent to Gemini and retaining strict local list/ID/candidate validation. Added the effective provider-schema hash to the canonical cache identity. Raw prompts/provider responses remain ignored under `results/raw/t12_v2_gemma/`.
- Results: parse 1.000; first-attempt schema compliance 0.867; overall accuracy 20/150 = 0.133. DAG 0.107; CPDAG invariant 0.200; CPDAG undetermined 0.114. Per-task accuracy: one-valid 0.300, all-minimal 0.067, minimal-size 0.200, count-valid 0.033, forbidden-controls 0.067.
- Verdict: only the parse gate passed. `causalds_oracle_development_eligible: false`; no 35-call Oracle-development run and no holdout access. Gemma remains a diagnostic/weaker baseline, not the primary measurement instrument.
- Reproducibility: `scripts/run_t12_v2_gemma_conformance.py --check` replayed all 150 cached responses and regenerated records/audit byte-for-byte. Records SHA-256 `12DDADC...AF08`; audit records the complete hashes.
- Tests: full repository 123/123 passed before the live run; focused v2 tests 8/8 passed after the provider-compatibility correction.
- Next: pre-register a stronger reasoner candidate and run the unchanged synthetic conformance gate.
- Next: T12 — fixed reasoner and scorers using graph + query + non-causal glossary only.

## T12 v2 GPT-5.4 Mini candidate

- Status: Engineering smoke complete; frozen candidate rejected before scientific conformance.
- Started: 2026-09-05
- Finished: 2026-09-05
- Config: `configs/t12_v2_openai_mini.yaml`; exact snapshot `gpt-5.4-mini-2026-03-17`, Responses API, OpenAI SDK 3.6.0, reasoning effort high, max output 4096, default service tier, store false, temperature omitted.
- Measurement audit: Independent active-path/exhaustive-orientation solver matched 150/150 synthetic targets. The deterministic 20-case review panel covers all five tasks and four DAG/CPDAG strata; sentinel values remain distinct. Semantic equivalence is diagnostic only.
- Provider compatibility: OpenAI strict Structured Outputs rejected `oneOf` and `uniqueItems`. The provider adapter now translates to the supported equivalent subset while the unchanged local strict parser remains authoritative. These HTTP 400 preflights did not produce model outputs.
- Official smoke: `SYN001` completed and was strict-correct. `SYN024` returned `incomplete/max_output_tokens` on all three registered attempts; each spent 4096 reasoning tokens and emitted zero visible characters. Captured standard-cost estimate is USD 0.059094 for four calls. Raw prompts/responses and preflight archives remain ignored under `results/raw/t12_v2_openai_mini/`.
- Engineering evidence: exact snapshot check passed; token/reasoning usage logging passed; cache/resume passed; `--smoke --check` reproduces the tracked failure audit byte-for-byte; holdout access is false.
- Verdict: `smoke_technical_passed: false`. The 150-case run, 35-call Oracle-development gate, full 175-record development matrix, and holdout were not started. This does not estimate Mini accuracy; it rejects only the frozen `high + 4096` candidate. Any token-budget or effort change requires a separately pre-registered candidate.
- Tests: 129/129 passed before live smoke; 130/130 passed after failure-audit and documentation synchronization.

## T12 v2 GPT-5.4 Mini-B 8192-token diagnostic

- Status: Engineering smoke passed; stopped for manual review before 150-case conformance.
- Started: 2026-09-06
- Finished: 2026-09-06
- Single change: created `configs/t12_v2_openai_mini_b.yaml` and changed only `reasoner.max_output_tokens` from 4096 to 8192 in the scientific runtime. Snapshot, high effort, prompt/schema/suite, smoke cases, evidence boundary, scorer and prospective gates remain unchanged; outputs use a separate raw/cache namespace.
- Results: 10/10 completed and parsed on the first attempt, zero retries, exact snapshot and full usage telemetry. Reasoning-token min/median/max = 447/2396/7937; latency min/median/max = 3395/14247.5/42404 ms. Estimated captured cost USD 0.147282.
- Diagnostic: `SYN024`, which exhausted 4096 tokens three times, answered correctly after 5414 reasoning tokens. This supports a token-ceiling explanation for the earlier failure. `SYN144` used 7937 reasoning tokens, so 8192 still has narrow headroom.
- Accuracy: 9/10 strict-correct, recorded as diagnostic only. `SYN092` returned `{"n":2}` instead of the official `no_backdoor` sentinel; ten smoke cases are not the registered scientific accuracy gate.
- Boundaries: stopped after smoke as planned. No 150-case conformance, Oracle-development, full development matrix, or holdout access.
- Reproducibility: Mini-B `--smoke --check` reproduces the tracked audit byte-for-byte. Audit SHA-256 `08325DE...B5B49`.
- Tests: final repository regression 132/132 passed.

## T12 v2 GPT-5.4 Mini-C 10240-token headroom diagnostic

- Status: Implemented and smoke-run complete; rejected by the prospectively registered headroom gate.
- Started: 2026-09-06
- Finished: 2026-09-06
- Single runtime change: `reasoner.max_output_tokens` 8192 -> 10240. All other model, prompt, schema, evidence, scorer, suite, retry and API settings remain fixed. Added a pre-live maximum-utilization gate of 0.80 over all provider calls, including retries.
- Results: all 10 cases eventually completed and parsed, but 11 calls were required. `SYN054` attempt 0 consumed 10240/10240 reasoning tokens with zero visible output; attempt 1 succeeded with 3324 reasoning tokens. All-call utilization reached 1.00, so `smoke_technical_passed: false`.
- Accuracy diagnostic: 8/10. `SYN024` changed from the correct Mini-B `undetermined` to `no_backdoor`; `SYN092` again returned count 2 instead of the official `no_backdoor` sentinel. Accuracy was not a smoke gate.
- Usage: 6556 input tokens and 36127 output tokens, including 35889 reasoning tokens; estimated captured cost USD 0.1674885.
- Verdict: Raising the ceiling did not remove truncation and exposed substantial run-to-run variability. Do not raise indefinitely or start the 150-case run under Mini-C. No Oracle-development, full matrix, or holdout access occurred.
- Reproducibility: Mini-C `--smoke --check` reproduces the audit; tracked SHA-256 `CCDD368...2F72`.
- Tests: final repository regression 134/134 passed.

## T12 v2 GPT-5.4 Mini-D medium-effort diagnostic

- Status: Engineering/headroom smoke passed; stopped for manual GO before 150-case conformance.
- Started: 2026-09-06
- Finished: 2026-09-06
- Single runtime change: kept `max_output_tokens: 10240` and prompt v2 fixed; changed only `reasoning_effort: high -> medium`. Snapshot, schemas, suite, 10 smoke IDs, evidence boundary, scorer, retry policy and prospective scientific gates are unchanged. Raw/cache use a separate Mini-D namespace.
- Results: 10/10 completed and parsed on first attempt, zero retries; maximum utilization 0.36259766 passed the registered 0.80 gate. Reasoning min/median/max = 286/1248.5/3689; total reasoning tokens 16999; latency min/median/max = 3923/11490.5/24815 ms; estimated captured cost USD 0.082014.
- Controlled comparison: Mini-C high/10240 required 11 calls, hit 1.00 utilization and used 35889 reasoning tokens. Mini-D used about 52.6% fewer reasoning tokens and did not truncate. This supports high-effort runaway in the observed smoke, without claiming a universal causal effect from one stochastic run per condition.
- Accuracy diagnostic: 7/10. `SYN054` and `SYN144` failed CPDAG `undetermined`; `SYN092` again returned count 2 instead of official `no_backdoor`. Ten cases are not the scientific accuracy gate.
- Smoke boundary: the initial run stopped before conformance pending a separate GO/budget decision; that GO was subsequently granted and is documented below. Oracle-development, full matrix and holdout remained blocked.
- Reproducibility: Mini-D `--smoke --check` replays from its effort-specific cache and reproduces the tracked audit.
- Tracked audit SHA-256: `5D0B2750E758248C0A379ED675AF93E590A9A41F9FDEF395B00AADED46E93A12`.
- Full conformance: after explicit GO, resumed the unchanged candidate over all 150 synthetic cases. Ten smoke responses were cache hits and 140 new calls were made. All 150 completed and passed schema validation on attempt zero; no retry or incomplete response occurred.
- Scientific results: strict and semantic-equivalent accuracy 105/150 = 0.700. DAG answered 0.560, CPDAG answered 0.925, CPDAG undetermined 0.742857. Per-task: one-valid 26/30, all-minimal 25/30, minimal-size 24/30, count-valid 23/30, forbidden-controls 7/30.
- Engineering results: all-call maximum utilization 0.5046875, reasoning min/median/max 117/369/5146, latency min/median/max 1566/3627/31129 ms. Total captured usage was 83400 input and 107391 output tokens including 103855 reasoning tokens; estimated standard cost USD 0.5458095.
- Gate verdict: parse, first-attempt schema and CPDAG-answered gates passed. Overall, DAG, CPDAG-undetermined and per-task gates failed. `causalds_oracle_development_eligible: false`; no Oracle-development, full matrix, or holdout access.
- Full-run reproducibility: `--check` regenerated records and audit byte-for-byte from cache. Records SHA-256 `DD0F3D5604CA682C44939BF63C6FA4DD1013970459319C106977146264B62E62`; audit SHA-256 `FCDF82156F88AE355D6A50E6C60C888FCC88BE70DCD7E8C09FC332E02F4C770A`.

## T12 v3 task-specific prompt contract

- Status: Prompt implementation complete; live candidate intentionally blocked pending a fresh sealed suite.
- Started: 2026-09-06
- Finished: 2026-09-06
- Controlled change: retained Mini-D snapshot/runtime and canonical JSON edge-list encoding; replaced only the generic v2 prompt with a shared base plus exactly one routed task-specific module.
- Semantics: operationalized compatible-DAG enumeration, CausalDS path-edge removal, eligible-candidate filtering, subset enumeration, d-separation, per-DAG answers and cross-DAG invariance. Internal `no_valid_adjustment_set` maps only to official `no_backdoor`; `[]`, `[[]]`, `0`, `no_backdoor` and `undetermined` are explicitly distinct.
- Modules: one-valid uses common-set intersection across compatible DAGs; all-minimal, minimum-size, count-valid and forbidden-controls require exact per-DAG answer equality. Forbidden-controls first applies no-valid-set sentinel precedence, then computes forbidden descendants/colliders only when valid sets exist.
- Examples: added five short five-node synthetic examples for empty versus absent valid sets, direct outcome-to-treatment, CPDAG invariant/non-invariant and forbidden controls. No CausalDS story or answer is included.
- Reproducibility: assembler/manifest builder rejects module/task mismatch, reserved markers and non-stripped evidence. Prompt bundle SHA-256 `B56769130309CC64CAD8A356F3D74E437F2C30B6DD42C76DDF3873A9714A10F6`; contract manifest SHA-256 `65912960D159191E8EF2FD0BBBBB425D9F8384C80733040B6ABE6EC40EE53B93`.
- Scientific boundary: the opened v2 suite is diagnostic-only. `live_execution.allowed: false` until a new deterministic 150-case suite (seed 1203) is generated, independently audited and hash-pinned. No API or holdout access occurred.

## T12 v3 sealed synthetic conformance suite

- Status: Complete offline; live candidate frozen for a separate 10-case smoke decision.
- Started: 2026-09-06
- Finished: 2026-09-06
- Generation: Built 150 new five-node cases with seed 1203, 30 per task. Exact strata are 90 DAG answered, 30 CPDAG invariant and 30 CPDAG undetermined. No CausalDS story, answer or holdout data was used; exact v2 graph/query/task identity overlap is zero.
- Sentinel balance: 40 valid-non-empty, 40 valid-empty, 40 internal `no_valid_adjustment_set`/official `no_backdoor`, and 30 `undetermined`. Each task has the same 18/6/6 DAG/invariant/undetermined layout.
- Structural coverage: generator-level minima were frozen before final selection. Final counts include mediation 10, collider 70, confounding 55, direct outcome-to-treatment 62, forbidden control 42, forbidden descendant 31 and multiple adjustment sets 72.
- Independent audit: production `conservative_target` and an independent active-simple-path/exhaustive-CPDAG solver matched targets and answer classes 150/150. A 20-case panel (4/task across four strata) was inspected directly and passed its checklist.
- Frozen smoke: 10 deterministic cases, two per task, cover DAG, invariant CPDAG, undetermined CPDAG and all four registered answer classes.
- Hashes: suite `55B8B8DB...22EECD`; audit `D1AA891943...04F8F`; panel `C722793A50...C3760`; smoke manifest `BFA8187630...5B49C`; prompt bundle remains `B567691303...A10F6`.
- Candidate: `configs/t12_v3_openai_mini.yaml` keeps Mini-D (`gpt-5.4-mini-2026-03-17`, medium, 10240) and pins prompt, suite, audit, panel, smoke and all five schemas. Only the later 10-case smoke is authorized; the 150-case run cannot auto-start.
- Reproducibility: both builders pass `--check`, reproducing prompt and four suite artifacts byte-for-byte. Focused v3 tests pass 11/11.
- Boundary: zero API calls, no Oracle-development call and no holdout access in this task.

## T12 v3 GPT-5.4 Mini live smoke

- Status: Engineering smoke passed; stopped before the 150-case scientific conformance run.
- Started: 2026-09-06
- Finished: 2026-09-06
- Runner: Extended the existing OpenAI runner without changing v2 replay. V3 verifies prompt-contract, assembled task templates, suite, measurement audit, manual panel, smoke manifest and five schema hashes before loading credentials. Added `scripts/run_t12_v3_openai_mini.py` as the candidate-specific entry point and an API-free `--preflight` mode.
- Official API alignment: Responses API with `text.format` Structured Outputs, `store: false`, default service tier, exact snapshot, medium reasoning and 10240 maximum output tokens.
- Preflight: 10 frozen IDs, 10 unique rendered task-routed prompts, all expected response fixtures parse, all hashes match, zero API calls.
- Live process: exactly 10 provider calls for 10 cases; all completed and validated on attempt zero, with zero retries. Exact snapshot and complete usage telemetry were recorded.
- Engineering gates: parse 10/10, first-attempt schema 10/10, snapshot 10/10, usage 10/10, maximum utilization `0.70195312 <= 0.80`, holdout not accessed. `smoke_technical_passed: true`.
- Usage: 16,330 input tokens, 2,560 cached input tokens, 24,304 output tokens including 24,061 reasoning tokens. Estimated standard cost USD 0.1198875. Reasoning min/median/max 308/1134.5/7165; latency min/median/max 2849/9323.5/48590 ms.
- Diagnostic accuracy: 9/10. `V3SYN103` expected official `no_backdoor` for a direct Outcome-to-Treatment DAG but returned count 8. This is diagnostic only and does not authorize prompt editing after suite opening.
- Reproducibility: `--smoke --check` regenerated the audit byte-for-byte from cache. Audit SHA-256 `81AB3F0E40C239EFD4A96BB19DAF3F518619E3A8FFAF35A04724B8D703B29F53`.
- Boundary: stopped after smoke as pre-registered. No 150-case v3 run, no Oracle-development call, no full development matrix and no holdout access.

## T12 v3 GPT-5.4 Mini full conformance

- Status: All prospective scientific conformance gates passed; stopped before the separately authorized Oracle-development gate.
- Started: 2026-09-07
- Finished: 2026-09-07
- Authorization: Added `configs/t12_v3_openai_mini_full.yaml`, pinning the smoke candidate (`8CD0CC...20C6`) and passed smoke audit (`81AB3F...29F53`). The runner rejects scientific-field drift and permits full conformance only under `next_action: full_150_conformance`.
- Offline preflight: 150/150 prompts rendered and expected fixtures parsed; 10 exact smoke cache hits and 140 planned new cases; zero preflight API calls; no holdout access.
- Execution: Preserved all ten smoke responses, made 140 new case calls plus five registered retries. A long provider/transport wait terminated one terminal process; cache-resume continued without re-running completed cases. Final raw history contains 155 calls: 150 completed and five incomplete max-token attempts.
- Accuracy: 146/150 = 0.973333 strict and semantic-equivalent. DAG 87/90, CPDAG invariant 29/30, CPDAG undetermined 30/30. Per task: one-valid 30/30, all-minimal 30/30, minimal-size 29/30, count-valid 29/30, forbidden-controls 28/30.
- Answer-class diagnostics: no-valid 38/40, undetermined 30/30, valid-empty 39/40, valid-nonempty 39/40. Errors: `V3SYN076` and `V3SYN103` missed `no_backdoor`; `V3SYN128` and `V3SYN139` missed forbidden-controls answers.
- Gates: parse, first-attempt schema, overall, DAG, CPDAG invariant, CPDAG undetermined and per-task all passed. `causalds_oracle_development_eligible: true`.
- Engineering caveat: first-attempt compliance was 145/150 = 0.966667, but five attempts exhausted 10240 tokens, so full-run headroom diagnostic failed (`max utilization=1.0`). All five retries succeeded under the frozen policy.
- Usage: 252,411 input tokens, 151,040 cached input tokens and 320,729 output tokens including 317,142 reasoning tokens; estimated standard cost USD 1.53063675, below the USD 4.50 captured-cost stop.
- Reproducibility: records hash `5E707CD91354F73B26963FF020EA18A88B39CF15F7FA50A32ECDC01A1F44F975`; audit hash `7A9721F6F13A940BE176FEAF2AD4ED3E7EDC14D3100B46A8F744EFC327B5C6E1`; cache-only replay regenerated both byte-for-byte.
- Boundary: no Oracle-development call, full development matrix or holdout access occurred. A separate GO remains required for the 35 Oracle-development tasks.

## T12 v3 documentation synchronization

- Status: Complete.
- Date: 2026-09-11.
- Scope: Updated `00_CONTEXT.md`, `CausalDS.md`, `05_CODING_AGENT_PLAN.md`, `README.md`, `reports/causalds_release_audit.md`, and the T12 summary row in `timeline.md` to reflect the sealed-suite, smoke, and 146/150 full-conformance result.
- Integrity boundary: No config, prompt, schema, manifest, score record, audit artifact, raw response, cache, or other hash-pinned input/output was modified. Historical v1/v2 candidate reports remain unchanged.
- Current gate: `causalds_oracle_development_eligible: true`; the separately authorized 35-task Oracle-development run, full development matrix, T13, and holdout remain unstarted.

## T12 v3 G_ORACLE development gate

- Date: 2026-09-11.
- Status: All applicable Oracle-development gates passed; stopped before the full development matrix.
- Registration: Added immutable candidate `configs/t12_v3_openai_mini_oracle_dev.yaml`, pinning the passed v3 conformance audit, exact frozen primary-dev IDs, task manifest, grading-only Oracle loader, prompt bundle, schemas, GPT-5.4 Mini snapshot, medium reasoning effort and 10240-token ceiling. Live authorization is restricted to `oracle_development_35`; automatic full-matrix/T13 execution and holdout access are disabled.
- Preflight: 7 primary development scenes × 5 tasks = 35 prompts; official targets and targets recomputed from Oracle DAGs were semantically equivalent 35/35. Target classes were 20 valid-nonempty and 15 valid-empty. Twelve records required exact empty representations: six `[]`, three `[[]]`, and three integer `0`. No `no_backdoor` target was present and CPDAG uncertainty was inapplicable because `G_ORACLE` is a DAG.
- Live result: 35/35 requests completed and parsed on attempt zero, with zero retries/incomplete responses. Oracle-answer and uncertainty-aware accuracy were both 34/35 = 0.97142857. One-valid reached 6/7; all-minimal, minimal-size, count-valid, and forbidden-controls each reached 7/7. All 12 required empty sentinels were correct.
- Failure retained: `scene_000511:identification__one_valid_adjustment_set` returned `[]`; the remaining fork `X005 <- X000 -> X006` requires a set containing `X000`. This is a reasoner error, not a parser/scorer failure, and no prompt/model retuning was performed after observing it.
- Usage: 55,210 input tokens including 28,160 cached input tokens; 13,846 output tokens including 13,038 reasoning tokens; median reasoning 313, maximum 1,213, maximum ceiling utilization 0.12080078. Estimated standard cost USD 0.0847065.
- Reproducibility: cache-only `--check` regenerated both artifacts byte-for-byte with zero live calls. Config SHA-256 `328DF4A6B76A71BA4B5C5890EC772B26FD87B0403323168C1C53D742BF3ED70C`; runner `CE75D95A4BB12421EF1DAA17D926B2CBF4E10F69A7A376A246C73CC164E54A17`; score records `CB31DC9179DFCD9F4C1EA56500806875EA2BDF7CAF07D5D1CEBD6083D04E20EA`; audit `3CEBE2329EEA2664F37449FF499BD0C323FDB09E9149D736FDA6F69DF0DB71D8`.
- Verdict: `oracle_development_passed: true`, `full_development_matrix_eligible: true`, `holdout_reasoner_ready: false`, `holdout_accessed: false`. The next permissible step is a separately registered full development matrix; T13 and holdout remain unstarted.

## T12 v3 full development matrix

- Date: 2026-09-11.
- Status: Complete; all registered engineering/integrity gates passed and reasoner frozen before holdout.
- Registration: Added `configs/t12_v3_openai_mini_full_development.yaml` as a lifecycle-only successor to the passed Oracle-development candidate. It pins all T08/T09/T10 graph manifests and audits, the grading-only Oracle loader, exact seven primary-dev IDs, five task panels, model snapshot, prompt bundle, schemas, parser/scorers, and parent Oracle raw/cache hashes. No graph-source accuracy threshold was registered because development ranking is exploratory and must not select a favorable result.
- Preflight: 7 scenes × 5 tasks × 5 graph conditions = 175 records. Canonical cache audit found 105 unique inputs, 35 inherited parent identities covering 90 records, and exactly 70 planned new calls. Graph-source labels are excluded from cache identity.
- Execution: Made exactly 70 new API calls, inherited 35 Oracle calls, and reused responses for 70 duplicate-input records. All 105 unique calls completed; 175/175 records were schema-valid on the first attempt, with zero validation retry and zero incomplete response.
- Oracle-answer accuracy: `G_ORACLE` 34/35 (0.9714), `G_LLM` 33/35 (0.9429), `G_HYBRID` 31/35 (0.8857), `G_SCD_PROJECTED` 6/35 (0.1714), and `G_SCD_RAW` 4/35 (0.1143).
- Uncertainty-aware correctness: `G_ORACLE` 34/35, `G_LLM` 34/35, `G_HYBRID` 32/35, `G_SCD_PROJECTED` 33/35, and `G_SCD_RAW` 35/35. Raw SCD had 31 undetermined targets/responses; high uncertainty-aware correctness is graph-conformance, not official-answer accuracy. The projected-DAG gap likewise shows that the reasoner generally followed a structurally wrong/arbitrary projection.
- Usage: Incremental run used 111,650 input tokens including 67,840 cached input tokens and 107,954 output tokens including 106,268 reasoning tokens. Estimated incremental standard cost was USD 0.5237385; total including inherited Oracle calls was USD 0.608445. Maximum utilization was 0.77900391; median reasoning 459 tokens, max 7,954.
- Integrity diagnostic: Initial audit compared runtime tuples with parent JSON lists and falsely counted only 14/35 inherited Oracle matches. The comparison was corrected to canonical JSON bytes, then cache-only replay verified 35/35 without another API call. No scientific field or result changed.
- Reproducibility: `--check` regenerated scores/audit byte-for-byte with zero calls. Config SHA-256 `B687B9AA3D46B7F013B57DC23052B52987F129661580BD44C324F74045B2AF47`; runner `9E3D8C41A4A3998A9326318105A7C474102229ABE48DEF860C909E7E4B7D1D61`; score records `BACD53AB9CD7B184CDB65D017864DD998800BB84ED4388C23F7723102C5F1037`; audit `F13738A8FD4CB17B52E298DB569467B095FA4F506C47CCF72D3485AA8A0FA503`.
- Boundary/verdict: No T08–T10 or reasoner retuning followed the development ranking. `full_development_matrix_passed: true`, `reasoner_frozen_for_holdout: true`, `holdout_reasoner_ready: true`, `t13_eligible: true`, and `holdout_accessed: false`. T13 and T14 remain unstarted.

## 2026-09-12 — T13 frozen holdout execution

- Scope: Froze the exact graph holdout at 25 scene IDs, partitioned into 20 primary and 5 supplementary IDs with one role per scene. The primary task manifest contains exactly five registered tasks per scene (100 queries); the supplementary holdout contributes 77 exploratory inventory rows and zero fixed-reasoner records.
- Protocol: Hash-pinned all graph/reasoner model snapshots and API settings, prompt/schema/parser/scorer dependencies, T05/T09 SCD method and projection, T10 Hybrid rule, canonical graph/variable contracts, retry/cache/resume/failure policy, execution order/paths/counts, graph/downstream metrics, and paired scene-clustered/BH statistics.
- Outputs: `t13_primary_holdout_tasks.jsonl`, `t13_supplementary_holdout_tasks.jsonl`, `t13_holdout_execution.json`, and `t13_holdout_execution_audit.json` reproduce byte-for-byte via the offline `--check` command.
- Reproducibility note: Historical T08–T11 config/artifacts remain unchanged, but legacy source checks expose declared drift in shared `llm_backend.py`, `graph_contract.py`, and a final newline in `causalds_scd.py`. T13 pins the current source bytes as the T14 baseline and records the exact legacy allowlist; no broader drift is accepted.
- Boundary/verdict: API calls 0; holdout artifacts read 0; gold answers/Oracle edges read 0; accuracy results 0. `t13_complete: true`, `holdout_accessed: false`, `t14_authorized: true`, `t14_started: false`. Any change now requires a new experiment version.
- Pre-checkpoint review: Added direct hashes for every builder/reasoner prompt and response/metric schema, verified declared model/method parameters against upstream frozen configs, and froze deterministic call ordering (`13014`), paired percentile bootstrap (`5000`, seed `13015`, 95% CI), all ten pairwise contrasts, two-sided tests, BH alpha/scope, and explicit failure scoring. This removed remaining choices that otherwise could have been made after seeing holdout behavior.

## 2026-09-12–13 — T14 one-time P0 holdout execution

- Graph phase: Opened exactly the 25 T13 graph-holdout IDs in deterministic seed-13014 order. `G_LLM`, raw SCD and projected SCD completed 25/25 each. Hybrid completed 23/25; `scene_000281` and `scene_000699` exhausted three frozen attempts because the proposed child DAG was outside the parent CPDAG equivalence class. Both were recorded terminal with no fallback or retuning.
- Evidence order: Sealed all non-Oracle graph conditions before loading 25 Oracle DAGs grading-only in memory. Emitted 125 scheduled metric rows (123 available, two unavailable); persisted Oracle edges zero; tasks and inference were not used during graph metrics.
- Reasoner: Restricted to the 20 primary scenes and five registered tasks. The 495 callable graph/query records reduced to 245 canonical identities; 243 succeeded and two identities on `scene_000281` terminated after three incomplete responses. Final schedule is 500 rows: 493 answered, five graph failures and two reasoner failures. Captured 258 reasoner attempts with 13 retries and reused canonical responses for 250 records.
- Usage: Reasoner consumed 412,964 input tokens (212,480 cached) and 438,415 output tokens including 432,647 reasoning tokens; captured estimated reasoner cost USD 2.1391665. Builders consumed 49,680 input and 13,341 output tokens. Total API attempts across builder/Hybrid/reasoner: 312.
- Resume boundary: The terminal wrapper timed out while its child process continued. No second worker was started; cache advanced within the same logical run and no cached identity was called again.
- Reproducibility: Offline check exactly rebuilt 25 LLM DAGs, 25 raw CPDAGs, 25 projections, 23 Hybrid DAGs plus two Hybrid failures; reasoner scores and final audit reproduce byte-for-byte. Raw artifacts remain ignored under `results/raw/t14_holdout/`; `data/manifests/t14_holdout_execution_audit.json` stores sanitized hashes/counts.
- Verdict: `t14_complete: true`, `all_scheduled_identities_terminal: true`, `t15_authorized: true`, `t15_started: false`. No aggregate ranking, paired bootstrap, CI, test or BH correction has yet been performed.

## 2026-09-13 — T15 P0 holdout analysis

- Boundary: Consumed only the sealed T14 graph-metric and primary-score files. Made zero API calls, reran zero failures, persisted zero Oracle edges, changed no T14 record and kept supplementary downstream at zero.
- Statistics: Built 225 scene-level summaries and 36 pairwise results. Used equal-weight scene macros, 5,000 paired scene-cluster bootstrap replicates rooted at seed 13015, percentile 95% intervals, two-sided bootstrap tail tests and BH correction within each metric family. Exact McNemar is retained as a record-level sensitivity only.
- Graph results: Scene-macro skeleton F1 was LLM 0.982, raw/projected SCD 0.959, Hybrid 0.964 on 23 successful graphs and Oracle 1.000. Directed F1 was LLM 0.949, projected SCD 0.296, Hybrid 0.918 and Oracle 1.000. Hybrid beat projection by 0.614 [0.447, 0.767], BH-adjusted p=0.000600; LLM–Hybrid was not significant.
- Hybrid attribution: Across the 23 successful Hybrid graphs, semantic orientation was correct on 52/54 evaluable unresolved edges versus 5/54 for deterministic projection; 47 choices improved on projection and none were worse. The two terminal Hybrid failures are excluded from edge attribution but retained in completion/downstream failure reporting.
- Downstream: Official accuracy was Oracle 0.930, LLM 0.820, Hybrid 0.710, projected SCD 0.110 and raw SCD 0.080. Hybrid beat projection by 0.600 [0.390, 0.790], BH-adjusted p=0.000667; LLM–Hybrid (+0.110) was not significant. Oracle exceeded LLM by 0.110 and Hybrid by 0.220 after BH correction.
- Uncertainty-aware diagnostic: projected SCD 0.980, raw SCD/Oracle 0.940 and LLM/Hybrid 0.910, with no BH-significant pair. This is graph-conditioned reasoning correctness, not ground-truth graph accuracy; it shows the reasoner usually followed even wrong/arbitrary graph inputs.
- Reproducibility: `scripts/analyze_t15.py --check`, the T14 final audit check and T13 freeze check all pass. T15 reports outcomes A–D; E is unavailable and F–G are outside clean P0. T16 is next.

## 2026-09-13 — T16 P0 findings and decision

- Findings: Published `reports/p0_findings.md` with graph/downstream estimates, intervals, corrected tests, Hybrid failures, residual Oracle-reasoner error, limitations and explicit supported/unsupported claim boundaries.
- Decision: Selected `REFINE`. `GO` was rejected because H1 has two graph failures, does not significantly beat standalone LLM downstream and the old DirectLiNGAM-only P1 does not directly test unresolved CPDAG orientation. `STOP` was rejected because semantic orientation strongly improves direction and official downstream accuracy over deterministic projection.
- Next boundary: Authorized only `T17_P1_HYBRID_PROTOCOL_DESIGN`. Fresh-scene generation, H2 live calls and P1 holdout access remain false until a new protocol is registered.
- Reproducibility: `configs/t16_p0_decision.yaml`, the findings report and all T15 parents are hash-checked by `scripts/finalize_t16_p0.py --check`. T16 made zero API calls and changed no T14/T15 artifact.

## 2026-09-13 — T17 frozen P1 Hybrid protocol

- Scope: Converted the T16 `REFINE` decision into a prospective, versioned P1 Hybrid protocol before generating any fresh SCM or implementing/running H2. The old `configs/p1_fresh.yaml` remains unchanged as a hash-pinned historical design.
- Scientific design: Frozen 100 linear non-Gaussian, causally sufficient scenes (20 development / 80 holdout), 5–7 nodes, `N=2000` primary observations, nested `N=500/10000` sensitivity on 20 scenes, exactly five tasks per scene, and balanced query-target strata.
- Graph design: Frozen BOSS + `BasisFunctionBicScore` raw CPDAG as the primary statistical substrate, lexicographic consistent extension as arbitrary projection sensitivity, and DirectLiNGAM as structural sensitivity only. H1 remains an independent-edge baseline; H2 globally maximizes semantic edge preferences subject to CPDAG consistency.
- Evidence/uncertainty: Frozen deterministic `full`, `partial`, and `ambiguous` semantic variants. H2 has a forced DAG view and a selective view; rejected orientation returns the unchanged raw CPDAG, not a missing record or repaired graph. Development threshold selection may use only graph validity, orientation precision, conflict, and coverage—not downstream ranking or holdout evidence.
- Evaluation: Frozen 12 structural views/scene (1,200 planned records), 11 downstream views/scene × five tasks (5,500 planned records), the T12-v3 provenance-blind reasoner, scene-paired bootstrap/BH analysis, failure retention, and prospective hypotheses/claim boundaries.
- Boundary: T17 generated 0 scenes, made 0 model calls, implemented/ran 0 H2 decisions, and accessed 0 P1 holdout results. Only `T18_FRESH_SCM_GENERATOR_AND_INVENTORY` is authorized; T18 still forbids live semantic calls and H2 execution.
- Artifacts: `configs/p1_hybrid_v1.yaml`, `schemas/p1_hybrid_protocol_v1.schema.json`, `reports/t17_p1_hybrid_protocol.md`, `scripts/freeze_t17_p1_hybrid_protocol.py`, `data/manifests/t17_p1_hybrid_protocol_freeze.json`, and `tests/test_t17_p1_hybrid_protocol.py`.

## 2026-09-13 — T18 fresh-SCM generator and frozen inventory

- Scope: Implemented the prospective T17 substrate without changing the frozen T17 protocol. Added a deterministic NumPy `PCG64DXSM` generator, exact Oracle-CPDAG eligibility, task generation under the frozen CausalDS convention, independent target verification, balanced split optimization, observation sampling/standardization, canonical manifests and a raw-tree replay audit.
- Population: Generated 100 connected linear non-Gaussian SCMs with 5–7 observed continuous nodes and no latent nodes. Node counts are 34/33/33; assigned chain/fork/collider/mediator/diamond motifs are 20 each; Laplace/logistic/Student-t(5) noise families are 34/33/33. Every Oracle CPDAG has at least two unresolved edges.
- Observations: Generated primary `N=2000` samples for 100/100 scenes. Twenty prespecified sensitivity scenes contain nested raw prefixes at `N=500`, `N=2000`, and `N=10000`; each sample size also has its own columnwise standardized array. The 480 raw files occupy 40,383,896 bytes and hash to `8161F9B440107FBF817ED5FFE1AFDE9168C5B470E26F083F5C6AEB2C663AA39C` as one canonical tree.
- Tasks: Generated five fixed adjustment/control tasks per scene. Query strata are balanced 25 each across valid empty, one non-empty minimal set, multiple minimal sets, and no valid adjustment set. Production and independent solvers agreed on all 500/500 expected targets; versioned task records expose only query and target/grading hashes, while exact grading records remain under ignored generated data.
- Split: Froze exact 20 development / 80 holdout study IDs plus 4/16 sensitivity IDs. Stratification uses node count, edge-density band, assigned motif, Oracle-CPDAG unresolved-edge band, query stratum and noise family; maximum rounded marginal deviation is 1 against the preregistered gate of 2. `P1S000…P1S099` map one-to-one to graph-contract IDs `scene_100000…scene_100099`.
- Reproducibility: `scripts/build_p1_t18.py --check` regenerated and byte-compared all 480 ignored raw artifacts and every versioned T18 artifact. Dedicated T18 tests cover the execution boundary, population allocations, nesting, split, gold-answer exclusion, hashes and component-separated seeds.
- Boundary: Made zero API calls; did not execute SCD, LLM, Hybrid or H2; did not score or inspect method results on holdout. T18 authorizes only T19 offline semantic-story generation and blinded audit. Live semantic calls, H2 execution and P1 holdout evaluation remain false.
- Artifacts: `configs/t18_p1_generation.yaml`, `schemas/p1_t18_generation_v1.schema.json`, `src/fourgraph/p1_generation.py`, `scripts/build_p1_t18.py`, the four `data/manifests/t18_p1_*` artifacts, `reports/t18_p1_generation.md`, and `tests/test_p1_t18.py`.

## 2026-09-13 — T19 deterministic semantic stories and blinded stimulus QA

- Scope: Implemented the T17-controlled semantic-evidence layer over the frozen T18 SCM population. Alias assignment, partial-edge selection, shared clause ordering, full/partial/ambiguous story rendering, builder-view allowlisting, blinded panel construction, unblinding validation and byte replay are deterministic and independently seeded.
- Aliases: Generated 100 adapter-only maps from seven neutral `* index` codewords. Assignment uses only canonical node IDs, scene ID and the `semantic_aliases` seed stream—never graph position, edges, query or split. Public model input is exactly `{"story": ...}`; canonical mappings are applied only after a semantic response and are never model/reasoner-visible.
- Evidence doses: Generated 300 public stories. Across 684 true edge claims per variant, full contains 684 directional clauses, partial contains 367 directional clauses under per-scene round-half-up and 317 symmetric clauses, and ambiguous contains 0 directional plus 684 symmetric clauses. Each variant covers every true adjacency exactly once.
- Truth QA: A parser independent of structured clause metadata reads the exact public English text back into alias pairs/directions and checks it against each frozen Oracle DAG. Audit found zero false directions, zero nonedge direct claims, zero canonical IDs, zero arrow notation and zero generator/Oracle metadata in story text.
- Blinded QA: Built 20 panels from all and only frozen development scenes; each contains seeded A/B/C slots without scene/study ID, split, variant label, canonical mapping, truth graph or seed. Internal blinded text QA passed 20/20 scenes, 60/60 evidence-dose classifications and 80/80 binary quality checks with minimum naturalness 4/5. This is explicitly an internal implementation audit, not independent external human validation; an external reviewer remains recommended before a natural-language realism claim.
- Reproducibility: `scripts/build_p1_t19.py --check` rebuilds and byte-compares 501 ignored raw artifacts plus story/alias manifests, blinded panel, report and audit. The raw T19 tree is 843,760 bytes with SHA-256 `8DE2C1FD4C62341639459B023B8AB36B5236E56DABD78D48CBCD27458FC80A58`.
- Boundary: T19 made zero API calls and ran no SCD, LLM, reasoner, H1 or H2. Holdout story generation and automated truth QA were authorized, but no holdout story entered manual review and no holdout method result/score was accessed. Only `T20_H2_OFFLINE_IMPLEMENTATION_AND_CONFORMANCE` is now authorized; live H2/model execution and P1 holdout evaluation remain false.
- Artifacts: `configs/t19_p1_semantic_stories.yaml`, `schemas/p1_t19_public_story_v1.schema.json`, `src/fourgraph/p1_stories.py`, `scripts/build_p1_t19.py`, `data/reviews/t19_p1_blinded_review.jsonl`, the four `data/manifests/t19_p1_*` artifacts, `reports/t19_p1_semantic_stories.md`, and `tests/test_p1_t19.py`.

## 2026-09-14 — T20 H2 offline implementation and conformance

- Scope: Implemented H2 without touching the frozen T17–T19 artifacts. Added a strict semantic-preference contract, exhaustive global `H2-Forced` optimization over CPDAG consistent extensions, and `H2-Selective` with normalized best-versus-second margin plus conflict-mass abstention.
- Independent verification: The production solver enumerates binary orientations of unresolved edges; a separate reference solver enumerates topological orders. They agreed on all 150/150 forced outputs and all 3,000/3,000 decisions over the preregistered 5-by-4 selective threshold grid.
- Coverage: The valid suite is balanced at 30 cases for each node count 3–7 and each chain/fork/collider/mediator/diamond target motif, with 25 cases for each of six preference regimes. The validator rejected 30/30 malformed preference/graph inputs with registered error classes.
- Invariants: All 150 selected extensions preserve the parent node universe, skeleton, compelled directions and unshielded colliders and remain acyclic. Selective acceptance returns the exact forced DAG; abstention returns the exact parent CPDAG. All inputs remained byte-equivalent after evaluation.
- Diagnostic: Independent per-edge argmax was globally invalid in 39/150 cases, demonstrating why H2 requires global consistency. Across the full grid there were 1,783 accepts and 1,217 abstentions; these counts are conformance diagnostics, not threshold selection or efficacy evidence.
- Boundary: Made zero API calls, imported no provider SDK, accessed no P1 SCM/story, and ran no P1 development or holdout method. No threshold was selected. Only `T21_DEVELOPMENT_GRAPH_CONSTRUCTION_AND_THRESHOLD_SELECTION` is authorized next; P1 holdout remains sealed.
- Artifacts: `configs/t20_h2_conformance.yaml`, `schemas/semantic_preference_v1.schema.json`, `schemas/h2_decision_v1.schema.json`, `src/fourgraph/hybrid_h2.py`, `src/fourgraph/h2_reference.py`, `scripts/build_t20_h2_conformance.py`, three `data/manifests/t20_h2_*` artifacts, `reports/t20_h2_conformance.md`, `tests/test_hybrid_h2.py`, and `tests/test_p1_t20.py`.

## 2026-09-15 — T21 P1 development execution and failed threshold gate

- Scope: Executed only the 20 T18-frozen development scenes. Ran BOSS, deterministic projection and DirectLiNGAM; captured one semantic-preference response for every scene × full/partial/ambiguous variant and one standalone full-story LLM graph per scene.
- Live calls: Captured 80/80 OpenAI model responses using `gpt-5.4-nano-2026-03-17`; all validated on the first model attempt. Usage was 50,362 input, 25,080 output, zero reasoning and zero cached-input tokens. Before those calls, one request was rejected pre-inference because the new response schema lacked an explicit `type` beside `const`; it created no model output/token usage, the schema/hash pin was corrected, and the incident is retained in the audit. Raw prompts/provider responses are under ignored `results/raw/p1_t21/`.
- Graphs: Materialized 160 non-Oracle records before selective threshold materialization and 180 structural metric rows including grading-only development Oracle. H1 local orientation was graph-valid on 8/20 scenes; H2-Forced was valid on 20/20 scenes for every evidence variant.
- Development diagnostics: H2-Forced orientation precision was 0.7612 full, 0.6119 partial and 0.4627 ambiguous. Mean directed F1 was 0.6234 projected SCD, 0.7237 H2-Forced-Full, 0.8115 standalone LLM and 0.9937 DirectLiNGAM. These values are not holdout claims.
- Threshold gate: Evaluated all 20 frozen `(tau_margin, tau_conflict)` pairs using development graph truth only. The best precision was 0.90 at 0.04975 coverage (9/10 evaluable orientations), below the preregistered 0.95 requirement. No threshold was selected and no H2-Selective final artifacts were created.
- Boundary: No P1 holdout SCM/story/result, downstream task answer, downstream ranking or reasoner output was accessed. The correct terminal action is a versioned protocol amendment on development; T22 and T23 remain unauthorized.
- Artifacts: `configs/t21_p1_development.yaml`, two T21 prompts/schemas, `src/fourgraph/p1_t21.py`, `src/fourgraph/t21_openai_backend.py`, `scripts/run_p1_t21.py`, five `data/manifests/t21_*` outputs, `reports/t21_p1_development.md`, and `tests/test_p1_t21.py`.

## 2026-09-16 — T21 Amendment v2 development-only diagnosis

- Conformance: Generated 120 synthetic cases with no P1 content: 40 forward, 40 reverse and 40 association-only. Independent generation truth and a separate text parser agreed on 120/120 expected classes. The 12-case smoke and full suite both achieved 100% parse, first-attempt schema and class accuracy with frozen GPT-5.4 Nano and prompt v2.
- Development rerun: Reused the unchanged 20 T21-v1 full-story graph responses and retained exactly 60 prompt-v2 preference responses on the same 20 development scenes. H2-Forced orientation precision was 0.7761 full, 0.5970 partial and 0.4627 ambiguous. The best unchanged-grid selective candidate reached only 0.7368 precision at 0.0945 coverage; no threshold was selected.
- Fair-evidence comparators: Captured 40 logical standalone graph calls for partial/ambiguous stories in 42 API attempts. Mean directed F1 was 0.7039 partial and 0.4706 ambiguous, compared with frozen full 0.8115. Comparators were excluded from threshold selection.
- Oracle-skeleton diagnostic: Applied the same all-pair semantic signal to BOSS and Oracle CPDAG parents. Precision improved from 0.8060 to 0.9028 for full and 0.7164 to 0.8472 for partial, but neither reached 0.95. Both SCD skeleton quality and semantic orientation remain bottlenecks.
- Incidents: A terminal timeout left a child process alive and caused 18 extra successful duplicate responses before termination (78 successful prompt-v2 preference responses were billed for 60 logical responses retained). The ignored original log was preserved; a deterministic first-seen projection excluded all duplicates from science. One 429 rejection created no model response. Comparator requests were paced at 3.2 seconds/request; two validation retries were retained.
- Boundary/verdict: P1 holdout, downstream tasks/answers and reasoner were not accessed. Conformance passed, but the scientific threshold gate failed. Further prompt tuning, T22 and holdout execution are unauthorized under P1 v1.

## 2026-09-16 — T21 Amendment v3-A Edge-Selective protocol freeze

- Scope: Froze a versioned P1-v2 successor after the terminal T21-v2 gate failure. `G_HYBRID_H2_EDGE_SELECTIVE` may orient only undirected BOSS edges and cannot add/delete adjacencies or reverse compelled directions.
- Algorithm: Registered exact enumeration of parent-consistent DAG extensions, summed log Bernoulli semantic scores, fixed-temperature softmax weights, weighted direction stability, exact globally compatible candidate-subset selection and deterministic Meek R1–R4 closure. Every output mark must be labeled compelled, semantic-selected, closure-propagated or unresolved.
- Gate: Froze 20 threshold candidates from the 5×4 semantic-confidence/global-stability grid. Eligibility requires graph validity 1.0, end-to-end selective precision at least 0.95, at least 20 answered edges and coverage at least 0.20. False BOSS adjacencies count as errors; parent-compelled edges are excluded from semantic precision; downstream results cannot select thresholds.
- Cohorts: Existing 20 development scenes are method-engineering only. Registered, but did not generate, 20 new validation SCMs under seed 21301. Existing 80 holdout IDs remain unchanged and unopened.
- Boundary: API calls 0; validation scenes generated 0; Edge-Selective implementation 0; existing development reanalysis 0; holdout scene artifacts/results accessed 0. Only T21 v3-B offline implementation and synthetic conformance are authorized.
- Artifacts: `configs/p1_edge_selective_v2.yaml`, `schemas/p1_edge_selective_protocol_v2.schema.json`, `reports/t21_v3a_edge_selective_protocol.md`, `scripts/freeze_t21_v3a_edge_selective_protocol.py`, `data/manifests/t21_v3a_edge_selective_protocol_freeze.json`, and `tests/test_t21_v3a_edge_selective_protocol.py`.

## 2026-09-16 — T21 Amendment v3-B Edge-Selective offline implementation

- Implementation: Added versioned decision and maximally oriented partial-graph contracts, an exact credible-extension production solver, an independent topological-order/brute-subset reference solver, exact globally compatible subset selection, deterministic Meek R1–R4 fixed-point closure, strict output validation and per-edge provenance.
- Conformance: Generated 180 synthetic CPDAG/preference cases (3–7 nodes, six balanced preference regimes) and evaluated all 20 frozen threshold candidates. Production and reference agreed on 3,600/3,600 decisions; all outputs were graph-valid and all 180 inputs remained unchanged. The suite observed 3,284 semantic-selected, 579 closure-propagated and 6,897 unresolved marks. Six explicitly off-grid algorithmic probes also forced mutually incompatible high-confidence local directions and confirmed that both solvers choose the same maximum globally compatible subset; these probes cannot select a study threshold.
- Negative fixtures: 40/40 malformed thresholds, preferences or output artifacts were rejected with the registered fail-closed error code.
- Reproducibility: `scripts/build_t21_v3b_edge_selective_conformance.py --check` regenerated the valid suite, invalid suite, audit and report byte-for-byte.
- Boundary: API calls 0; validation scenes generated 0; P1 development/holdout scenes accessed 0; no SCD, LLM or reasoner execution; no study threshold selected. Only T21 v3-C offline generation and freeze of the new 20-scene validation cohort is authorized next.

## 2026-09-16 — T21 Amendment v3-C validation cohort generation

- Cohort: Generated exactly 20 prospective validation-only SCMs from seed 21301 using the frozen T18 linear non-Gaussian family. IDs are `P1V000–P1V019`, mapped one-to-one to `scene_110000–scene_110019`; they do not overlap the existing P1S development/holdout namespace.
- Balance: Node counts are 5/6/7 = 7/7/6; five assigned motifs = 4 each; noise families laplace/logistic/student-t = 7/7/6; four query strata = 5 each. Every Oracle CPDAG has at least two unresolved edges.
- Data/tasks: Generated raw and standardized N=2000 observations for every scene. Each scene has the frozen five graph-sensitive tasks; production and independent solvers agreed 100/100. Public task manifests contain queries and target commitments, not gold answers.
- Stories: Deterministically generated 60 full/partial/ambiguous stimuli with the T19 templates and seed 21301. Automated truth checks passed; public manifests contain only hashes/counts, while story text, alias mappings and truth remain under the ignored generated tree.
- Reproducibility: 180 raw files and six versioned output/report artifacts are hash-frozen; `scripts/build_t21_v3c_validation.py --check` reproduced them byte-for-byte.
- Boundary: API calls 0; semantic model/SCD/H1/H2/reasoner execution 0; threshold selection false; existing development/holdout raw artifacts accessed 0. T21 v3-D is authorized next, but the final 80-scene holdout remains sealed.

## 2026-09-16 — T21 Amendment v3-D validation gate

- Preflight: Froze the validation config and runner before live execution. Offline preflight ran BOSS on 20/20 P1V scenes, rendered 60 prompts, found zero cached responses and confirmed zero existing-development/final-holdout access.
- Live semantic execution: GPT-5.4 Nano returned 60/60 structured semantic-preference responses in 60 attempts with zero validation retry. Captured usage was 46,210 input tokens, 11,726 output tokens and zero reasoning/cached-input tokens. Raw provider logs remain under ignored `results/raw/p1_t21_v3d_validation/`.
- Gate: Evaluated exactly 20 frozen `(tau_semantic, tau_global)` candidates over 60 scene-variant units. Graph validity was 1.0 for every candidate. No candidate met all requirements: precision ≥0.95, answered edges ≥20 and coverage ≥0.20.
- Best precision-first result: 83/97 correct orientations = 0.8556701031 precision at 97/213 = 0.455399061 coverage; 13 false BOSS adjacencies were oriented. Direct semantic directions were 70/79 correct and closure-propagated directions 13/18 correct.
- Verdict: No threshold selected; selected-graph manifest is intentionally empty. Validation tasks/answers, existing development results and final holdout artifacts were not accessed. Only T21 v3-E terminal decision is authorized; T22 and final holdout execution remain forbidden.
- Replay incident: The first `--check` exposed that `new_api_calls_last_resume` was run-local (60 live versus 0 from cache), although all scientific manifests matched. Audit schema v2 removed that non-canonical field, preserved the original preflight/live runner hash, recorded a replay-only memoization amendment with `scientific_inputs_prompts_responses_scoring_changed: false`, and then passed byte-for-byte replay without any new API call.

## 2026-09-19 — T21 Amendment v3-E terminal closure

- Decision: Closed P1-v2 with `STOP_P1_V2_BEFORE_FINAL_HOLDOUT`. The preregistered validation result remains 83/97 correct (`0.8556701031`) at `0.455399061` coverage versus the required `0.95` precision; no threshold was selected.
- Integrity: Hash-pinned 70 versioned T21 v2/v3 artifacts without changing them. The selected-graph manifest remains empty and the closure reproduces byte-for-byte with `scripts/finalize_t21_v3e.py --check`.
- Boundary: Made zero API calls, accessed no downstream answers or final-holdout method results, and did not authorize T22. The existing 80-scene holdout remains sealed; the failed gate will not be lowered and the same validation cohort will not be retuned.
- Successor: Authorized design only for P1-v3 Evidence-Selective Hybrid. Frozen starting choices are GPT-5.4 Nano, whole-graph semantic calls and Bootstrap-BOSS primary; the SCD ensemble is deferred. No Bootstrap run, new cohort generation or semantic call is yet authorized.

## 2026-09-19 — P1-v3 Evidence-Selective protocol freeze

- Statistical design: Frozen Bootstrap-BOSS as the sole primary statistical method. Each study scene will use 200 bootstrap resamples, each retaining N=2000 rows sampled with replacement and standardized independently. Every pair records absent/undirected/A→B/B→A frequencies over all runs; five adjacency and three direction thresholds form 15 preregistered candidates. The SCD ensemble is deferred to a later robustness experiment.
- Semantic design: Retained `gpt-5.4-nano-2026-03-17` and whole-graph batching. Frozen six paraphrases balanced 3–3 by variable order, strict cause/effect/quote output, deterministic normalization, Very High/High/Medium/Uncertain/Conflict agreement classes and exact-story evidence validation. Only empirically safe Very High/High groups may auto-orient; self-reported probability is not confidence.
- Hybrid/risk design: Frozen statistical veto, downgrade of unstable directions to undirected, fail-closed invalid-PDAG handling, global consistency, source-labeled Meek closure and edge evidence ledgers. Selection requires familywise risk control with α=0.05, δ=0.05 and coverage lower bound at least 0.20; failure stops without gate reduction or holdout access.
- Cohorts/boundary: Historical 20-scene development and 20-scene P1V validation are diagnostics only. New method-development/calibration/validation scene counts require prospective power simulation and disjoint splits. This freeze ran zero bootstraps, generated zero scenes, made zero API calls and left the 80-scene holdout sealed. Only offline Bootstrap-BOSS implementation and synthetic conformance are authorized.
- Artifacts: `configs/p1_evidence_selective_v1.yaml`, four JSON contracts, the six-prompt bundle, report, deterministic freeze script, audit and tests.

## 2026-09-19 — P1-v3 Bootstrap-BOSS offline implementation and conformance

- Implementation: Added deterministic SHA-256-derived `PCG64DXSM` row resampling, size-N sampling with replacement, independent column standardization, a strict 200-run aggregator and completed-PDAG validation. Each unordered pair records absent/undirected/A→B/B→A counts and unconditional rates; conditional direction rates are diagnostic only.
- Parent construction: Applied the frozen five adjacency × three direction thresholds. Weak edges are excluded, stable directions retained and unstable directions downgraded to undirected. Every thresholded parent must have a consistent DAG extension; invalid parents fail without repair. Versioned aggregate, edge-evidence and parent contracts were added.
- Conformance: Built 60 synthetic cases spanning stable undirected, unstable adjacency, stable forward/reverse, direction conflict and usually-absent regimes over 3–7 nodes. Production/reference aggregation agreed 60/60 and parent graphs 900/900. Run-order invariance, node-input-order normalization and input immutability passed 60/60; 30/30 malformed cases, including non-completed PDAGs, failed closed.
- Boundary: Aggregated 12,000 synthetic graph-state fixtures but loaded zero study observations and started neither Tetrad nor BOSS. Generated zero successor scenes, made zero API calls and accessed no historical method result or final holdout. Only offline semantic-reliability/statistical-veto conformance is authorized next.

## 2026-09-19 — P1-v3 semantic reliability and statistical-veto offline conformance

- Implementation: Added a strict whole-graph response validator, exact directional-quote checks against the supplied story, deterministic `A_TO_B`/`B_TO_A`/`UNDETERMINED` normalization, six-vote agreement classification, empirical-reliability records and the frozen statistical-veto decision table.
- Conformance: Generated 90 synthetic whole-graph cases with two requested pairs each. Production and independently structured reference logic agreed on 180/180 edge classifications. Across all six votes, 810 exact directional quotes and 270 valid null-evidence abstentions passed validation; 48/48 malformed responses failed closed.
- Reliability and veto: Nine synthetic reliability groups reproduced their registered correct/total counts, counted false adjacencies as errors and remained `pending_risk_control`. Production/reference veto decisions agreed 36/36; weak/absent statistical edges were never semantically revived, and diagnostic reliability never self-certified.
- Reproducibility: `scripts/build_p1_v3_semantic_veto_conformance.py --check` reproduces all manifests, audit and report byte-for-byte.
- Boundary: API/model calls 0; BOSS/Bootstrap runs 0; study observations and historical cohorts accessed 0; successor scenes generated 0; Oracle/final holdout access 0. Only prospective power and cohort design is authorized next; study execution remains forbidden.

## 2026-09-19 — P1-v3 prospective power and independent-cohort design

- Inference unit: Froze the scene as the independent unit. Every semantic group/candidate produces a bounded within-scene error fraction, so multiple directions from one SCM cannot create pseudo-replication.
- Risk allocation: Split total `δ=0.05` into `0.025` for six semantic calibration groups and `0.025` for fifteen statistical-threshold candidates. Registered one-sided Hoeffding–Bentkus tests with Bonferroni correction, target error `0.05` and coverage `0.20`.
- Power: At 280 contributing calibration scenes, prospective power is `0.8486` for a true 1% error method. At 340 contributing validation scenes it is `0.8716`. Coverage power at true coverage 0.30 is above 0.80. These are planning assumptions, not observed results.
- Cohorts: Planned 40 method-development, 400 semantic-calibration and 400 one-time threshold-validation scenes, with separate namespaces/seeds and exact stratification margins. Calibration cannot select thresholds; validation cannot redefine semantic reliability.
- Feasibility envelope: Full later execution would require 168,000 Bootstrap-BOSS fits and 15,120 whole-graph semantic calls, so a runtime/cost pilot is mandatory before authorization.
- Boundary: Generated no scene, observation or exact scene-ID manifest; ran no BOSS/bootstrap; made no API call; accessed no historical cohort or final holdout. Only offline generator/split implementation and synthetic conformance is authorized next.

## 2026-09-19 — P1-v3 successor generator/split offline conformance

- Implementation: Added a deterministic exact-marginal allocator, synthetic-only linear non-Gaussian SCM blueprint generator, reserved-namespace guard and independent SHA-256 allocation reference. The frozen real role arithmetic/ranges/seeds are validated without materializing IDs.
- Synthetic suite: Generated 24 in-memory/versioned blueprint summaries across `SYNDEV`, `SYNCAL` and `SYNVAL`. Exact node/motif/noise/query margins passed 12/12 checks; generation replay matched 24/24 and seed perturbation changed 3/3 role fixtures.
- Semantics: Every synthetic DAG met connectivity, motif, CPDAG-uncertainty and query-stratum constraints. Production/reference task solvers agreed 120/120 targets. No observation arrays or semantic stories were generated.
- Failure handling: 30/30 malformed count, namespace, range-overlap and seed fixtures failed closed. Reserved `P1V3D/C/T` namespaces cannot be used by this offline module.
- Boundary: Real successor IDs/scenes 0; observation rows 0; Bootstrap/BOSS runs 0; API calls 0; historical/final-holdout access 0. Only offline runtime/cost-pilot design is authorized next.

## 2026-09-19 — P1-v3 runtime/cost pilot offline design

- Scope: Froze an engineering-only synthetic pilot with 9 planned scenes, 9 deterministic replays, 3 excluded BOSS warm-ups, 270 measured Bootstrap-BOSS fits and 108 whole-graph GPT-5.4 Nano calls. No workload was executed.
- Projection: Registered extrapolation to 840 successor scenes, 168,000 BOSS fits and 15,120 semantic calls using scene-stratified median, p95 and leave-one-scene-out ranges with a 1.25 reserve multiplier.
- Gates: Required deterministic generation, at least 268/270 successful measured BOSS fits and at most 1% failure, projected single-worker runtime at most 168 hours, 108/108 API cases, 100% final schema success, at least 95% first-attempt schema success, at most 5% retry, exact snapshot and registered cost/storage limits.
- Cost integrity: Set a USD 1.50 pilot cap but did not invent or fetch current pricing offline. A later preflight must hash-pin the official rate card, remaining approved budget and machine/software environment.
- Boundary: Materialized pilot scenes 0; observation rows 0; BOSS/bootstrap runs 0; semantic API calls 0; successor scenes 0; historical/final-holdout access false. Only offline preflight freeze is authorized next.

## 2026-09-19 — P1-v3 runtime/cost pilot offline preflight

- Identity: Froze nine exact synthetic pilot IDs and blueprint hashes with 45/45 task-solver agreements; selected six semantic timing IDs deterministically. Generated zero observations and stories.
- Runtime: Pinned runner/planning/backend/prompt/schema hashes and captured CPython 3.10.21, OpenAI SDK 3.6.0, JPype 1.6.0, JVM 21.0.10, Tetrad jar hash, 10-core/16-thread CPU, RAM and disk snapshot. Java PATH/JAVA_HOME are absent, so the exact conda JVM DLL is required.
- Credentials: Captured only `OPENAI_API_KEY_present: true`; no secret value entered any artifact.
- Cost: Pinned the existing higher project rate schedule solely as a conservative offline accounting ceiling and USD 1.50 as the dedicated pilot budget. Did not claim it is current Nano pricing; official price and remaining platform balance remain live-execution blockers.
- Boundary: BOSS/bootstrap runs 0, API calls 0, observation rows 0, stories 0, successor scenes 0, holdout access false. Preflight is frozen but `execution_ready: false`; only a separate authorization checkpoint is allowed next.

## 2026-09-19 — P1-v3 execution-authorization checkpoint

- Official rate: Verified GPT-5.4 Nano Standard pricing from OpenAI at USD 0.20/M input, 0.02/M cached input and 1.25/M output; confirmed snapshot `gpt-5.4-nano-2026-03-17`.
- Balance: The official organization-cost endpoint requires an Admin key. The available project key received HTTP 403 on one read-only attempt; no model request or tokens were generated. Current spend/balance therefore remains unverified.
- Adapter: Added a separately hash-pinned semantic adapter with worst-case reservation, required usage telemetry, exact cost accounting and fail-closed USD 1.50 cap. Its guarded entrypoint checks authorization before any workload.
- Decision: Frozen `DENY_PENDING_BALANCE_VERIFICATION`; only a balance-attestation amendment is permitted. Observations/BOSS/semantic calls/successor generation/holdout access remain zero.

## 2026-09-19 — P1-v3 balance-attestation amendment

- User attestation: Recorded USD 5.52 current spend, USD 15.00 project limit, hard limit off, no prepaid credits and expected reset 2026-09-30. No account identifier, API key or screenshot was stored.
- Arithmetic: Exact headroom is USD 9.48, which is 6.32× the frozen USD 1.50 pilot cap; technical budget gate passed.
- Safety: Platform hard-limit absence and concurrent-spend risk are explicit. Frozen internal controller remains mandatory; re-attestation is required after 24 hours or reset.
- Boundary: This is readiness evidence, not an execution order. Model/API calls, tokens, observations, BOSS runs, successor generation and holdout access remain zero.

## 2026-09-19 — P1-v3 final runtime/cost pilot GO/NO-GO

- Decision: Froze `GO_READY` because every blocking identity, dependency, environment, rate, budget-controller, attested-headroom and holdout-seal gate passed at decision time.
- Scope: Exactly 9 synthetic IDs, 9 generator replays, 3 excluded BOSS warm-ups, 270 measured fits, 108 semantic calls, at most 120 attempts and USD 1.50 API spend. The 840-scene study is explicitly excluded.
- Safety: Platform hard limit remains off; internal reservation/accounting and runtime spend freshness are mandatory. Attestation expires after 24 hours or project reset.
- Boundary: GO is eligibility, not execution. Live authorization stays false; model/API calls, tokens, observations, BOSS runs, successor scenes and holdout access remain zero.

## 2026-09-23 — P1-v3 runtime/cost pilot execution

- Authorization: Re-attested unchanged spend USD 5.52 / USD 15.00 (headroom USD 9.48), reverified the frozen Nano snapshot/rates, and froze pilot-only live authorization. The 840-scene study and final holdout remained forbidden.
- Generator/BOSS: Materialized 9 pilot scenes, 18,000 rows and 27 stories; all 9 observation replays matched. The recorded recovery run completed 270/270 measured BOSS fits after 3 warm-ups; median fit time 0.0117 s and the 168,000-fit single-worker projection with 1.25 reserve was 0.69 h.
- Incident: The first pass completed 3 warm-ups + 270 BOSS fits but lost phase metrics when OpenAI rejected a provider schema missing an explicit `type` beside `const`. The incident and 273 extra uncheckpointed runs are retained; provider-only schema normalization and phase checkpointing were added without changing the frozen scientific validator.
- Semantic stop: Only 3/108 logical calls completed. `SYNPILOT003:full:P4` failed all three registered attempts because returned cause/effect conflicted with the exact evidence quote. Nine model responses plus one provider-rejected request cost USD 0.006996; 6,622 input and 4,537 output tokens were recorded.
- Verdict: `REDESIGN_REQUIRED`. Artifacts reproduce byte-for-byte. No full-study cost projection was made from the incomplete failure-selected sample; no successor scene or holdout was opened.

## 2026-09-23 — P1-v3 pilot v2 stable-pair offline conformance

- Contract change: Replaced model-authored `cause/effect` with immutable per-pair A/B anchors and one direction label (`A_TO_B`, `B_TO_A`, `UNDETERMINED`). Code now derives cause/effect after strict evidence validation.
- Prompt/schema: Added six balanced P1–P6 formulations whose mention order may change but whose A/B meanings never change. The strict provider schema explicitly types `schema_version` and forbids extra root/judgment fields.
- Conformance: Passed 120/120 valid whole-graph fixtures balanced across 5/6/7 nodes and full/partial/ambiguous labels; 1,840 pair judgments and 720 prompt renders. Production, independent reference and expected targets agreed in every case, including shuffled response order.
- Failure coverage: Both validators rejected 84/84 malformed fixtures, including missing/duplicate/unknown pair IDs, invalid labels, non-exact or association quotes, direction–quote contradictions and reintroduced `cause/effect` fields.
- Boundary: API/model calls 0, BOSS/bootstrap runs 0, successor scenes 0 and holdout access false. Live smoke remains forbidden; only a separate v2 preflight freeze is authorized next.

## 2026-09-23 — P1-v3 pilot v2 preflight freeze

- Exact inputs: Deterministically regenerated and froze six pilot scenes, six stable-pair manifests, 18 story inputs and 108 exact whole-graph prompts. Expected completed output cardinality is 1,656 pair judgments.
- Smoke: Froze 12 exact calls: P1–P6 on `SYNPILOT004/full` (5 nodes) and `SYNPILOT006/ambiguous` (7 nodes). Their cache identities are an ordered subset of the full 108 and must be reused later.
- Runner: Pinned a fail-closed runner with SDK retries disabled, only 429/5xx/connection/timeout application retries, no corrective retry after semantic-contract errors, 18 RPM pacing, 120-attempt global ceiling and append-only duplicate-safe cache.
- Budget: Pinned Nano snapshot/decoding/schema/rate card and the USD 1.50 hard cap with pre-call reservation. Both official-rate reverification and a fresh project-spend attestation are required before any live authorization.
- Verification: All dependency, prompt, pair, cache-identity and output hashes reproduce byte-for-byte. The execute path without a separate authorization artifact fails before client construction.
- Boundary: API/model calls 0, BOSS/bootstrap runs 0, successor scenes 0, historical/final-holdout access false. Next step is a separate live-authorization checkpoint; smoke and full execution remain forbidden.

## 2026-09-23 — P1-v3 pilot v2 live-authorization checkpoint

- Re-attestation: Ghi nhận xác nhận mới của người dùng rằng project `causal_builder` vẫn ở USD 5,52 / USD 15,00, còn USD 9,48 headroom; không lưu API key hoặc project identifier.
- Rate waiver: Theo yêu cầu rõ ràng của người dùng, không truy vấn lại official rate. Checkpoint tái sử dụng rate card Nano đã đóng băng và ghi rõ rủi ro rate có thể thay đổi, được giới hạn bởi phạm vi 12 calls, cap nội bộ USD 1,50 và kiểm tra Usage sau smoke.
- Authorization: Chỉ đúng 12 call trong frozen smoke manifest đủ điều kiện chạy. Full 108, BOSS/bootstrap, sinh successor cohort và final holdout tiếp tục bị khóa; không tự động chuyển giai đoạn.
- Boundary: Checkpoint không chạy workload, dùng 0 API/model calls và 0 tokens. Một lệnh chạy smoke riêng vẫn bắt buộc; authorization hết hạn sau 24 giờ hoặc khi project reset.
- Verification: Artifact và audit tái sinh byte-for-byte; runner chấp nhận mode smoke nhưng từ chối mode full.

## 2026-09-23 — P1-v3 pilot v2 smoke execution

- Execution: Chạy đúng 12 frozen calls gồm P1–P6 trên `SYNPILOT004/full` và `SYNPILOT006/ambiguous`; không mở rộng sang full 108.
- Contract: 12/12 responses hoàn tất ngay attempt đầu, 186/186 pair judgments vượt strict stable-pair/schema/pair-coverage/evidence-quote validation; không retry hoặc terminal failure.
- Telemetry: 9.212 input tokens, 0 cached-input tokens, 4.520 output tokens, 0 reasoning tokens; median latency 3.533,5 ms, maximum 8.056 ms.
- Cost: USD 0,0074924 theo frozen rate card, thấp hơn cap USD 1,50. Đây là engineering smoke measurement, chưa phải scientific accuracy result.
- Boundary: Full 108, BOSS/bootstrap, successor cohorts, historical cohorts và final holdout vẫn chưa được mở. Full run cần authorization checkpoint riêng.
- Verification: Smoke scores/audit/report tái sinh byte-for-byte từ append-only raw cache mà không gọi lại API.

## 2026-09-23 — P1-v3 pilot v2 full-108 authorization checkpoint

- Authorization: Người dùng cấp quyền hoàn tất frozen 108-call semantic pilot; checkpoint pin chính xác 12 successful smoke cache entries và cho phép tối đa 96 logical calls mới.
- Cache semantics: Runner phải chạy `mode=full` trên cả 108 inputs và tự bỏ qua 12 cache entries. Không dùng `--call-limit 96`, vì tham số đó cắt logical target list thay vì giới hạn số call mới.
- Budget: Smoke đã dùng USD 0,0074924; còn USD 1,4925076 trong shared internal cap USD 1,50. Conservative project headroom sau smoke là USD 9,4725076, nhưng không quan sát concurrent external spend.
- Boundary: Checkpoint dùng 0 API calls/tokens và chưa bắt đầu full execution. BOSS/bootstrap, successor cohorts, historical cohorts và final holdout vẫn bị khóa.
- Verification: Authorization/audit/report tái sinh byte-for-byte; runner chấp nhận artifact cho full mode mà không khởi tạo live workload.

## 2026-09-23 — P1-v3 pilot v2 full-108 execution — stopped fail-closed

- Cache reuse: Runner tái sử dụng đủ 12 smoke responses, sau đó tạo 8 provider responses mới. Bảy response mới hợp lệ; response thứ tám dừng execution tại `SYNPILOT003:partial:P2:v2`.
- Terminal failure: Model chọn direction mâu thuẫn với exact evidence quote. Strict validator phân loại `StablePairContractError: direction conflicts with evidence_quote`; đây là lỗi semantic non-retryable nên không corrective retry.
- Completion: 19/108 logical calls có valid response; 88 chưa được bắt đầu và tổng cộng 89 chưa có valid response. Có 291 validated pair judgments trước khi dừng.
- Telemetry: Cumulative 15.249 input tokens, 7.365 output tokens, 0 reasoning tokens; tổng cost USD 0,01225605, trong đó 8 new responses tốn USD 0,00476365.
- Verdict: `STOPPED_FAIL_CLOSED_REDESIGN_REQUIRED`; không ngoại suy full-pilot cost từ incomplete failure-selected sample và không tiếp tục 88 calls còn lại.
- Boundary: Không chạy BOSS/bootstrap, không sinh successor cohort, không truy cập historical/final holdout, không đổi prompt/model/validator/gate trong lượt chạy.
- Verification: Stopped-run scores/audit/report tái sinh byte-for-byte từ append-only cache mà không gọi thêm API.

## 2026-09-23 — P1-v3 pilot v3 successor protocol — per-call INVALID abstention

- Decision: Giữ nguyên Nano snapshot, prompt/schema v2, 108 inputs, decoding và rate card; chỉ thay outcome handling cho completed response vi phạm semantic contract.
- Policy: Response vi phạm được gắn `INVALID`, không corrective retry, không recall, không sửa direction theo quote và không dùng bất kỳ direction nào từ whole-graph response đó; runner tiếp tục input kế tiếp.
- Lineage: Tái sử dụng nguyên trạng 20 observations từ v2 gồm 19 `VALID` và 1 `INVALID`; chỉ 88 inputs chưa từng gọi còn lại. Invalid response vẫn nằm trong mọi denominator.
- Metrics frozen: valid-response rate, self-contradiction rate, invalid-response rate, call coverage, pair coverage, coverage lost, input/cached/output/reasoning tokens và incremental/total cost.
- Budget: Không reset cap; cumulative v2 cost USD 0,01225605, còn USD 1,48774395 và 100 provider-attempt slots cho 88 unstarted inputs.
- Boundary: Hoàn toàn offline; 0 API calls, successor raw cache chưa tồn tại, live execution false; BOSS/bootstrap, cohorts và holdout vẫn khóa.

## 2026-09-23 — P1-v3 pilot v3 live-authorization checkpoint

- Authorization: Cấp eligibility cho đúng 88 frozen inputs chưa từng gọi; checkpoint không tự động bắt đầu execution.
- Parent evidence: Pin 20 responses v2 gồm 19 `VALID` và 1 `INVALID`; không recall, retry, repair hoặc sử dụng direction từ parent INVALID.
- Budget: Shared cap vẫn USD 1,50; cumulative v2 cost USD 0,01225605, còn USD 1,48774395. Conservative project headroom là USD 9,46774395; concurrent external spend vẫn là limitation được công bố.
- Attempts: Giữ ceiling 120 attempts tính cả parent; 20 attempts đã dùng, còn 100 slots cho 88 unstarted calls và transport retries đăng ký trước.
- Boundary: Checkpoint dùng 0 API calls/tokens; successor cache vẫn trống. BOSS/bootstrap, successor cohorts, historical cohorts và final holdout tiếp tục bị khóa.
- Verification: Authorization/audit/report tái sinh byte-for-byte; runner chấp nhận artifact nhưng execution vẫn cần lệnh riêng.

## 2026-09-24 — P1-v3 pilot v3 remaining-88 execution

- Completion: Runner tái sử dụng 20 parent responses và gọi đúng 88 unstarted inputs; đủ 108/108 inputs có đúng một observed response, không transport retry.
- Reliability: 98 `VALID`, 10 `INVALID`; valid-response/call coverage 90,74%, self-contradiction 9/108 = 8,33%, overall INVALID 10/108 = 9,26%.
- Coverage: 1.488/1.656 pair opportunities usable = 89,86%; mất 168 pair opportunities = 10,14% vì whole-graph response INVALID. Không direction nào từ INVALID được sử dụng.
- Diagnostics: INVALID phân bố full=2, partial=8, ambiguous=0; P1=2, P2=1, P5=3, P6=4. Chín lỗi direction–quote conflict và một lỗi quote không chứa đủ hai alias; đây không phải selection gates.
- Telemetry: 83.418 input tokens, 39.255 output tokens, 0 cached/reasoning tokens; median latency 3.127 ms, max 8.056 ms.
- Cost: Successor increment USD 0,05349630; cumulative USD 0,06575235, thấp hơn shared cap USD 1,50.
- Verdict: `COMPLETE_MEASUREMENT_AVAILABLE`; không tự động scale lên 840 scenes vì chưa preregister scale-up gate cho observed INVALID rate. BOSS/bootstrap, cohorts và final holdout vẫn khóa.

## 2026-09-24 — Pair-level offline re-score của 1.656 judgments

- Separation: Giữ response-level validity 98/108 = 90,74% nhưng re-score từng judgment độc lập thay vì loại toàn bộ whole-graph response.
- Pair validity: 1.645/1.656 votes hợp lệ = 99,34%; chỉ 11 votes INVALID (10 direction–quote conflicts, một missing-alias quote). Coverage loss thực ở pair level là 0,66%, không phải conservative whole-response loss 10,14%.
- Aggregation: 1.656 votes tạo 276 scene–story–pair groups. Có 269 groups đủ sáu valid votes và 7 `incomplete_invalid`; INVALID không bị đổi thành `UNDETERMINED`.
- Agreement: 7 very-high, 4 medium, 258 uncertain, 7 incomplete-invalid; không có high/conflict trong pilot này. Chỉ preregistered very-high/high được publish.
- Oracle scoring: 7 published directions, đúng 7/7 nhưng coverage chỉ 7/276 = 2,54%. Đây là engineering-pilot estimate trên sáu synthetic scenes, không phải calibrated reliability hoặc scale-up evidence.
- Boundary: Hoàn toàn offline, không gọi API, không sửa raw responses, không chạy BOSS/bootstrap, không sinh cohort hoặc truy cập holdout.

## 2026-09-24 — Cause/effect successor paired diagnostic (108 inputs)

- Controlled change: Giữ nguyên GPT-5.4 Nano snapshot, sáu pilot scenes, ba story variants, sáu prompt variants và whole-graph batching; chỉ thay model output từ `A_TO_B/B_TO_A/UNDETERMINED` sang `DIRECTED/NO_EVIDENCE/PROCESSING_UNCERTAIN` với public `cause/effect/evidence_quote`. Code thực hiện deterministic A/B mapping.
- Offline gate: Synthetic conformance đạt 96/96 production-reference agreements, 96/96 invalid mutations bị cả hai implementation từ chối và 576 prompt renders không lộ canonical IDs; zero API calls.
- Execution: Hoàn tất đúng 108 logical inputs với 110 provider attempts; hai transport errors được retry theo policy. Tổng 92.040 input tokens, 60.066 output tokens, zero reasoning/cached tokens; accounted cost USD 0,0934905.
- Pair validity: 1.336/1.656 judgments hợp lệ; 320 invalid gồm 304 false `NO_EVIDENCE`, 14 uncertain quotes không nhắc đủ hai biến và hai cause/effect–quote contradictions. Có 17/108 responses sạch hoàn toàn.
- Paired result: Baseline có 258 uncertain, 7 incomplete-invalid và 7 published directions; successor có 167 uncertain, 95 incomplete-invalid và 14 published directions. Vì phần lớn mức giảm uncertain chuyển thành invalid nên không được diễn giải là cải thiện 91 cases.
- Useful change: Trên 64 groups mà story nói direction rõ, số publish tăng 7/64 lên 14/64; 14/14 direction mới publish đúng Oracle. Ambiguous-direct và no-direct-evidence vẫn có zero published direction, nên không thấy tăng false-direction trong pilot.
- Boundary: Đây là paired engineering diagnostic trên cùng pilot inputs, không phải independent confirmation. Không chạy BOSS/bootstrap, không sinh cohort và không truy cập final holdout.

## 2026-09-24 — Freeze protocol so sánh Single-BOSS và Bootstrap-BOSS

- Scientific decomposition: Khóa bốn nhánh A0/A1/B/C. A0 chỉ là historical context; A1–B cô lập thay đổi semantic pipeline; B–C là primary comparison cô lập statistical parent.
- Cohorts: Đăng ký development 40, calibration 400, validation 400 theo scene độc lập; existing final holdout 80 scene tiếp tục sealed và exact successor IDs chưa được materialize.
- Statistical protocol: Single-BOSS dùng cấu hình cũ; Bootstrap-BOSS dùng 200 resamples N=2000 và lưới 5 adjacency × 3 direction thresholds. Invalid parent candidate phải fail, không repair.
- Semantic protocol: Giữ `gpt-5.4-nano-2026-03-17`, full story, sáu prompt cân bằng và cause/effect/evidence quote; một common union-edge cache được dùng lại giữa B/C. Pair invalid không làm mất pair hợp lệ khác.
- Risk control: Khóa ba tier certified-auto/review-required/sensitivity-only. Chỉ certified-auto với precision lower bound ≥0,95, common-universe coverage lower bound ≥0,20 và graph validity 100% mới được tự động orient.
- Resources: Đăng ký ceiling 840 Single-BOSS fits, 168.000 Bootstrap-BOSS fits và tối đa 18.240 semantic logical calls; chưa tiêu thụ bất kỳ tài nguyên nào ở freeze.
- Verification: Manifest/audit/report tái sinh byte-for-byte; 5/5 test protocol đạt. Evidence boundary: 0 API, 0 BOSS, 0 Bootstrap-BOSS, 0 cohort, 0 observations và holdout chưa truy cập.

## 2026-09-24 — A1/B/C offline implementation và synthetic conformance

- Implementation: Thêm common union-edge semantic cache, strict six-vote/risk-tier validation, global compatible-extension selection, Meek closure, per-edge provenance và ba coverage denominators.
- A1: Giữ nguyên old self-reported-probability H2 và threshold `tau_semantic=0,999`, `tau_global=0,95`; không retune.
- Controlled comparisons: A1/B bị buộc dùng cùng Single-BOSS parent; B/C bị buộc dùng cùng semantic-cache hash và chỉ được khác statistical parent. A0 tiếp tục descriptive-only.
- Synthetic suite: 30 scene fixtures; production/reference khớp 30/30 A1, 30/30 B và 420/420 valid C branches. Mỗi scene có đúng 15 Bootstrap threshold slots, trong đó một invalid slot fail mà không repair.
- Contracts: 420/420 B/C cache-identity checks, 30/30 A1/B parent-identity checks, 450/450 coverage checks và 36/36 malformed mutations bị từ chối.
- Boundary: 0 cohort scenes, 0 observations, 0 Single-BOSS fits, 0 Bootstrap-BOSS fits, 0 semantic API calls, final holdout chưa truy cập.

## 2026-09-24 — Successor exact identity/split freeze

- Exact roles: Đóng băng `P1V3D000–039`, `P1V3C000–399`, `P1V3T000–399` tương ứng development 40, calibration 400 và validation 400.
- Identity plan: Mỗi dòng pin contract scene ID, bốn stratification assignments, một story-template-instance ID và sáu component seeds; chưa chứa DAG, SCM, Oracle, observation hoặc story.
- Allocation: 12/12 exact marginal checks và 12/12 independent SHA-256-rank reference checks đạt; deterministic replay đạt 840/840.
- Isolation: 840 study IDs, 840 contract scene IDs, 840 story instances và 5.040 component seeds đều unique; không overlap role.
- Fail closed: Materialization guard đạt 3/3 role checks và 40/40 malformed fixtures bị từ chối.
- Boundary: identity plans=840 nhưng real scene artifacts=0, graphs=0, observations=0, stories=0, BOSS/Bootstrap=0, API=0; final holdout 80 scene vẫn sealed.

## 2026-09-24 — Comparison-specific runtime/cost pilot checkpoint

- Scope: Đăng ký 9 engineering-only identities `CMPILOT000–008`, tách hoàn toàn khỏi 840 successor identities; chưa materialize bất kỳ scene nào.
- Workload frozen: 9 Single-BOSS fits, 3 excluded warmups, 270 measured Bootstrap-BOSS fits (30/scene), 135 parent builds, 18 A1 calls, 108 shared B/C calls và 54 non-edge diagnostic calls. Ceiling là 180 logical calls/200 provider attempts.
- Rate: Xác minh OpenAI Standard/default pricing ngày 24/09/2026 ở mức USD 0,20/M input, 0,02/M cached input và 1,25/M output cho GPT-5.4 Nano.
- Planning estimate: Ngoại suy usage pilot v4 cho khoảng USD 0,1558175/180 logical calls hoặc USD 0,1699827/200 attempts; reserve 2× là USD 0,3399655, không phải hard cap.
- Verdict: `DENY_PENDING_FRESH_BALANCE_AND_LIVE_PREFLIGHT`. Spend attestation ngày 19/09 đã stale theo cửa sổ 24 giờ và comparison runner/live preflight chưa được hash-freeze.
- Boundary: 0 generated scenes, 0 BOSS, 0 Bootstrap-BOSS, 0 API, không truy cập final holdout; 5/5 test chuyên biệt và byte-exact replay đạt.

## 2026-09-24 — Comparison live runner/preflight và fresh balance attestation

- Runner: Xây `run_p1_v3_comparison_runtime_cost_pilot.py` với phase cache/resume, exact 9/270/180 workload guards, 200-attempt ceiling, B/C response reuse, transport-only retry và fail-closed authorization check.
- Pilot aggregate boundary: 30-run stability aggregate chỉ mang nhãn engineering runtime/cost; production Bootstrap evidence vẫn bắt buộc đúng 200 runs/scene.
- Platform attestation: `causal_builder` spend USD 5,68 / limit USD 15,00, headroom USD 9,32, reset dự kiến 2026-09-30. Nano snapshot nằm trong allowlist; hard-limit/prepaid state không được cung cấp nên ghi `not_attested`.
- Rate safety: Project 50.000 TPM/20 RPM; runner bị giới hạn ở 45.000 TPM/15 RPM với token reservation bảo thủ.
- Guard audit: runner offline trả đúng 9 pilot plans, 9 Single-BOSS, 270 Bootstrap và 180 semantic calls; thử `--execute` fail trước mọi side effect vì live authorization artifact chưa tồn tại.
- Verdict: `READY_FOR_SEPARATE_FINAL_GO_NO_GO_NOT_AUTHORIZED`. 0 pilot/scientific scenes, 0 BOSS/Bootstrap, 0 API/token/cost và final holdout chưa truy cập; 10/10 targeted tests đạt.

## 2026-09-25 — Comparison runtime/cost pilot final GO/NO-GO

- Decision: `GO_READY_NOT_AUTHORIZED`; tất cả preflight/hash/environment/model/budget gates đạt tại thời điểm `2026-09-24T22:24:14.647699Z`.
- Freshness: balance attestation còn hiệu lực tới `2026-09-25T15:12:48.377671Z`; headroom USD 9,32 lớn hơn conservative reserve USD 0,339965 khoảng 27,41 lần.
- Frozen scope: 9 engineering-only scenes, 9 Single-BOSS fits, 270 pilot Bootstrap fits, 180 logical semantic calls và 200-attempt ceiling.
- Warning: trạng thái hard-limit enforcement chưa được attested; đây không phải hard spending guarantee.
- Boundary: checkpoint không tạo live authorization, không materialize scene, không chạy BOSS/Bootstrap, không gọi API, không phát sinh token/spend và không truy cập holdout.

## 2026-09-25 — Comparison runtime/cost pilot live authorization

- Authorization: Cấp quyền chính xác cho engineering pilot gồm 9 scene, 9 Single-BOSS fits, 270 pilot Bootstrap fits, 180 semantic logical calls và tối đa 200 provider attempts.
- Expiry: Quyền có hiệu lực tới `2026-09-25T15:12:48.377671Z`, không vượt quá hạn của balance attestation; executor mới kiểm tra expiry và dependency hashes trước khi chạy.
- Scope exclusions: Cấm materialize 840 successor scenes, cấm truy cập existing 80-scene holdout, cấm scientific threshold selection và scientific Bootstrap repetitions.
- Lifecycle safety: Sửa replay guard của preflight/GO checkpoint để successor artifact không kích hoạt lại `--execute`; frozen scientific runner không thay đổi.
- Boundary: Authorization đã tồn tại nhưng `automatic_execution=false`, `execution_started=false`; 0 scene, 0 fit, 0 API/token/spend mới.

## 2026-09-25 — Comparison runtime/cost pilot execution

- Completed workload: 9 pilot scenes, 9 Single-BOSS fits, 270 pilot Bootstrap-BOSS fits và 180/180 semantic calls; 180 provider attempts, 0 retry, 0 provider error.
- Runtime: Single-BOSS median/p95 `0,0111s/0,7898s`; Bootstrap-BOSS median/p95 `0,0124s/0,0287s`; semantic latency median/p95 `2000,5ms/3430,4ms`.
- Usage: 122.927 input tokens, 42.920 output tokens, 0 reasoning/cached tokens; accounted cost USD `0,0782354`, bằng 50,21% projection và thấp hơn reserve USD `0,3399655`.
- Planning-only scale-up: 15.120 semantic calls ngoại suy khoảng 10.325.868 input + 3.605.280 output tokens, USD `6,5718` và tối thiểu `16,8 giờ` ở 15 RPM. 168.000 Bootstrap fits tương ứng khoảng `0,58 giờ` pure-fit theo median hoặc `1,34 giờ` theo p95, chưa gồm JVM/orchestration/validation overhead.
- Strict validity: response-level 80/180 = 44,44%; pair-level 684/957 = 71,47%. Có 273 invalid pair judgments, chủ yếu 208 false `NO_EVIDENCE`; tất cả được giữ trong denominator và không dùng làm direction.
- Diagnostics: A1 18/18 response-valid; B/C 18/108 valid; non-edge 44/54 valid. Đây là engineering measurement, không phải kết quả khoa học.
- Incidents: Sửa story-config pointer trước fit/API; hoán đổi hai semantic role 5-node không dùng Oracle để giữ quota non-edge; thêm rate-limit key aliases nhưng giữ nguyên 45k TPM/15 RPM. BOSS fits được cache và không chạy lại.
- Boundary: Không sinh 840 scientific scenes, không truy cập 80 holdout, không chọn threshold; automatic scale-up vẫn `false`.

## 2026-09-25 — Pair-level successor protocol freeze

- Model status universe: Khóa đúng `DIRECTED`, `NO_DIRECT_DIRECTION_EVIDENCE`, `PROCESSING_UNCERTAIN`; tiếp tục GPT-5.4 Nano, whole-graph calls và P1–P6; chưa dùng evidence packets.
- Validator: Khóa precedence `INVALID_SCHEMA → INVALID_MAPPING → INVALID_QUOTE → INVALID_FALSE_NO_EVIDENCE → VALID`; invalid pair abstain riêng, không retry/repair và không biến thành valid undetermined vote.
- Completeness: `COMPLETE=6/6`, `NEAR_COMPLETE=5/6`, `INCOMPLETE≤4/6`. Chỉ COMPLETE nhận agreement class; conflict có precedence.
- Hybrid: VERY_HIGH/HIGH chỉ là semantic candidate, chưa tự publish; mọi lớp khác giữ undirected. Closure phải gắn `closure_propagated`, tách khỏi `semantic_selected`.
- Metrics: Đóng băng response-, pair-, false-no-evidence-, completeness-, agreement-, precision- và coverage denominators; invalid/incomplete luôn nằm trong denominator.
- Evidence boundary: 180 responses/957 pair chỉ development diagnostic; cấm claim, ranking, threshold/gate selection và overwrite. Checkpoint thực hiện 0 rescore, 0 synthetic case, 0 API/BOSS/cohort access.

## 2026-09-25 — P1_V3_PAIR_LEVEL_VALIDATOR_V4_AND_SYNTHETIC_CONFORMANCE_OFFLINE

- Xây production validator v4 và một reference validator độc lập; khóa precedence `INVALID_SCHEMA → INVALID_MAPPING → INVALID_QUOTE → INVALID_FALSE_NO_EVIDENCE → VALID`.
- Synthetic conformance đạt `210/210` single-pair cases và `105/105` six-vote groups giữa hai implementation.
- 30 mixed whole-response fixtures chứng minh pair locality: giữ `60/60` pair hợp lệ, chỉ abstain `30/30` pair lỗi.
- Kiểm tra đủ ba model statuses, đảo A/B, exact quote, false-no-evidence, completeness và conflict precedence.
- Evidence boundary: `0` API call, `0` BOSS fit, `0` cohort scene, không đọc/re-score 180 responses hay 957 pair records, không truy cập holdout.
- Kết quả chỉ cấp trạng thái offline conformance; re-score và live execution vẫn bị khóa.

## 2026-09-26 — P1_V3_PAIR_LEVEL_RESCORE_180_OFFLINE_AUTHORIZATION_CHECKPOINT

- Hash-pin raw cache, statistical fits, 27 public story files, execution artifacts và validator/reference v4.
- Read-only inventory xác nhận `180` responses / `957` pair opportunities, nhưng có hai schema: `162/864` records dùng cause/effect và áp dụng được v4; `18/93` A1 dùng probability schema legacy.
- Khóa quy tắc không coercion: lần execution sau phải xuất đủ 957 records nhưng gắn 93 A1 records là `LEGACY_A1_NOT_V4_APPLICABLE`, loại khỏi denominator validity v4.
- Checkpoint chỉ cấp eligibility cho một execution order riêng: `0` response được score, `0` API call, `0` BOSS/Bootstrap fit, không aggregate votes, không Oracle scoring, không mở cohort/holdout.

## 2026-09-26 — P1_V3_PAIR_LEVEL_RESCORE_180_OFFLINE_EXECUTION

- Đọc đúng raw cache đã pin: `180` responses, không gọi lại provider và không sửa raw.
- Sinh đúng `957` pair records: `864` B/C + non-edge records áp dụng validator v4; `93` A1 records giữ `LEGACY_A1_NOT_V4_APPLICABLE` và bị loại khỏi denominator v4.
- Production/reference khớp `864/864`.
- V4 validity: `652/864 = 75.46%`; invalid `212/864 = 24.54%`. Outcome: `VALID=652`, `INVALID_FALSE_NO_EVIDENCE=138`, `INVALID_QUOTE=65`, `INVALID_MAPPING=9`.
- Branch: B/C `507/702` valid; non-edge `145/162` valid. Fully clean v4 responses: `67/162`.
- Không aggregate sáu votes, không Oracle scoring, không threshold/gate selection, không API/BOSS/cohort/holdout.

## 2026-09-26 — P1_V3_SIX_VOTE_DIAGNOSTIC_AGGREGATION_AUTHORIZATION_CHECKPOINT

- Pin artifact re-score `957` records và aggregator v4; inventory chỉ đọc xác nhận `864` records tạo đúng `144 × 6` P1–P6 groups.
- Group strata: `117` B/C, `27` non-edge; mỗi story variant có `48` groups. `93` A1 legacy records bị loại khỏi aggregation.
- Khóa COMPLETE/NEAR_COMPLETE/INCOMPLETE, complete-only agreement, conflict precedence và VERY_HIGH/HIGH chỉ là candidate—không phải direction đã công bố.
- Tách denominator B/C coverage khỏi non-edge candidate rate; invalid votes vẫn nằm trong six-vote opportunity denominator.
- Checkpoint chưa aggregate group nào, không Oracle/accuracy, không graph modification/closure/threshold, không API/BOSS/cohort/holdout.

## 2026-09-26 — P1_V3_SIX_VOTE_DIAGNOSTIC_AGGREGATION_OFFLINE_EXECUTION

- Aggregate `864` v4 records thành đúng `144` groups; production/reference khớp `144/144`; loại `93` A1 legacy records.
- Completeness: `93 COMPLETE`, `11 NEAR_COMPLETE`, `40 INCOMPLETE`.
- Trong 93 COMPLETE groups: `20 VERY_HIGH`, `73 UNCERTAIN`; không có HIGH/MEDIUM/CONFLICT.
- B/C semantic candidates: `18/117 = 15.38%`; non-edge diagnostic candidates: `2/27 = 7.41%`.
- Theo story toàn bộ branches: full `13/48`, partial `7/48`, ambiguous `0/48`. Riêng B/C: full `12/39`, partial `6/39`, ambiguous `0/39`.
- Candidate direction không được publish/apply; không Oracle accuracy, closure/Hybrid, threshold, API/BOSS/cohort/holdout.

## 2026-09-26 — Story-only versus Single-BOSS CPDAG controlled diagnostic

- Đóng băng 6 pilot scenes, 3 story variants, 6 prompt variants: `108` S1 calls, `558` pair judgments và `93` six-vote groups; requested pairs đúng bằng Single-BOSS undirected edges.
- Execution v1 bị vô hiệu hóa do thứ tự edge kiểu set làm `90/108` pair mappings và `108/108` prompt hashes drift giữa Python processes. Raw log được giữ làm incident evidence; không dùng số liệu v1. Incident tạo `121` provider attempts (gồm `13` overlap và `6` calls hoàn tất sau recovery), chi phí `$0.05903035`.
- Successor v2 sort canonical edges; hai preflight process độc lập tái sinh cùng input-manifest hash. Live run hoàn tất `108/108`, đúng snapshot, `0` retry/provider error; `92,748` input + `26,116` output tokens, chi phí `$0.0511946`.
- Paired diagnostic: S0 validity `390/558 = 69.89%`, S1 `367/558 = 65.77%`; COMPLETE `56→48`; INCOMPLETE `32→40`; candidate coverage `11/93 = 11.83% → 7/93 = 7.53%`. Tổng chi phí thực trả gồm incident + valid successor là `$0.11022495`.
- False no-evidence gần như không đổi `126→125`; invalid mapping giảm `8→0`, nhưng invalid quote tăng `34→66`. S1 giữ 4 candidates, mất 7 và sinh 3 candidates mới.
- Không đọc Oracle, không đo direction accuracy, không áp direction, không chạy BOSS/Bootstrap mới và không truy cập cohort/holdout. Kết luận chỉ là thêm full CPDAG context không cải thiện semantic usability trong whole-scene contract hiện tại.

## 2026-09-26 — S2a compact pair-context diagnostic

- Giữ nguyên whole-scene batching, 6 scenes × 3 stories × 6 prompts = `108` calls, `558` Single-BOSS pair judgments và `93` six-vote groups; giữ Nano snapshot, schema v3 và validators v4.
- Thay full CPDAG bằng direction-neutral pair context và rút gọn instruction. Hai preflight process độc lập tạo cùng manifest/protocol hashes trước API.
- Hoàn tất `108/108`, `0` retry/provider error; `65,190` input + `23,901` output tokens, chi phí `$0.04291425`. Input giảm `29.71%` so với S1.
- S2a đạt pair validity `375/558 = 67.20%`, COMPLETE `46/93`, NEAR_COMPLETE `13/93`, INCOMPLETE `34/93`, semantic candidates `7/93 = 7.53%`.
- So S1: validity tăng `367→375`, INCOMPLETE giảm `40→34`, invalid quote giảm `66→33`; nhưng mapping errors tăng `0→20`, false no-evidence tăng `125→130` và candidate coverage không đổi.
- Theo story, S2a validity full/partial/ambiguous là `41.40% / 65.05% / 95.16%`; candidates `5/2/0`.
- Comparability amendment: S0 cached model-visible workload chứa union `117` groups/`702` judgments rồi mới lọc còn 93 groups; S1/S2a chỉ thấy đúng 93 groups. Vì vậy S1–S2a là controlled comparison, S0 chỉ descriptive cho tới khi rerun S0-exact.
- Không dùng Oracle, không đo direction accuracy, không áp direction và không truy cập cohort/holdout.

## 2026-09-27 — S0-exact story-only diagnostic

- Chạy lại nguyên prompt v3 story-only trên đúng workload của S1/S2a: 6 scenes × 3 stories × 6 prompts = `108` calls, `558` judgments và `93` Single-BOSS groups.
- Hai preflight process độc lập tạo cùng manifest/protocol hashes; model không nhận CPDAG, BOSS context, Oracle hoặc canonical X labels.
- Hoàn tất `108/108`, `0` retry/provider error; `70,032` input + `26,497` output tokens, chi phí `$0.04712765`.
- S0-exact: validity `396/558 = 70.97%`, COMPLETE `56/93`, NEAR_COMPLETE `5/93`, INCOMPLETE `32/93`, candidates `10/93 = 10.75%`.
- Controlled comparison: S0-exact dẫn S1 (`65.77%`, 7 candidates) và S2a (`67.20%`, 7 candidates). Invalid statuses của S0-exact: false no-evidence `122`, mapping `9`, quote `31`.
- Theo story, validity full/partial/ambiguous `44.09% / 74.73% / 94.09%`; candidates `7/3/0`.
- Cached S0 subset gần S0-exact (`69.89%`, 11 candidates), nhưng chỉ S0-exact có model-visible workload khớp S1/S2a.
- Chưa dùng Oracle hoặc đo direction accuracy. Kết quả không ủng hộ thêm graph context; S2b tối đa 3 cạnh/call là diagnostic riêng hợp lý tiếp theo.

## 2026-09-27 — S2b story-only batch-3 diagnostic

- Giữ nguyên prompt v3 story-only, exact 93 Single-BOSS groups, sáu prompts, model/schema/validators; chỉ chia deterministic tối đa 3 pairs/call.
- Frozen allocation: `216` calls gồm `126×3` pairs và `90×2` pairs, tổng đúng `558` judgments; mỗi edge xuất hiện đúng một lần trong từng story/prompt identity.
- Hoàn tất `216/216`, `0` retry/provider error; `129,006` input + `30,226` output tokens, chi phí `$0.06358370`.
- S2b: validity `412/558 = 73.84%`, COMPLETE `57/93`, NEAR_COMPLETE `6/93`, INCOMPLETE `30/93`, candidates `13/93 = 13.98%`.
- So S0-exact: validity `+2.87 pp`, candidates `+3.23 pp`, false no-evidence `122→102`; mapping `9→10`, quote `31→34`. Giữ 9 candidates cùng direction, mất 1 và thêm 4.
- Theo story, validity full/partial/ambiguous `51.08% / 76.34% / 94.09%`; candidates `9/4/0`. Ambiguous abstention không suy giảm.
- Trade-off: input tokens `+84.21%`, cost `+34.92%` so S0-exact do lặp story/instruction. Chưa dùng Oracle nên candidate gain chưa phải accuracy gain.

## 2026-09-27 — Sentence-ID shared-union semantic diagnostic

- Đóng băng shared semantic pool là union các cạnh undirected của Single-BOSS và mọi Bootstrap-BOSS candidate trên đúng 6 pilot scenes; 3 story variants × 6 prompt variants tạo `108` calls, `702` pair votes và `117` six-vote groups.
- Thay exact free-text quote bằng tối đa 3 `evidence_sentence_ids`; model trả `cause/effect`, còn code resolve ID thành text, xác minh evidence và ánh xạ direction. Production/reference validators khớp `702/702`; synthetic conformance khớp `65/65` checks.
- Live run hoàn tất `108/108` responses với `73,488` input + `25,830` output tokens, chi phí `$0.04698510`. Có `110` provider attempts: một schema rejection trước inference do `uniqueItems` không được Structured Outputs hỗ trợ và một transport timeout; không retry/repair semantic output.
- Pair validity đạt `334/702 = 47.58%`; lỗi chính: false no-evidence `202`, mapping `137`, evidence ID `15`, direction–evidence contradiction `14`. Chỉ `8/108` whole responses hoàn toàn sạch, xác nhận pair-level vẫn phải là đơn vị chấm chính.
- Balanced aggregation đạt `17 VERY_HIGH`, `6 HIGH`, `2 MEDIUM`, `92 UNCERTAIN`, `0 CONFLICT`. Automatic candidates `23/117 = 19.66%`, đúng Oracle `23/23`; one-sided 95% Wilson lower bound chỉ `89.47%`, dưới target `90%`. Auto+review đạt `25/117 = 21.37%`, đúng `25/25`, thấp hơn coverage target `45%`.
- Coverage automatic theo story: full `14/39 = 35.90%`, partial `9/39 = 23.08%`, ambiguous `0/39`; không ép Ambiguous đóng góp direction. So với old responses/old rule `18/117`, combined successor tăng 5 automatic candidates, nhưng ablation cho thấy balanced vote rule đóng góp nhiều hơn sentence-ID contract riêng lẻ.
- Đây là controlled development diagnostic trên shared semantic pool, không phải B/C end-to-end, calibration/validation độc lập hay final holdout. Không chạy BOSS/Bootstrap mới, không sửa graph và không cấp quyền scale-up.

## 2026-09-27 — Controlled GPT-5.4 Nano → Mini ablation

- Hash-froze một successor candidate dùng byte-identical 108-input manifest của Sentence-ID shared-union; prompt, schema, validators, stories, pair pool và aggregation không đổi. Scientific factor duy nhất đổi là `gpt-5.4-nano-2026-03-17` → `gpt-5.4-mini-2026-03-17`.
- Smoke đạt `12/12` completions, `12/12` schema đúng ngay lần đầu, đúng snapshot, không retry/error; sau đó resume đúng `96` calls còn lại từ cache.
- Full run đạt `108/108` logical calls qua đúng `108` provider attempts, `0` provider error; dùng `73,488` input, `25,401` output, `0` reasoning tokens; accounted cost `$0.16942050`.
- Production/reference validators khớp `702/702`. Pair validity tăng `334/702 = 47.58%` → `433/702 = 61.68%`; fully clean responses tăng `8/108` → `28/108`.
- Mapping errors giảm `137→22`, evidence-ID errors `15→4`; nhưng false-no-evidence tăng `202→220` và direction-evidence errors `14→23`.
- Balanced automatic candidates tăng `23/117 = 19.66%` → `37/117 = 31.62%`, đúng Oracle `37/37`; auto+review tăng `25/117` → `40/117`, đúng `40/40`. Story automatic coverage: full `66.67%`, partial `28.21%`, ambiguous `0%`.
- One-sided 95% Wilson lower bound của automatic precision là `93.19%`. Diagnostic đạt 5/6 tiêu chí đã đăng ký; không đạt mục tiêu giảm false-no-evidence, nên `all_diagnostic_criteria_passed=false`.
- Freeze, smoke và scoring replay byte-for-byte; kết quả vẫn là six-scene development diagnostic, không phải calibration/validation độc lập và không cấp quyền holdout/scale-up.

## 2026-09-27 — Controlled GPT-5.4 Mini none → medium ablation

- Đóng băng candidate dùng đúng 108 Sentence-ID shared-union inputs, cùng Mini snapshot/prompt/schema/validators/aggregation; scientific factor đổi `reasoning_effort: none→medium`, còn output cap `2,400→8,192` chỉ là headroom control.
- Candidate v1 bị HTTP 400 trước inference vì `temperature` không được hỗ trợ với medium: 1 failed attempt, 0 scientific response, 0 token/cost. Incident được pin; successor v2 bỏ đúng wire parameter này và dùng raw cache mới.
- Successor smoke đạt `12/12`, schema đúng ngay lần đầu, 0 retry/truncation; dùng `6,744` reasoning tokens, tối đa `1,032` reasoning và `1,318` total output tokens/call.
- Full run đạt `108/108` qua đúng `108` provider attempts, 0 provider error; `73,488` input, `82,300` output, trong đó `56,291` reasoning tokens; chi phí `$0.42546600`, median latency `3.643s`.
- Production/reference khớp `702/702`. Pair validity tăng `433/702 = 61.68%` → `667/702 = 95.01%`; fully clean responses `28→93`.
- False-no-evidence giảm `220→20`, mapping `22→13`, direction-evidence `23→0`. Automatic candidates tăng `37/117 = 31.62%` → `50/117 = 42.74%`, đúng Oracle `50/50`; ambiguous vẫn `0/39` direction.
- Story automatic coverage: full `84.62%`, partial `43.59%`, ambiguous `0%`. One-sided 95% Wilson lower bound của `50/50` là `94.87%`, chưa vượt 95%; tổng coverage cũng còn dưới mốc tham khảo 45%.
- Tất cả registered diagnostic criteria đạt; freeze/smoke/scoring replay byte-for-byte. Đây vẫn là six-scene development diagnostic và chưa cấp quyền calibration/validation/holdout.

## 2026-09-27 — Controlled Nano-medium versus Mini-medium ablation

- Hoàn thiện cell thứ tư của ma trận Nano/Mini × none/medium trên đúng 108 frozen inputs; Nano-medium giữ cùng prompt/schema/validators/aggregation, effort `medium`, cap 8.192 và bỏ `temperature` giống Mini-medium.
- Smoke đạt `12/12`, 0 lỗi/truncation; full run đạt `108/108` qua đúng `108` provider attempts, 0 retry/error. Usage: `73,488` input, `82,866` output, `56,530` reasoning tokens; cost `$0.11828010`, median latency `5.212s`.
- Offline scorer v1 lỗi wiring trước khi sinh score vì helper thiếu ba secondary target keys. Incident được lưu; scorer v2 chỉ inject default keys trong memory, không đổi raw responses, validators hoặc aggregation. Replay byte-for-byte đạt.
- Nano-medium pair validity `640/702 = 91.17%`, false-no-evidence `35`, automatic `33/117 = 28.21%`, đúng Oracle `33/33`; auto+review `45/117 = 38.46%`, đúng `45/45`; ambiguous automatic `0/39`.
- So Mini-medium: validity thấp hơn `3.85 pp` nhưng trong noninferiority margin 5 pp; automatic coverage thấp hơn `14.53 pp`, không đạt margin 5 pp. Mini automatic `50/117 = 42.74%`.
- Theo story Nano automatic: full `43.59%`, partial `41.03%`, ambiguous `0%`. Nano sinh nhiều Medium review candidates hơn Mini, đặc biệt ở full stories.
- Nano-medium chỉ tốn `27.8%` chi phí Mini-medium (`$0.1183` vs `$0.4255`) nhưng latency median cao hơn (`5.212s` vs `3.643s`). Kết quả vẫn là six-scene diagnostic, chưa cấp quyền independent validation/holdout.

## 2026-09-28 — Semantic matrix checkpoint và independent-confirmation freeze

- Đóng băng byte-for-byte cả bốn cells `Nano/Mini × none/medium`: 432 logical calls, 293.952 input tokens, 216.397 output tokens, 112.821 reasoning tokens, tổng accounted cost `$0.7601517`; giữ nguyên hai incident Mini-medium v1 và Nano-medium scorer v1.
- Pin prompt `p1_semantic_sentence_ids_v1`, response schema, production/reference validators, exact 108-input manifest và balanced six-vote rules. `mini_medium` trở thành primary semantic candidate; `nano_medium` là cost-sensitive comparator. Không được tuning tiếp trên sáu pilot scenes.
- Sinh hoàn toàn offline 20 fresh confirmation identities `P1IC000–019` / `scene_130000–130019`, master seed `53001`, 180 component seeds và 60 exact story texts. Cohort không trùng CMPILOT/P1S/P1V.
- SCM/Oracle truth chỉ được tạo trong memory để sinh deterministic stories rồi chuyển thành hash commitments; versioned artifacts không chứa Oracle edges. Không scoring/threshold selection/manual Oracle review trước response freeze.
- Preregister gates và scene-clustered analysis. Checkpoint gọi 0 API, materialize 0 observations, chạy 0 Single-BOSS/Bootstrap-BOSS fits và không truy cập holdout. Live execution vẫn bị khóa.

## 2026-09-28 — Independent-confirmation statistical-parent preflight freeze

- Tái sinh đúng 20 SCM commitments `P1IC000–019`, materialize 20 bảng quan sát N=2.000 và xác nhận story commitments không drift.
- Chạy đúng 20 Single-BOSS fits và 4.000 Bootstrap-BOSS fits (200/scene). Tất cả raw fit graphs qua CPDAG validator trước khi ghi append-only cache.
- Dựng 300 thresholded Bootstrap parents: 200 valid completed PDAGs; 100 fail-closed theo quy tắc `candidate_fail_no_repair`.
- Tạo shared semantic pool hoàn toàn Oracle-blind gồm 119 scene-edge groups; đóng băng 360 exact inputs/model và 12 smoke IDs. Mini-medium là primary; Nano-medium comparator vẫn tắt.
- Planning estimate từ frozen pilot: Mini-medium khoảng `$1.41822` cho 360 calls; Nano-medium nếu được cấp quyền riêng khoảng `$0.394267`.
- Ghi nhận nguyên trạng runtime incident `P1IC016/bootstrap/167 = 2194.0568s`; không rerun, không thay graph và không chọn kết quả thay thế. Median/p95 fit vẫn là `0.01244s/0.03821s`.
- Không gọi API, không chấm/đọc Oracle graph để chọn pair, không chọn threshold và không truy cập existing 80-scene holdout. Live semantic execution vẫn bị khóa.

## 2026-09-28 — Independent-confirmation semantic live-authorization checkpoint

- Pin exact 360 inputs, 12 smoke IDs, Mini snapshot `gpt-5.4-mini-2026-03-17`, reasoning `medium`, output cap 8.192, prompt/schema/validators và runner/cache/retry policy.
- Pin official Standard rate card ngày 2026-09-28: `$0.75/M` uncached input, `$0.075/M` cached input và `$4.50/M` output gồm reasoning.
- Đăng ký smoke scope `12` logical calls, tối đa `16` attempts, safe `4 RPM / 45k TPM`, projected `$0.047274`, internal stop `$0.10`. Full 360 calls và Nano comparator không được tự động cấp quyền.
- `.env` có `OPENAI_API_KEY`, nhưng secret không được ghi/hiển thị. Runner preflight đạt và `--execute-smoke` fail-closed trước provider import/request.
- Quyết định: `DENY_PENDING_FRESH_SPEND_AND_LIMIT_ATTESTATION`, vì attestation gần nhất `$5.68/$15` ngày 2026-09-24 đã quá 24 giờ. API calls/tokens/spend mới đều bằng 0; Oracle và holdout vẫn khóa.

## 2026-09-28 — Fresh spend amendment và 12-call smoke authorization

- Giữ nguyên checkpoint DENY trước đó; ghi amendment riêng từ xác nhận của người dùng: project `causal_builder`, spend `$5.87`, hard limit `$18.00`, headroom `$12.13`, reset sau 3 ngày.
- Fresh attestation qua budget gate so với projected smoke cost `$0.047274` và internal stop `$0.10`; artifact và audit tái sinh byte-for-byte.
- Cấp successor live authorization cho đúng 12 frozen smoke IDs, tối đa 16 provider attempts, Mini-medium và 4 RPM / 45k TPM. Authorization không tự thực thi.
- 348 calls còn lại, Nano comparator, Oracle scoring, threshold selection và existing P1 holdout vẫn bị khóa. Checkpoint gọi 0 API, dùng 0 token và không phát sinh spend.

## 2026-09-28 — Mini-medium independent-confirmation smoke execution

- Thực thi đúng 12 frozen smoke inputs qua 12 provider attempts; không retry, provider error hoặc automatic follow-on.
- Structured parse thành công 12/12. Có 11/12 response hoàn toàn hợp lệ; pair-level là 62/63 = 98,41%. Một pair `INVALID_EVIDENCE_ID` được giữ nguyên và abstain, không retry hoặc sửa hộ model. Production/reference validators khớp 63/63.
- Usage: 7.740 input tokens, 7.078 output tokens gồm 4.649 reasoning tokens; accounted cost `$0.037656`, dưới internal stop `$0.10`. Latency median/p95 `4,428s/6,684s`.
- Max observed output là 974/8.192 tokens nên không có truncation. Raw cache được hash-pin; offline score/audit replay byte-for-byte.
- Smoke đạt `PASS_ENGINEERING_SMOKE`, nhưng không phải Oracle accuracy test. 348 calls còn lại vẫn chưa được cấp quyền.

## 2026-09-28 — Smoke review và full-run GO/NO-GO

- Đối chiếu offline smoke audit với toàn bộ technical gates đã đăng ký: 12 terminal/parse, pair validity 98,41% ≥ 90%, validator agreement 100%, 0 provider error/retry/truncation và `$0.037656 < $0.10`; tất cả cùng đạt.
- Dự báo 348 calls còn lại: `$1.092024` theo observed smoke rate; `$1.370946` theo frozen planning rate và được dùng làm conservative projection. Phần cumulative internal cap còn lại là `$1.962344`; conservative project headroom sau smoke là `$12.092344`.
- Quyết định `GO_READY_NOT_AUTHORIZED`: workload đủ điều kiện nhận live authorization riêng, nhưng checkpoint gọi 0 API và không tự cấp quyền/chạy 348 calls.
- Concurrent external spend vẫn không quan sát được; authorization kế tiếp phải kiểm tra attestation còn hạn, pin exact IDs, attempt/resume policy và cumulative `$2.00` stop. Oracle, threshold và holdout vẫn khóa.

## 2026-09-28 — Full-348 live authorization checkpoint

- Sinh exact remaining manifest bằng phép trừ deterministic `360 frozen inputs − 12 completed smoke IDs = 348`; manifest và toàn bộ call IDs được hash-pin.
- Cấp trạng thái `ELIGIBLE_WAITING_FOR_FULL_348_EXECUTION_ORDER`, nhưng không tự thực thi. New provider-attempt ceiling là 464; mỗi call tối đa hai transport-only retries. Semantic/schema invalidity không retry và trở thành pair-level abstention.
- Runner mới kiểm tra cache append-only, tái sử dụng terminal calls, từ chối unexpected ID, duplicate terminal hoặc attempt index không liên tục. Preflight thấy 12 smoke records, 0/348 remaining completed và planned 348 new calls.
- Cumulative stop giữ ở `$2.00` cho toàn bộ 360 calls; smoke đã dùng `$0.037656`, remaining cap `$1.962344`, và runner dành reserve `$0.05` trước mỗi request.
- Authorization hết hạn cùng spend attestation `2026-09-29 10:34:48 +07:00`. Checkpoint gọi 0 API; Oracle, threshold, Nano comparator và holdout vẫn khóa.

## 2026-09-28 — Mini-medium independent-confirmation full-348 execution

- Hoàn thành đúng 348 calls còn lại và tái sử dụng 12 smoke calls; tổng cache có 360 terminal responses qua đúng 360 provider attempts, không retry, provider error hoặc truncation.
- Structured output parse `360/360`; response hoàn toàn sạch `311/360`. Pair-level validator chấp nhận `2.004/2.142 = 93,56%`; lỗi gồm 105 false-no-evidence, 27 mapping và 6 evidence-ID.
- Production/reference khớp `2.142/2.142` pair records và `357/357` six-vote groups. Có `153/357 = 42,86%` automatic candidates; Full `99/119 = 83,19%`, Partial `54/119 = 45,38%`, Ambiguous `0/119`.
- Usage: 237.882 input, 266.556 output gồm 186.069 reasoning tokens; accounted cost `$1,3779135`, dưới cumulative stop `$2,00`. Latency median/p95 `4,411s/9,163s`; max output `2.487/8.192` tokens.
- Raw cache, call scores, 2.142 pair records, 357 groups và audit được hash-pin; replay byte-for-byte không gọi API. Oracle/accuracy, threshold selection, Nano comparator và holdout vẫn khóa.

## 2026-09-28 — Response-freeze review và Oracle-scoring authorization

- Review xác nhận đủ 360 terminal calls, 2.142 pair records, 357 six-vote groups và 153 frozen automatic candidates; pair validity `93,56%`, coverage `42,86%`, Ambiguous tự động `0`.
- Tất cả prerequisite cùng đạt: structured parse, production/reference agreement, byte-exact replay, no truncation, Nano comparator đã disable trước live calls, không threshold selection/holdout/Oracle access trước đó.
- Cấp trạng thái `ELIGIBLE_WAITING_FOR_ORACLE_SCORING_EXECUTION_ORDER` cho đúng 153 candidate identities. Pin scorer, Oracle seal, cohort 20 scenes, denominator và các gate precision/coverage đã đăng ký.
- Checkpoint hoàn toàn offline: chưa regenerate Oracle, chưa tính accuracy/precision, chưa gọi API và chưa tự chạy bước kế tiếp.

## 2026-09-28 — Mini-medium independent-confirmation Oracle scoring

- Thực thi đúng authorization: regenerate và xác minh `20/20` Oracle commitments, sau đó chấm đúng `153` frozen automatic candidate identities; không thêm candidate hoặc chọn threshold.
- Kết quả `153/153 = 100%` selective precision; one-sided 95% Wilson lower bound `98,26%`; scene-clustered bootstrap interval `[100%, 100%]`; coverage `153/357 = 42,86%`.
- Full `99/99`, Partial `54/54`; Ambiguous không công bố direction. Agreement gồm 120 VERY_HIGH và 33 HIGH; toàn bộ 153 quan hệ đều là Oracle `MATCH`, không reverse hay false adjacency trong published set.
- Tất cả gate đã đăng ký cùng đạt. Không gọi API, không thay prompt/schema, không chọn threshold và không truy cập existing P1 holdout.
- Kết quả là selective precision trên synthetic Oracle-consistent stories, không phải whole-graph accuracy hoặc bằng chứng generalization ngoài domain. Score/audit/finalization được hash-pin và replay byte-for-byte.

## 2026-09-28 — Independent-confirmation result review và successor-study GO/NO-GO

- Tất cả confirmation và integrity checks đạt; semantic component Mini-medium được xác nhận trên 20 independent scenes.
- Verdict `GO_SUCCESSOR_PROTOCOL_AMENDMENT_ONLY_NOT_EXECUTION`: chỉ cho phép thiết kế amendment, chưa cho materialize scene, chạy BOSS/Bootstrap hoặc gọi API.
- Phát hiện protocol A0/A1/B/C cũ pin `gpt-5.4-nano-2026-03-17` và contract cũ; phải re-freeze sang Mini-medium + sentence-ID contract để không trộn nguồn cải thiện.
- Exact identity plan 840 scenes vẫn dùng được và chưa materialize: development 40, calibration 400, validation 400. Calibration/validation/final holdout tiếp tục khóa.
- Ngoại suy planning-only từ chi phí confirmation cho 15.120 Mini calls là khoảng `$57,87`; cần runtime/cost và budget checkpoint mới. Không có live side effect ở bước review.

## 2026-09-28 — Mini-medium successor protocol amendment freeze

- Đóng băng amendment A0/A1/B/C hoàn toàn offline. A0 giữ nguyên historical; A1 dùng Mini-medium/medium nhưng giữ legacy probability contract; B và C dùng chung sentence-ID six-vote semantic contract, chỉ khác Single-BOSS với Bootstrap-BOSS.
- Giữ nguyên exact identity plan `40/400/400` nhưng chưa materialize. Gate successor certified-auto vẫn yêu cầu precision lower bound `95%` và coverage lower bound `20%`; không hạ xuống gate qualification `90%` của confirmation.
- Planning-only: B/C dùng chung `15.120` calls, maximum gồm A1/non-edge là `18.240`; chi phí ngoại suy lần lượt khoảng `$57,87/$69,82` và phải được tái thẩm định trước từng live phase.
- Audit `PASS_OFFLINE_AMENDMENT_FREEZE`; scene/data/BOSS/Bootstrap/API/holdout đều bằng 0. Chỉ bước offline conformance kế nhiệm được phép.

## 2026-09-28 — Successor scene-count optimization design note

- Đồng thuận giảm Bootstrap-BOSS threshold family từ 15 xuống 6: adjacency `[0.60, 0.80, 0.95]` × direction `[0.80, 0.90]`.
- Certification chính gộp thành hai automatic policies `Full` và `Partial`; Very High/High vẫn phải báo riêng, với numeric High guardrail cần được preregister trong power amendment. Ambiguous chuyển thành stratified abstention diagnostic 80 scenes/phase, gate one-sided 95% upper scene-failure bound `≤5%`.
- Thiết kế cần kiểm định offline: development 30; calibration looks `120/160/200/240`; validation looks `160/200/240/280`; anytime-valid scene-level confidence sequences và deterministic best-case futility.
- A1 dự kiến chỉ chạy development + 120-scene validation subset; non-edge diagnostic 80 scenes/phase. Đây mới là design note, chưa sửa artifact frozen, chưa sinh scene, fit graph hoặc gọi API.
- Bước kế tiếp: successor prospective-power/sequential-design amendment hoàn toàn offline; chỉ khi audit đạt mới re-freeze protocol và exact identity plan.

## 2026-09-28 — Successor sequential power/cohort amendment

- Xây mixture e-process confidence-sequence implementation ở cấp scene cho risk/coverage, 2 semantic policies và 6 Bootstrap-BOSS candidates; optional stopping hợp lệ tại các registered looks.
- Chạy 20.000 power/stopping simulations và 50.000 familywise-null simulations. Thiết kế `30/240/280` bị bác: calibration joint power `16,39%`, validation power `32,90%`.
- Không hạ gate. Extension nhỏ nhất đạt target là calibration max `440` (joint power `82,78%`) và validation max `480` (power `86,55%`). Familywise false-certification estimates `0,854%/0,760%`, dưới budget `2,5%/phase`.
- High guardrail: error ceiling `10%`, minimum 60 contributing scenes, thiếu evidence thì HIGH review-only. Ambiguous tăng lên 120 scenes/phase vì e-process cần ít nhất 101 zero-failure scenes để chứng nhận upper failure bound `≤5%`.
- Observed-like expected stopping khoảng 221 calibration + 160 validation; tổng envelope kỳ vọng 411 scenes, 82.200 Bootstrap fits, 7.969 calls, `$30,50`. Worst-case 950 scenes, 190.000 fits, 14.430 calls, `$55,23`.
- Status `PASS_WITH_REVISED_MAXIMA`; chưa tạo identity plan, scene/data/fit/API/Oracle/holdout đều bằng 0. Bước kế tiếp chỉ là offline successor protocol re-freeze.

## 2026-09-28 — Mini-medium successor sequential protocol re-freeze

- Chuyển power amendment thành protocol chính thức `FROZEN_OFFLINE_SEQUENTIAL_PROTOCOL`: development 30, calibration max 440, validation max 480 và chỉ kiểm tra tại registered looks.
- Khóa six-candidate Bootstrap grid, hai Full/Partial automatic policies, precision/coverage `95%/20%`, familywise budget 5%, High guardrail 90%/60 contributing scenes và Ambiguous/non-edge/A1 subsets.
- Khóa success/futility, threshold-selection tie-breaks và fail-closed actions. High thiếu evidence dẫn tới review-only và dừng để amend; không safe candidate thì dừng trước final holdout.
- Audit `PASS_OFFLINE_PROTOCOL_REFREEZE`, 16/16 checks; replacement identities/scenes/data/fits/API/Oracle/holdout đều bằng 0. Chỉ exact sequential identity-plan freeze offline được cấp quyền.

## 2026-09-28 — Successor sequential exact identity plan freeze

- Đóng băng deterministic đúng `950` identities trong namespace mới: development `30`, calibration `440`, validation `480`; toàn bộ study IDs, contract scene IDs, strata và `5.700` component seeds là duy nhất.
- Khóa batch membership cho 19 registered looks: calibration `120 + 8×40`, validation `160 + 8×40`; mỗi identity ghi first look và toàn bộ later looks mà nó tham gia.
- Khóa trước diagnostic subsets: A1 development `30`, A1 validation `120`, Ambiguous `120/phase`, non-edge `80/phase`; non-edge nằm trong Ambiguous và validation A1 dùng cùng 120 scene IDs với Ambiguous.
- Audit `PASS_OFFLINE_EXACT_IDENTITY_FREEZE`; replay byte-for-byte đạt. Không sinh SCM/data/story/Oracle, không chạy BOSS/Bootstrap, không gọi API và không truy cập final holdout.
- Targeted tests `5/5`; regression không gồm replay lịch sử `t21_v3b_replay_is_byte_exact` đạt `548/548` (test bị loại là kiểm tra chậm đã biết, không liên quan checkpoint này).

## 2026-09-28 — Successor generator/split synthetic conformance

- Chạy conformance hoàn toàn offline trên 24 synthetic fixtures riêng (`SYNSEQDEV/CAL/VAL`), không dùng bất kỳ successor study ID nào để generate.
- Production/reference allocation khớp 12/12 dimension checks; sequential batch membership khớp 24/24; blueprint replay đạt 24/24; task solvers khớp 120/120.
- Kiểm tra read-only 950 identities thật bằng 22 arithmetic/nesting/containment checks; 36/36 malformed fixtures bị từ chối.
- Audit `PASS_SYNTHETIC_OFFLINE_CONFORMANCE`; study SCM/data/story/Oracle, BOSS/Bootstrap/API/final holdout đều bằng 0. Targeted tests `5/5`.
- Regression không gồm replay lịch sử chậm đã biết đạt `553/553`; artifact replay byte-for-byte và JSON/diff checks đều đạt.

## 2026-09-28 — Successor runtime/cost and budget preflight

- Dùng 360 Mini-medium calls đã đo và official rate card đã pin để khóa mean `660,78` input + `740,43` output-including-reasoning tokens/call, tương ứng `$0,0038275/call`.
- Development-only: 30 scenes, 6.000 Bootstrap fits, 630 calls, point/reserved cost `$2,41/$3,01`, API lower bound `0,70h` tại 15 RPM.
- Expected stopping: 411 scenes, 82.200 fits, 7.969 calls, `$30,50/$38,13`, API lower bound `8,85h`. Worst case: 950 scenes, 190.000 fits, 14.430 calls, `$55,23/$69,04`, `16,03h`.
- Status `PASS_OFFLINE_PREFLIGHT`, nhưng whole-study authorization là false. Mỗi phase/look cần fresh spend attestation và cost stop riêng; study materialization/BOSS/API/Oracle/holdout đều bằng 0. Targeted tests `5/5`.
- Replay byte-for-byte, JSON/diff checks và regression `558/558` (không gồm replay lịch sử chậm đã biết) đều đạt.

## 2026-09-30 — External research summary PDF

- Tạo bản tổng hợp repository-grounded để gửi paperreview.ai: mục tiêu nghiên cứu, chronology T00–T10, P0 T11–T16, P1 T17–T21, independent Mini-medium confirmation, negative gates và successor Evidence-Selective Hybrid protocol.
- Giữ riêng exploratory/development/validation/planning-only evidence; không biến kết quả synthetic confirmation thành claim khái quát hóa.
- PDF: `reports/project_research_summary_for_paperreview.pdf`, 15 trang, 252,845 bytes (<10MB). HTML source: `reports/project_research_summary_for_paperreview.html`.

## 2026-10-01 — P1-v3 successor method-development 30 preflight freeze

- Đóng băng offline đúng 30 identity `P1V3SD000–P1V3SD029` theo exact identity plan; mỗi record giữ study ID, contract scene ID, master/component seeds và strata. Không materialize SCM, observation hay story.
- Khóa generator linear non-Gaussian acyclic, `N=2000` (sensitivity `N=500/10000` chỉ được ghi nhận, chưa được phép chạy), Single-BOSS 1 fit/scene và Bootstrap-BOSS `200` repetitions/scene.
- Khóa 6 threshold candidates: adjacency stability `0.60/0.80/0.95` × direction stability `0.80/0.90`; invalid parent fail-closed, không repair.
- Khóa semantic contract `gpt-5.4-nano-2026-03-17`, reasoning `medium`, sentence-ID prompt/schema và production/reference validators. Inputs chỉ gồm A1 và B/C với `full`/`partial`; Ambiguous/non-edge development subset **không nằm trong identity plan đã đóng băng** và được tắt rõ ràng.
- Envelope: `630` logical calls (90 A1 + 540 B/C), `30` Single-BOSS fits, `6.000` Bootstrap fits; dự báo `416.294` input và `466.473` output-including-reasoning tokens, point cost `$2,411348625`, reserve `$3,01418578125`.
- Audit `PASS_OFFLINE_METHOD_DEVELOPMENT_PREFLIGHT_FREEZE`; replay byte-for-byte đạt, targeted tests `5/5`. Calibration, validation, holdout, Oracle, scene materialization, BOSS/Bootstrap execution và semantic API đều bằng `0`/`false`. Bước kế tiếp cần live authorization riêng.
