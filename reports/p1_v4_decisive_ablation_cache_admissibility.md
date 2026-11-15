# Decisive ablation cache admissibility audit

Status: PASS audit; condition-specific BLOCKED gates are not overridden.

| Parent | Variant | Required pairs | Cached | Missing | Blocked scenes | Gate |
|---|---|---:|---:|---:|---:|---|
| Bootstrap-BOSS | full | 1235 | 1097 | 138 | 90/160 | BLOCKED_FULL_SCOPE |
| Bootstrap-BOSS | partial | 1235 | 1097 | 138 | 90/160 | BLOCKED_FULL_SCOPE |
| Bootstrap-BOSS | ambiguous | 933 | 829 | 104 | 67/120 | BLOCKED_FULL_SCOPE |
| Constrained-BOSS | full | 1103 | 1103 | 0 | 0/160 | CACHE_ADMISSIBLE |
| Constrained-BOSS | partial | 1103 | 1103 | 0 | 0/160 | CACHE_ADMISSIBLE |
| Constrained-BOSS | ambiguous | 834 | 834 | 0 | 0/120 | CACHE_ADMISSIBLE |
| Constrained-FGES | full | 1074 | 1074 | 0 | 0/160 | CACHE_ADMISSIBLE |
| Constrained-FGES | partial | 1074 | 1074 | 0 | 0/160 | CACHE_ADMISSIBLE |
| Constrained-FGES | ambiguous | 810 | 810 | 0 | 0/120 | CACHE_ADMISSIBLE |
| Single-BOSS | full | 1354 | 1098 | 256 | 122/160 | BLOCKED_FULL_SCOPE |
| Single-BOSS | partial | 1354 | 1098 | 256 | 122/160 | BLOCKED_FULL_SCOPE |
| Single-BOSS | ambiguous | 1027 | 829 | 198 | 91/120 | BLOCKED_FULL_SCOPE |

Counts are scene–variant–unordered pairs; six requested judgments per pair. Missing pairs are enumerated in records, not replaced by abstentions.
All 2,640 effective responses were reconstructed byte-for-byte from raw plus 28 authorized overlays. Raw response content hashes, public stories, rendered prompts, identity mapping and 18,252 frozen vote links were checked without Oracle.
Cached invalid model judgments remain observed outcomes, not missing API calls. This audit does not recompute semantic validity, agreement or scientific metrics.
Reuse preserves the original shared-pool prompt context. No claim about predictions under a different parent-specific prompt is authorized.
Single-BOSS/Bootstrap full-parent replay is blocked where pairs were never requested. An intersection analysis needs its own explicitly restricted denominator; new calls require separate authorization.
Parser-only and ablations retaining the original constrained parent have input coverage, but execution/scoring still needs a separate checkpoint. Parent-free parser evaluation requires a separately fixed complete-pair universe.
No API, discovery, new Oracle/reference access or holdout access. Source hashes are recorded in the audit.
