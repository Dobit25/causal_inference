# P1V4 independent validation look160 — corrected overlay replay review

Status: **PASS_CORRECTED_REPLAY_REVIEW**. Registered decision: **CONTINUE_TO_REGISTERED_LOOK_200**. This is an offline replay of the **same** 160 frozen validation scenes, not a new cohort, a new semantic run or a threshold change. The historical scorer/result is preserved separately as incident evidence.

## Why replay was needed

The prior validation scorer validated the visible publication overlay as if it were a new CPDAG/partial graph. When a parent-compelled arrow was withheld because Mini did not confirm it, that scorer could suppress every published direction in the scene. The frozen contract instead keeps the statistical parent CPDAG immutable and records the withheld arrow as an unresolved **publication overlay**. The [scorer correction amendment](p1_v4_validation_look160_overlay_scorer_correction_amendment.md) froze that implementation difference before the separately authorized Oracle replay.

## Corrected results versus historical incident result

Coverage is the scene-mean fraction of parent adjacencies with a published direction. Counts of correct/published directions are pooled over the same 160 scenes; the percentage in the coverage column is a scene-macro mean, not necessarily the pooled count ratio.

| Parent / story | Historical correct/published; coverage | Corrected correct/published; coverage | Corrected compelled / semantic-selected |
| --- | ---: | ---: | ---: |
| Constrained-BOSS / Full | 854/854; 79.88% | **889/889; 80.70%** | 476/476; 413/413 |
| Constrained-BOSS / Partial | 274/274; 25.93% | **513/513; 46.96%** | 260/260; 253/253 |
| Constrained-FGES / Full | 772/772; 74.78% | **729/729; 67.63%** | 374/374; 355/355 |
| Constrained-FGES / Partial | 269/269; 26.69% | **423/423; 39.82%** | 197/197; 226/226 |

All published directions in this replay match the reconstructed Oracle: **100% observed point precision** in the four tracks above. That is not a generalization claim or an unconditional certificate. The new scorer uses no Meek closure and counts a false adjacency that gets oriented as an error. Ambiguous is diagnostic only: **0/120** scenes published an automatic semantic direction for both parents.

The corrected BOSS Partial coverage, **46.96%**, is close to calibration look440 (46.98%) and supplemental80 (46.51%), so the 25.93% anomaly was largely a scorer-contract artifact. FGES Partial rises to 39.82% but remains below its historical ~42% level; cohort/parent differences may remain. FGES Full falls under the correct contract, illustrating why the replay cannot be treated as a one-directional “coverage repair.”

## Registered gate decision, primary Constrained-BOSS

| Gate | Full | Partial |
| --- | ---: | ---: |
| Precision risk e-process, scene-level | PASS; 152 contributing scenes, 0 observed errors | PASS; 156 contributing scenes, 0 observed errors |
| Coverage ≥20% | PASS; 80.70% mean | PASS; 46.96% mean |
| High guardrail, minimum 60 contributing scenes | **NOT PASS**; 37 scenes | **NOT PASS**; 18 scenes |
| Published overlay validity | PASS; 160/160 | PASS; 160/160 |

The Ambiguous abstention diagnostic passes. Best-case futility checks are false for Full and Partial. Since the High-scene minimum is not met, **the overall validation claim is not certified** despite the observed 100% point precision and improved Partial coverage. The unchanged registered decision rule returns `CONTINUE_TO_REGISTERED_LOOK_200`; this is a protocol decision, **not** permission to materialize or run look200. No further look, validation cohort or holdout has been opened here.

## Reproducibility and boundary

- New authorization: [artifact](../data/manifests/p1_v4_validation_look160_corrected_overlay_oracle_replay_authorization.json), SHA-256 `1F7A1B8B7486E7B2735F888A0F9FAF7ECB9F38C65832B0D47EC33C4C0D0CBC34`; its checkpoint was Oracle-free.
- Corrected [results](../data/manifests/p1_v4_validation_look160_corrected_overlay_results_v1.json), SHA-256 `0FD1AF95FA92FE0D4B9ECDA107963D4A54B85EED25BC560EF5B2FADA160146B9`.
- Corrected [metric dataset](../data/manifests/p1_v4_validation_look160_corrected_overlay_metric_dataset_v1.jsonl): **5,998** edge records, SHA-256 `614B80408DEB7CCCDA33E5D42F28350B4159779B5444EC4726EC34B0689B30D0`.
- Corrected [overlay outputs](../data/manifests/p1_v4_validation_look160_corrected_overlay_outputs_v1.jsonl): **880**, SHA-256 `6C5227930BE787C7A3B40112A21159C967E2E12CAE0D6E68719A8C5381A65DAC`.
- [Execution audit](../data/manifests/p1_v4_validation_look160_corrected_overlay_audit_v1.json) and independent [review audit](../data/manifests/p1_v4_validation_look160_corrected_overlay_execution_review_audit.json), SHA-256 of review audit `7AFAC7183ED3AEB607EF414E161024F6C46688320F53671B9C253DB7B3BE95BD`.
- Recomputed scorer `check` and review-audit `check`: **byte-for-byte PASS**. Exactly **160/160** Oracle commitments were opened and verified; **0** API calls, statistical reruns, new scenes, Meek closure or holdout access.

Next step is a **scientific result-review checkpoint**: record the corrected result alongside the historical incident, decide how to report the non-certified High guardrail, and ask separately before any registered look200 action. Do not lower the gate or combine this validation cohort with calibration to force certification.
