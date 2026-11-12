# CausalArena tranche-12 matched baseline predictions

Status: **PASS_48_EFFECTIVE_PREDICTIONS_FROZEN**

The 12 original TabCausal adapter failures remain immutable. Twelve exact overlays use TabCausal's pinned public `_as_two_channel` conversion: observational values in channel 0 and all-zero intervention flags in channel 1.

- Effective records: 48/48
- Effective status counts: `{"FAILED_RETAINED_IN_DENOMINATOR": 2, "VALID": 46}`
- Per-method status: `{"DAGMA": {"VALID": 12}, "External-PC-alpha-0.05": {"FAILED_RETAINED_IN_DENOMINATOR": 2, "VALID": 10}, "FoundCause": {"VALID": 12}, "TabCausal": {"VALID": 12}}`
- External PC failures retained: 2
- Reference graph reads: 0
- Semantic API and P1V4 Oracle/holdout access: 0

Predictions are now frozen; reference scoring requires the separately registered authorization.
