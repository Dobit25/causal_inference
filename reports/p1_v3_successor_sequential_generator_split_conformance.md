# P1-v3 successor sequential generator/split conformance

This checkpoint tested the generator and sequential split logic on **24 synthetic-only fixtures** (`SYNSEQDEV`, `SYNSEQCAL`, `SYNSEQVAL`). Production allocation matched the independent reference in 12 dimension checks; batch/registered-look membership matched in 24 records; deterministic generation replay passed 24/24 and production/reference task solvers agreed 120/120. All 36 malformed fixtures failed closed.

The frozen 950-identity plan was read only for 22 arithmetic, nesting and containment checks. No reserved identity was passed to the generator. The checkpoint produced no study SCM, observations, stories or Oracle artifacts; ran no BOSS/Bootstrap-BOSS fit; made no API call; and did not access the existing final holdout.
