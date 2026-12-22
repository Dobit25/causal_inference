# Controlled GPT-5.4 Mini none-to-medium reasoning ablation

Status: **PASS_CONTROLLED_MINI_NONE_MEDIUM_ABLATION_COMPLETE**. The exact 108 frozen inputs, prompt, schema, validators and aggregation were reused. The scientific change was reasoning effort `none` to `medium`; `max_output_tokens` increased from 2,400 to 8,192 only to avoid truncating hidden reasoning.

| Metric | Mini-none | Mini-medium | Change |
|---|---:|---:|---:|
| Pair validity | 433/702 (61.68%) | 667/702 (95.01%) | +33.33% |
| False no-evidence | 220 | 20 | -200 |
| Mapping errors | 22 | 13 | -9 |
| Automatic coverage | 31.62% | 42.74% | +11.11% |
| Automatic precision | 100.00% | 100.00% | — |
| Auto + review coverage | 34.19% | 42.74% | +8.55% |

## Medium by story

| Story | Automatic answered/39 | Automatic coverage | Auto precision | Auto + review coverage |
|---|---:|---:|---:|---:|
| Full | 33/39 | 84.62% | 100.00% | 84.62% |
| Partial | 17/39 | 43.59% | 100.00% | 43.59% |
| Ambiguous | 0/39 | 0.00% | NA | 0.00% |

## Usage

- 108 logical calls; 108 provider attempts.
- 73,488 input, 82,300 output and 56,291 reasoning tokens.
- Accounted cost: $0.42546600.

This remains a paired six-scene development diagnostic, not independent calibration, validation or holdout evidence.

## API compatibility incident

The frozen v1 smoke request was rejected before inference because `temperature` is unsupported with medium reasoning. It produced zero scientific responses and zero accounted cost. This v2 successor omitted only that wire parameter and started a fresh raw cache.
