# Coding Agent Plan

## Rules

- Work task-by-task and meet each Definition of Done before advancing.
- Update `codinglog.md` after every completed task.
- Keep all package code under `src/fourgraph/`.
- Never pool observations across scenes.
- Enforce public/grading access with code-level allowlists and tests.
- Use explicit seeds and versioned configs.
- Preserve raw inputs/outputs outside Git and version their manifests/hashes.
- Never tune on holdout results.

## Completed history

### T00 — Bootstrap

Complete: package skeleton, CLI, YAML loader, deterministic seed utility, tests.

### T01 — NoisyCausal artifact audit

Complete with `scd_ready: false`. Retained as a historical negative audit that motivated the CausalDS substrate decision.

### T02 — CausalDS design freeze and release audit

Complete: pinned provenance/hashes, synchronized documents/configs, public/grading boundary, and nested 33/27/6 P0 cohort verification.

### T03 — Scene inventory and provisional nested split

Complete: inventoried all 100 scenes and generated the deterministic provisional graph 8/25, primary 7/20, and supplementary 1/5 allocation with one role per scene.

### T04 — Data integrity and final cohort freeze

Complete: all 33 graph scenes passed parquet, schema, mapping, graph, task, and grading-isolation gates; exact nested IDs and separate primary/supplementary task manifests are frozen.

### T05 — P0 SCD and projection decision

Complete: preregistered 18 mixed-data configurations, selected `BOSS + BasisFunctionBicScore` (`penalty_discount=1.0`, `truncation_limit=3`) using only eight graph-development scenes, froze raw CPDAG as primary, and implemented/tested deterministic consistent extension for sensitivity.

## Current sequence

### T06 — Canonical graph contract

Complete: froze `fourgraph.graph.v1` plus the separate variable map, canonical serialization and structure/artifact hashes, exact DAG/CPDAG validators, evidence allowlists, projection/Hybrid parent checks, provenance-blind reasoner view, metrics view, adapters, schemas, reproducible fixtures, and byte-check manifest without accessing holdout data or rewriting T05 artifacts.

### T07 — Oracle loader

Complete: implemented the typed grading-only CausalDS Oracle loader, canonical public-schema mapping, DAG validation, edge-free deterministic development audit, SCD grading-dependency removal, and negative architecture/leakage tests on eight frozen development scenes without holdout access.

### T08 — LLM graph builder

Complete: the public-story/schema-only loader, all-pairs prompt/response schema, strict DAG parser, no-repair retry policy, T06 adapter, OpenAI Responses live adapter, raw-call contract, and deterministic replay are frozen. Snapshot `gpt-5.4-nano-2026-03-17` produced 8/8 valid development DAGs in one attempt each; holdout was not accessed. T10 reused this exact semantic configuration without consuming the T08 graph artifacts.

### T09 — SCD graph builder

Complete: reran the T05-frozen BOSS/BasisFunctionBicScore configuration from anonymized same-scene observations only; emitted 8/8 canonical raw CPDAGs and 8/8 parent-linked projected-DAG sensitivity artifacts; exact full rerun and T05 graph regression pass without holdout, semantic, task, LLM, or Oracle access.

### T10 — Hybrid H1

Complete: preserved every raw T09 CPDAG skeleton and compelled direction, used only the T08-frozen semantic model/configuration to orient the 27 unresolved development edges, and emitted 8/8 parent-linked canonical Hybrid DAGs. Every orientation has confidence and rationale; T06 validation proves exact parent hashes and equivalence-class membership. All calls passed without validation retry, replay is byte-exact, and no holdout, table, T08 graph, projected DAG, task, or Oracle input was accessed. Next is T11 graph metrics.

### T11 — Graph metrics

Complete: froze skeleton, CPDAG, DAG, SHD, normalization, zero-denominator, applicability, and scene-macro conventions; evaluated 5 graph views on each of 8 development scenes; emitted 40 byte-reproducible records plus Hybrid error attribution. Oracle edges remained in memory, holdout/tasks/builders were untouched, and no LLM calls occurred. SID/AID are explicitly unavailable rather than zero because no implementation is pinned and validated. Next is T12.

