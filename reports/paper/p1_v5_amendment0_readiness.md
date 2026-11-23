# P1V5 v5.6 — Amendment 0 readiness review

Decision: **READY_FOR_OWNER_SIGNOFF** for the 34-file J6 candidate only. See `p1_v5_amendment0_owner_decision_review.md` for the manifest and receipt pins. Historical reviews below are retained. This is not a signature or execution authorization.

### Owner-approved naive comparator checkpoint

The disposition `p1_v5_amendment0_naive_hybrid_disposition.md` supersedes the earlier request for clarification. The fixture ledger and JSON schema cover all three routes, missing versus explicitly non-directional responses, compelled overrides, coin identity and cycle membership. Example: 3 LLM, 1 parent, 1 coin, 1 override and 3 cyclic edges in 1 graph. The schema was separately checked against the emitted fixture with Draft 2020-12 validation. The alias check concerns the fixture mapper only. Whole-suite staged replay: 43/43 PASS, exit 0. A 33-file candidate manifest and separate machine-readable replay receipt are in data/manifests (p1_v5_amendment0_naive_candidate.sha256 and p1_v5_amendment0_naive_replay_receipt.json). No certification, signature or study execution. A final owner-facing reconciliation of this candidate remains separate.

### Owner clarification before final sign-off

Three additional offline tests (`tests/test_p1_v5_signoff_boundaries.py`) passed. With 220/10,000 adverse draws after the only unaudited label flips, nominal RQ2 rank 250 stays positive; selected rank 200 gives zero. The common sensitivity implementation therefore returns “not reached” versus rho*=1, respectively. An independent fixture verifies positive counts for empty non-supported only (123) and both reasons (234), total 357. A descriptive point helper scores supplied frozen publications and checks the non-abstaining baseline; its fixture checks Δc_max=1/2 and naive risk=1/2. These synthetic values are not research results.

Signed §1/§2 specifies the naive comparator's scope and single non-abstaining point, but no unambiguous direction source for a parent-reversible pair with no usable directional text was identified. Scoring a supplied point is deterministic; generating that point may not silently introduce a tie-break or a different baseline. Owner must identify the frozen producer/rule, or explicitly place producer choice in a later preregistered implementation stage with only artifact scoring frozen now. Final per-edge provenance, schema/replay receipt and release manifest remain pending. No replacement of the previous candidate's manifest and no signature.

### Positive-control reporting checkpoint

Final clean replay: 38/38 tests passed in the rebuilt locked environment. The 28-file candidate inventory is `data/manifests/p1_v5_amendment0_positive_report_candidate.sha256`; staged source/tests were byte-compared with the checkout. Enriched report digest: `1f579db5c6b82a90713dd9286ae42c143d58e3121e5c1a6986995b61b96df272`; phase trace: `0465a58caca022a41c8ef7c8823301e2cccb61d0f3b17b45b0a2575db641a01d`. This is a candidate, not an authorization.

Scorer NA flags are tallied separately per registered positive contrast. The phase evaluator rejects incomplete partitions and reports detected, estimable non-detection, NA, full denominator, detection/NA rates and a descriptive equal-tailed exact 95% Clopper–Pearson interval. The decision uses integer counts only. For 1600/2000 with 100 NA the remaining count is 300 and the interval is [0.7817853421, 0.8173307021]; 1599/2000 fails. All-NA and all-detected fixtures check the two endpoint formulas. A separate decision-phase field distinguishes NOMINAL, fresh VERIFY, and a STOP before positive gates were evaluated.

For paired VERIFY studies, retain both nominal and selected decision tails and lower bounds on the same payloads/draws. Only selected decisions supply claims. Report-enabled RQ2 diagnostics partition empty draws into zero match alone, empty non-supported denominator alone, and both; rates use all draws and preserve multiplicities. These schema additions change enriched report hashes, not the registered scientific thresholds. Remaining owner-review items (including complete handoff/schema reconciliation) are not cleared by this fixture checkpoint.

### Registered study RQ payload binding — fixture PASS

