# P1-v3 six-vote diagnostic aggregation — Authorization checkpoint

Status: **PASS_AUTHORIZATION_CHECKPOINT_AGGREGATION_NOT_STARTED**.

The frozen 957-record artifact contains 864 validator-v4 records that form exactly 144 groups with one P1–P6 opportunity each: 117 B/C groups and 27 non-edge diagnostic groups. The 93 legacy A1 records are excluded because they are not six-vote validator-v4 observations.

A later, separate offline execution may calculate COMPLETE/NEAR_COMPLETE/INCOMPLETE, complete-only agreement, B/C semantic-candidate coverage and the separate non-edge candidate rate. It may not use Oracle, score direction accuracy, publish/apply a direction, run closure/Hybrid, select a threshold, call an API, run BOSS, generate a cohort or access holdout data.
