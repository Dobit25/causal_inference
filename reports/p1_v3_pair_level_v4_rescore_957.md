# P1-v3 pair-level validator v4 offline re-score

Status: **PASS_OFFLINE_RESCORE_DEVELOPMENT_DIAGNOSTIC**.

- Source responses: 180.
- Output pair records: 957.
- Validator-v4 scope: 864 B/C + non-edge records; valid 652, invalid 212, validity 75.46%.
- Production/reference agreement: 864/864.
- Legacy A1: 93 records marked `LEGACY_A1_NOT_V4_APPLICABLE` and excluded from v4 validity.
- Validator outcomes: {'INVALID_FALSE_NO_EVIDENCE': 138, 'INVALID_MAPPING': 9, 'INVALID_QUOTE': 65, 'VALID': 652}.

No six-vote aggregation, Oracle scoring, threshold selection, API call, BOSS fit, cohort materialization or holdout access occurred. Results remain engineering/development diagnostic only.