The registered phase entrypoint rejects legacy single-payload studies. Each paired item binds role, study identity, separate payload digests, common scene/method contexts and the keyed draw digest before scoring. The tally takes three RQ1 decisions from the first invocation of the shared scorer and two RQ2 decisions (including F clone diagnostics) from the second. Legacy single-stream helpers remain for historical unit fixtures only. No scorer endpoint, alpha or gate changed.

Two targeted P3/F4 wiring fixtures passed in the rebuilt prefix: reader RQ1 lower bound 1, both RQ2 effects zero; all five decisions equal independent calls on their intended inputs. Missing, role-swapped, scene-misaligned and draw-mismatched pairs failed before the scorer even after updating container hashes. Replays: P3 `dd5a391af3eedd717904d03701451f3e0b104f0ea359167d5c716dc7b1921167`; F4 `acc4f4f82ed6f42a780dc17b28ac325ec2a722e9be6f0677e9f74daa5ce86dd0`. Fixed synthetic predictions/draws test routing, not scientific power. The previous 27-file candidate is historical, not a manifest for this changed code. Next: reporting schema and full clean replay.

### Cell B 8–20 nodes and prefix replay

Clean staged replay of the final candidate in the rebuilt locked environment: **35/35 tests PASS**. The primary report digest remains `566122d3d7567f8a7abd6eb44f64b63ab06ce4372049aa79f1aa2daad36431ea`.

For 8–20 nodes, recover the equivalence-class constraints from the skeleton and unshielded colliders and test each edge orientation by consistent DAG extension; do not enumerate permutations. A connected reversible path at 8 nodes also passes the independent exhaustive completion check. Fixture paths at every integer size through 20 verify the prefix-dependent conflict: accepting A→B makes C→B incompatible on A—B—C, while C→B alone is compatible. Replay verifies ordered indices, queried reversible pairs, unique proposals and each logged decision, adding only compatible proposals to the accepted prefix. Missing, reordered and relabelled traces are rejected. The fixture inventory binds per-scene/pair graph, pool and trace via runtime source digest. Scope: replay of a pinned prefix, not independent proof that a live engine emitted it or sorted all candidate scores correctly.

The four-outcome graph-to-table fixture also runs at 20 nodes (same core, additional isolated nodes) and produces the unchanged hand-checked table digest `77a8a97f344e4567b5956eaec3a157029fba3e05b6996cc6e11fd96779344758`. The 27-file candidate manifest digest is `111c41a5a0db963fd11cc0e7710d8167fd5e25481e9c435f7932907341265bf2`. This closes the scale/prefix fixture checkpoint, not final approval of all protocol outputs; final requirements reconciliation and owner sign-off remain separate.

### Cell B graph derivation fixture

Clean staging in the rebuilt hash-locked prefix: **33/33 tests PASS** after the graph-source change. The canonical primary report digest `566122d3d7567f8a7abd6eb44f64b63ab06ce4372049aa79f1aa2daad36431ea` and phase replay digests are unchanged.

The graph-backed fixture verifies the reference CPDAG against its truth DAG, validates the injected reversal and true neighbor directions, and distinguishes GT-i from GT-ii/iii by compatibility with a consistent extension. For runtime outcomes it reads the estimated parent edge type, the query inventory and the matching trace. A queried edge without a trace fails closed. A hand-checked four-scene fixture exercises all four outcome columns and all three insertion rows, including the same chain reversal with and without a covered neighbor. Rehashed incorrect insertion labels and missing trace fail, and reversing source row order preserves bytes. Graph fixture SHA-256: `77a8a97f344e4567b5956eaec3a157029fba3e05b6996cc6e11fd96779344758`. Candidate manifest SHA-256: `094b9bed3afa35d194eea180e081a3618cb5123f86db8e1e2f822af50076b1b9`.

Final reporting review: Cell A primary contrasts, sensitivity and descriptive CI have fixture evidence; the Cell B 3×4 join now has graph-backed fixture evidence. The exact CPDAG validator used here is limited to eight nodes and does not cover the registered 8–20-node range. Runtime conflict/compatibility is read from the frozen trace, not independently recomputed from the accepted orientation prefix. Production artifact binding and those larger-graph/trace checks must be resolved before sign-off; no signed artifacts or live execution.

### Cell B source-binding fixture

