# P1-v3 six-vote diagnostic aggregation

Status: **PASS_OFFLINE_DIAGNOSTIC_AGGREGATION**.

- Aggregated: 864 v4 pair records into 144 six-prompt groups; excluded 93 legacy A1 records.
- Production/reference agreement: 144/144.
- Completeness: {'COMPLETE': 93, 'INCOMPLETE': 40, 'NEAR_COMPLETE': 11}.
- Complete-only agreement: {'UNCERTAIN': 73, 'VERY_HIGH': 20}.
- B/C semantic candidates: 18/117 (15.38%).
- Non-edge semantic candidates: 2/27 (7.41%).

Candidate directions were not published or applied. No Oracle accuracy, graph modification, closure, threshold selection, API call, BOSS fit, cohort materialization or holdout access occurred. This remains a development diagnostic.
