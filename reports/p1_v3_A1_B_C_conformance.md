# P1-v3 A1/B/C offline implementation and conformance

The offline comparison layer now implements the frozen four-role design: A0 remains descriptive and is not rerun; A1 reuses the historical self-reported-probability H2 algorithm at fixed thresholds `0.999/0.95`; B applies the new six-vote evidence-selective pipeline to Single-BOSS; C applies exactly the same semantic cache and selector to each valid Bootstrap-BOSS threshold parent.

The synthetic suite contains 30 scenes, 30 A1 branches, 30 B branches and 420 valid C candidate branches. Production and independently structured reference implementations agreed on every output graph and provenance record. All 420 B/C candidate comparisons reused the exact same semantic-cache hash, and all 30 A1/B comparisons shared the same Single-BOSS parent. Three coverage denominators were checked on 450 branch outputs. All 36/36 mutated contracts failed closed.

The suite uses only synthetic CPDAGs, synthetic six-vote records and synthetic old-probability artifacts. It generated zero cohort scenes, loaded zero observations, ran zero Single-BOSS/Bootstrap-BOSS fits, made zero semantic API calls and did not access the final holdout.
