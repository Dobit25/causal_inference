# P1-v3 comparison runtime/cost pilot — final GO/NO-GO

## Decision

`GO_READY_NOT_AUTHORIZED` at `2026-09-24T22:24:14.647699+00:00`.

All registered gates passed: the parent offline preflight and runner guard passed, hashes match, the platform attestation was still within 24 hours, the requested Nano snapshot is allowed, machine capacity passed, and USD 9.32 headroom covers the conservative USD 0.3400 reserve by 27.41x.

## Registered pilot scope

- 9 engineering-only pilot scenes; 9 Single-BOSS fits.
- 270 measured Bootstrap-BOSS fits (30/scene), never the scientific 200 repetitions/scene.
- 180 semantic logical calls; at most 200 provider attempts.
- Model: `gpt-5.4-nano-2026-03-17`, default tier, safety limits 45,000 TPM / 15 RPM.

## Safety boundary

This checkpoint is **not** a live execution authorization. It created no authorization artifact, scenes, BOSS/Bootstrap fits, API calls, tokens, spend, or holdout access. The hard-limit state remains unverified and is retained as a warning. A separate `P1_V3_COMPARISON_RUNTIME_COST_PILOT_LIVE_AUTHORIZATION_CHECKPOINT` is required before any pilot execution.
