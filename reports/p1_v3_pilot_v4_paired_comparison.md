# P1-v3 cause/effect paired diagnostic comparison

## Controlled change

The same 108 pilot inputs, GPT-5.4 Nano snapshot, stories, six query variants and whole-graph batching were retained. Only the model-authored output contract changed from A/B direction labels to public cause/effect extraction plus `NO_EVIDENCE` / `PROCESSING_UNCERTAIN`. This is a paired engineering diagnostic, not independent scientific confirmation.

## Results

- Baseline agreement: {'incomplete_invalid': 7, 'medium': 4, 'uncertain': 258, 'very_high': 7}.
- Successor agreement: {'high': 2, 'incomplete_invalid': 95, 'uncertain': 167, 'very_high': 12}.
- Explicit-direction story groups: baseline published 7/64; successor published 14/64.
- Successor published directions overall: 14/276; Oracle-correct 14/14.
- Pair validity: 1336/1656; fully clean responses: 17/108.
- Model-authored statuses: {'DIRECTED': 167, 'NO_EVIDENCE': 1191, 'PROCESSING_UNCERTAIN': 298}.
- Cost: $0.093490; tokens: {'input_tokens': 92040, 'cached_input_tokens': 0, 'output_tokens': 60066, 'reasoning_tokens': 0}.

The raw uncertain count must not be interpreted alone: any movement from `uncertain` to `incomplete_invalid` is a detected extraction failure, not an improvement. Valid ambiguity/non-edge abstention and false-direction rates are reported separately in the audit.
