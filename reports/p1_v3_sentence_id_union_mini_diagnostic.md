# Controlled GPT-5.4 Nano–Mini sentence-ID ablation

Status: **PASS_CONTROLLED_NANO_MINI_ABLATION_COMPLETE**. Mini processed the exact same 108 frozen inputs as Nano; the model snapshot and registered rate card were the only planned changes.

## Primary paired metrics

| Metric | Nano | Mini | Change |
|---|---:|---:|---:|
| Pair validity | 334/702 (47.58%) | 433/702 (61.68%) | +14.10% |
| False NO_EVIDENCE | 202 | 220 | +18 |
| Mapping errors | 137 | 22 | -115 |
| Automatic coverage | 23/117 (19.66%) | 37/117 (31.62%) | +11.97% |
| Automatic precision | 100.00% | 100.00% | — |
| Auto + review coverage | 21.37% | 34.19% | +12.82% |

## Mini by story variant

| Story | Automatic answered/39 | Automatic coverage | Auto precision | Auto + review coverage |
|---|---:|---:|---:|---:|
| Full | 26/39 | 66.67% | 100.00% | 71.79% |
| Partial | 11/39 | 28.21% | 100.00% | 30.77% |
| Ambiguous | 0/39 | 0.00% | NA | 0.00% |

## Usage

- Calls: 108 logical inputs; 108 provider attempts.
- Tokens: 73,488 input; 25,401 output; 0 reasoning.
- Accounted cost: $0.16942050.

## Interpretation boundary

This is a six-scene paired development diagnostic. It isolates model capability under one demanding whole-scene sentence-ID contract; it is not independent calibration, final validation, or evidence that Mini is universally superior. Oracle relations were read only after all 108 Mini responses were frozen.
