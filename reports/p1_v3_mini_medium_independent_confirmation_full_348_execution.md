# Mini-medium independent-confirmation full execution

Status: **PASS_FULL_360_RESPONSE_FREEZE**.

- 360/360 calls terminal: 12 smoke reused + 348 new; 360 attempts, 0 retry/provider error.
- Fully valid responses: 311/360; pair validity: 2004/2142 = 93.56%.
- Validator statuses: {'INVALID_EVIDENCE_ID': 6, 'INVALID_FALSE_NO_EVIDENCE': 105, 'INVALID_MAPPING': 27, 'VALID': 2004}; production/reference agreement 2142/2142 pairs and 357/357 groups.
- Six-vote groups: 357; automatic candidates 153/357 = 42.86%; review candidates 0.
- Full/Partial/Ambiguous automatic coverage: 83.19% / 45.38% / 0.00%.
- Tokens: input 237,882; output including reasoning 266,556; reasoning 186,069; visible estimate 80,487.
- Accounted cumulative cost: `$1.377913` below stop `$2.00`; latency median/p95 `4.411s/9.163s`.

These are response-quality and coverage diagnostics only. No Oracle direction was loaded, so precision/accuracy is intentionally absent. All raw responses are now hash-frozen; Oracle scoring still requires a separate authorization checkpoint.