### T12 — Fixed reasoner and scorers

Complete at the implementation/development-evaluation level: froze the graph+query+ID/type-only glossary view, implemented exact compatible-DAG enumeration and conservative CPDAG `undetermined` semantics, added isolated official-target loading and both scorers, and produced 175 replay-verifiable development records with no holdout access. The Gemma `G_ORACLE` sanity result is only 19/35, so the contract is ready but this model is explicitly not holdout-ready; T12 must be refined/versioned before T13/T14.

T12 v2 model-independent amendment complete: preserves v1 as a diagnostic baseline, adds 150 answer-free synthetic conformance cases, five task-specific response schemas, canonical identical-input caching, and a Pearl back-door construct-validity sensitivity. The first separately frozen GPT-5.4 Mini candidate failed its engineering smoke because three attempts exhausted the 4096-token reasoning budget before visible JSON. It was stopped before the 150-case and Oracle-development gates; no holdout call occurred. A new candidate must be pre-registered before continuing.

Mini-B was then pre-registered with the sole runtime change `max_output_tokens: 8192`. It passed the 10-case technical smoke with 10/10 first-attempt parses and zero retries; diagnostic strict accuracy was 9/10. The run intentionally stopped before the 150-case prospective accuracy gate for budget review. No development or holdout evidence was accessed.

Mini-C increased only the ceiling to 10240 and added a pre-live <=0.80 utilization gate. One attempt consumed the full 10240 reasoning tokens without visible output, then the retry completed with 3324; therefore the headroom gate failed despite 10/10 eventual parses. The 150-case run remains blocked. Further work should test medium effort or a separately versioned prompt rather than repeatedly lifting the ceiling.

Mini-D performed that controlled effort test: it kept the 10240 ceiling and prompt v2 unchanged and changed only `reasoning_effort: high -> medium`. It passed the engineering smoke, then completed the approved 150-case conformance run with 150/150 first-attempt parses, zero retries and maximum utilization 0.5047. Scientific accuracy was 105/150 = 0.700: only CPDAG-answered accuracy passed, while overall, DAG, CPDAG-undetermined and per-task gates failed; forbidden-controls reached only 7/30. Mini-D is therefore not eligible for Oracle-development, full matrix, or holdout. A separately versioned candidate is required before T13/T14.

T12 v3 prompt contract is implemented as a separately versioned candidate design. It preserves Mini-D's model/runtime and canonical graph encoding while replacing the generic prompt with a shared base plus one routed task module. The base operationalizes compatible-DAG enumeration, CausalDS edge removal, subset enumeration, d-separation and sentinel precedence; internal `no_valid_adjustment_set` is serialized only as official `no_backdoor`. The opened v2 suite remains diagnostic-only.

The sealed v3 suite was subsequently generated with seed 1203 and frozen before live inference: 150 five-node cases, 30 per task, with 90 answered DAG, 30 invariant CPDAG and 30 undetermined CPDAG cases. It contains no CausalDS story, answer or holdout evidence, has zero exact v2 case overlap, and its production/independent solvers agree 150/150. The frozen 10-case smoke passed every engineering gate.

The authorized full conformance run reused the ten smoke responses, added 140 new case calls and five registered retries, and reached 146/150 = 0.9733 strict accuracy. DAG was 87/90, invariant CPDAG 29/30, undetermined CPDAG 30/30, and all five task accuracies were at least 28/30. Every prospective scientific gate passed. Five incomplete attempts reached the 10240-token ceiling before successful retries; retain this failed headroom diagnostic in the audit.

The separately registered `G_ORACLE` development gate then ran exactly 35 tasks over the seven frozen primary development scenes. It reached 34/35 = 0.9714, with 35/35 first-attempt schema compliance, no retries, every task at least 6/7, and all 12 required empty-sentinel records correct.

