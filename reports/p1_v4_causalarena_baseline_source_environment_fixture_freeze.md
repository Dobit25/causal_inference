# CausalArena baseline source/environment fixture checkpoint

Status: **PASS — live tranche remains locked**.

This checkpoint acquired and verified the exact external baseline sources and
model checkpoints, created isolated Python 3.10.21 environments, and exercised
each method on an observation-only fixture. It did not run any of the 2,472
registered tranche jobs and did not read a reference graph.

## Frozen sources

| Baseline | Frozen source | Checkpoint |
|---|---|---|
| PC | TabCausal `6ca71944...` wrapper | none |
| DAGMA | upstream `08861688...` | none |
| TabCausal | `6ca71944...` | SHA `A835DB7E...` |
| FoundCause | `d937cbfc...`, release `checkpoint-2026-11` | SHA `703DEFA1...` |

All source repositories and large checkpoints live in the gitignored raw cache;
their immutable commit/checkpoint hashes are frozen in the audit.

## Independent environments

Three separate conda environments were created: one for PC/DAGMA, one for
FoundCause, and one for TabCausal. Each uses Python 3.10.21 and has its own
hash-pinned `pip freeze`. This prevents one baseline's dependencies from
silently changing another baseline.

## Input-only fixtures

The fixture contains exactly `x` and `node_ids` (1,000 rows, 20 variables).
Graph/reference keys are rejected. All four methods returned a 20 x 20 output:

| Method | Result | Predicted edges |
|---|---:|---:|
| PC | PASS | 23 |
| DAGMA | PASS | 0 |
| TabCausal | PASS | 8 |
| FoundCause | PASS | 21 |

The edge counts are not benchmark scores. DAGMA uses shortened optimization and
FoundCause uses one permutation run only in this fixture; registered production
settings remain unchanged. The purpose is to prove source, checkpoint, runtime,
graph-blind input and output wiring.

## Gate and next step

- Source/checkpoint hashes: PASS.
- Independent environment locks: PASS.
- Input-only fixtures: 4/4 PASS.
- Reference graph reads: 0.
- Tranche fits: 0.
- API calls: 0.

The next permitted step is a **separate live authorization checkpoint** for the
already frozen 12-file/2,472-job tranche plan. This checkpoint does not itself
authorize those jobs or any accuracy scoring.
