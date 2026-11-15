# P1V4 reproducibility checklist

## Data and identity
- [x] Development, calibration, supplemental and validation namespaces are disjoint.
- [x] Validation scope is exactly 160 scenes; holdout remains sealed.
- [x] CausalArena scope is one preregistered file from each of 50 scenarios.
- [x] Reference graphs were isolated until predictions were frozen.

## Methods
- [x] Primary parent: Constrained-BOSS; robustness: Constrained-FGES.
- [x] Mini snapshot and medium reasoning are pinned.
- [x] Prompt SHA: `26D2B4EB42F316F9DFB2CCB38D93A7E506E83FA0A43CBEF371B6B12ECA82A276`.
- [x] Schema SHA: `9B448071DCAB8D81CF727B6FE481E98CD73BF810ED5FA16DC7830C24565EC591`.
- [x] VERY_HIGH/HIGH automatic; MEDIUM review-only; UNCERTAIN/CONFLICT abstain.
- [x] No primary Meek closure.

## Evaluation
- [x] Pair-level validation and six-vote aggregation replay deterministically.
- [x] Failures and invalid graphs remain in denominators.
- [x] Validation is labeled descriptive, not certified.
- [x] CausalArena is labeled statistical-only.
- [x] No calibration/supplemental/validation denominator pooling.

## Artifacts
- [x] Evidence snapshot SHA: `CD755E8C09FAD93E64517F3A173E8D716FB9983241DE610CADA9A93E0F10F210`.
- [x] Figure 3 SHA: `014C5A97D461D0AA0630FD1554D21605A9246DDF36862D1269B8F6AE0E50990E`.
- [x] Table 3 SHA: `7838956545301A371475C7379B4260F408072BAB7E9D3567259176F209F602BE`.
- [x] Machine-readable Table 1 and Table 2 included.
- [x] Incident appendix included.
- [x] Release manifest uses a whitelist; no bulk add of historical worktree files.

## Before submission
- [ ] Audit every bibliography entry and add DOI/URL metadata.
- [ ] Render manuscript to the target venue template.
- [ ] Verify figure fonts and accessibility in final PDF.
- [ ] Mechanically consolidate provider token/cost ledgers for the supplement.
- [ ] Run a clean-clone reproduction using the release whitelist.
