# P1V5 Selective Causal Orientation — Preregistration Protocol (Draft)

Checkpoint: `P1_V5_PREREGISTRATION_PROTOCOL_DRAFT`

Status: **DRAFT_FOR_SIGN_OFF — NO EXECUTION, NO API CALLS, NO HOLDOUT ACCESS**

Target venue: **TMLR** (primary; continuous submission).

Historical boundary: All P1V4 artifacts—including validation look160 corrected overlay (`reports/p1_v4_validation_look160_corrected_overlay_review.md`), decisive ablation (`reports/paper/p1_v4_decisive_ablation_review.md`), CausalArena tranche 50 (`reports/paper/p1_v4_causalarena_tranche50_result_review_full250_go_no_go.md`), and the semantic stress-test (`data/manifests/p1_v4_semantic_stress_study_gold_scoring_results.json`)—are strictly development and diagnostic motivation. They are **not** confirmatory test evidence for P1V5. Because P1V5 design simplifications (single prompt `P1`, removal of Tier-2 rule/regex verifier, confidence-score thresholding) were informed by those diagnostics, P1V5 requires a fresh, hash-frozen TEST cohort scored once. The sealed P1V4 holdout remains closed.

---

## 1. Research Questions and Two-Axis Evaluation Claim Boundary

### Research Questions

- **RQ1 (Risk–Coverage Dominance):** On matched tabular observational data paired with diverse non-templated text, does P1V5 improve the selective risk–coverage frontier (AURC and precision at matched coverage) over statistical-only, LLM-only, naive hybrid, parser/rule, and LLM-as-prior baselines?
- **RQ2 (Two-Axis Error Protection):** Under controlled linguistic phenomena and injected factual errors, where does protection come from, and what error floor remains unidentifiable?
- **RQ3 (Cost and Robustness):** What is the nominal market cost per correct published direction, and do findings hold under a secondary-family LLM reader and continuous real-data case studies (Tier 2)?

### Mandatory Two-Axis Claim Boundary for RQ2

Aggregate summaries such as *"abstention protects x% of errors"* are **explicitly forbidden**, because mechanical safeguards and linguistic abstention measure distinct constructs and injected error-type ratios are chosen by design. RQ2 must be reported as two separate axes (and cross-tabulated where applicable, with only specific preregistered cells interpreted as primary):

1. **Axis A — NLP Contribution (by Linguistic Phenomenon):**
   Report precision, abstention rate, supported-direction recall, and unsupported-direction rate separately across all linguistic strata:
   - Direct paraphrase / passive voice
   - Multi-sentence cross-reference
   - Negation / retraction
   - Hypothesis / unconfirmed / uncertain
   - Association / temporal order / indirect mediation / common-cause
   - Internal source conflict (unresolved competing statements)
   - Absent causal evidence
2. **Axis B — Graph–Text Interaction (by CPDAG Position under Injected Factual Errors):**
   Report outcomes separately across three distinct error columns:
   - *(i) Compelled-contradicting false claims:* blocked by the architectural compelled-confirmation rule (*by-design safeguard*, not an LLM linguistic discovery).
   - *(ii) Reversible cycle- or v-structure-inducing false claims:* blocked by global extension consistency checks (*graph-compatibility safeguard*).
   - *(iii) Reversible Markov-compatible false claims:* unidentifiable from observational data plus compatible text (*unidentifiable error floor*).

---

## 2. P1V5 Method Specification (Frozen Design)

### Statistical Parents

All statistical runs use the pinned Tetrad JAR (`BasisFunctionBicScore` for BOSS; `SemBicScore` for FGES; `FisherZ` for PC) on continuous/binary data:

- **Primary parent:** `Single-BOSS` (`BasisFunctionBicScore`).
- **Secondary conservative operating point:** `Constrained-BOSS` (`BasisFunctionBicScore`) restricted to the **P1V4 3/5 majority skeleton mask** over `{Single-BOSS, Bootstrap-BOSS, PC, MMPC, FGES}`, preserving exact continuity with CausalArena tranche 50. Across 120 scenes (40 DEV + 80 TEST), the extra non-bootstrap runs for `PC`, `MMPC`, and `FGES` add 360 fits (~15 CPU minutes).
- **Bootstrap-BOSS stability ($B = 100$):** Execute $B = 100$ bootstrap resamples per independent SCM scene ($40 \text{ DEV} + 80 \text{ TEST} = 120 \text{ scenes} \rightarrow 12{,}000 \text{ fits}$; empirically ~2.64–2.70 s/fit on CausalArena tranche 50 $\approx 8.8$ worker-hours, or ~4.5 hours at concurrency 2). The resulting adjacency stability $s_{ij} \in [0, 1]$ is explicitly defined as a **shared `Bootstrap-BOSS` stability feature** applied to both `Single-BOSS` and `Constrained-BOSS` (never mislabeled as a separate bootstrap of `Constrained-BOSS`).

