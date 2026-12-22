# Review: S2b story-only, maximum three pairs per call

S2b completed 216/216 calls over the exact 93 Single-BOSS edge–story groups used by S0-exact. It retained the original v3 story-only prompt, six prompt variants, model snapshot, output schema and validators. The only scientific change was splitting each whole-scene request into deterministic batches of at most three pairs.

## Controlled batch-size comparison

| Metric | S0-exact whole-scene | S2b max 3 pairs/call | Change |
|---|---:|---:|---:|
| Pair validity | 396/558 (70.97%) | 412/558 (73.84%) | +2.87 pp |
| COMPLETE groups | 56/93 | 57/93 | +1 |
| NEAR_COMPLETE groups | 5/93 | 6/93 | +1 |
| INCOMPLETE groups | 32/93 | 30/93 | -2 |
| Semantic candidates | 10/93 (10.75%) | 13/93 (13.98%) | +3.23 pp |
| False no-evidence | 122 | 102 | -20 |
| Invalid mapping | 9 | 10 | +1 |
| Invalid quote | 31 | 34 | +3 |

Nine S0-exact candidates were retained with the same direction, one was lost, and four new candidates were produced. Candidate coverage improved, but no candidate has been compared with Oracle in this diagnostic.

## Story strata

| Story | S0-exact validity | S2b validity | S0-exact candidates | S2b candidates |
|---|---:|---:|---:|---:|
| Full | 82/186 (44.09%) | 95/186 (51.08%) | 7 | 9 |
| Partial | 139/186 (74.73%) | 142/186 (76.34%) | 3 | 4 |
| Ambiguous | 175/186 (94.09%) | 175/186 (94.09%) | 0 | 0 |

The improvement is concentrated in full and partial stories, while correct conservative behavior on ambiguous stories is preserved. This is consistent with reduced multi-pair search burden rather than more aggressive guessing.

## Batch diagnostics and trade-off

The frozen allocation produced 126 calls with three pairs and 90 calls with two pairs. Pair validity was 72.49% in size-three batches and 76.67% in size-two batches. This is descriptive because batch size is correlated with scene structure; it is not a randomized size-two versus size-three comparison.

S2b used 129,006 input and 30,226 output tokens for USD 0.06358370. Relative to S0-exact, input tokens increased 84.21% and cost increased 34.92%, because the story and instructions were repeated across 216 rather than 108 calls. The gain is therefore real at the semantic-usability level but comes with material runtime/token overhead.

No Oracle directions were read, no direction was published, no graph was modified, no BOSS/Bootstrap fit was run, and no cohort or holdout was accessed. The result supports batch-size reduction as an engineering improvement; it does not establish direction accuracy or scientific superiority.
