# P1-v3 runtime/cost pilot v2 full-108 execution

## Verdict

**STOPPED_FAIL_CLOSED_REDESIGN_REQUIRED**. The runner reused all 12 frozen smoke responses, made 8 new provider calls and stopped on the first terminal semantic-contract failure. It did not continue to the remaining inputs.

## Execution result

- Valid completed calls: 19/108 total, comprising 12 cached smoke calls and 7 new calls.
- Terminal call: `SYNPILOT003:partial:P2:v2` on attempt 0. The selected direction contradicted the exact evidence quote, so the registered validator classified the response as non-retryable.
- Unstarted inputs: 88; total inputs still lacking a valid response: 89.
- Validated pair judgments before stop: 291.
- Tokens including smoke: 15249 input and 7365 output; reasoning tokens: 0.
- Observed cumulative cost: USD 0.01225605; the 8 new responses cost USD 0.00476365, below the shared USD 1.50 cap.

This is not an API transport incident and must not be retried under the frozen policy. No full-study cost projection is reported from the incomplete, failure-selected sample.

## Boundary

No BOSS/bootstrap job, successor cohort, historical cohort or final holdout was opened. Prompt, model, validator and gates were not changed during execution. Continuing requires a separately registered successor pilot design; this stopped run cannot be relabeled as a pass.
