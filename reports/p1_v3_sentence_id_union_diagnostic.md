# Sentence-ID shared-union diagnostic

Status: **PASS_CONTROLLED_DIAGNOSTIC_COMPLETE**. Exactly 108 responses were collected for 117 B/C shared-union edge-story groups.

## Primary results

- Pair validity: 334/702 = 47.58%.
- Balanced automatic: 23/117 = 19.66%; precision 23/23 = 1.0.
- Balanced auto + review: 25/117 = 21.37%; precision 25/25 = 1.0.
- Fully valid responses: 8/108. Cost: $0.04698510.

## Controlled decomposition

| Responses | Aggregation | Automatic coverage | Auto precision | Auto + review coverage | Auto + review precision |
|---|---|---:|---:|---:|---:|
| Old exact-quote | Old strict | 15.38% | 100.00% | 15.38% | 100.00% |
| Old exact-quote | New balanced | 17.95% | 100.00% | 19.66% | 100.00% |
| New sentence-ID | Old strict | 14.53% | 100.00% | 14.53% | 100.00% |
| New sentence-ID | New balanced | 19.66% | 100.00% | 21.37% | 100.00% |

## New balanced result by story

| Story | Automatic coverage | Auto + review coverage | Automatic precision |
|---|---:|---:|---:|
| Full | 35.90% | 38.46% | 100.00% |
| Partial | 23.08% | 25.64% | 100.00% |
| Ambiguous | 0.00% | 0.00% | NA |

The automatic point result is 23/23 correct, but its diagnostic one-sided 95% Wilson lower bound is 89.47%, just below the 90% target. Auto coverage is also just below 20%, while auto-plus-review coverage is far below 45%. This six-scene paired pilot is diagnostic, not independent calibration or validation. Oracle was used only after all responses were frozen.