The separately registered full development matrix is complete: 7 scenes × 5 tasks × 5 graph conditions = 175 records, but only 105 unique canonical inputs. It inherited 35 Oracle identities, made 70 new calls, and reused one response for every identical canonical input. All 175 records passed schema on the first attempt with zero retry/incomplete calls. Oracle-answer results were Oracle 34/35, LLM 33/35, Hybrid 31/35, projected SCD 6/35, and raw SCD 4/35; uncertainty-aware results were 34/35, 34/35, 32/35, 33/35, and 35/35. These are descriptive development results and were not used to retune T08–T10 or the reasoner. All integrity gates passed; `reasoner_frozen_for_holdout: true`, `holdout_reasoner_ready: true`, and `t13_eligible: true`. T13 and holdout remain unstarted.

### T13 — Frozen task manifest

Complete: froze the exact 25-scene graph holdout (20 primary + 5 supplementary), the common five-task primary panel, all five graph conditions, model snapshots/API parameters, prompts/schemas/parser/scorers, SCD/Hybrid/graph contract, retry/cache/resume/failure rules, T14 order/paths/counts, metrics and paired scene-clustered/BH analysis. The 77 supplementary rows remain exploratory inventory with zero fixed-reasoner records. Four T13 artifacts replay byte-for-byte; zero API call or holdout/gold/Oracle-edge access occurred. T14 is authorized but not started; any change requires a new experiment version.

### T14 — Released P0

Complete: opened the graph-cohort 25-scene holdout as one logical resumable run after the T13 seal. Built 25 LLM, 25 raw SCD, 25 projected SCD and 23 Hybrid graphs; two Hybrid conditions terminated without fallback. Loaded 25 Oracle DAGs grading-only in memory and emitted 125 graph schedule rows without persisting Oracle edges. Completed all 500 primary downstream rows from 245 canonical identities; supplementary reasoner rows remained zero. Offline graph/reasoner/audit replay passes. T15 statistics have not started.

### T15 — Clustered analysis

Complete: computed scene-macro summaries, 5,000 paired scene-clustered bootstrap replicates, all compatible pairwise contrasts, BH correction, exact McNemar sensitivity, projection sensitivity and applicable A–D outcomes. The analysis replays byte-for-byte with zero API calls and leaves T14 unchanged.

### T16 — P0 findings

Complete: published `reports/p0_findings.md`, froze supported/unsupported claims, retained null/adverse findings and selected `REFINE`. This authorized T17 design only; T17 has since frozen that protocol without starting P1 execution.

### T17 — Freeze P1 Hybrid protocol

Complete: froze the fresh-SCM generator contract, exact task/query balance, three semantic-evidence doses, BOSS CPDAG primary substrate, DirectLiNGAM sensitivity role, global H2 forced/selective rules, abstention selection, evaluation schedule, statistics, evidence boundaries, and stage gates. No scene was generated and no model/H2/holdout execution occurred.

### T18 — Fresh SCM generator and inventory

Complete: implemented and audited the deterministic 100-scene generator, five tasks per scene, exact 20/80 split, primary `N=2000` samples, nested raw `N=500/10000` prefixes on 20 scenes, and Oracle-CPDAG eligibility. Production and independent solvers agreed 500/500; byte replay covers all 480 ignored raw artifacts and versioned manifests. No semantic model, SCD, Hybrid, H2, or holdout scoring ran.

### T19 — Controlled semantic-story variants

Complete: generated 300 deterministic stories for 100 scenes with exact full/partial/ambiguous evidence rules, 100 neutral alias maps assigned independently of graph position, a story-only model allowlist, public-text truth parsing, and a 20-development-scene blinded internal QA panel. QA passed 20/20 scenes and 60/60 evidence classifications, but is explicitly internal rather than independent external human validation. No API, SCD, LLM, reasoner, H1/H2 or holdout evaluation ran.

### T20 — H2 offline implementation and conformance

Complete: implemented strict semantic-preference input validation, global H2-Forced optimization over consistent CPDAG extensions, and H2-Selective exact-parent abstention. Production and independent solvers agreed on 150/150 forced and 3,000/3,000 selective decisions; 30/30 invalid inputs were rejected. No API or P1 scene was accessed.

