# Controlled GPT-5.4 Nano-medium versus Mini-medium ablation

Status: **PASS_CONTROLLED_NANO_MINI_MEDIUM_ABLATION_COMPLETE**. The same 108 frozen inputs, prompt, schema, validators, medium reasoning effort and 8,192-token cap were used. The primary scientific factor was the model snapshot.

| Metric | Nano-medium | Mini-medium | Nano − Mini |
|---|---:|---:|---:|
| Pair validity | 640/702 (91.17%) | 667/702 (95.01%) | -3.85% |
| False no-evidence | 35 | 20 | +15 |
| Automatic coverage | 28.21% | 42.74% | -14.53% |
| Automatic precision | 100.00% | 100.00% | — |

## Complete 2×2 matrix

| Model/effort | Pair validity | False no-evidence | Automatic coverage | Auto correct | Cost |
|---|---:|---:|---:|---:|---:|
| Nano none | 47.58% | 202 | 19.66% | 23/23 | $0.046985 |
| Mini none | 61.68% | 220 | 31.62% | 37/37 | $0.169420 |
| Nano medium | 91.17% | 35 | 28.21% | 33/33 | $0.118280 |
| Mini medium | 95.01% | 20 | 42.74% | 50/50 | $0.425466 |

## Nano-medium by story

| Story | Automatic answered/39 | Coverage | Precision |
|---|---:|---:|---:|
| Full | 17/39 | 43.59% | 100.00% |
| Partial | 16/39 | 41.03% | 100.00% |
| Ambiguous | 0/39 | 0.00% | NA |

## Usage

- 73,488 input, 82,866 output, 56,530 reasoning tokens.
- Accounted cost: $0.11828010; median latency 5212 ms.

This is a paired six-scene development diagnostic, not independent validation or final holdout evidence.

## Scoring successor

The first offline scorer failed before producing scores because three secondary helper target keys were absent. V2 injected only fixed compatibility defaults in memory; no API call, response, validator or aggregation rule changed.
