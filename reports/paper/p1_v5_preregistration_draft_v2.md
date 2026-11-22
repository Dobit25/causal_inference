# P1V5 Selective Causal Orientation — Preregistration Protocol (Draft v2)

Checkpoint: `P1_V5_PREREGISTRATION_PROTOCOL_DRAFT_V2`

Status: **DRAFT_V2_FOR_SIGN_OFF — NO EXECUTION, NO API CALLS, NO HOLDOUT ACCESS**

Supersedes (without overwriting): `reports/paper/p1_v5_preregistration_draft.md` (v1 SHA-256: `1657AB699266034B45597AD352827A12FFB9D81651963856662C72C69CAEA8FE`).

Target venue: **TMLR** (primary; continuous submission).

External timestamp commitment: Upon sign-off and **prior to executing TEST**, the frozen protocol will be registered on **OSF** (with signed Git tag + SHA-256 published externally).

Historical boundary: All P1V4 artifacts—validation look160 corrected overlay (`reports/p1_v4_validation_look160_corrected_overlay_review.md`), decisive ablation (`reports/paper/p1_v4_decisive_ablation_review.md`), CausalArena tranche 50 (`reports/paper/p1_v4_causalarena_tranche50_result_review_full250_go_no_go.md`), and the semantic stress-test (`data/manifests/p1_v4_semantic_stress_study_gold_scoring_results.json`)—are strictly development/diagnostic motivation and **not** confirmatory test evidence for P1V5. The sealed P1V4 holdout remains closed.

---

## Changelog: v1 → v2 (Summary of All Revisions)

| Item | v1 Draft | v2 Draft (Locked) |
|---|---|---|
| **RQ1 primary endpoint & fair comparison** | 9 listed "primary metrics"; AURC compared across mismatched coverage caps; `Bootstrap-only` lacked directional scores | **Single primary endpoint** for RQ1: scene-mean **normalized partial AURC** over the **shared coverage interval** $[0, \min(c_{\max}^{(1)}, c_{\max}^{(2)})]$ on Cell A for exactly 2 contrasts (Bonferroni-2): `P1V5 vs. Bootstrap-BOSS directional frequency` and `P1V5 vs. LLM-only`. Coverage unit locked as scene-mean fraction of full reference directed edges $G$. Tie-group trapezoidal (exact analytical expected tie-break) integration locked. Compelled vs. Reversible stratified in RQ1; `Bootstrap-BOSS directional` explicitly noted as near-chance on reversible edges (informative comparators there are `LLM-only` and `Naive hybrid`). |
| **RQ2 primary endpoint** | Compared `P1V5` vs. `Naive hybrid` (trivial since Naive never abstains) and unmatched coverage | **Single primary endpoint** for RQ2 (Axis A): **unsupported-direction rate** on non-supported linguistic strata **at matched supported-group coverage**, for 2 contrasts (Bonferroni-2): `P1V5 vs. LLM-only` and `P1V5 vs. Parser/rule`. `Naive hybrid` moved exclusively to RQ1 as a non-abstaining operating point. |
| **Axis B ground-truth vs. estimated parent & quotas** | Only ground-truth classification; mislabeled B(ii) as a design safeguard; unverified quotas | Explicitly separates **Insertion class** (ground-truth CPDAG: `GT-i`, `GT-ii`, `GT-iii`) from **Outcome class** (estimated parent CPDAG: `Est-compelled`, `Est-reversible-conflict`, `Est-reversible-compatible`, `Not-queried`) in a **3 × 4 cross-tabulation**. Only `Est-compelled` is an architectural by-design safeguard; `Est-reversible-conflict` is an empirically measured rate. Adds a **0-API offline SCM density sweep** before locking the `1+1+1` per-scene quota (target $\ge 60$ eligible scenes/edges per insertion class). |
| **Gate 1 & Tier 2(b)** | Vague "improve" + undefined 1-pp precision clause; uncoupled 1-SE; Tier 2(b) gated on Gate 1 PASS | **Single crisp numeric Gate 1 criterion:** 95% scene-clustered paired bootstrap CI lower bound of $\Delta\text{AURC} > 0$ on the shared domain vs. both `Bootstrap-BOSS directional` and `LLM-only` (vague 1-pp precision clause removed). Framed strictly as an internal investment gate, never scientific evidence. 1-SE rule locked to **paired** $\text{SE}_{\text{paired}}(\Delta\text{AURC})$. **Tier 2(b) (secondary reader on 40 TEST scenes)** made **unconditional** in both branches. |
| **Audit protocol** | Undefined "flip"; per-stratum $\kappa$ (prevalence paradox); unbounded regeneration rounds; 6 vs. 7 strata mismatch; open "or" fallback | Exact **flip** definition (post-adjudication 2-human consensus $\ne$ construction-time label). Audit unit locked as **statement block** (multi-sentence passage for multi-sentence and conflict strata); exact 1–1 mapping of all 7 Axis A strata (6 relational strata audited = 150 units; 7th *absent* stratum verified mechanically). Ceiling **`K_max = 3` rounds** with all rounds reported and **single locked fallback** (`AUDIT_SCREEN_FAILED`, freeze best round, rely on sensitivity analysis—no manual rewrite). Reports **per-stratum raw agreement + 95% CI**, and **pooled 6×6 unweighted Cohen's $\kappa$ + Gwet's AC1** (no per-stratum $\kappa$, no optional reweighted $\kappa$). Explicitly framed as a coarse screen (~46–47% pass probability at 5% true flip rate); sensitivity analysis carries evidential protection. |
| **Mask 3/5, $B=200$, MMPC & preflight timing** | Claimed $B=100$ gave "exact continuity" and said all statistical runs used Tetrad JAR; omitted BOSS preflight timing | Locked default **`B = 200`** with `method_level_bootstrap_adjacency_stability = 0.80`; pinned exact SHA-256 hashes of `configs/p1v3_algorithm_manifest.yaml` and `configs/p1_v4_causalarena_tranche50_incremental38_runner.yaml`. Corrected **MMPC** runtime to **R 4.4.3 + `bnlearn 5.3-20260901` (`test="zf"`, `alpha=0.01`, `max.sx=NULL`, `undirected=TRUE`)**. Added 3-scene 20-node timing preflight with single projected wall-clock fallback (`> 16.0` hours at concurrency 2 $\rightarrow B = 100$). |
| **`LLM-as-prior`, sealed seed, OSF & schedule** | Vague "adapted cleanly"; unclear sealed-seed owner; overloaded Week 4 | Explicitly defined `LLM-as-prior` from `LLM-only` cache into Tetrad `Knowledge` + constrained `BOSS` fits (160–320 CPU fits, 0 new API). Sealed TEST seed locked as **post-publication independent audit artifact** (not run in paper). Added OSF external registration commitment and dependency-ordered 12-week schedule with explicit Audit Rounds 1–3 and overnight CPU bootstrap slots. |

