# Calibration look 120: alias-mapping amendment

Status: **PASS_ALIAS_MAPPING_AMENDMENT_AND_ORACLE_RESCORE**.

- Recovered deterministic T19 alias maps for 120/120 scenes and replayed all 360 frozen public-story payloads exactly.
- Replayed 34,560 pair records and 5,760 six-vote groups from 2,640 frozen raw semantic responses; no API call or statistical rerun occurred.
- Corrected internal node identity changed in 32,316/34,560 pair records. Alias-level validation and six-vote classifications are unchanged.
- The original Oracle metric artifacts remain immutable incident evidence and are not used for gates.
- Oracle access is limited to the 120 registered development-calibration scenes; holdout access is zero.

## Corrected registered diagnostics

- full_automatic: 413/413 correct; point precision 100.00%; gate pass=False.
- partial_automatic: 286/286 correct; point precision 100.00%; gate pass=False.
- Ambiguous automatic-direction scenes: 0/120.
- No threshold/candidate selection, calibration look 160, downstream reasoner, or holdout action occurred.