Full clean staging replay in the previously rebuilt, hash-locked temporary environment: **32/32 fixture tests PASS**. The primary scorer report and registered phase fixture digests are unchanged. All 26 candidate file hashes matched the local checkout.

The optional descriptive report now joins Cell B inventory, reference and runtime rows by cohort, cell, scene and canonical pair, checking artifact digests and independently pinned per-record source digests. It requires exact identity coverage. A `Not-queried` count requires an explicit runtime row with absent parent state and not-queried handling; omission is rejected. Fixture tests reject rehashed swapped reference labels, rehashed runtime edits, missing rows and duplicates. Reordering all three source files and updating only their file hashes leaves the table bytes unchanged. Fixture SHA-256: `74e75b94b7617bbd8c3c0c894880fc695b0bb443b9ee3beafa37396b4cbba1da`. Candidate manifest SHA-256: `34a70ae1c734c17140b8978feda14da0ff539a0ba88515b32c763f0a9ba6f269`.

This verifies the join against a frozen inventory but does not derive reference classes directly from the reference CPDAG or verify the declared runtime state against a production parent/query trace. Those bindings and the final reporting inventory review remain open before sign-off. No signed files, TEST, timing, simulation or API execution.

### Hash-locked rebuild and reversible reporting candidate

Clean-prefix replay: **31/31 fixtures PASS**, `pip check` PASS, and 22/22 staged source/test hashes match the 26-file candidate manifest. Existing golden report and phase digests are unchanged. Joined descriptive fixture SHA-256: `af49945326ee94c890200998822229120f45cf0f54fada8625bc90443f1e6b8d`. Candidate manifest SHA-256: `8f5ea58db0c01850bdd55c12e9681bc9c508811c976c88d640e5810f53ce22c7`. The rebuild and replay do not close the Cell B production provenance/reporting gap.

Added optional descriptive output on the shared fixture replay path. It verifies the metadata digest and exact Axis A query-pair inventory, checks each annotation against the frozen primary context, and derives publication and SCM correctness from scorer inputs. It reports compelled/reversible counts and a descriptive 95% scene-cluster percentile CI on published reversible directions, with 50% chance as reference and undefined draws counted separately. Axis B remains an aggregation of supplied, hash-pinned classifications, not a production classifier or a verified Cell B join. The actual artifact manifest binding for descriptive metadata and the Cell B classification/identity contract must still be reviewed before sign-off.

The win-64 wheel lock pins eleven distributions by SHA-256. The rebuild uses a new temporary Conda prefix from the explicit Conda lock and installs the pinned wheels locally with pip hash enforcement. The original cau is unchanged. An offline first attempt stopped on an uncached Conda dependency; the next build was allowed to fetch that package. No protocol file, tag, OSF registration, pilot, TEST, simulation or semantic API was touched.

### Reporting and clean replay candidate

Clean-directory result: **30/30 fixture tests PASS** in `cau`. The report, phase, integrated tally and F-draw replay digests match their previous values. All 25 candidate entries were rehashed against the checkout; candidate inventory SHA-256: `62942cf902db575022e32d86500bd2d41fc8a7444bb1cb3c0f5831c06ce5f286`. This is clean source staging, not a clean rebuild of the runtime.

Added a fixture-tested descriptive aggregator for the seven Axis A strata and the Cell B 3×4 insertion/outcome table. Axis A returns exact denominators and null ratios where undefined; mixed-method inputs and duplicate identities fail closed. This helper consumes already joined records and is not yet a verified production report adapter. The signed package verifier passed. The per-method reversible-edge scene-cluster CI, full descriptive report binding and production results schema still need conformance before sign-off.

Captured the win-64 `cau` Conda explicit package inventory with SHA-256s, and a version-pinned Python fixture dependency inventory in `configs/`. Python wheel bytes are not pinned and a fresh environment has not been rebuilt from these files. The 25-file fixture candidate byte inventory and staging script are separate from the signed v5.6 package. Offline clean replay stages only scorer source and fixture tests in a fresh temp directory, disables user site and third-party pytest plugins, and uses the existing `cau` runtime. It does not access real TEST or start simulation, timing, or provider execution.

### F1–F4 draw-level invariant conformance