---

## 1. Research Questions, Primary Endpoints, and Claim Boundaries

To control multiplicity, each research question has **exactly one primary endpoint** with explicit Bonferroni adjustment. All other metrics are **Secondary / Descriptive** and are never used to claim primary statistical superiority.

### RQ1 — Selective Risk–Coverage Dominance (Cell A)

- **Coverage & Risk Definitions:**
  - Coverage $c(\tau)$ is the **scene-mean** fraction of directed edges published relative to the **total directed edges $G$ of the reference graph** (micro/pooled coverage is reported in the appendix only).
  - Risk $r(\tau)$ at coverage $c(\tau)$ is the scene-mean directed error rate among published edges (counting wrong direction or off-skeleton false adjacency as an error; scenes with zero published edges contribute 0 error and 0 coverage to the risk–coverage numerator/denominator per standard selective-risk accounting).
- **AURC Integration & Tie Conventions (Locked):**
  - *Common-coverage integration:* Because `P1V5` is bounded by the union statistical skeleton ($c_{\max}^{\text{hyb}}$) while `LLM-only` can publish off-skeleton edges, every pairwise comparison between methods $(m_1, m_2)$ computes **normalized partial AURC** integrated strictly over the **shared coverage interval** $[0, c_{\text{shared}}]$ where $c_{\text{shared}} = \min(c_{\max}^{(m_1)}, c_{\max}^{(m_2)})$, divided by $c_{\text{shared}}$ so values lie in $[0, 1]$. Full-domain endpoints $(c_{\max}, r(c_{\max}))$ are always reported alongside.
  - *Tie handling:* Score ties (common in `LLM-only` and discrete tiers) are evaluated **at ordered tie-group boundaries** using exact trapezoidal area across each tie group's start and end coverage—which equals the exact analytical expectation over all uniform random tie-breakings, with zero Monte Carlo variance and no arbitrary ordering.
