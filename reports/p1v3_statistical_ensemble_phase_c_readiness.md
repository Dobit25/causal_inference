# P1-v3 Phase C — execution-readiness report

## Verdict

**STOP — do not start Phase D/E**

Failed checks: `r_bnlearn, python, java_tetrad`.

## Checks

| Check | Result |
|---|---|
| R + bnlearn | FAIL |
| Python exact version | FAIL |
| Java + Tetrad | FAIL |
| Provider token preflight | DIAGNOSTIC PASS (provider usage pending) |
| End-to-end offline fixture | PASS |

Observed Python: `3.10.21` (required `3.10.20`).
Observed Tetrad JAR hash: `5A3BA56ADECE35DA8A209B39DB8B8BF29D4037FB79ED56C4B63F8D3B4C1A7051`; hash match: `True`.
Rscript available: `False`; required R `4.4.3`; bnlearn verified: `False`.
Official CRAN version observed: `unavailable`; this is **not** accepted as a substitute for the required `5.3-20260901`.

The token values above are an offline diagnostic estimate only. `request_id` is
null by design because no provider call is allowed in Phase C; provider-reported
usage becomes authoritative only during a separately authorized semantic run.

## Fail-closed boundary

No study scene was materialized, no observation loaded, no statistical fit was
run, no Oracle/holdout accessed and no semantic API call made. Phase D and E
remain locked until every check passes and a separate live authorization is
issued.

Audit SHA-256: `9E779D3CE110F683DCC6BB19C2A5802BC90F14D441873E7A9A30214689DDB0C9`
