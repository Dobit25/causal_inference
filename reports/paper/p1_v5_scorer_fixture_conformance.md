# P1V5 Cell A scorer: fixture checkpoint (not Amendment 0)

## Pinned human-audit fixture

The optional, jointly pinned audit-block inventory and consensus artifact must match by scene and block ID. Each block binds the scene, canonical pair, and SHA-256 of the UTF-8 scene-text slice defined by its character offsets; each consensus record binds the block digest. Missing or duplicate consensus rows and wrong block bindings fail before scoring. Manifest-pinned byte mutation checks apply to these artifacts as well. Reversing the row order for the simulation adapter yielded the same bytes as the TEST adapter, and the primary output was unchanged by the audit. Audit replay SHA-256: `2dc1710bf15ec602e816bb883f538a0f65245b18b08ee82dcdbc8828e44e7b59`.

Three fixture flips include one inversion, one support-status change, and one within-non-supported relabeling. Clean RQ1 keeps 2 audited scenes; exclusion retains 77/80 scenes; correction gives 81 non-supported pairs (80 before correction). This validates supplied fixture inventory and consensus linkage, not actual participant attestation, generation of the production audit sample, or Amendment 0 readiness.

## Sensitivity fixture checkpoint

Eleven focused tests pass. Both fixture adapters produce identical final bytes with the audit supplied in memory, including unchanged primary results. Clean audited RQ1 retained 79/80 scenes after one inversion; RQ2 correction retained 80 scenes and 81 non-supported pairs, and exclusion retained 79 scenes and 79 non-supported pairs. The verified-subset branch uses only audited pairs and consensus support. Fixed-draw tipping fixtures gave rho=1 and not reached, respectively:

- `13178c24de402030156920a024797e0d32abfdbf1549c5db9318f1ff58dd885b`
- `144035f60d78da7e943805f0f267823e7350d9eaef9334729aae9b893c08810a`

This is fixture conformance, not a certified production audit loader. Production audit-label provenance and full categorical flip metadata (including changes within non-supported subclasses) remain open. Sensitivity subsets retain original draws and mask excluded scenes; no new draws are generated.

Both fixture adapters call the same Cell A evaluator. Nine focused tests passed under cau. The fixture identities are synthetic and the 10,000 draw indices are explicitly constructed (not inferential simulation). The final canonical JSON matches byte-for-byte between entrypoints. Digests:

- 40 guaranteed scenes, 166 empty prior draws, parser exactly at floor: `ea225fb9bd11fa7b34b365bf201806b48b4e9155e10f73940c0704cae8818b72`.
- 39 guaranteed scenes, 167 empty prior draws, both RQ2 comparators NA: `b24d2d1c29db508cbb7b6b26a6beb18b6866847c92275286ca26128096bcdd08`.

Separate checks cover draw-dependent threshold deduplication and rematching, exact arithmetic over permutations, publication scope, malformed fixture records and repeated scene weighting.

## Batched bootstrap integration

Ten focused tests now pass. The default scorer precomputes per-scene integer counts by exact rank and stratum plus threshold publication/error counts. Shared multiplicity batches multiply this matrix; exact risk, UDR, deduplication and matching follow on each unique draw pattern. Repeated patterns retain their full bootstrap multiplicity. The scalar path remains a reference for count aggregation. Both adapters at batch sizes 7 and 31 and the scalar reference returned byte-identical final results on the two boundary fixtures above and on a fixed 10,000-index fixture containing 128 distinct weight patterns. Its replay SHA-256 is `eddf8d561a2f5fd3d123402cb1bf3ab3ddb263424ab269e76100614472896e21`.

Not production conformance: live-artifact provenance (including actual prior execution attestation), full endpoint and sensitivity reporting, and the remaining registered fixtures are open. There is no timing claim: matrix pooling is batched, but exact contrast arithmetic remains per unique draw. The signed v5.6 package verifier still passes. No OSF amendment, real TEST, model calls or inferential simulation.

## Fixture artifact provenance

The byte-pinned manifest and six artifacts are checked before scoring. Scene, label, parent, prediction and prior request/output links use keyed identities, not row positions. Reversed artifact order through the simulation adapter and ordinary order through the TEST adapter gave the same final canonical SHA-256 `eddf8d561a2f5fd3d123402cb1bf3ab3ddb263424ab269e76100614472896e21`. Rejections covered a modified byte, wrong scene label binding, wrong threshold request binding, missing fit, duplicate prediction and text hash mismatch. Ten focused tests and the v5.6 verifier passed. This envelope is fixture-only; sensitivity and Amendment 0 are not complete.
