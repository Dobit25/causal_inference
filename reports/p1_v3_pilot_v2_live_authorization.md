# P1-v3 pilot v2 live-authorization checkpoint

The user re-attested that project spend remains USD 5.52 of USD 15.00 (USD 9.48 headroom) and explicitly requested no new official-rate lookup. The checkpoint therefore reuses the previously frozen Nano rate card and records the limitation that actual platform cost could differ if provider pricing changed. The mitigation is a 12-call-only scope, the existing USD 1.50 internal cap and mandatory post-smoke Usage review.

This checkpoint makes exactly 12 frozen smoke calls eligible but does not start them. Full 108 execution, BOSS/bootstrap, successor generation and final holdout remain forbidden. A separate explicit smoke run order is still required, and authorization expires at 2026-09-24T09:33:39.890994Z or at project reset, whichever comes first.

No API/model call or token was consumed by this checkpoint.
