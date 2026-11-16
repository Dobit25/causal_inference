# P1V4 decisive ablations: exploratory offline results

This is post-validation exploratory analysis of the old 160 validation scenes. It is NOT a new certification or independent validation. No policy or original result was retuned.

| Parent / story | Policy | Correct / published | Precision | Micro coverage | Scene-macro coverage | Abstention (macro) | Reference recall (micro) |
|---|---|---:|---:|---:|---:|---:|---:|
| Constrained-BOSS / full | confirmation_off | 893/991 | 90.11% | 89.85% | 89.45% | 10.55% | 79.38% |
| Constrained-BOSS / full | naive_P1 | 870/968 | 89.88% | 87.76% | 87.36% | 12.64% | 77.33% |
| Constrained-BOSS / full | one_prompt_P1 | 835/835 | 100.00% | 75.70% | 76.05% | 23.95% | 74.22% |
| Constrained-BOSS / full | parser_only | 895/895 | 100.00% | 81.14% | 81.18% | 18.82% | 79.56% |
| Constrained-BOSS / full | six_prompt_reference | 889/889 | 100.00% | 80.60% | 80.70% | 19.30% | 79.02% |
| Constrained-BOSS / partial | confirmation_off | 733/831 | 88.21% | 75.34% | 75.00% | 25.00% | 65.16% |
| Constrained-BOSS / partial | naive_P1 | 724/822 | 88.08% | 74.52% | 74.05% | 25.95% | 64.36% |
| Constrained-BOSS / partial | one_prompt_P1 | 494/494 | 100.00% | 44.79% | 44.94% | 55.06% | 43.91% |
| Constrained-BOSS / partial | parser_only | 515/515 | 100.00% | 46.69% | 47.13% | 52.87% | 45.78% |
| Constrained-BOSS / partial | six_prompt_reference | 513/513 | 100.00% | 46.51% | 46.96% | 53.04% | 45.60% |
| Constrained-FGES / full | confirmation_off | 731/873 | 83.73% | 81.28% | 79.64% | 20.36% | 64.98% |
| Constrained-FGES / full | naive_P1 | 702/844 | 83.18% | 78.58% | 76.88% | 23.12% | 62.40% |
| Constrained-FGES / full | one_prompt_P1 | 677/677 | 100.00% | 63.04% | 62.91% | 37.09% | 60.18% |
| Constrained-FGES / full | parser_only | 732/732 | 100.00% | 68.16% | 67.89% | 32.11% | 65.07% |
| Constrained-FGES / full | six_prompt_reference | 729/729 | 100.00% | 67.88% | 67.63% | 32.37% | 64.80% |
| Constrained-FGES / partial | confirmation_off | 602/744 | 80.91% | 69.27% | 67.74% | 32.26% | 53.51% |
| Constrained-FGES / partial | naive_P1 | 591/733 | 80.63% | 68.25% | 66.51% | 33.49% | 52.53% |
| Constrained-FGES / partial | one_prompt_P1 | 403/403 | 100.00% | 37.52% | 37.60% | 62.40% | 35.82% |
| Constrained-FGES / partial | parser_only | 424/424 | 100.00% | 39.48% | 39.91% | 60.09% | 37.69% |
| Constrained-FGES / partial | six_prompt_reference | 423/423 | 100.00% | 39.39% | 39.82% | 60.18% | 37.60% |

## Paired differences against six-prompt reference (percentage points)
Primary Constrained-BOSS family reserves 12 comparisons per metric family; no alpha reallocation for four blocked comparisons. This is not simultaneous familywise control across all different metrics. FGES is descriptive robustness only. Intervals refer to micro-ratio differences under paired scene resampling, not independent edges or prompts.