The phase tally now checks each clone contrast on the same bootstrap counts used by the scorer, retaining draw multiplicities. Matched draws require absolute ΔUDR ≤ 1e-12. Empty draws must be represented as missing in the raw evaluation and contribute zero via the shared percentile-bound conversion; original-sample NA remains fixed. The phase trace includes opportunity and violation counts for matched and empty draws, observed clone equality, availability, fixed tail, and no claim when unavailable. The gate counts affected studies, not raw violations, for its zero-tolerance decision.

Fixture coverage: F1–F4 each exercise 9,999 matched and one zero-match parser draw; F4 additionally covers the LLM-only clone. A deliberately non-clone F1 parser produces 9,999 draw violations and stops at NOMINAL_LOGIC under the test phase gate. Scoring with and without instrumentation gives identical primary decisions. Canonical fixture replay SHA-256: `f51c81f70f20ecafcb22e0c6f25cafa62ac266f7b68d8c95ddfc0ab16287c09a`. This supersedes the missing per-draw check in the prior update. Required reporting, environment lock and clean package replay remain open. No full study round, pilot, TEST, API or amendment.

### Integrated phase tally fixture

The strict offline phase entrypoint binds scorer-generated tallies to the registered gate evaluator and requires exact scenario/study inventories per phase before scoring. CAL reuses the prepared inventory. F1–F4 now forward observed availability, fixed-tail, no-claim and observed clone checks to the phase evaluator. Per-draw clone/zero-draw assertions and per-invariant opportunity reporting are not yet wired into this path.

A reduced P3 fixture gives the hand-checked RQ1 LLM-only lower bound of 1 and one detection, with a prior NA counted as zero of one. Its scorer tally feeds the shared phase controller with a test-only gate and exercises both PASS and STOP. Registered gates and denominators are unchanged. Seven harness tests passed in cau; matched canonical phase replay and combined SHA-256 `bb921cf83b48e868af83f1542a9eb9bd23f733425329fa142c78fe72454f81e0`. Full registered rounds were not executed.

### Scorer-to-tally fixture integration

Reduced offline scoring now binds phase, scenario, study index, payload digest, paired draw digest and exact tail multipliers to each result. It rejects missing, duplicated or cross-phase fixture identities before scoring. The P3 all-abstain fixture gives zero detections for each of its three targets out of one study; NA does not reduce the denominator. CAL candidates share payload and draws, while VERIFY uses distinct phase-keyed data and draws. Six harness tests passed in cau; canonical scorer-to-tally replay SHA-256: `b28e7cec944ca462fda455b6dc06cff881a8cbb4c0d5bc7cca6c60f1aabcfc12`.

The reduced tally is not sent to the registered gate evaluator. Phase PASS/STOP is still checked separately with synthetic full-size tallies. Remaining: nonzero scorer-driven tally conformance and binding the complete registered study inventory (including logic checks) to phase gates, then reporting, environment lock and clean package replay.

### NOMINAL / CAL / VERIFY orchestration fixture

PASS on synthetic tallies: nominal acceptance, RQ1-only fallback (0.8 selected; RQ2 unchanged), no passing CAL candidate, and a fresh VERIFY positive-control failure with no return to CAL. All CAL candidates receive the same prepared artifact and paired draw matrix. The tested phase seed streams and draw matrices differ. The runner checks complete scenario manifests of tallies and delegates registered gate arithmetic to `assess_counts`. Five harness tests passed in cau. Canonical four-case replay matched byte-for-byte, SHA-256 `80cbaf05d10bcd10e6a6c8edfe93c331bb04f1532398a8f178aaeccfeb2d8f81`.

This closes the fixture phase-control check, not live readiness: production study/tally binding, required reporting, environment lock and clean package replay still need review before signing. No timing, inference, TEST access or provider execution.

### Approved J4/J6 interpretation and fixture update

The owner approved pooling accepted edges across scenes for the synthetic J4/J6 prior cutoff only. Rank pooled pairs by score with a dedicated, outcome-independent tie stream and return selected edges to their source scene. This aligns the simulated cutoff with the pooled risk estimand; it does not change TEST prior fits, endpoints, or the signed v5.6 files. Freeze those selections within each study before resampling. The scorer reweights and rematches, never regenerates prior selections.