- **RQ1 Primary Endpoint (Bonferroni-2):** Scene-mean difference in normalized partial AURC on **Cell A** for exactly two registered contrasts (10,000 scene-clustered paired bootstrap draws):
  1. `P1V5 vs. Bootstrap-BOSS directional frequency`
  2. `P1V5 vs. LLM-only`
- **Mandatory Compelled vs. Reversible Stratification in RQ1:**
  - Report RQ1 metrics stratified by **Compelled** vs. **Reversible** edges (under the parent CPDAG).
  - *Explicit interpretive boundary:* Theory predicts `Bootstrap-BOSS directional frequency` performs near chance (~50%) on reversible edges; it serves strictly as a statistical lower-bound reference on reversible edges, not a strawman. The informative comparators on reversible edges are **`LLM-only`** and **`Naive hybrid`** (single non-abstaining operating point).

### RQ2 — Two-Axis Error Protection

Aggregate summaries such as *"abstention protects x% of errors"* are **explicitly forbidden**. RQ2 is reported along two distinct axes:

- **Axis A — NLP Contribution (by Linguistic Phenomenon; RQ2 Primary Endpoint):**
  - **RQ2 Primary Endpoint (Bonferroni-2):** Difference in **unsupported-direction rate** across the 5 non-supported linguistic strata (*negation/retraction, hypothesis/uncertain, association/temporal/indirect/common-cause, internal source conflict, absent evidence*) evaluated **at matched supported-group coverage** (at the lower method's supported-group coverage using tie-group thresholding) for exactly two registered contrasts:
    1. `P1V5 vs. LLM-only`
    2. `P1V5 vs. Parser/rule`
  - `Naive hybrid` never abstains and is excluded from RQ2's primary endpoint (retained in RQ1 as a non-abstaining operating point).
  - Secondary descriptive breakdown: report precision, abstention, supported recall, and unsupported-direction rate across all 7 Axis A strata individually (*direct paraphrase/passive, multi-sentence, negation/retraction, hypothesis/uncertain, association/indirect, internal conflict, absent*).
- **Axis B — Graph–Text Interaction under Injected Factual Errors (Cell B; Descriptive Only):**
  - Explicitly separate **Insertion Class** (defined on the **ground-truth CPDAG**, governing Cell B error quotas) from **Outcome Class** (defined on the **estimated parent CPDAG**, governing actual runtime safeguards):
    - *Insertion classes (3 rows):*
      - `GT-i`: false claim contradicting a ground-truth compelled edge.
      - `GT-ii`: false claim reversing a ground-truth reversible edge whose reversal cannot coexist with covered true adjacent edges (induces a cycle or new v-structure in the ground-truth CPDAG).
      - `GT-iii`: false claim reversing a ground-truth reversible edge that remains Markov-compatible with the full ground-truth CPDAG.
    - *Outcome classes (4 columns):*
      - `Est-compelled`: edge is compelled in the estimated parent CPDAG (*only* this column represents an architectural by-design confirmation safeguard).
      - `Est-reversible-conflict`: edge is reversible in the estimated parent CPDAG and conflicts with accepted neighbor orientations during greedy global extension checking (*empirically measured rate*, dependent on score order and neighbor text coverage—**not** a by-design guarantee).
      - `Est-reversible-compatible`: edge is reversible and remains extension-compatible (*unidentifiable error floor*).
      - `Not-queried`: true edge was missed by the estimated statistical skeleton and therefore never queried.
  - Report the complete **3 × 4 cross-tabulation** descriptively without collapsing into a single aggregate percentage.

### RQ3 — Nominal Cost and Robustness (Descriptive)

- Report **nominal market cost per correct published direction** (current public API rate card $\times$ measured micro-preflight input/output/reasoning token mix; never reported as `$0` despite free daily quota).
- Report **secondary-family LLM reader** results (Tier 2(b), unconditional) and **continuous real-data case studies** (Tier 2(a), contingent on Gate 1).

---

## 2. P1V5 Method Specification (Frozen Design)

### Statistical Parents and Pinned Continuity Manifests

Statistical configuration continuity with CausalArena tranche 50 is verified via pinned SHA-256 hashes (not asserted informally):
- `configs/p1v3_algorithm_manifest.yaml` — SHA-256: `4444709F243050BF14D3B48E20D253286EEBF70958BD851533F6C28AA98A7B28`
- `configs/p1_v4_causalarena_tranche50_incremental38_runner.yaml` — SHA-256: `7DBC276CEB2CB9C27B300AB38956480D651699C3733E363DDE9C27B73275FADF`

Exact statistical engines (continuous/binary data):
- **Tetrad JAR (`5A3BA56ADECE35DA8A209B39DB8B8BF29D4037FB79ED56C4B63F8D3B4C1A7051`):**
  - `Single-BOSS` (primary parent): `BOSS` + `BasisFunctionBicScore` (`penalty_discount=1.0`, `truncation_limit=3`, `num_starts=1`, `use_bes=false`, `use_data_order=true`).
  - `PC`: `FisherZ` (`alpha=0.01`, `depth=-1`, `stable_fas=true`).
  - `FGES`: `SemBicScore` (`penalty_discount=1.0`, `max_degree=-1`).
  - `Constrained-BOSS` (secondary conservative operating point): `BOSS` + `BasisFunctionBicScore` constrained by the **P1V4 3/5 majority skeleton mask** over `{Single-BOSS, Bootstrap-BOSS, PC, MMPC, FGES}`.
- **R / `bnlearn` (NOT Tetrad JAR):**
  - `MMPC`: **R 4.4.3**, `bnlearn 5.3-20260901`, `bnlearn::mmpc(d, test="zf", alpha=0.01, max.sx=NULL, undirected=TRUE)`; fail-closed on asymmetric adjacency matrix.
- **Bootstrap-BOSS (`B = 200` default; single deterministic fallback):**
  - Default **`B = 200`** resamples per independent SCM scene ($120 \text{ scenes} \rightarrow 24{,}000 \text{ fits}$), method-level vote threshold **`method_level_bootstrap_adjacency_stability = 0.80`**.
  - **Single deterministic runtime fallback (locked):** During micro-preflight on 3 synthetic 20-node scenes, project total wall-clock time at concurrency 2 for $120 \times 200$ fits. If projected total wall-clock time **exceeds 16.0 hours** (>32 worker-hours), deterministically switch to `B = 100` (keeping vote threshold `0.80`) prior to DEV and log the change; otherwise retain `B = 200`.
  - Its adjacency stability $s_{ij} \in [0, 1]$ is explicitly defined as a **shared `Bootstrap-BOSS` stability feature** applied to both parents (never mislabeled as a separate bootstrap of `Constrained-BOSS`). Its conditional direction frequency $d_{i\to j} \in [0, 1]$ (`src/fourgraph/bootstrap_boss.py`) supplies the `Bootstrap-BOSS directional frequency` baseline.

### Immutable Parent CPDAG, Publication Overlay, and Semantic Extractor

- **Immutable CPDAG:** The statistical parent CPDAG is never modified; published orientations form an **evidence-annotated publication overlay** with explicit unresolved states.
- **Compelled confirmation:** Retained from P1V4; both prevented compelled errors and withheld true compelled coverage are reported.
- **Graph scale unlocked (8–20 nodes):** Query the LLM only on skeleton edges rather than all $\binom{p}{2}$ pairs.
- **Semantic extractor:** Single prompt (`P1`), fixed snapshot `gpt-5.4-mini-2026-03-17`, `reasoning=medium` locked prior to DEV (verified within the active 2.5M free daily token quota; `$18` cash reserve preserved for Tier 2(b) secondary reader and contingencies).
- **Validation:** Mechanical Tier-1 validation only (JSON schema, pair mapping, valid sentence IDs, abstention fields). **Tier-2 regex/rule verifier removed.**

### Zero-Weight Lexicographic Scoring and Monotonic Tie-Group Greedy Consistency

- **Score tuple (zero tuned weights):** $\text{score}(e) = (\text{LLM\_tier}(e),\; s_{ij}(e))$.
- **Tie-group greedy publication:** Process candidate orientations in descending score order, evaluating **exact tie groups simultaneously**:
  - Test whether jointly adding the tie group to the already-accepted overlay edges preserves at least one valid DAG extension in the parent CPDAG's Markov equivalence class.
  - If consistent, accept the entire tie group; if inconsistent, abstain the conflicting subset within the tie group (abstaining the full group if minimal conflict resolution is non-unique among exact ties).
- **Explicit Meek distinction:** Dor–Tarsi / Meek closure is used **strictly as a feasibility/consistency check**, NEVER to propagate Meek-inferred directions into the published overlay.
- **Monotonicity & blocked coverage:** Accepted edges at higher thresholds form a prefix of lower thresholds, guaranteeing monotonic coverage and a well-defined partial AURC. Log `blocked_correct_coverage` (correct lower-score edges blocked by an earlier accepted higher-score wrong edge).

---

## 3. Micro-Preflight, Offline Feasibility Check, and DEV Protocol

### Step 3.1 — Offline SCM Density Feasibility Check (0 API, Prior to Locking Quotas)

Before freezing SCM generator parameters or Cell B quotas, run an **offline 0-API generator sweep** across candidate average degrees (e.g., 2.0, 2.5, 3.0 for 8–20 nodes) over 80 simulated scenes at 60% edge coverage. Count eligible edges per scene for `GT-i`, `GT-ii`, and `GT-iii`, and lock the single density parameter achieving **$\ge 60$ eligible scenes/edges per insertion class** across 80 TEST scenes.

### Step 3.2 — Micro-Preflight (Separate Authorization Required)

1. **Statistical timing preflight:** Run `Single-BOSS`, `Bootstrap-BOSS` (sample resamples), `PC`, `MMPC` (R/`bnlearn`), and `FGES` on **3 synthetic 20-node scenes** at the locked SCM sample size $N$ to project 120-scene wall-clock runtime and deterministically resolve the `B = 200` vs. `B = 100` (>16.0 h concurrency-2) rule.
2. **API token & rate-card preflight:** Run 5 synthetic scenes (10–20 nodes) with `gpt-5.4-mini-2026-03-17` (`reasoning=medium`) to measure exact input, output, and reasoning token ratios for scene-batched queries and pin nominal market pricing weights for RQ3.
3. **Local paraphrase preflight:** Run 20 statements on laptop RTX 4050 (6GB VRAM, 16GB RAM) with `Qwen2.5-7B-Instruct` (`Q4_K_M`, Ollama, no thinking block) to verify speed and VRAM headroom.
4. **Human audit timing pilot:** Time 20 statement blocks (including multi-sentence and conflict passages) under the 6-label relational interface.

### Step 3.3 — DEV Selection (40 Scenes, 3 Candidates, Paired 1-SE Rule)

- **DEV cohort:** 40 independent synthetic SCM scenes (8–20 nodes, continuous data, `neutral_aliases`).
- Run `P1` (`reasoning=medium`) **3 times** once on DEV; simulate 1-sample and 2-sample subsets from the same cache, restricting selection to **exactly 3 preregistered candidates**:
  1. `1-sample + verbalized 5-level tier` + `Bootstrap-BOSS` $s_{ij}$ tie-break
  2. `2-sample agreement` + `Bootstrap-BOSS` $s_{ij}$ tie-break
  3. `3-sample majority` + `Bootstrap-BOSS` $s_{ij}$ tie-break
- **Mandatory DEV diagnostics:** distinct score count and tie rate; **`Bootstrap-BOSS directional frequency` vs. `Bootstrap + LLM`** ablation on DEV to confirm Risk–Coverage gains derive from LLM semantic extraction.
- **Paired 1-SE parsimony rule:** Let $c^*$ be the lowest-AURC candidate on DEV (Cell A shared coverage). Select the fewest-sample candidate $c$ satisfying:
  $$\text{AURC}(c) - \text{AURC}(c^*) \le 1 \times \text{SE}_{\text{paired}}\!\left(\text{AURC}(c) - \text{AURC}(c^*)\right)$$
  where $\text{SE}_{\text{paired}}$ is computed via 10,000 scene-clustered paired bootstrap draws. Lock **exactly ONE configuration** for TEST.
- **Gate 1 (Internal Resource-Allocation Gate — Not Scientific Evidence):**
  - **Single numeric criterion:** On DEV Cell A, the **lower bound of the 95% scene-clustered paired bootstrap CI** of $\Delta\text{AURC} = \text{AURC}(\text{baseline}) - \text{AURC}(\text{P1V5}) > 0$ on the shared coverage interval against **both** `Bootstrap-BOSS directional frequency` and `LLM-only`.
  - *Status:* Because Gate 1 is evaluated on the same DEV cohort used to choose among 3 candidates, it is optimistic and serves **strictly as an internal investment decision** (whether to execute Tier 2(a) real-data case studies or pivot to a TMLR diagnostic/benchmark framing), never as confirmatory evidence in the paper.

---

## 4. Synthetic TEST Benchmark, Local Paraphrasing, and Human Audit Protocol

### TEST Cohort and Quotas

- **Cohort:** 80 independent SCM scenes (8–20 nodes, continuous data, `neutral_aliases` primary) $\times$ **2 primary cells = 160 scene-conditions** (paired by scene):
  - **Cell A (Clean Partial):** 60% edge coverage, 0% injected factual contradiction, spanning all 7 Axis A strata.
  - **Cell B (Controlled Error Injection):** 60% edge coverage with fixed target quota **`1 GT-i + 1 GT-ii + 1 GT-iii` per scene** (verified feasible by Step 3.1 to yield $\ge 60$ eligible scenes/edges per insertion class; any scene lacking a valid `GT-ii` geometric configuration is logged as `ineligible_for_GT_ii` and excluded only from the `GT-ii` denominator).
- **Sealed future-check TEST seed:** Generate and hash-seal **1 additional independent TEST seed** that is **never** sent over OpenAI's free data-sharing API channel. Explicitly designated as a **post-publication independent audit artifact** (not executed in this paper; preserves the `$18` cash reserve for Tier 2(b) and contingencies).
- **Prompt query isolation:** Primary TEST queries run strictly on the **statistical parent union (`Single-BOSS ∪ Constrained-BOSS`)**, never mixing `Skeleton Oracle` edges into the primary prompt. The `Skeleton Oracle` upper bound runs in a separate isolated pass.

### Local Paraphrasing, Pre-Freeze Filtering, and Diversity Reporting

- **Paraphraser:** `Qwen2.5-7B-Instruct` (`Q4_K_M`, Ollama; log GGUF SHA-256, Ollama version, prompt, and seed; release frozen public text bytes as the authoritative benchmark artifact; disclose distillation-overlap limitation).
- **Filter pipeline (pre-freeze):** (1) Mechanical checks first (exact alias preservation; required linguistic cues) $\rightarrow$ (2) optional local LLM coarse filter (`Llama-3.1-8B-Instruct Q4_K_M`, logging exact rejection/regeneration rate) $\rightarrow$ (3) report lexical/syntactic **diversity metrics** (`distinct-n`, `self-BLEU`) on the post-filter corpus.

### Two-Human Audit Protocol (Post-Filter Text Only, Zero LLM Suggestions)

- **Annotator provenance:** Two causal-inference researchers who have a high-level overview of the project, working **blind** to construction-time labels, each other's labels, and all LLM predictions/suggestions. Disclosed transparently as domain-researcher annotators aware of the general project overview (not naive external crowdworkers). Disagreements are resolved by human discussion or a third human, never an LLM.
- **Exact Flip Definition:** A unit is counted as a **flip** iff the **post-adjudication 2-human consensus label** differs from the `construction-time label`. The rate of *"at least one annotator differed from construction-time label"* is reported additionally as a conservative diagnostic.
- **Audit unit and exact 1–1 mapping to the 7 Axis A strata:**
  - The audit unit is a **statement block** (single sentence for single-sentence strata; **multi-sentence passage** for *multi-sentence* and *internal source conflict*).
  - The 7th Axis A stratum (*absent causal evidence*) emits zero relational statements and is verified mechanically (`0` relational statements present).
  - The 6 relational strata map 1-to-1 to **150 audited units** drawn strictly from final post-filter text:
    - **35 units $\times$ 3 high-risk strata:** negation/retraction, hypothesis/uncertain, association/temporal/indirect/common-cause.
    - **15 units $\times$ 3 remaining strata:** direct paraphrase/passive, multi-sentence passage, internal source conflict passage.
  - Report the exact audited fraction relative to total generated TEST statement blocks.
- **6 Directed Relational Labels:** `A_TO_B_DIRECT`, `B_TO_A_DIRECT`, `NEGATED`, `HYPOTHETICAL_UNCERTAIN`, `ASSOCIATION_OR_INDIRECT`, `CONFLICT_OR_ABSENT`.
- **Coarse screen ceiling & SINGLE locked fallback (zero open degrees of freedom):**
  - Coarse screen threshold: `<= 1/35` flips per high-risk stratum and `0/15` per remaining stratum.
  - **Ceiling:** Maximum **`K_max = 3` rounds** of (prompt revision $\rightarrow$ stratum regeneration $\rightarrow$ fresh independent audit sample); results of **all rounds** are reported transparently.
  - **Locked single fallback if any stratum still fails after round 3:** Flag that stratum as **`AUDIT_SCREEN_FAILED`**, freeze the lowest-flip round's text as-is (no manual corpus rewrite), disclose the failure prominently in Limitations, and rely on the preregistered sensitivity analysis.
- **Agreement & Screen Interpretation (Locked):**
  - Per stratum: report **raw human–human agreement %** with 95% Clopper–Pearson CI (per-stratum $\kappa$ is **not** computed due to the prevalence paradox).
  - Pooled 6×6 confusion matrix: report **unweighted Cohen's $\kappa$ AND Gwet's AC1** with an explicit oversampling disclosure (no optional reweighted $\kappa$).
  - Label preservation: report per-stratum flip count and **95% Clopper–Pearson upper bound** (explicitly noting that under a 5% true flip rate, the binomial pass probability is ~47% for `<=1/35` and ~46% for `0/15`; hence the screen only catches gross breakage and does **not** certify label purity).
  - **Evidential protection:** Preregistered sensitivity analysis recomputes RQ1 and RQ2 primary endpoints restricted to the human-verified subset and under flagged-flip sensitivity bounds. Optional blind third-rater LLM evaluations are reported strictly as separate human–LLM diagnostic $\kappa$ and never merged into gold.

---

## 5. Baselines, Secondary Metrics, and Statistical Inference

### Registered Baselines

- **Statistical-only:** `Single-BOSS`, `Bootstrap-BOSS directional frequency` (using conditional direction frequency $d_{i\to j}$ across $B$ resamples), `Constrained-BOSS` (3/5 mask), `PC`, `FGES`.
- **Text / Hybrid comparators:**
  - `LLM-only`: reads passage only, same snapshot (`gpt-5.4-mini-2026-03-17`, `reasoning=medium`).
  - `Parser/rule`: deterministic parser baseline from P1V4 ablation.
  - `Naive hybrid`: single non-abstaining operating point (plotted explicitly as a point in RQ1, never as a risk–coverage curve).
  - `LLM-as-prior`: extract directed edges from the frozen `LLM-only` cache at two fixed registered thresholds (`high-confidence` and `all-directed`, cycle-filtered in descending score order), encode them as Tetrad `Knowledge` (required/forbidden directed arcs), and execute **new constrained `BOSS` fits** (`BasisFunctionBicScore`; 160–320 CPU fits $\approx$ 7–14 CPU minutes, 0 new API calls—explicitly not a 0-CPU replay).
  - `P1V4 frozen`: evaluated on a comparable subset/policy where applicable.

### Secondary / Descriptive Metrics & Inference

- **Secondary metrics:** Precision at matched coverage, full-reference directed recall, SHD, `blocked_correct_coverage`, full-domain endpoints $(c_{\max}, r(c_{\max}))$, Axis B 3×4 cross-tabulation, nominal market cost per correct direction.
- **Inference:** **10,000 scene-clustered paired bootstrap draws** (resampling scenes with all nested statements/edges intact).

---

## 6. Three-Tier Execution Scope and Dependency-Ordered 12-Week Schedule

| Tier | Scope | Activation Rule |
|---|---|---|
| **Tier 1 (Mandatory — TMLR Core)** | Core P1V5 pipeline (8–20 nodes, single prompt `P1`, Tier-1 only, tie-group greedy feasibility check with non-propagated Meek, `B=200` default / `>16h` fallback to `B=100`, 3/5 `Constrained-BOSS` mask with R/`bnlearn` MMPC); offline density sweep; micro-preflight (BOSS timing + 5 API scenes + 20 local paraphrase + 20 human timing); DEV 40 scenes (3-sample single run, 3 candidates, paired 1-SE rule); 2-human audit (150 statement blocks, up to `K_max=3` rounds); OSF timestamp; TEST 80 scenes $\times$ 2 cells = 160 scene-conditions (statistical parent union only) + sealed future-check seed; isolated `Skeleton Oracle` pass; all baselines including constrained `BOSS` fits for `LLM-as-prior`. | Always executed |
| **Tier 2(b) (Unconditional Robustness)** | **Secondary-family LLM reader:** Evaluate 40 TEST scenes using a different-family API model funded from the `$18` cash reserve to test single-model dependence. | **Always executed** (both if Gate 1 passes AND if pivoting to a TMLR benchmark/diagnostic paper) |
| **Tier 2(a) (Contingent Real-Data Case Studies)** | Continuous real-data **case studies** (row/edge bootstrap only, **never** scene-level statistics): **Causal Chambers** (`lt_interventions_standard_v1/uniform_reference.csv`, pre-registered physical subset, human-authored mechanism text — low memorization risk) and **Sachs** (11 nodes, 17 edges, continuous protein data; `name-only` interpreted as knowledge/memorization upper bound + anonymized comparison). Discrete multi-state BNLearn networks (`Child`, `Insurance`, `Alarm`, `Sangiovese`) are explicitly excluded from Tier 2 due to `BasisFunctionBicScore` incompatibility. | Executed **only if Gate 1 passes** |
| **Tier 3 (Optional Surplus)** | Exploratory coverage sweep (30% / 90% on 40 scenes), tabular sample-size $N$ sensitivity, synthetic `anti-prior` meaningful-name branch, or discrete-score (`BdeuScore`) adapter extension. | Executed **only after Tier 1 + Tier 2 complete** with surplus time/quota |

### Dependency-Ordered 12-Week Schedule

Dependency chain for TEST: `Code complete → Offline density sweep → Generate DEV/TEST data & paraphrased text → Human Audit (Rounds 1–3) → Freeze & OSF Timestamp → Run TEST`. Heavy `B = 200` CPU bootstrap batches (~9 h at concurrency 2) are scheduled in overnight/idle machine slots.

| Weeks | Dependency Stage & Activities | Deliverable / Gate |
|---|---|---|
| **1** | Literature audit (`LLM-as-prior`, hybrid discovery); B signs off v2 protocol; record P1V4 gold provenance amendment (offline). | Signed P1V5 preregistration (`v2`) |
| **2–3** | Implement P1V5 core, tie-group greedy checker, R/`bnlearn` MMPC wrapper, `LLM-as-prior` Knowledge runner, SCM + text generator, `Qwen2.5-7B` local paraphraser, offline unit tests (`0` API). | All offline conformance tests PASS |
| **4** | Run offline SCM density sweep (`0` API) to lock density/quotas; run micro-preflight (3-scene 20-node BOSS/MMPC timing $\rightarrow$ lock `B=200` vs. `100`, 5-scene API token mix, 20-sentence local paraphrase, 20-block human timing); generate DEV + TEST corpora; run **Human Audit Round 1**; run overnight CPU bootstrap on 40 DEV scenes. | Preflight & density locked; Audit Round 1 complete |
| **5** | Run DEV 3-sample API pass, `Bootstrap-BOSS directional` vs. `Bootstrap+LLM` ablation, paired 1-SE selection $\rightarrow$ **Gate 1**; in parallel complete **Human Audit Round 2 (and Round 3 if triggered, `K_max=3`)**; run overnight CPU bootstrap on 80 TEST scenes; hash-freeze TEST & register **OSF external timestamp**. | **Gate 1** (internal investment decision); Audit finalized; TEST frozen & OSF-timestamped |
| **6–7** | Execute Tier 1 TEST (80 scenes $\times$ 2 cells on 2.5M/day free quota, isolated `Skeleton Oracle`, `LLM-only`, constrained `BOSS` fits for `LLM-as-prior`, parser/rule); keep 1 sealed seed unexposed; execute **Tier 2(b)** secondary-family API reader (40 scenes from `$18` reserve). | Frozen, hash-pinned TEST & Tier 2(b) response caches |
| **8** | One-shot TEST scoring (RQ1/RQ2 primary endpoints, Axis B 3×4 table, sensitivity analysis, cache-replay ablations); if Gate 1 passed, execute **Tier 2(a)** (Causal Chambers + Sachs case studies). | **Gate 2:** Lock final claim–evidence matrix |
| **9–11** | Draft TMLR manuscript, risk–coverage figures, two-axis tables, reproducibility bundle, incident/limitations appendix; Tier 3 only if surplus remains. | Complete manuscript draft |
| **12** | Internal review, hash/reproducibility verification, TMLR submission. | TMLR submission |

---

## 7. Limitations, Disclosures, and Authorization Gates

- **Free-quota data-sharing disclosure:** Transmitting TEST inputs over OpenAI's 2.5M/day free tier permits provider training use, creating future contamination risk. Mitigations: P1V4 sealed holdout is never sent; 1 independent TEST seed is sealed unexposed for post-publication verification; disclosed explicitly in Limitations.
- **Annotator provenance disclosure:** Both audit annotators are causal-inference researchers aware of the high-level project overview; disclosed explicitly rather than framed as naive crowdworkers.
- **Paraphrase distillation overlap:** Open-weight local paraphrasers reduce same-vendor circularity but do not eliminate shared pretraining/distillation lineage; human-authored Causal Chambers mechanism text provides a non-LLM text check.
- **Execution gates:** Each live stage (micro-preflight, DEV, TEST freeze/run, Tier 2(b), Tier 2(a), Tier 3) requires separate explicit user authorization. Drafting or signing off this v2 protocol performs **0 API calls**, **0 statistical fits**, and **0 holdout reads**.

