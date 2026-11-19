# Semantic stress-test — Corpus Freeze FINAL v1

Checkpoint: `P1_V4_SEMANTIC_STRESS_CORPUS_FREEZE`.

Status: **PASS_CORPUS_FROZEN_NOT_GOLD**.

- Source: `reports/annotation/semantic_stress_v1/corpus_working_v2_authored_v2_qa.xlsx`.
- Source SHA-256: `7B6971E9D41F101E02054B34025C8366C3A6ACE82966F0F07BEA7856B6D89C5E`.
- Exactly 120 scenarios, 240 unique inputs and 542 numbered sentences.
- Uses edited_text verbatim. IDs, requested A/B and original draft text verified.
- 240/240 rows have the user's qa_1/PASS attestation. This is not an invented
  human signature or an independent human review performed by the assistant.
- Author IDs are retained as recorded in the private provenance; no human
  authorship is inferred from their values.
- Both renderings mechanically align under the registered alias substitution.
  This does not itself prove semantic equivalence.
- Sentence IDs and Unicode code-point offsets are regenerated from authored text,
  with exact substring checks. Original text bytes after UTF-8 encoding are hashed.
- Public tasks have no label, stratum, author/QA identity, seed or model prediction.
- Corpus manifest is compatible with the existing annotation CLI.
- Original workbook unchanged; a byte-identical snapshot is stored under
  `reports/annotation/semantic_stress_final_v1/coordinator_only/` for provenance.
- Deterministic rebuild PASS, 7/7 corpus conformance tests PASS.

The sentence rule is terminal `.`, `!` or `?` followed by whitespace. Character
offsets are end-exclusive on original plain text, not numbered display text.
If a sentence boundary is disputed later, open a corpus-version incident before
annotation; never silently modify this freeze or mix text versions.

## Outputs

- `reports/annotation/semantic_stress_final_v1/public_tasks_FINAL.jsonl`
- `reports/annotation/semantic_stress_final_v1/corpus_manifest_FINAL.json`
- `reports/annotation/semantic_stress_final_v1/coordinator_only/provenance.jsonl`
- `reports/annotation/semantic_stress_final_v1/coordinator_only/source_workbook_QA_snapshot.xlsx`
- `data/manifests/p1_v4_semantic_stress_final_corpus_audit.json`

The coordinator-only files must NOT be distributed to blind annotators. The
public-task file is for preparing their final forms, not an authorization to run
predictors. The previous DRAFT forms must not be used as final annotation forms.

## Next gate

Export two blank FINAL annotation forms with these exact text hashes and sentence
IDs, plus plain text/span-selection support; then conduct independent human
annotation, agreement and adjudication. No independent gold has been created.
API/discovery/new Oracle/holdout access remains zero. No API authorization follows
automatically from corpus freeze. Exact baseline/verifier, prompt/schema and
budget/readiness freezes are still required.

Limitations remain unchanged: controlled authored text, repeated lexical cues,
no independent natural-source generalization or end-to-end graph evidence.