The original 9/80 counterexample is retained. A three-threshold fixture verifies rematching: on the B,B draw threshold 1 is empty, threshold 2 duplicates it, and threshold 3 remains matched. J6 generated-fixture input SHA-256: `7448fd6b3325a12f40b8fc4af257e7c701ae2ed694d9662eb50798e875d6f2a3`; canonical shared output across both adapters: `132aaea83ae44bd5fc4b6edc6f8d8d186e15e26ee7a2c836378ac491a142c2a3`. This is not a general FWER result.

Paired keyed index generation and CAL candidate selection are available as fixture-tested primitives. End-to-end phase orchestration (shared CAL study artifacts per candidate, fresh VERIFY, final gates/STOP and reporting), environment lock and clean replay remain open. No Amendment 0 or scientific execution.

### J4/J6 cutoff-scope blocker

An exact two-scene counterexample through the shared prior matcher passed (`tests/test_p1_v5_prior_cutoff_scope.py`; SHA-256 `5f6997c1d0a2016f7f2a4a822e222a1d4da2152f77af86ebc8305428e6db537e`). One scene contains five high-bin edges, the other five low-bin edges. At q=2, pooled matching compares four high-bin edges; scene-wise prior selection yields two high and two low while the scorer still compares to four high. J4 expectation is zero for both estimable constructions; J6 difference is 0 pooled versus 9/80 scene-wise. Fixed A,A and B,B draws reweight frozen selections, not refit: both give zero if estimable, but B,B makes the pooled single-threshold comparison unavailable. This fixture does not prove a null for every reweighted draw.

The signed appendix defines n accepted edges and a top prefix but does not explicitly say to pool across scenes; its J6 equal-risk rationale supports pooled selection in the observed sample. Seek owner approval of an explicit pooled interpretation, plus review of diagnostic behavior under resampling, before changing the fixture DGP or wiring CAL/VERIFY. No scientific execution; signed package verifier passed.

### Scenario DGP fixture update

Three targeted tests passed. A fixture-only generator covers all 14 scenario IDs and separates RQ1/RQ2 perturbations. J6 enumerates 24 boundary tie orders with one higher-ranked correct edge and two errors among four tied edges; the expected two-edge risk is exactly 1/4. Generated J6 fixture inputs SHA-256 `1220e1e7fd58bd91f2ddbd3bd3efa42f2781a3e90d3ca7b61307e17e173a15d7`; shared scorer result through both adapters `ab575050cd8c4ca5e602436b2d2c0959a20a0a09a3e24b3e59b1e2e1978fb771`. All indices are fixed for replay. Package verifier PASS.

This does not certify a production generator: J4/J6 fixture cutoffs are per scene; the scope of the pooled cutoff construction versus scene-wise construction must be checked before locking the DGP. Check analytic null premises for the pooled matched statistic, threshold deduplication, and the RQ-specific composition of study outputs. Paired draw generation, CAL/VERIFY orchestration and remaining reporting gates are still open. No simulation round or pilot has run.

### Simulation harness fixture update

Four targeted tests passed. Registry digest `4c9492edd467c000474194b9f6a5ea94f5815b32b4c3f5885d77a630e8206206` covers 49,000 planned studies, phase keys, five positive controls and family-specific true null inventories. The golden TIME/J0/0/draws seed is 248847995380695322035608943866622036215; first PCG64 raw value is 12222598006727758381. All four phase vectors are asserted in `tests/test_p1_v5_simulation_harness.py`. Null boundary 272/5000 passes and 273/5000 fails. Each positive gate passes exactly at 80% and fails one below, with full denominators. F-cell FWER tallies are rejected. Fixture harness invokes the same replay/scorer as TEST; the audit replay stayed `e45399b706cc931c38e4fc48d3c32f7c5cc8ffea1144f5b6b55c9a04582b4fae`. Signed package content verifier passed.

Still open: executable DGPs and their analytic/fixture conformance (including J6), paired draw generation and orchestration, actual F invariant observation, CAL/VERIFY fallback selection/wiring, broader stratified reports and environment lock. These fixture gates are not simulation results or proof of readiness.

### Primary report and F-invariant update