### T21 — Development graph construction and threshold gate

Execution complete, gate not passed: 80 captured API attempts yielded 60 shared preference artifacts across 20 development scenes. H2-Forced remained valid on all scenes/variants, whereas H1 was valid on 8/20 full-story scenes. No selective candidate reached the frozen 0.95 orientation-precision minimum, so no threshold exists for P1 v1 and holdout remains sealed.

### T21 amendment, then T22–T24

T21 Amendment v2 complete, gate not passed. Prompt v2 passed a sealed 120-case semantic-preference suite at 100% for forward, reverse and ambiguous classes. The development rerun preserved the model, BOSS substrate, H1/H2 implementation and threshold grid, but no candidate met 0.95 orientation precision. The additional standalone partial/ambiguous graphs and Oracle-skeleton diagnostic were not used to select a threshold. Further prompt tuning and T22 are not authorized; the next scientific action is to revise the P1 claim/design as a new protocol version or close P1 with the negative development finding.

T21 Amendment v3-A complete: froze the P1-v2 Edge-Selective successor without implementation or execution. Only BOSS-undirected edges are mutable; exact credible-extension consensus and Meek closure must produce a provenance-labeled partial graph. The 20 existing development scenes are engineering-only, a new 20-scene validation cohort will select among 20 frozen threshold candidates, and the existing 80 holdout scenes remain sealed. Only T21 v3-B offline implementation and synthetic conformance are authorized next.

T21 Amendment v3-B complete: implemented the versioned partial-graph/decision contracts, exact credible-extension Edge-Selective production solver, independent topological-order/brute-subset reference, deterministic Meek R1–R4 closure and a 180-case synthetic suite. All 3,600 threshold decisions agreed and all 40 invalid fixtures failed closed. No P1 scene or API was accessed. T21 v3-C may now generate and freeze exactly 20 new validation SCMs offline; semantic calls and holdout access remain unauthorized.

T21 Amendment v3-C complete: generated and froze the prospective threshold-validation cohort with exact IDs `P1V000–P1V019`, seed 21301, N=2000 observations, 5 tasks/scene and 3 deterministic story variants/scene. All registered allocations and 100/100 independent target agreements passed; raw and versioned artifacts replay byte-for-byte. No model or causal method ran and existing development/holdout artifacts remained untouched. T21 v3-D may run the frozen semantic model on this cohort and evaluate exactly 20 threshold candidates; final holdout access remains unauthorized.

T21 Amendment v3-D complete, gate failed: 20 BOSS validation graphs and 60 frozen GPT-5.4 Nano preference artifacts were produced with no retry. Exactly 20 preregistered Edge-Selective candidates were evaluated. Graph validity was 100%, but the maximum observed precision was 0.8557 at 97 answered edges and 0.4554 coverage; therefore no candidate met the 0.95 safety gate and no threshold was selected. T21 v3-E must record the fail-closed terminal decision; T22/final holdout execution is not authorized.

T21 Amendment v3-E complete: closed P1-v2 as a retained negative result, froze 70 versioned v2/v3 artifacts by hash, prohibited post-validation gate changes and confirmed the final holdout remains sealed. T22 is not authorized. Only design of a separately frozen P1-v3 Evidence-Selective Hybrid is allowed; Bootstrap-BOSS execution, semantic API calls and new cohort generation remain blocked until that protocol exists.

P1-v3 Evidence-Selective protocol freeze complete: registered Bootstrap-BOSS as the sole primary statistical method with 200 size-N resamples, deferred the SCD ensemble, froze the five adjacency and three direction thresholds, six balanced whole-graph GPT-5.4 Nano prompts, deterministic evidence validation, empirical-reliability classes, statistical veto, partial-graph/ledger contracts and Learn-then-Test risk control. The next action is implementation and synthetic conformance only; study-scene Bootstrap execution, cohort generation, API calls and final holdout remain forbidden.