### Immutable Parent CPDAG and Publication Overlay

- The statistical parent CPDAG remains **immutable**. Published orientations are recorded as an **evidence-annotated publication overlay** with explicit unresolved states.
- **Compelled confirmation:** Retained from P1V4; a parent-compelled arrow is published only when confirmed in the same direction by the semantic stage. Both blocked erroneous compelled arrows and withheld true compelled coverage cost are reported.
- **Unlocked graph size (8–20 nodes):** Rather than enumerating all $\binom{p}{2}$ variable pairs, the semantic stage queries only edges present in the parent skeleton (eliminating the $\le 7$-node / 21-pair ceiling).

### Semantic Extractor and Verification

- **Single prompt (`P1`):** Fixed snapshot `gpt-5.4-mini-2026-03-17`, `reasoning=medium` locked prior to DEV (verified eligible under the active 2.5M free daily token quota; `$18` cash reserve retained for contingencies and Tier-2 secondary reader).
- **Mechanical Tier-1 validation only:** Enforce JSON schema, canonical variable pair mapping, valid cited sentence IDs within the input text, and abstention-field consistency.
- **Tier-2 removed:** The frozen rule/regex witness verifier (which rejected 55/68 valid `Mini P1` directions on the P1V4 stress-test) is removed.

### Zero-Weight Lexicographic Scoring and Monotonic Greedy Consistency

- **Score tuple (zero tuned weights):** Each candidate semantic orientation $e$ is ranked lexicographically by:
  $$\text{score}(e) = (\text{LLM\_consistency\_or\_verbalized\_tier}(e),\; s_{ij}(e))$$
  where the primary key comes from the LLM confidence tier (defined per DEV candidate in Section 3) and exact ties are broken by shared `Bootstrap-BOSS` adjacency stability $s_{ij}(e)$.
- **Tie-group greedy publication rule:** Process candidates in **descending score order**, grouping candidates with **identical score tuples into tie groups** evaluated simultaneously:
  - Test whether jointly adding the entire tie group to the already-accepted overlay edges preserves at least one valid DAG extension in the parent CPDAG's Markov equivalence class.
  - If consistent, accept the entire tie group.
  - If inconsistent with the already-accepted edges or internally conflicting within the tie group, **abstain the conflicting subset** within the tie group (and abstain the entire group if minimal conflict resolution is non-unique among exact ties).
- **Explicit Meek distinction:** Dor–Tarsi / Meek closure is executed **strictly as a feasibility/consistency check** during publication acceptance. Meek-inferred directions are **never** propagated into the published overlay.
- **Monotonicity guarantee & blocked-coverage metric:** Because lower-score acceptance evaluates the same prefix run, the accepted set at any higher threshold $\tau_1$ is a prefix of the accepted set at any lower threshold $\tau_2 < \tau_1$. Coverage is strictly non-decreasing as the threshold drops, ensuring a well-defined **AURC**. Report `blocked_correct_coverage`—the fraction of correct lower-score edges blocked by an earlier accepted higher-score erroneous edge.

---

## 3. Micro-Preflight and DEV Selection Protocol (Anti-Overfitting)

### Micro-Preflight (Separate Authorization Required Before DEV)

1. **API token & pricing check:** Run 5 synthetic scenes (spanning 10–20 nodes) with `gpt-5.4-mini-2026-03-17` (`reasoning=medium`) to measure exact input, output, and reasoning token ratios for scene-batched queries and establish exact public rate-card weights for RQ3.
2. **Local paraphrase benchmark:** Run 20 sentences on the target laptop (RTX 4050 6GB VRAM, 16GB RAM) using `Qwen2.5-7B-Instruct` (`Q4_K_M` via Ollama, no thinking blocks) to measure throughput, VRAM headroom, and output cleanliness.
3. **Human audit timing pilot:** Time 20 sample statements under the 6-label relational interface to establish realistic audit effort before scaling to the full audit sample.