The report-enabled scorer separates descriptive endpoints for the primary-scored methods, observed prior threshold dispositions, matched supported precision (ratio of expected counts), contrast decisions/NA and bootstrap diagnostics. For supplied deterministic indices, seed is null unless supplied as metadata; generating/pinning registered draws is a harness responsibility. The two adapters replayed the same enriched bytes; legacy contrasts were exactly equal. SHA-256: `566122d3d7567f8a7abd6eb44f64b63ab06ce4372049aa79f1aa2daad36431ea`. The clone fixture gives yields 20/80 (estimable) and 19/80 (NA), zero matched effect for the eligible whole-tie prefix, no alpha transfer, no claims with both NA, and observed NA held across draws that cross the yield floor in either direction. Four targeted tests and the signed-package content verifier passed. Execution of the F1–F4 scenario harness, broader descriptive/stratified reporting and Amendment 0 remain open.

### Independent LLM-only numerical fixtures

`tests/test_p1_v5_llm_only_expected.py`: both tests PASS. Both adapters returned identical bytes on fixed draw indices. RQ1 expected and observed: shared 160 / 400 SCM edges, guaranteed 80 scenes; 80 correct off-parent and 80 false tied baseline publications vs 160 correct primary ones; effect and lower bound 1/2, favorable at alpha 1/60. SHA-256 `3f7c047a1f0204c1b6771f986402baa5130ca4511470ae77c125aad8f2a5ae2e`.

RQ2 expected and observed: primary yield 320; baseline exactly at floor 80 (true off-query publications excluded), matched 80, UDR difference and lower bound 1, favorable. Below floor (yield 0) returns NA, no favorable decision. Alpha remains 1/40 and the eligible contrast is identical whether parser is eligible or NA. Digests in (LLM eligible, parser eligible) order:

- (yes, yes): `d7585450a5b12ab1d71f553407897325f03a7471fbb58b39e01308aec94c0dd9`
- (yes, no): `d8cdb4cd0d57c350c02e762410215bd7bc6de9c93e3da85b1dc7aeacaf8f7f14`
- (no, yes): `db06ab1a88580c0cd167eb1599fe85a59d5a14e6b620206cdd400118e12f8912`
- (no, no): `390cdf135f1e99e9b33837d032fb3f9b8c121a8c9d644471585ce5fb9022a0e8`

This supersedes the two contrast-specific numerical test gaps below; full reporting, F invariants and registered harness remain open. v5.6 verifier PASS.

### Audit lineage integration (supersedes the wiring gap below)

Both artifact adapters now require the pinned frame, two-rater votes and decisions when an audit is supplied. The 150-block selection (143 A + 7 B) is reconstructed and verified before the scorer is invoked. Only the selected A blocks enter sensitivity; submitted consensus must equal the verified decisions. Rehashed off-sample votes, missing votes, cross-block decision bindings and direct consensus edits fail on both full adapter entrypoints. Reversing all input rows preserved final canonical bytes and enabling sensitivity left the primary bytes unchanged. Audit replay SHA-256: `e45399b706cc931c38e4fc48d3c32f7c5cc8ffea1144f5b6b55c9a04582b4fae`. This is fixture-only: sampling serialization still requires freeze and real human attestations were not collected. The two LLM-only numerical checks, reporting and registered harness remain open.

## Provenance implementation update

Two targeted tests passed. Both fixture scorer adapters now exercise the pinned prior-run envelope: request, engine hash and input hash define run identity; the run binds the output digest. Cross-threshold output linkage, engine drift, missing output and duplicate run identity are rejected even when the replacement artifact has a fresh manifest hash. Reordered valid inputs preserve canonical scorer output SHA-256 `eddf8d561a2f5fd3d123402cb1bf3ab3ddb263424ab269e76100614472896e21`, and pinned audit replay remains `2dc1710bf15ec602e816bb883f538a0f65245b18b08ee82dcdbc8828e44e7b59`.