P1-v3 Bootstrap-BOSS offline conformance complete: the production aggregator and an independent reference counted four edge states identically on 60/60 synthetic cases and created identical valid parents on 900/900 registered threshold decisions. Deterministic bootstrap indices, independent standardization, completed-PDAG inputs, run/node ordering, immutability and 30 fail-closed fixtures are covered. No study method execution occurred. Next is offline semantic vote/reliability and statistical-veto conformance; power analysis, cohorts and API remain blocked.

The next action is to implement the six-vote semantic agreement classifier, evidence-quote validator, empirical-reliability records and statistical-veto decision table completely offline. The existing P1-v2 development/validation cohorts may not be reused for tuning, and the 80-scene final holdout remains sealed. T22/T23 remain unauthorized.

The offline semantic-reliability/statistical-veto implementation is complete. Before any study execution, the next authorized task is prospective power analysis and disjoint successor-cohort design. It must determine calibration/validation sample sizes and freeze split rules; it does not authorize 200-run Bootstrap-BOSS, scene generation, semantic API calls or final-holdout access.

Prospective power/cohort design is complete: 40 method-development, 400 semantic-calibration and 400 threshold-validation scenes are planned as disjoint roles. The next authorized task is offline implementation and synthetic conformance of the successor generator/split allocator only. It must not materialize the 840 study scenes, run Bootstrap-BOSS, call the semantic model or access the final holdout.

Successor generator/split conformance is complete using synthetic namespaces only. The next authorized task is to design and freeze a runtime/cost pilot offline. The pilot itself, real cohort generation, Bootstrap-BOSS execution, semantic API calls and final-holdout access remain unauthorized.

Runtime/cost-pilot design is complete and frozen offline. It preregisters a 9-scene synthetic panel, 270 measured Bootstrap-BOSS fits, 108 semantic calls, resource projections, feasibility gates and strict scientific-use boundaries. No pilot artifact was materialized and no execution occurred. The next authorized action is only an offline preflight freeze that must pin exact synthetic IDs, runners, environment, official rate card, approved budget and disk capacity; pilot execution still requires explicit user authorization.

Runtime/cost-pilot preflight is complete and frozen offline. Exact synthetic identities/blueprints, runner dependencies, environment, machine capacity, conservative cost ceiling and USD 1.50 pilot budget are pinned. Official current Nano pricing and remaining platform balance remain unverified offline, so `execution_ready` is false. Only a separate execution-authorization checkpoint may resolve those blockers; no pilot workload is currently authorized.

Execution-authorization checkpoint complete with `DENY_PENDING_BALANCE_VERIFICATION`. Official GPT-5.4 Nano Standard pricing and the budget-guarded semantic adapter are pinned. The project key cannot read the Admin-only organization-cost endpoint, so balance remains unknown and no pilot execution is authorized. Only a balance-attestation amendment is allowed next.

Balance-attestation amendment complete: USD 5.52 spend / USD 15.00 limit leaves USD 9.48 headroom, passing the technical budget gate against the USD 1.50 pilot cap. Because the platform hard limit is off, the internal controller and freshness recheck are mandatory. Execution remains unauthorized until a separate final GO/NO-GO instruction.

Final pilot GO/NO-GO complete with `GO_READY`. All blocking gates passed and the exact synthetic pilot is execution-eligible, but this checkpoint neither authorizes nor starts the workload. A separate explicit run order is required; attested spend must still be fresh at runtime and the 840-scene study remains forbidden.

P1-v3 A1/B/C offline conformance complete: the orchestration fixes A1 at the historical H2 thresholds, shares the Single-BOSS parent for A1–B, and shares one semantic cache for B–C. Production/reference agreement passed on 30 A1, 30 B and 420 valid C branches; 450 coverage checks and 36 fail-closed mutations passed. The next planned stage is a separately authorized offline successor cohort generator and exact split freeze. Study-scene BOSS/Bootstrap, cohort materialization, semantic API and final holdout remain unauthorized.

P1-v3 successor exact split freeze complete: exact identities and strata are pinned for 40 development, 400 calibration and 400 validation scenes, but these are identity-plan rows rather than generated cohort artifacts. Six component seeds and one story-template-instance ID are unique per future scene; the generator materialization entry point still fails closed. A separate comparison-specific runtime/cost authorization checkpoint is next. Scene generation, BOSS/Bootstrap, semantic API and final holdout remain unauthorized.

