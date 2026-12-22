# P1-v3 pair-level successor protocol freeze

## Decision

The successor contract is frozen offline. GPT-5.4 Nano, whole-graph calls and six balanced prompts remain fixed; evidence packets, retries and model changes are forbidden.

The model has exactly three statuses: `DIRECTED`, `NO_DIRECT_DIRECTION_EVIDENCE` and `PROCESSING_UNCERTAIN`. Validation is pair-local. Invalid schema, mapping, quote or false-no-evidence judgments abstain only that pair and can never be converted into a valid undetermined vote.

## Six-vote contract

- `COMPLETE`: 6/6 valid pair judgments; only this group receives the frozen VERY_HIGH/HIGH/MEDIUM/UNCERTAIN/CONFLICT agreement labels.
- `NEAR_COMPLETE`: 5/6 valid; diagnostic only and remains undirected.
- `INCOMPLETE`: at most 4/6 valid; abstains and remains undirected.

VERY_HIGH and HIGH are semantic candidates, not automatically published directions. Independent calibration, statistical veto and global graph validity remain mandatory. Closure-derived directions are reported as `closure_propagated`, never as `semantic_selected`.

## Evidence and execution boundary

The existing 180 responses/957 pair records are development diagnostics only. They cannot support scientific claims, model/prompt ranking, thresholds or gates. This checkpoint performed zero rescoring, synthetic generation, API calls, BOSS/Bootstrap fits or cohort access.

Next: `P1_V3_PAIR_LEVEL_VALIDATOR_V4_AND_SYNTHETIC_CONFORMANCE_OFFLINE`. That successor must build independent production/reference validators and a synthetic conformance suite offline before any rescoring or live execution.
