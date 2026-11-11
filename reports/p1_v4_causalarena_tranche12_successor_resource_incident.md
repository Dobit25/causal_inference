# CausalArena tranche-12 successor resource incident

Status: **STOP — resource-guard disposition required**.

The successor replacement succeeded. The runner then completed 25
Bootstrap-BOSS fits and stopped before starting the next worker because free RAM
fell below the frozen safety floor.

## Exact progress

- Planned identities: **2,472**.
- Valid normalized outputs: **26**.
  - Single-BOSS: 1 (the authorized replacement).
  - Bootstrap-BOSS: 25.
- Invalid graphs: **0**.
- Failed pre-worker attempt: **1** (`Bootstrap-BOSS`, repetition 25).
- Untouched identities: **2,445**.

The failed attempt observed 2,038,513,664 bytes available, below the frozen
2,147,483,648-byte minimum. The worker was not launched, so the event produced
no graph and consumed no algorithm fit. The runner did not lower the threshold
or retry.

## Runtime and memory of completed fits

- Total measured worker time: **51.62 seconds**.
- Median: **1.916 seconds/fit**.
- p95: **2.569 seconds/fit**.
- Peak job memory: **928.88 MiB**, below the 6 GiB per-fit ceiling.
- Completed graph validity: **26/26 VALID**.

These partial measurements are operational diagnostics, not benchmark accuracy
or a basis for expansion to 250 files.

## Boundaries

Reference graph, accuracy scoring, semantic API, external baseline execution,
P1V4 validation Oracle and holdout access all remain zero.

## Required next action

Create a resource-incident disposition that retains this failed attempt and
authorizes exactly one replacement attempt for
`A79ADE6AF672A39E6E9B615D19489D6539534C7C42A57B00C326AC11DF9C5DD0`
plus 2,445 untouched identities. Execution should begin only after a fresh RAM
preflight passes the unchanged 2 GiB floor. No resource threshold should be
lowered based on this incident.