P1-v3 comparison-specific runtime/cost pilot checkpoint registered: exact engineering-only IDs and workload ceilings are frozen, but the decision is `DENY_PENDING_FRESH_BALANCE_AND_LIVE_PREFLIGHT`. The next permitted action is an offline comparison runner/live-preflight freeze plus a fresh platform spend/limit attestation. It does not authorize pilot scene materialization, any BOSS/Bootstrap fit, semantic API calls, 840-scene generation or final-holdout access.

Comparison live runner/preflight complete: runner, environment, cache/retry policy, exact ceilings, project allowlist/rate limits and fresh USD 5.68/15.00 attestation are frozen. The preflight is ready only for a separately instructed final GO/NO-GO. Until that artifact exists, `--execute` must fail before side effects and no pilot/scientific workload is authorized.

Comparison-pilot final GO/NO-GO complete with `GO_READY_NOT_AUTHORIZED`. The exact 9-scene/270-fit/180-call engineering pilot is eligible for a separate live-authorization checkpoint, but execution remains false and the runner must still fail closed without that artifact. Hard-limit enforcement remains unattested; no 840-scene materialization or final-holdout access is permitted.

Comparison-pilot live authorization complete with `ELIGIBLE_WAITING_FOR_SEPARATE_EXECUTION_ORDER`. The expiry-aware executor may run only the registered engineering scope after a separate explicit run order; automatic execution is false. Scientific cohort generation, existing holdout access and scientific threshold selection remain unauthorized.

Comparison runtime/cost pilot complete with the exact 9/279/180 workload and no provider retry. Runtime, storage, tokens, cost, response validity and pair validity are frozen in the execution audit. Because this is an engineering pilot and strict pair validity is 684/957, scientific scale-up remains blocked pending a separate review/GO-NO-GO checkpoint.

Pair-level successor protocol freeze complete offline. The successor must implement independent production/reference validators and synthetic conformance against the frozen three-status, five-validator-outcome and complete-only six-vote contract. Current pilot responses cannot select gates or claims; no rescoring or execution is authorized yet.

## Research integrity checklist

- [x] reasoner never sees causal story or observational table
- [ ] no oracle leakage
- [ ] raw CPDAG distinguished from projected DAG
- [x] hybrid cannot change skeleton in H1
- [x] same reasoner across graph conditions
- [ ] scene-level inference without pseudo-replication
- [ ] holdout configuration frozen
- [ ] all co-equal outcomes reported, including null/adverse results

P1-v3 semantic model/effort pilot checkpoint complete: the exact Nano/Mini × none/medium matrix, prompt/schema/validators, balanced six-vote rules, raw caches, incidents and usage accounting are frozen. Mini-medium is the primary semantic candidate and Nano-medium is the cost-sensitive comparator. The six pilot scenes are closed to further prompt tuning.

P1-v3 Mini-medium independent-confirmation protocol freeze complete offline: exact IDs `P1IC000–P1IC019`, master seed 53001, component seeds and 60 public story texts are pinned. Oracle truth is represented only by commitments in versioned artifacts and may not be used for scoring until all authorized responses are frozen. No observation, BOSS/Bootstrap fit, API call or holdout access occurred. Only an offline statistical-parent/input preflight freeze is authorized next.

P1-v3 Mini-medium independent-confirmation statistical-parent preflight complete: exact observations, 4,020 statistical fits, 300 thresholded candidates, 119 Oracle-blind pair groups, 360 future semantic inputs/model and 12 smoke IDs are hash-frozen. The next permitted action is a separate semantic live-authorization checkpoint; no call or Oracle unseal is implied.

P1-v3 Mini-medium semantic live-authorization checkpoint complete and fail-closed. The exact smoke scope is registered, but live permission is denied until a fresh current project spend/limit attestation is recorded. The runner must reject `--execute-smoke`; full confirmation, comparator, Oracle and holdout remain unauthorized.

