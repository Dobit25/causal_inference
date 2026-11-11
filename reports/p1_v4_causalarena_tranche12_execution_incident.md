# CausalArena tranche-12 live execution incident

Status: **STOP — fail-closed implementation amendment required**.

The authorized tranche started and stopped at the first identity as required.
No automatic retry was attempted.

## What happened

- Planned jobs: **2,472**.
- Attempted: **1**.
- Completed normalized fits: **0**.
- Untouched identities: **2,471**.
- Failed identity: `83871A0...`, Single-BOSS on the first frozen input.
- Wall time: **2.364 seconds**.
- Peak job memory: **884.05 MiB**, below the 6 GiB limit.
- Timeout: **no**.

The algorithm/adapter reached the final worker serialization step, but the
worker tried to write its output before creating the frozen `worker/` parent
directory. Windows raised `FileNotFoundError`. This is a deterministic output
wiring defect; it is not evidence that BOSS failed on CausalArena, that the
graph was invalid, or that the 17–25-variable scope exceeds resources.

Because the result existed only in worker memory and was not written, graph
validity is **not assessable** for this attempt.

## Scientific and execution boundary

- Reference graph reads: 0.
- Accuracy scoring: 0.
- Semantic API calls: 0.
- P1V4 validation Oracle/holdout access: 0.
- External baseline fits: 0.
- Retry: 0.

The attempt, resource log and error artifact are retained unchanged.

## Required successor action

Create a narrow implementation amendment that:

1. creates the exact worker output parent directory before serialization;
2. adds a fixture proving a clean workspace can write the first worker output;
3. reruns readiness tests and hash-freezes the changed worker/plan;
4. authorizes exactly one replacement attempt plus the 2,471 untouched
   identities;
5. does not delete or overwrite this incident.

The tranche must not resume under the current authorization.
