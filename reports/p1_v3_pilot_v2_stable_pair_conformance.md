# P1-v3 runtime/cost pilot v2 — stable-pair offline conformance

The v2 contract removes model-authored `cause` and `effect`. Every pair now has immutable A/B anchors, and the model returns only `pair_id`, `direction` (`A_TO_B`, `B_TO_A`, or `UNDETERMINED`) and an exact evidence quote. Deterministic code derives cause/effect after validation.

Offline conformance passed 120/120 valid whole-graph cases balanced across 5/6/7 nodes and full/partial/ambiguous labels. Production and independent reference validators agreed with expected targets on every case, including permuted response order. All 720 P1–P6 prompts preserved the same public A/B table and exposed no canonical IDs. The validators rejected 84/84 malformed fixtures covering identity, coverage, label, nullability, quote, direction and forbidden cause/effect-field failures. The provider schema explicitly types its constant field and forbids extra fields at both object levels.

No API/model call, BOSS/bootstrap run, successor generation, historical-cohort access, Oracle loading or final-holdout access occurred. This artifact authorizes only a separate offline preflight freeze; live smoke remains forbidden.
