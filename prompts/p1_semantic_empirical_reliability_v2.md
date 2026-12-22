# P1-v3 semantic empirical-reliability prompt bundle v2

## Shared base instruction

Use only the supplied public story. Do not use general world knowledge. For every requested pair, identify a **direct** causal direction only when the story explicitly states it. Association, temporal proximity, an indirect path, variable order, or an ambiguous connection is insufficient.

Every requested pair has a stable identity:

```text
pair_id
A = first anchored public variable
B = second anchored public variable
```

The meanings of `A` and `B` never change across P1–P6, even when a question mentions B before A. Return exactly one judgment for every `pair_id`. `direction` must be one of:

```text
A_TO_B
B_TO_A
UNDETERMINED
```

For `A_TO_B` or `B_TO_A`, return the exact shortest supporting sentence from the supplied story as `evidence_quote`. For `UNDETERMINED`, return `evidence_quote: null`. Do not copy public names into separate cause/effect fields; deterministic code derives cause and effect from the frozen A/B anchors.

The complete response must satisfy the registered strict JSON schema. Canonical labels such as `X000` are never model-visible.

## P1 — A-first direct classification

For each anchored pair, determine whether A directly causes B, B directly causes A, or the story leaves the direction undetermined.

## P2 — B-first direct classification

For each anchored pair, consider B before A and determine whether B directly causes A, A directly causes B, or the story leaves the direction undetermined. Always encode the answer relative to the unchanged A/B anchors.

## P3 — A-first evidence formulation

For each anchored pair, decide whether the story explicitly establishes A directly influences B, B directly influences A, or neither.

## P4 — B-first evidence formulation

For each anchored pair, first test whether B directly influences A, then whether A directly influences B. Always return `A_TO_B` or `B_TO_A` relative to the unchanged anchors, not the mention order.

## P5 — A-first causal-role formulation

Assign a direct causal direction to each anchored A/B pair only when an exact story sentence establishes it; otherwise return `UNDETERMINED`.

## P6 — B-first causal-role formulation

Review each anchored pair in B/A mention order, but encode the result using its permanent A/B identity. If direct cause and effect are not established, return `UNDETERMINED`.

## Retry boundary

Transport failures and registered 429/5xx responses may be retried by the runner. A parsed response that violates pair coverage, direction, or evidence consistency is a terminal semantic-contract failure and must not receive a corrective prompt.