Separately, the production-shaped audit lineage validator reconstructs 143 A + 7 B selections on a synthetic frame with decoys, requires exactly two distinct declared raters per block, and rejects off-sample votes, missing votes, duplicate rater identities and decisions bound to other votes. SHA-256 ranking uses a candidate canonical key serialization to be pinned/reviewed before Amendment 0. The two-rater validator is not yet wired to produce the consensus artifact consumed by both scorer adapters. Human independence/blinding cannot be established by hashes alone, and the prior checks bind declared artifact provenance, not proof of engine execution. v5.6 package verifier passed. No simulation, real TEST or API.

| Requirement | Disposition | Evidence / gap |
|---|---|---|
| RQ1 Bootstrap vs P1V5 | PASS on fixture | `test_boundaries_and_replay`: lower bound 1, 39/40 screen. |
| RQ1 LLM-only vs P1V5 | Thiếu test | Shared implementation is exercised in replay; add a contrast-specific nonzero expected effect and lower bound with text-only publications outside the primary parent. |
| RQ1 prior vs P1V5 | PASS on fixture | `test_boundaries_and_replay` covers 166/167; `test_prior_rededuplicates_and_rematches_on_resampled_scenes` covers sampled-support dedup and loss of matches. |
| RQ2 parser vs P1V5 | PASS on fixture | `test_boundaries_and_replay`: exact floor and expected 1/8 effect. |
| RQ2 LLM-only vs P1V5 | Thiếu test | Add an independently expected nonzero result for this named contrast and standalone test of invariant claims; replay alone is insufficient. |
| Exact ties and shared bootstrap pooling | PASS on fixture | `tests/test_p1_v5_scoring_math.py` enumerates permutations; `test_many_distinct_weight_patterns` checks scalar/batch parity across 128 distinct patterns; repeated-scene weighting also tested in replay module. |
| NA and fixed alpha | Thiếu test | Both-NA, exact floor and prior instability covered. Add both one-sided availability combinations, explicit no-transfer and all F1–F4 invariants including whole-tie-prefix clone and zero-draw cases. |
| Sensitivity and audit labels | PASS on fixture; thiếu test for production contract | `test_sensitivity_replay_and_known_tipping`, pinned human-audit fixture: found/not reached, flipped scope, counts and unchanged primary. Add explicit adjudication/sample provenance and coverage of decision-tail configuration. |
| Required reporting | Chưa triển khai đầy đủ | Core returns contrasts and selected denominators, not all full endpoints, supported precision, percentile tail diagnostic, complete seed/draw metadata or descriptive/stratified output required by spec. Freeze results schema after adding them. |
| End-to-end replay | PASS on fixture | Final canonical outputs equal through both entrypoints, including reordered pinned audit artifacts. Digests in `p1_v5_scorer_fixture_conformance.md`. |
| Production-normalized artifact contract | Chưa triển khai | Existing envelope explicitly accepts FIXTURE/Cell A only. Specify actual frozen cohorts/cells, external trusted manifest, fit run identity and attestation binding request, engine/config and output bytes for each scene × threshold. Add decoy, duplicate, omission and swapped-run fixtures. No real fits needed. |
| Human-audit attestations and deterministic sample | Chưa triển khai | Existing join verifies supplied block inventory and consensus digest; it does not independently derive the registered stratified sample or verify two annotator submissions/adjudication lineage. Test these from synthetic signed-off inputs without collecting labels. |
| Shared live simulation/TEST routing | Chưa triển khai | Both fixture entrypoints share `score_cell_a`. No executable registered scenario harness, phase-keyed RNG configuration, separate truth-of-null flags or null/positive-control gate runner was found in the V5 scoring files. Add harness importing the same decisions; do not reinterpret inference inside it. |

Runtime observed for fixture checks: conda cau, Python 3.10.21, NumPy 1.26.4, pytest 8.4.2 (version inventory, not timing pilot). Existing fixture draws are supplied indices, not an implementation of the protocol's phase-keyed simulator. A full dependency lock and executable seed/config conformance, including namespace test vectors, are required before pinning. Local tag verification and the original package verifier are integrity checks, not scorer certification.

Order to close: production-format joins and audit sampling on fixtures → missing numerical/reporting conformance → common scorer wiring and deterministic harness/gate fixtures → rerun clean replay and freeze manifest candidate → human sign-off and OSF Amendment 0. Timing pilot only afterward. No TEST access, inferential simulation, provider usage, timing pilot, or Amendment 0 in this review.