| Contrast | Metric | Difference pp | Pointwise 95% CI pp | Familywise-12 CI pp |
|---|---|---:|---:|---:|
| Constrained-BOSS/full/confirmation_off-reference | abstention | -9.25 | [-12.08, -6.63] | [-13.56, -5.62] |
| Constrained-BOSS/full/confirmation_off-reference | coverage | 9.25 | [6.63, 12.08] | [5.62, 13.56] |
| Constrained-BOSS/full/confirmation_off-reference | precision | -9.89 | [-13.05, -6.99] | [-14.67, -5.79] |
| Constrained-BOSS/full/confirmation_off-reference | reference_recall | 0.36 | [0.00, 0.87] | [0.00, 1.08] |
| Constrained-BOSS/full/naive_P1-reference | abstention | -7.16 | [-10.56, -3.84] | [-12.12, -2.44] |
| Constrained-BOSS/full/naive_P1-reference | coverage | 7.16 | [3.84, 10.56] | [2.44, 12.12] |
| Constrained-BOSS/full/naive_P1-reference | precision | -10.12 | [-13.31, -7.16] | [-14.90, -5.95] |
| Constrained-BOSS/full/naive_P1-reference | reference_recall | -1.69 | [-3.39, -0.09] | [-4.14, 0.71] |
| Constrained-BOSS/full/one_prompt_P1-reference | abstention | 4.90 | [2.39, 7.54] | [1.36, 8.97] |
| Constrained-BOSS/full/one_prompt_P1-reference | coverage | -4.90 | [-7.54, -2.39] | [-8.97, -1.36] |
| Constrained-BOSS/full/one_prompt_P1-reference | precision | 0.00 | [0.00, 0.00] | [0.00, 0.00] |
| Constrained-BOSS/full/one_prompt_P1-reference | reference_recall | -4.80 | [-7.42, -2.33] | [-8.79, -1.33] |
| Constrained-BOSS/full/parser_only-reference | abstention | -0.54 | [-1.17, -0.09] | [-1.50, 0.00] |
| Constrained-BOSS/full/parser_only-reference | coverage | 0.54 | [0.09, 1.17] | [0.00, 1.50] |
| Constrained-BOSS/full/parser_only-reference | precision | 0.00 | [0.00, 0.00] | [0.00, 0.00] |
| Constrained-BOSS/full/parser_only-reference | reference_recall | 0.53 | [0.09, 1.15] | [0.00, 1.48] |
| Constrained-BOSS/partial/confirmation_off-reference | abstention | -28.83 | [-31.99, -25.68] | [-33.67, -24.35] |
| Constrained-BOSS/partial/confirmation_off-reference | coverage | 28.83 | [25.68, 31.99] | [24.35, 33.67] |
| Constrained-BOSS/partial/confirmation_off-reference | precision | -11.79 | [-15.29, -8.45] | [-17.12, -7.06] |
| Constrained-BOSS/partial/confirmation_off-reference | reference_recall | 19.56 | [17.47, 21.60] | [16.43, 22.59] |
| Constrained-BOSS/partial/naive_P1-reference | abstention | -28.01 | [-31.22, -24.80] | [-32.94, -23.48] |
| Constrained-BOSS/partial/naive_P1-reference | coverage | 28.01 | [24.80, 31.22] | [23.48, 32.94] |
| Constrained-BOSS/partial/naive_P1-reference | precision | -11.92 | [-15.46, -8.53] | [-17.28, -7.13] |
| Constrained-BOSS/partial/naive_P1-reference | reference_recall | 18.76 | [16.58, 20.87] | [15.46, 21.86] |
| Constrained-BOSS/partial/one_prompt_P1-reference | abstention | 1.72 | [0.73, 2.90] | [0.43, 3.49] |
| Constrained-BOSS/partial/one_prompt_P1-reference | coverage | -1.72 | [-2.90, -0.73] | [-3.49, -0.43] |
| Constrained-BOSS/partial/one_prompt_P1-reference | precision | 0.00 | [0.00, 0.00] | [0.00, 0.00] |
| Constrained-BOSS/partial/one_prompt_P1-reference | reference_recall | -1.69 | [-2.84, -0.71] | [-3.41, -0.42] |
| Constrained-BOSS/partial/parser_only-reference | abstention | -0.18 | [-0.46, 0.00] | [-0.63, 0.00] |
| Constrained-BOSS/partial/parser_only-reference | coverage | 0.18 | [0.00, 0.46] | [0.00, 0.63] |
| Constrained-BOSS/partial/parser_only-reference | precision | 0.00 | [0.00, 0.00] | [0.00, 0.00] |
| Constrained-BOSS/partial/parser_only-reference | reference_recall | 0.18 | [0.00, 0.45] | [0.00, 0.62] |

