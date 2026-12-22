# P1-v3 pilot pair-level offline re-score

## Validity at two levels

- Response level: 98/108 fully clean responses (90.74%); 10 responses contain at least one invalid judgment.
- Pair level: 1645/1656 judgments valid (99.34%); only 11 individual votes are invalid. This is the appropriate usable-vote coverage for the six-prompt method.

The prior 89.86% pair coverage discarded every judgment inside an invalid whole-graph response. This offline re-score is more granular: it discards only the invalid pair vote and retains other independently valid votes. Raw responses were not changed or recalled.

## Agreement and Oracle direction accuracy

- Scene–story–pair groups: 276; complete six-vote groups: 269; incomplete groups containing at least one INVALID vote: 7.
- Agreement distribution: {'incomplete_invalid': 7, 'medium': 4, 'uncertain': 258, 'very_high': 7}.
- Published classes remain preregistered `very_high` and `high`; incomplete groups are not published and INVALID is never converted to UNDETERMINED.
- Published directions: 7/276 (2.54% coverage); Oracle-correct: 7/7 (100.00% accuracy).

These are engineering-pilot estimates on six synthetic scenes excluded from scientific cohorts. They do not authorize scale-up or establish calibrated reliability for development/calibration/validation cohorts.

## Boundary

The re-score was completely offline: zero API calls, no raw-response modification, no BOSS/bootstrap execution, no cohort generation and no holdout access.
