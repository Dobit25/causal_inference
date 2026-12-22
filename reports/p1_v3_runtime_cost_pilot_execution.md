# P1-v3 runtime/cost pilot execution

## Verdict

**REDESIGN_REQUIRED**. The engineering pilot stopped fail-closed; it did not authorize or start the 840-scene study.

## Completed measurements

- Generator: 9/9 scenes, all 9 deterministic observation replays matched; 18,000 observation rows and 27 story variants were materialized.
- Recorded BOSS recovery run: 270/270 measured fits succeeded after 3 warm-ups. Median fit time was 0.0117 seconds; the preregistered 168,000-fit single-worker projection with 1.25 reserve is 0.69 hours.
- An earlier adapter failure occurred after another 3 warm-ups and 270 measured BOSS runs but before phase metrics were checkpointed. These extra runs are disclosed as an orchestration incident and excluded from the recorded runtime distribution.

## Semantic stop

- Planned: 108 logical calls. Completed valid logical calls before the stop: 3; provider responses recorded: 9.
- Terminal item: `SYNPILOT003:full:P4`. Across three registered attempts, cause/effect conflicted with the model's own exact evidence quote, so the strict validator rejected every response.
- One earlier HTTP 400 provider-schema rejection created no model response. The provider-only schema normalization fixed that compatibility issue without changing the frozen output contract or scientific validator.
- Observed token spend: 6622 input, 4537 output (including reasoning), cost $0.006996; below the $1.50 cap.

Because final schema success was not 100%, the protocol required stopping. No full-study cost projection is reported from this incomplete and failure-selected semantic sample.

## Boundary

No successor development/calibration/validation scene was generated, no historical cohort was accessed, and final holdout remained sealed. Prompt/model/gates were not tuned after observing this result.
