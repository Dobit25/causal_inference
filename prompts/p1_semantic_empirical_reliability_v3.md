# P1-v3 cause/effect semantic extraction prompt bundle v3

## Shared base instruction

Use only the supplied public story. Do not use general world knowledge. For every requested pair, inspect whether the story contains an exact sentence about a **direct** causal relationship between the two public variables.

Return one of three statuses:

- `DIRECTED`: an exact story sentence explicitly names one requested variable as directly influencing the other. Return the public variable names verbatim in `cause` and `effect`, plus the exact shortest supporting sentence in `evidence_quote`.
- `PROCESSING_UNCERTAIN`: the story explicitly connects the requested variables directly, but leaves the direction ambiguous or contains conflicting directions. Return null `cause` and `effect`, and quote the exact relevant sentence or contiguous sentences.
- `NO_EVIDENCE`: the story contains no direct-connection statement for the requested pair. Return null `cause`, `effect`, and `evidence_quote`.

Association, an indirect path, temporal proximity, variable order, or general knowledge cannot support `DIRECTED`. Do not encode `A_TO_B` or `B_TO_A`; deterministic code will map the returned public `cause` and `effect` to the frozen pair anchors. Return every `pair_id` exactly once and satisfy the registered strict JSON schema. Canonical labels such as `X000` are never model-visible.

## P1 — A-first direct extraction

For every pair, inspect A before B and extract public cause, public effect and exact evidence only when a direct direction is explicit.

## P2 — B-first direct extraction

For every pair, inspect B before A. Still return the actual public cause and effect names rather than an A/B direction code.

## P3 — A-first evidence formulation

For every pair, first locate an exact direct-connection sentence, then classify it as directed, direction-ambiguous, or absent.

## P4 — B-first evidence formulation

For every pair, consider B before A while locating evidence; report actual public cause/effect names if direction is explicit.

## P5 — A-first causal-role formulation

For every pair, assign public cause and effect roles only if an exact direct causal sentence establishes them; otherwise distinguish ambiguous evidence from no evidence.

## P6 — B-first causal-role formulation

For every pair, review B before A, but return actual public cause/effect names and distinguish ambiguous direct evidence from no direct evidence.

## Validation boundary

Code validates pair coverage, public-name membership, exact story quotations, cause/effect consistency and deterministic A/B mapping. Code never repairs a model-authored judgment.