## Components and diagnostics
| Parent / story / policy | Component | Correct / published |
|---|---|---:|
| Constrained-BOSS/full/confirmation_off | compelled | 480/578 |
| Constrained-BOSS/full/confirmation_off | undirected | 413/413 |
| Constrained-BOSS/full/naive_P1 | compelled | 480/578 |
| Constrained-BOSS/full/naive_P1 | undirected | 390/390 |
| Constrained-BOSS/full/one_prompt_P1 | compelled | 445/445 |
| Constrained-BOSS/full/one_prompt_P1 | undirected | 390/390 |
| Constrained-BOSS/full/parser_only | compelled | 480/480 |
| Constrained-BOSS/full/parser_only | undirected | 415/415 |
| Constrained-BOSS/full/six_prompt_reference | compelled | 476/476 |
| Constrained-BOSS/full/six_prompt_reference | undirected | 413/413 |
| Constrained-BOSS/partial/confirmation_off | compelled | 480/578 |
| Constrained-BOSS/partial/confirmation_off | undirected | 253/253 |
| Constrained-BOSS/partial/naive_P1 | compelled | 480/578 |
| Constrained-BOSS/partial/naive_P1 | undirected | 244/244 |
| Constrained-BOSS/partial/one_prompt_P1 | compelled | 250/250 |
| Constrained-BOSS/partial/one_prompt_P1 | undirected | 244/244 |
| Constrained-BOSS/partial/parser_only | compelled | 262/262 |
| Constrained-BOSS/partial/parser_only | undirected | 253/253 |
| Constrained-BOSS/partial/six_prompt_reference | compelled | 260/260 |
| Constrained-BOSS/partial/six_prompt_reference | undirected | 253/253 |
| Constrained-FGES/full/confirmation_off | compelled | 376/518 |
| Constrained-FGES/full/confirmation_off | undirected | 355/355 |
| Constrained-FGES/full/naive_P1 | compelled | 376/518 |
| Constrained-FGES/full/naive_P1 | undirected | 326/326 |
| Constrained-FGES/full/one_prompt_P1 | compelled | 351/351 |
| Constrained-FGES/full/one_prompt_P1 | undirected | 326/326 |
| Constrained-FGES/full/parser_only | compelled | 376/376 |
| Constrained-FGES/full/parser_only | undirected | 356/356 |
| Constrained-FGES/full/six_prompt_reference | compelled | 374/374 |
| Constrained-FGES/full/six_prompt_reference | undirected | 355/355 |
| Constrained-FGES/partial/confirmation_off | compelled | 376/518 |
| Constrained-FGES/partial/confirmation_off | undirected | 226/226 |
| Constrained-FGES/partial/naive_P1 | compelled | 376/518 |
| Constrained-FGES/partial/naive_P1 | undirected | 215/215 |
| Constrained-FGES/partial/one_prompt_P1 | compelled | 188/188 |
| Constrained-FGES/partial/one_prompt_P1 | undirected | 215/215 |
| Constrained-FGES/partial/parser_only | compelled | 198/198 |
| Constrained-FGES/partial/parser_only | undirected | 226/226 |
| Constrained-FGES/partial/six_prompt_reference | compelled | 197/197 |
| Constrained-FGES/partial/six_prompt_reference | undirected | 226/226 |

Ambiguous remains diagnostic; publication counts are reported for every policy, including confirmation-off/naive which may publish statistical arrows without text confirmation. No adverse policies/scenes are excluded.

| Ambiguous condition | Correct / published |
|---|---:|
| Constrained-BOSS/ambiguous/confirmation_off | 376/442 |
| Constrained-BOSS/ambiguous/naive_P1 | 376/442 |
| Constrained-BOSS/ambiguous/one_prompt_P1 | 0/0 |
| Constrained-BOSS/ambiguous/parser_only | 0/0 |
| Constrained-BOSS/ambiguous/six_prompt_reference | 0/0 |
| Constrained-FGES/ambiguous/confirmation_off | 289/405 |
| Constrained-FGES/ambiguous/naive_P1 | 289/405 |
| Constrained-FGES/ambiguous/one_prompt_P1 | 0/0 |
| Constrained-FGES/ambiguous/parser_only | 0/0 |
| Constrained-FGES/ambiguous/six_prompt_reference | 0/0 |

## Cost and interpretation
Provider usage is taken from frozen effective-response metadata. Reasoning tokens are already inside output tokens. Full usage details and historical rate-card estimate bounds are in the usage summary; amounts are NOT an invoice. Parent conditions share responses, so costs must not be doubled.
No incremental provider spending occurred in this replay. Parser-only has zero model calls, but its CPU cost is not claimed to be zero.
Zero observed errors and [0,0] bootstrap differences do not certify zero population risk or model-independent semantic accuracy. Template parser success demonstrates the limits of the synthetic evidence setting. Statistical parents, paired units and all failed/conflicting publication steps stay fixed.
Single-BOSS/Bootstrap full-parent, intersection study, semantic stress-test, full250 and holdout remain blocked. Any simpler-method dominance is reported; no new cohort tuning is authorized.