Fresh spend amendment and successor smoke authorization complete: USD 5.87 spend / USD 18.00 hard limit leaves USD 12.13 headroom. Exactly 12 frozen Mini-medium smoke calls and at most 16 provider attempts are eligible, but no call has started and a separate execution order is mandatory. The remaining 348 calls, Nano comparator, Oracle scoring and holdout access remain unauthorized.

The separately ordered 12-call Mini-medium smoke is complete and passes all engineering gates: 12 parses, no retry/error/truncation, 62/63 valid pairs, full production/reference agreement and USD 0.037656 accounted cost. One invalid evidence-ID pair is retained as an abstention. A distinct review/GO-NO-GO checkpoint is required before any of the remaining 348 calls.

Post-smoke review is frozen as `GO_READY_NOT_AUTHORIZED`. All registered smoke and budget gates pass; the conservative USD 1.370946 remaining projection is below the USD 1.962344 remaining cumulative cap. No API call or live permission was created. Next is a separate exact-348 live-authorization checkpoint with a still-valid spend attestation, attempt/resume ceiling and cumulative USD 2.00 stop.

The exact-348 live-authorization checkpoint is complete. It hash-pins the remaining call set, a 464 new-attempt ceiling, two transport-only retries per call, append-only resume guards, pair-level abstention without semantic retry, and a cumulative USD 2.00 cost stop. It is eligible but idle: execution requires a separate order before attestation expiry, while Oracle, threshold selection, Nano and holdout remain blocked.

The exact-348 execution is complete and the full 360-response cache is frozen. The run reused 12 smoke calls and added 348 calls with no retry, provider error or truncation. Production/reference validators agree on all 2,142 pair records and all 357 six-vote groups; pair validity is 93.56%, while automatic-candidate coverage is 42.86% overall (83.19% Full, 45.38% Partial, 0% Ambiguous). Accounted cost is USD 1.3779135, below the USD 2.00 stop. These are Oracle-blind response-quality and coverage measurements; accuracy, threshold selection, Nano comparison and holdout access remain blocked pending a separate response-freeze review and Oracle-scoring authorization.

The response-freeze review and Oracle-scoring authorization checkpoint passes all prerequisites and grants a separately ordered deterministic scoring run over exactly 153 frozen automatic candidates. The scorer, 357-group denominator, 20-scene cohort, Oracle seal, commitments, gates and clustered analysis are hash-pinned. The checkpoint itself performs no Oracle regeneration, accuracy calculation, threshold selection, API request or holdout access; registered precision gates remain unevaluated until execution.

The separately ordered Oracle-scoring execution verified all twenty commitments and scored the exact 153 authorized candidates. All 153 match the Oracle direction: selective precision 100%, one-sided 95% Wilson lower bound 98.26%, and coverage 42.86% over 357 frozen edge–story groups. Full and Partial contribute 99 and 54 correct directions respectively; Ambiguous publishes none. Every preregistered gate passes. This is selective precision under synthetic Oracle-consistent stories, not whole-graph accuracy or external generalization. No threshold was selected and the existing holdout remains untouched.

The result-review GO/NO-GO grants only a successor-protocol amendment. Existing A0/A1/B/C artifacts remain useful as historical/offline conformance evidence, but their frozen semantic component is Nano with an older contract; they cannot be silently reinterpreted as Mini-medium results. The exact 840 identity plans remain reusable and unmaterialized. The next checkpoint must replace and hash-freeze the semantic model/contract, preserve the primary B-versus-C isolation, stage execution as 40 development then 400 calibration then 400 validation, and update runtime/cost controls. No successor execution is currently authorized.

The successor amendment is now frozen offline. A0 remains immutable historical context; A1 uses the Mini-medium runtime with the legacy probability contract; B and C share the confirmed Mini-medium sentence-ID six-vote responses so their primary contrast isolates Single-BOSS versus Bootstrap-BOSS. The 95% certified-auto precision lower-bound gate remains unchanged. The exact 40/400/400 identities are reused but unmaterialized, and the only authorized successor action is offline A1/B/C conformance.