### DEV Cohort and Restricted Candidate Grid

- **Cohort:** 40 independent synthetic SCM scenes (8–20 nodes, continuous linear/nonlinear data, `neutral_aliases` primary).
- **Single 3-sample run:** Run `P1` with `reasoning=medium` **3 times** once on the 40 DEV scenes; simulate 1-sample and 2-sample subsets from the same frozen DEV cache. Limit selection strictly to **3 preregistered candidate configurations**:
  1. `1-sample + verbalized tier` (5-level confidence rubric in JSON) + `Bootstrap-BOSS` stability tie-break.
  2. `2-sample agreement` ($\{0, 0.5, 1\}$) + `Bootstrap-BOSS` stability tie-break.
  3. `3-sample majority` ($\{0, 1/3, 2/3, 1\}$) + `Bootstrap-BOSS` stability tie-break.
- **Mandatory DEV diagnostics:**
  - Number of distinct score values and residual tie rate (verifying whether verbalized confidence collapses onto discrete bins).
  - **`Bootstrap-only` vs. `Bootstrap + LLM` ablation** on DEV to verify that risk–coverage gains originate from LLM semantic extraction rather than bootstrap stability alone.
- **1-SE parsimony selection rule:** Select the cheapest (fewest-sample) candidate whose DEV AURC lies within 1 standard error (scene-clustered bootstrap SE) of the lowest-AURC candidate. Lock **exactly ONE configuration** for TEST.
- **Gate 1 (Go/No-Go):** If the locked P1V5 configuration does not improve DEV Risk–Coverage over statistical-only baselines, pivot transparently to a TMLR diagnostic/benchmark analysis without tuning on TEST or expanding scope.

---

## 4. Synthetic Benchmark, Local Paraphrasing, and Human Audit Protocol

### TEST Cohort

- **Cohort size:** 80 independent SCM scenes (8–20 nodes, continuous data, `neutral_aliases` primary) $\times$ **2 primary text conditions = 160 scene-conditions**, paired by scene:
  - **Cell A (Clean Partial):** 60% edge coverage, 0% injected factual contradictions, spanning all 6+ linguistic phenomena.
  - **Cell B (Controlled Error Injection):** 60% edge coverage with **preregistered per-type error quotas** across: *(i)* compelled-contradicting claims, *(ii)* reversible cycle/v-structure-inducing claims, and *(iii)* reversible Markov-compatible false claims.
- **Sealed future-check seed:** Generate and hash-seal **1 additional independent TEST seed** that is **never** transmitted through OpenAI's free data-sharing API channel, preserving a clean unexposed test check against future model-training contamination.
- **Prompt query isolation (anti-distribution-shift):** Primary TEST queries run strictly on the **statistical parent union (`Single-BOSS ∪ Constrained-BOSS`)**, ensuring the prompt pair density matches deployment without oracle leakage. The `Skeleton Oracle` upper bound is executed as a separate isolated pass.

### Local Paraphrasing, Pre-Freeze Filtering, and Diversity Reporting

- **Paraphraser:** `Qwen2.5-7B-Instruct` (`Q4_K_M` via Ollama; pin exact GGUF SHA-256, Ollama version, prompt, and seed; release frozen public text bytes as the authoritative benchmark artifact; disclose potential distillation overlap between open-weight and frontier models in Limitations).
- **Pre-freeze filter order:**
  1. **Mechanical checks first:** verify exact preservation of both variable aliases and required linguistic cue markers for negation/hypothesis/association strata.
  2. **Local LLM coarse filter second (optional):** use a second open model (e.g., `Llama-3.1-8B-Instruct` `Q4_K_M`) solely to flag obvious meaning inversions before freeze; log exact rejection and regeneration rates.
  3. **Diversity reporting:** compute and report lexical/syntactic diversity metrics (e.g., `distinct-n`, `self-BLEU`) on the post-filter corpus to verify that marker retention did not collapse paraphrased text into templates.

### Two-Human Audit (Post-Filter Text Only, Zero LLM Label Suggestions)

