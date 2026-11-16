# Annotation tooling and DEV conformance freeze

This checkpoint executes only 12 P1V4STDEV fixtures. It does not load the 120
evaluation scenarios or their draft texts, and it does not generate independent
human gold. Fixture labels and fixture attestations are synthetic schema tests,
not human judgments or signatures. All historical artifacts are unchanged.

## Annotation workflow

`scripts/semantic_stress_annotation_tools.py` provides `qa`, `agreement`, and
`adjudicate`. It requires an explicitly frozen final corpus manifest with:
`status=FROZEN_CORPUS_FOR_ANNOTATION`, `tasks_path` relative to that manifest,
`tasks_sha256` (byte hash), and sorted `exact_input_ids`. Every task must be marked
`FROZEN_FOR_ANNOTATION`; existing DRAFT files are refused. Creation/sign-off of
that final manifest is a separate human corpus-QA checkpoint, not automatic here.

Example after the future final corpus is approved:

```powershell
python scripts/semantic_stress_annotation_tools.py qa --corpus-manifest FINAL_MANIFEST.json --A annotator_A.csv --out qa_A.json
python scripts/semantic_stress_annotation_tools.py agreement --corpus-manifest FINAL_MANIFEST.json --A annotator_A.csv --B annotator_B.csv --out agreement.json
python scripts/semantic_stress_annotation_tools.py adjudicate --corpus-manifest FINAL_MANIFEST.json --A annotator_A.csv --B annotator_B.csv --decisions human_decisions.json --out adjudication.json
```

CSV evidence fields contain JSON arrays, e.g. `["S001"]` and
`[{"start":0,"end":12,"quote":"..."}]`. Offsets are 0-based Unicode code-point
indices, end-exclusive, on original plain text (not numbered display text, UTF-8
bytes or JavaScript UTF-16 positions). Exports require every task exactly once,
one annotator identity per export, explicit true blind attestation, unchanged
hashes/pairs/display text, existing sentence IDs and exact in-sentence spans.
Blank labels or attestation are errors, never defaulted to abstain or agreement.

Original exports are never overwritten. Byte SHA-256 of the original files is
retained separately from canonical parsed rows. Person identities and author-role
separation must also be verified by the coordinator: different IDs alone do not
prove two independent people. If task author_ids are supplied, QA rejects an
author annotating their own text. Keep the coordinator's identity/role register
away from prediction inputs.

Agreement reports direction raw agreement, Cohen's kappa, marginals/confusion,
exact label/evidence-field agreement and the complete disagreement queue before
adjudication. Kappa is NA for constant identical marginals, not falsely 1.
Differences in evidence require review even if direction labels agree.

Each disagreement needs a human decision object with input_id, adjudicator_id,
rationale and final_annotation matching the annotation schema; final_annotation's
annotator_id is the adjudicator. The adjudicator must differ from both annotators.
No automatic majority vote, LLM judge or score-driven label selection is used.
Unresolved annotations remain explicitly quarantined, with counts; no silent
deletion. Equal labels are retained with two-human-agreement provenance. Both
original labels and every adjudication decision remain in the audit trail.
An adjudication export is NOT a signed gold-freeze checkpoint.

## Tier 1 and runner/scorer skeleton

Tier 1 checks response fields/status, requested pair, exact cause/effect aliases,
one-to-three cited IDs for directed/uncertain outputs, valid unique IDs in story
order, and null/empty abstention fields. It does not check causal semantics or
look at human gold. A negated/hypothetical claim can pass Tier 1 mechanically;
this is tested intentionally. PASS never means a direction is factually correct.

The pure runner accepts a supplied predictor callable and DEV IDs only. It gives
the predictor a copy of public input, never gold or intended stratum. No model or
provider adapter is implemented. The fixture scorer requires exactly matching
prediction/gold/task identities; a missing prediction is BLOCKED, not abstain.
It reports total/eligible/quarantined counts, precision (NA with no publication),
publication coverage/abstention, supported recall, unsupported direction rate,
and Tier-1 invalid counts. Supplied synthetic semantic-acceptance flags exercise
the future post-filter boundary; they are not a Tier-2 implementation or evidence
of its quality. No claim that Tier-1-only scores are framework semantic scores.

## Limits and next step

`python scripts/run_p1_v4_semantic_stress_dev_smoke.py dry-run` inventories only
12 DEV inputs. `fixture-smoke` runs a fixed abstaining stub to exercise the scorer;
it reports plumbing assertions, not a baseline performance estimate. There is no
API client, model loading or evaluation runner command. The environment is not
modified: annotation schema checks use an internal strict subset validator for
the frozen schema; unsupported schema constraints fail closed.

No evaluation execution, real annotation import, inference, training, discovery,
new Oracle access or holdout access is performed in this checkpoint. Gold remains
blocked. General-rule extractor, small extractor, Tier-2 verifier, exact new
production prompt/schema and model execution are separate future freezes.
Current fixture scorer is point-estimate infrastructure, not the final clustered
CI/threshold-selection implementation. Human corpus QA and final text freeze can
proceed in parallel with later baseline/verifier development on these DEV inputs.
