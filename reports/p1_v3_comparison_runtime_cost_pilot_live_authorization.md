# P1-v3 comparison runtime/cost pilot — live authorization

## Status

`ELIGIBLE_WAITING_FOR_SEPARATE_EXECUTION_ORDER`.

The user explicitly authorized the checkpoint. The exact engineering scope is now eligible: 9 pilot scenes, 9 Single-BOSS fits, 270 measured pilot Bootstrap-BOSS fits, 180 semantic logical calls and at most 200 provider attempts. Authorization expires at `2026-09-25T15:12:48.377671+00:00` and the expiry-aware executor must be used.

## Budget and limitations

The attested project headroom is USD 9.32; the conservative two-times reserve is USD 0.339965. Hard-limit enforcement remains `not_attested`, so exact ceilings and a post-run Usage review are mandatory.

## Boundary

This checkpoint does not execute the pilot. It produced no scene, fit, API call, token, spend or holdout access. Materializing the 840 successor scenes, accessing the existing 80-scene holdout and scientific threshold selection remain forbidden. A separate `P1_V3_COMPARISON_RUNTIME_COST_PILOT_EXECUTION` order is required.