- **Annotator provenance:** Two causal-inference researchers who have a high-level overview of the project, working **blind** to construction-time labels, each other's labels, and all LLM predictions/suggestions. Reported transparently as domain-researcher annotators aware of the general project overview (never framed as naive external crowdworkers). Disagreements are resolved by human discussion or a third human, never by an LLM.
- **Relational label taxonomy (6 directed status labels, not phenomenon categories):**
  `A_TO_B_DIRECT`, `B_TO_A_DIRECT`, `NEGATED`, `HYPOTHETICAL_UNCERTAIN`, `ASSOCIATION_OR_INDIRECT`, `CONFLICT_OR_ABSENT`.
- **Stratified oversampled audit (~150 statements from final post-filter text):**
  - **35 statements $\times$ 3 high-risk groups:** negation, hypothesis/uncertain, association/indirect.
  - **15 statements $\times$ 3 remaining groups:** direct paraphrase/passive, multi-sentence, internal conflict / absent evidence.
  - Report the exact audit fraction relative to total generated statements in TEST.
- **Preregistered pass/regenerate rule (frozen before TEST hash):**
  A stratum passes iff observed flips vs. construction-time labels are **$\le 1/35$** in each high-risk group and **$0/15$** in each remaining group. If any stratum exceeds its threshold, revise the paraphrase prompt, regenerate that stratum, and **conduct a fresh audit on a newly drawn independent sample** prior to hashing TEST.
- **Reporting & sensitivity analysis:**
  - Report per-stratum label preservation rate alongside its **95% Clopper–Pearson upper bound on the flip rate** (explicitly noting that $1/35$ carries a ~14.9% 95% upper bound).
  - Report **per-stratum human–human Cohen's $\kappa$** (no single pooled $\kappa$ across oversampled strata).
  - Optional blind third-rater LLM evaluations are reported strictly as separate human–LLM diagnostic $\kappa$ and never merged into gold.
  - **Preregistered sensitivity analysis:** recompute main TEST metrics restricted to the human-verified subset and under flagged-flip sensitivity bounds.

---

## 5. Baselines, Metrics, and Statistical Inference

### Registered Baselines

- **Statistical-only:** `Single-BOSS`, `Bootstrap-BOSS` (continuous adjacency-stability curve), `Constrained-BOSS` (3/5 mask), `PC`, `FGES`.
- **Text / Hybrid comparators:**
  - `LLM-only` (reads passage only, same model snapshot).
  - `Parser/rule` baseline (from P1V4 ablation).
  - `Naive hybrid` (single non-abstaining operating point; explicitly plotted as a point rather than a risk–coverage curve).
  - `LLM-as-prior` (mandatory/forbidden edge constraints fed into BOSS search, adapted cleanly for compatibility).
  - `P1V4 frozen` (evaluated on a compatible subset/policy where applicable).

### Metrics and Statistical Inference

- **Primary metrics:** Risk–coverage curves and **AURC**, discrete policy operating points, precision at matched coverage, directed recall over the full reference graph, SHD, unsupported-direction rate, `blocked_correct_coverage`, and nominal market cost per correct direction (public rate card $\times$ preflight token ratios).
- **Inference:** **10,000 scene-clustered paired bootstrap draws** (resampling scenes with all nested statements/edges intact) for confidence intervals and paired contrasts.

---

## 6. Three-Tier Execution Scope and 12-Week Schedule

