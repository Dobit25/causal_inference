# P1V4 validation look160 — scorer incident disposition and offline amendment

Status: **PASS_OFFLINE_FROZEN_AWAITING_SEPARATE_ORACLE_AUTHORIZATION**. No Oracle replay has run under this amendment.

## Incident

The historical validation look160 scorer used the original `output_for_scene_variant` function from the look120 calibration scorer. That function treated the visible publication overlay as a new partial graph and, on a `consistent_extension` failure, suppressed every published direction in the scene. The frozen validation config instead required an evidence-annotated overlay on an immutable statistical parent CPDAG. Calibration look440 and supplemental80 used the registered overlay function. This implementation-contract mismatch is documented in the separate [offline gap audit](p1_v4_validation_look160_partial_gap_offline_audit.md).

The existing validation results and decision are **preserved as incident evidence**; none is overwritten or silently corrected. The oracle-free audit found that BOSS Partial scene-mean coverage would change from 25.93% to 46.96% under the registered overlay publication rule. That number is diagnostic only: neither new precision nor a new gate verdict has been calculated.

## Narrow correction

The new scorer uses the existing registered `scene_output`/`validate_evidence_annotated_overlay` implementation. Parent CPDAG remains immutable; unconfirmed compelled arrows are shown as unresolved in the publication overlay, without converting them to reversible CPDAG edges. Semantic directions are selected only on parent-undirected edges, with the existing compatibility/fail-closed rule. No Meek closure.

Everything else is inherited from the hash-pinned validation look160 execution config: the same 160 scene IDs, 320 Constrained-BOSS/FGES parents, 2,640 effective Mini-medium responses, 3,042 six-vote groups, Full/Partial certification, Ambiguous diagnostic, VERY_HIGH+HIGH policy, scene-level risk/coverage e-process, High guardrail, futility rule and output cardinalities. The old formula functions are reused unchanged; the old output-construction function is **not** called. Expected corrected outputs have new `corrected_overlay_*` paths.

## Offline freeze evidence

- Corrected scorer SHA-256: `736496565C453FEE00D700F6C608B9473E6282C19650D8B64BD1AA43CAA606F9`.
- Amendment config SHA-256: `F293DDB058AC9864C481F8B2B7D49F3FE3B2E6829478CC1E9449E1CC7E58C8A7`.
- Offline freeze audit SHA-256: `7AC7C9FAB21D7E7B1DF1FC9CFA09C7FB4352BFF7C963BDCE2184D251BEA9F8F7`.
- Oracle-free preflight: 160 scene IDs, 320 hash-verified valid parents, 3,042 six-vote groups, 5,998 expected edge records and 880 expected scene/condition/story outputs.
- Synthetic conformance: 9 tests PASS in canonical `cau`, including compelled abstention, compatible semantic orientation, semantic cycle fail-closed, and rejection of old/missing authorization.
- CLI negative check: `execute` without a new authorization exits nonzero with `corrected Oracle replay requires a new separate authorization file`, before Oracle reconstruction.
- Historical outputs are not target paths. New Oracle access, API calls, statistical fits, new scenes and holdout access: **0**.

The amendment audit is designed for byte-for-byte replay with `D:\Coding\Anaconda\envs\cau\python.exe scripts/freeze_p1_v4_validation_look160_overlay_scorer_correction.py check`.

## Authorization boundary and next action

The [request checkpoint](../configs/p1_v4_validation_look160_corrected_overlay_oracle_replay_authorization_request.yaml), SHA-256 `609DAE826C51C3CC0E59DC3C18CF73E5C7E90430E33E569D8893E1282B1CDE73`, is `PENDING_EXPLICIT_USER_AUTHORIZATION`. It pins the corrected scorer/config, existing look160 checkpoint and the ordered 160-scene identity hash. The historical Oracle authorization cannot unlock the new scorer. Calling the scorer's `execute` or `check` without a **new** authorization file and hash-verified authorization audit fails closed.

Once the user explicitly authorizes the corrected replay, create and audit a separate authorization artifact, then replay **only the same 160 validation Oracle commitments offline** into new paths. Report corrected compelled/semantic-selected/end-to-end precision, scene-mean coverage, High guardrail, Ambiguous abstention, graph validity and the registered decision alongside the old incident result. Do not create scenes, call an API, rerun discovery, tune a rule or open holdout.
