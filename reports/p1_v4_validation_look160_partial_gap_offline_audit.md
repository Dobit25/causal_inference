# P1V4 Partial coverage gap — offline contract audit

Status: **PASS as a read-only diagnostic; implementation-contract mismatch identified.** This is **not** an Oracle re-score, a new validation result, or a policy change.

## Question and denominator

The previously reported scene-mean Partial coverage for Constrained-BOSS was 46.98% at calibration look 440, 46.51% on the supplemental 80, but 25.93% at independent validation look 160. All three calculations use `published directions / parent adjacencies` within each scene, then average scenes equally. The numerator, not the coverage formula, differs.

| Frozen cohort | BOSS Full, published/edges; scene-mean coverage | BOSS Partial, published/edges; scene-mean coverage | FGES Partial, published/edges; scene-mean coverage |
| --- | ---: | ---: | ---: |
| Calibration 440 | 2,335/2,952; 79.06% | 1,386/2,952; 46.98% | 1,228/2,879; 42.71% |
| Supplemental 80 | 443/540; 81.91% | 252/540; 46.51% | 222/530; 42.27% |
| Validation 160, frozen official metric | 854/1,103; 79.88% | 274/1,103; 25.93% | 269/1,074; 26.69% |

`published/edges` is a pooled count shown for orientation; the percentage is the registered scene-macro mean, so it need not equal the pooled ratio exactly. These cohorts have different scene identities; cross-cohort precision or uncertainty is not inferred here.

## Root-cause evidence

The frozen validation execution config specifies `evidence_annotated_overlay_on_immutable_parent_cpdag`. The validation scorer nevertheless imports `score_p1_v4_independent_calibration_look120_oracle.py` and calls its old `output_for_scene_variant`. That routine creates a new partial graph from *visible* directions; if `consistent_extension` rejects it, it suppresses **every** published direction in that scene as `fail_closed_output_inconsistent`. Under the registered overlay contract, the statistical parent CPDAG remains immutable; a compelled arrow withheld from publication is an **abstention**, not a reversible CPDAG arrow. Correct handling validates the parent and semantic constraints separately. The calibration/supplemental overlay scorer follows that contract.

In frozen validation metrics, the old whole-scene suppression affects 79/160 BOSS Partial scenes (257 edge records) and 70/160 FGES Partial scenes (226 edge records). This is a strong implementation-contract explanation for the anomalous Partial gap. It is not evidence that independent validation data are intrinsically much harder.

## Oracle-free replay of publication flags

Using only the hash-verified 320 constrained parent graph artifacts, the registered 160 scene IDs, frozen pair pools and 3,042 six-vote groups, the diagnostic replay applied the existing `validate_evidence_annotated_overlay` function. It compared each resulting publication flag with the 5,998 previously frozen metric records. **No Oracle was reconstructed or opened; correctness was not calculated.**

| Condition / story | Frozen official coverage | Correct-contract diagnostic coverage | Direction flags gained / lost | Old fail-closed scenes | New semantic-conflict scenes |
| --- | ---: | ---: | ---: | ---: | ---: |
| BOSS / Full | 79.88% | 80.70% | 102 / 67 | 23 | 24 |
| BOSS / Partial | **25.93%** | **46.96%** | **245 / 6** | **79** | **6** |
| FGES / Full | 74.78% | 67.63% | 104 / 147 | 29 | 39 |
| FGES / Partial | 26.69% | 39.82% | 169 / 15 | 70 | 24 |

For BOSS Partial, the correct-contract replay publishes 513/1,103 candidate directions versus 274/1,103 in the old metric artifact; it recovers 127 compelled-confirmed and 118 semantic-selected directions, while removing 6 old semantic directions because overlay constraints fail. The scene-macro difference is **+21.02 percentage points**. BOSS Partial diagnostic coverage is therefore close to the historical 46–47% level. FGES Partial also rises, but remains below its historical 42%: a residual cohort/parent/semantic difference still needs investigation after the scorer incident is resolved. Full results also move, including a decline for FGES Full, so the defect cannot be fixed by a simple Partial-only adjustment.

The diagnostic replay has **no new precision, confidence-sequence, High-guardrail or gate verdict**. Extra published directions may be wrong; the old 100% point precision must not be carried over to the new numerator. The frozen validation scoring artifact and its existing decision remain preserved as incident evidence, but should not be used as a clean contract-comparable validation estimate until an independently authorized correction is completed.

## Required disposition before further scenes or benchmarks

1. Register a separate scorer-implementation incident/amendment that pins the evidence-annotated-overlay function and preserves every old artifact. Do not alter model, prompt, stories, parent algorithms, thresholds or cohorts.
2. Build independent conformance tests for compelled-direction abstention, semantic constraint conflict, Full/Partial parity and byte replay. Freeze the corrected scorer before opening Oracle again.
3. Seek a separate authorization for an **offline Oracle replay of the same 160 validation scenes**. Compute corrected precision, coverage, confidence sequences and High guardrail for both parents; report old and corrected results side by side. Do not promote this diagnostic replay to an official result automatically.
4. Only after scientific review decide whether the registered look 200 is needed. No new validation scenes, API calls, calibration tuning or holdout access are justified by this audit alone.

## Audit boundary and reproducibility

Machine-readable artifact: `data/manifests/p1_v4_validation_look160_partial_gap_offline_audit.json`, SHA-256 `D874ED5B94E2C33BDE5D2F0EDD5033F91D779B723CEF39A79043D298C3CC3722`. Re-run `D:\Coding\Anaconda\envs\cau\python.exe scripts/audit_p1_v4_validation_partial_gap_offline.py check` to verify every input hash and exact output bytes; this replay **PASS** in the canonical `cau` environment. Focused overlay/validation tests: **5 passed** in `cau`. All input hashes, parent-graph hash inventory digest and affected scene IDs are recorded in the audit JSON. This diagnostic made **0** API calls, **0** statistical fits, **0** new scenes, **0** new Oracle accesses and did not overwrite official metrics.