| Tier | Scope | Activation Gate |
|---|---|---|
| **Tier 1 (Mandatory — TMLR Core)** | Core P1V5 pipeline (unlock 8–20 nodes, single prompt `P1`, Tier-1 only, monotonic tie-group greedy feasibility check with Meek non-propagated, $B=100$ shared `Bootstrap-BOSS`, 3/5 `Constrained-BOSS` mask); micro-preflight (5 API scenes + 20 local paraphrase + 20 human audit timing); DEV 40 scenes (3-sample single run, 3 candidates, 1-SE rule, `Bootstrap-only` vs. `Bootstrap+LLM`); 2-human audit (~150 sentences, `<=1/35` & `0/15` rules); TEST 80 scenes $\times$ 2 cells = 160 scene-conditions (statistical parent union only) + sealed future-check seed; isolated `Skeleton Oracle` pass; all baselines & cache-replay ablations. | Always executed (Weeks 1–7) |
| **Tier 2 (Contingent Extensions)** | *(a) Real-data continuous case studies* (explicitly framed as case studies with row/edge bootstrap, **never** scene-level inference): **Causal Chambers** (`lt_interventions_standard_v1/uniform_reference.csv`, pre-registered physical subset, human-authored mechanism text — low memorization risk) and **Sachs** (11 nodes, 17 edges, continuous protein data; `name-only` interpreted as memorization upper bound + anonymized check). Discrete multi-state BNLearn graphs (`Child`, `Insurance`, `Alarm`, `Sangiovese`) are explicitly excluded from Tier 2 due to `BasisFunctionBicScore` incompatibility.<br>*(b) Secondary reader check:* 40 TEST scenes evaluated with a different-family API model funded from the `$18` reserve to test single-model dependence. | Activated **only if Gate 1 (Week 4) passes** |
| **Tier 3 (Optional Surplus)** | Exploratory text coverage sweep (30% / 90% on 40 scenes), tabular sample-size $N$ sensitivity, synthetic `anti-prior` meaningful-name branch, or discrete-score (`BdeuScore`) adapter extension. | Activated **only after Tier 1 + Tier 2 complete** with surplus time and quota |

### 12-Week Schedule (TMLR Continuous Submission)

| Weeks | Activities | Gate / Deliverable |
|---|---|---|
| **1** | Literature audit (`LLM-as-prior`, hybrid causal discovery), sign off P1V5 preregistration, record P1V4 gold provenance amendment (offline). | Signed preregistration (`P1_V5_PREREGISTRATION_FREEZE`) |
| **2–3** | Implement P1V5 core, union-of-statistical-parents prompt batching, SCM + text generator, `Qwen2.5-7B` local paraphraser, offline unit tests (`0` API calls). | All offline conformance tests PASS |
| **4** | Run micro-preflight; execute DEV (40 scenes $\times$ 3 samples); run `Bootstrap-only` vs. `Bootstrap+LLM`; lock 1 config via 1-SE; run 2-human audit & re-audit if needed; freeze/hash TEST. | **Gate 1:** Does locked P1V5 improve DEV Risk–Coverage over statistical-only? If not, pivot transparently to TMLR diagnostic/benchmark paper |
| **5–6** | Execute Tier 1 TEST (80 scenes $\times$ 2 cells on 2.5M/day free quota + isolated `Skeleton Oracle` + baselines); keep 1 sealed seed unexposed. | Frozen, hash-pinned raw response caches |
| **7** | One-shot TEST scoring, two-axis RQ2 tables, scene-clustered bootstrap, sensitivity analysis, cache-replay ablations. | Locked Tier 1 results tables |
| **8** | If Gate 1 passed: execute Tier 2 (Causal Chambers + Sachs case studies, secondary-family API reader on 40 scenes); Tier 3 only if surplus remains. | **Gate 2:** Lock final claim–evidence matrix |
| **9–11** | Draft paper, figures (risk–coverage curves, two-axis breakdown), reproducibility checklist, incident & limitations disclosure. | Complete manuscript draft |
| **12** | Internal review, audit-bundle verification, TMLR submission. | Submission |

---

## 7. Limitations, Data-Sharing Disclosure, and Execution Gates

- **Free-quota data-sharing disclosure:** Transmitting TEST inputs over OpenAI's 2.5M/day free tier permits provider training use, creating future contamination risk. Mitigations: P1V4 sealed holdout is never sent; one additional TEST seed is generated and sealed unexposed; this disclosure is documented explicitly in Limitations.
- **Annotator provenance disclosure:** Both audit annotators are causal-inference researchers aware of the high-level project overview; reported accurately rather than claimed as naive external crowdworkers.
- **Paraphrase distillation overlap:** Open-weight local paraphrasers reduce same-vendor circularity but do not eliminate shared pretraining/distillation lineage; human-authored real-data mechanism text (Causal Chambers) serves as the clean non-LLM text check.
- **Strict authorization gates:** Every execution step—micro-preflight, DEV run, TEST hash-freeze & run, Tier 2 runs, and any optional Tier 3 extension—requires separate explicit user authorization. Drafting or signing off this protocol performs **0 API calls**, **0 statistical fits**, and **0 holdout reads**.

