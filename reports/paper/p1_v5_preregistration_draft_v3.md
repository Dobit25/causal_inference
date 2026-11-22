# P1V5 Selective Causal Orientation — Preregistration Protocol (Draft v3)

Checkpoint: `P1_V5_PREREGISTRATION_PROTOCOL_DRAFT_V3`

Status: **DRAFT_V3_FOR_SIGN_OFF — NO EXECUTION, NO API CALLS, NO HOLDOUT ACCESS**

Supersedes (without overwriting):
- `reports/paper/p1_v5_preregistration_draft.md` (v1 SHA-256: `1657AB699266034B45597AD352827A12FFB9D81651963856662C72C69CAEA8FE`)
- `reports/paper/p1_v5_preregistration_draft_v2.md` (v2 SHA-256: `CEE663A3F7903E62BADA82B45FEF048337505BFD87949CC119DF1B07A8F792C0` — note: `v2` was finalized on disk at `12:37:01` with SHA-256 `CEE663A3…`, matching the file received by Reviewer B)

Target venue: **TMLR** (primary; continuous submission).

Reproducible line endings & hash verification: All Markdown, Python, YAML, and JSONL artifacts in this protocol are normalized to pure **LF (`\n`, 0 CR bytes)** without UTF-8 BOM, enforced across platforms via `.gitattributes` (`*.md text eol=lf`) and verified mechanically prior to sign-off by `scripts/verify_p1_v5_preregistration_hashes.py`.

Two-stage external registration commitment:
1. **OSF #1 (Pre-DEV):** Upon sign-off of `v3`, register the frozen protocol + signed Git tag + verified configuration/JAR SHA-256 hashes on OSF prior to DEV execution.
2. **OSF Amendment (Post-DEV, Pre-TEST):** After DEV selection and human audit complete—and strictly **before any TEST API call**—register a timestamped OSF amendment locking DEV-selected sample count $m^*$, resolved bootstrap count $B$, locked SCM density & quotas, Tier 2(b) exact model/snapshot/provider route & retention policy (`TIER_2B_MODEL_AND_SNAPSHOT`), complete audit results across all executed rounds (including any `AUDIT_SCREEN_FAILED` flags), and the frozen TEST corpus SHA-256.

Historical boundary: All P1V4 artifacts—validation look160 corrected overlay (`reports/p1_v4_validation_look160_corrected_overlay_review.md`), decisive ablation (`reports/paper/p1_v4_decisive_ablation_review.md`), CausalArena tranche 50 (`reports/paper/p1_v4_causalarena_tranche50_result_review_full250_go_no_go.md`), and the semantic stress-test (`data/manifests/p1_v4_semantic_stress_study_gold_scoring_results.json`)—are strictly development/diagnostic motivation and **not** confirmatory test evidence for P1V5. The sealed P1V4 holdout remains closed.

---

## Changelog: v2 → v3 (Summary of All Revisions)

| Item | v2 Draft | v3 Draft (Locked for Sign-Off) |
|---|---|---|
| **Hash hygiene & verification** | Reported interim hash `E6A616EB…` before final disk save (`CEE663A3…`); no mechanical verification script | Records exact v2 hash `CEE663A3…` matching B's received file; enforces pure LF via `.gitattributes` (`*.md text eol=lf`); adds `scripts/verify_p1_v5_preregistration_hashes.py` checking all pinned manifests, Tetrad JAR, v1, v2, and v3 hashes + 0 CR bytes. |
| **AURC tie expectation & accepted-edge scope** | Claimed trapezoidal integration over tie groups equaled exact random tie-breaking expectation; did not explicitly restrict sum to post-feasibility accepted edges; no explicit $r(0)$ exclusion | Replaces trapezoidal formula with the **exact discrete expected-tie formula** over **post-feasibility accepted edges only**, starting strictly at $m = 1$ (no $r(0)$ artifact). |
| **Pooled selective risk** | Used scene-mean risk (empty scenes = 0 error, equal weight for 1-edge and 10-edge scenes) | Locks **pooled selective risk** ($\text{risk}(m) = E(m)/m$ across all 80 TEST scenes) for primary endpoints, matching the discrete expectation formula; inference remains 10,000 **scene-clustered** paired bootstrap draws. Scene-mean metrics move to Appendix. |
| **Unified one-sided $\alpha=0.05$ & decision rules** | Mixed "Bonferroni-2" and "95% CI" without specifying one- vs. two-sided or partial-pass claims | Standardizes all primary and gate tests as **one-sided $\alpha = 0.05$**: Gate 1 = one-sided 95% lower bound (5th percentile $> 0$); RQ1 Primary (Bonferroni-3) = one-sided 98.33% lower bound (1.67th percentile $> 0$); RQ2 Primary (Bonferroni-2) = one-sided 97.5% lower bound (2.5th percentile $> 0$). Explicit **contrast-wise decision rule** defined. |
| **`LLM-only` parity & scoring** | Unspecified sample count and ranking field | Locked to the **same DEV-selected sample count $m^*$** as P1V5, same snapshot (`gpt-5.4-mini-2026-03-17`, `reasoning=medium`), with **5-level verbalized confidence tier** $v \in \{1..5\}$ in schema; explicit tie-group ranking rule. |
| **`LLM-as-prior` 5-point primary contrast (RQ1 #3)** | 2 operating points only, not in primary RQ1 | Expands to **5 cumulative thresholds** (~800 constrained BOSS fits $\approx$ 36 CPU min, 0 new API calls) with simultaneous tie-group cycle filtering; added as **RQ1 Contrast #3 (Bonferroni-3)** evaluated via **mean operating-point risk difference $\overline{\Delta r}$** at matched P1V5 coverage. |
| **`Bootstrap-BOSS CPDAG directional` verification** | Incorrectly speculated near-chance behavior on reversible edges | Verified directly in `src/fourgraph/causalds_scd.py:285` (`OUTPUT_CPDAG = True`) and `bootstrap_boss.py` (`_STATES = ("absent", "undirected", "A_to_B", "B_to_A")`). Renamed **`Bootstrap-BOSS CPDAG directional frequency`**, using unconditional $f_{i\to j} = s_{ij} \cdot d_{i\to j}^{\text{cond}}$; clarifies it leaves reversible edges mostly undirected (lower $c_{\max}$). |
| **DEV saturation diagnostic & RQ2 sign** | No warning for $s_{ij}=1.0$ tie saturation; sign of $\Delta\text{UDR}$ implicit | Adds DEV diagnostic warning `max_tie_group_fraction > 0.30`; locks $\Delta\text{UDR} = \text{UDR}(\text{baseline}) - \text{UDR}(\text{P1V5}) > 0$. |
| **Tipping-point sensitivity $\rho^*$** | Undefined "flagged-flip sensitivity bounds" / worst-case bound | Replaces uninformative worst-case bound with **tipping-point flip rate $\rho^*$** among unaudited statements alongside human-verified subset and audited-flip sensitivity analyses. |
| **Removal of all "optional" toggles** | Optional Llama-3.1-8B coarse filter; optional blind LLM third-rater | **Both removed.** Mechanical pre-freeze filter only (+ few-shot prompt & temp `0.4–0.5` calibrated in preflight); pure 2-human audit only (fast keyboard UI keys `1–6`, 0 LLM label suggestions). |
| **Tier 2(b), Two-Stage OSF, 13-week schedule** | Unspecified 40-scene stratification, single OSF milestone, crowded Week 5 | Locks **4 node-count strata** (`[8–10]`, `[11–13]`, `[14–16]`, `[17–20]`, 10/stratum via seed `P1V5_TIER2B_40_SEED_20261121`), runs both P1V5 & `LLM-only`, defers exact OpenRouter model/snapshot lock to **OSF Post-DEV Amendment** before TEST; decompresses schedule to **13 weeks** (Audit Round 3 + freeze + OSF Amendment in Week 6). |

---

## 1. Research Questions, Primary Endpoints, Exact Discrete Tie Formula, and Decision Rules

### Pooled Selective Risk, Coverage, and Exact Discrete Tie-Group Expectation

- **Denominators & pooled risk/coverage:** Across the 80 TEST scenes in Cell A, let $G_{\text{total}} = \sum_{s=1}^{80} G_s$ be the total number of directed edges in the ground-truth reference graphs. For any ordered list of **post-feasibility accepted** edges totaling $M_{\max}$ published edges across the 80 scenes, let $m \in \{1, \dots, M_{\max}\}$ index the accepted edge count:
  - Pooled coverage at rank $m$: $c(m) = \frac{m}{G_{\text{total}}}$.
  - Pooled selective risk at rank $m$: $\text{risk}(m) = \frac{E(m)}{m}$, where $E(m)$ is cumulative directed errors (wrong direction or off-skeleton false adjacency).
  - *Note:* Scene-mean coverage and non-empty scene-mean precision are reported in Secondary/Appendix tables only; primary inference uses pooled selective risk to match the discrete ratio expectation below, with all confidence intervals and standard errors estimated via **10,000 scene-clustered paired bootstrap draws** (resampling scenes with all nested edges/statements intact).
- **Exact discrete expected-tie formula (applied strictly to post-feasibility ACCEPTED edges; no $r(0)$ term):**
  - Partition a method's **post-feasibility accepted edges** (edges rejected by global consistency checking never enter this sequence) into ordered tie groups $t = 1, \dots, T$ in descending score order. Let group $t$ contain $n_t \ge 1$ accepted edges of which $k_t$ are errors, and let $P_{t-1} = \sum_{u < t} n_u$ and $E_{t-1} = \sum_{u < t} k_u$ be the accepted and error counts strictly preceding group $t$.
  - Because every uniform random permutation within tie group $t$ places an error at offset $j \in \{1, \dots, n_t\}$ with equal marginal probability $k_t / n_t$, by linearity of expectation over the fixed prefix $(P_{t-1}, E_{t-1})$, the exact expected pooled risk at accepted count $m = P_{t-1} + j$ is:
    $$\mathbb{E}\!\left[\text{risk}(P_{t-1} + j)\right] = \frac{E_{t-1} + j \cdot (k_t / n_t)}{P_{t-1} + j}, \quad j \in \{1, \dots, n_t\}$$
  - Integration starts strictly at $m = 1$ (no $r(0)$ boundary term). For any two curve-producing methods $(m_1, m_2)$, let $M_{\text{shared}} = \min(M_{\max}^{(m_1)}, M_{\max}^{(m_2)})$ be the shared accepted-edge domain. The **normalized partial AURC** over $[1, M_{\text{shared}}]$ is:
    $$\text{pAURC}_{\text{norm}}(m_i; M_{\text{shared}}) = \frac{1}{M_{\text{shared}}} \sum_{m=1}^{M_{\text{shared}}} \mathbb{E}\!\left[\text{risk}_{m_i}(m)\right]$$
  - Full-domain endpoints $(M_{\max}/G_{\text{total}}, \text{risk}(M_{\max}))$ are always reported alongside $\text{pAURC}_{\text{norm}}$.

### Unified One-Sided $\alpha = 0.05$ Statistical Convention

All directional hypothesis tests in this protocol are **one-sided at family-wise $\alpha = 0.05$**:
- **Gate 1 (DEV internal investment gate):** one-sided 95% lower bound (5th percentile of 10,000 scene-clustered paired bootstrap draws $> 0$).
- **RQ1 Primary (Bonferroni-3):** per-contrast $\alpha_1 = 0.05 / 3 \approx 0.0167$, i.e., **one-sided 98.33% lower bound** (1.67th bootstrap percentile $> 0$).
- **RQ2 Primary (Bonferroni-2):** per-contrast $\alpha_2 = 0.05 / 2 = 0.025$, i.e., **one-sided 97.5% lower bound** (2.5th bootstrap percentile $> 0$).

### RQ1 — Single Primary Endpoint & Contrast-Wise Decision Rule (Cell A)

On Cell A (clean partial text, 80 TEST scenes), RQ1 tests **exactly three registered contrasts** under Bonferroni-3:
1. **Contrast 1 (`P1V5` vs. `Bootstrap-BOSS CPDAG directional frequency`):**
   $\Delta\text{pAURC}_1 = \text{pAURC}_{\text{norm}}(\text{Boot-CPDAG}; M_{\text{shared},1}) - \text{pAURC}_{\text{norm}}(\text{P1V5}; M_{\text{shared},1}) > 0$.
2. **Contrast 2 (`P1V5` vs. `LLM-only`):**
   $\Delta\text{pAURC}_2 = \text{pAURC}_{\text{norm}}(\text{LLM-only}; M_{\text{shared},2}) - \text{pAURC}_{\text{norm}}(\text{P1V5}; M_{\text{shared},2}) > 0$.
3. **Contrast 3 (`P1V5` vs. `LLM-as-prior`, 5-threshold operating-point risk difference):**
   Because each `LLM-as-prior` threshold invokes a separate constrained BOSS fit yielding non-nested graphs, pAURC does not apply. Instead, for each of the 5 registered thresholds $q \in \{1, \dots, 5\}$ yielding pooled coverage $c_q^{\text{prior}}$ and pooled risk $r_q^{\text{prior}}$ with $c_q^{\text{prior}} \le c_{\max}^{\text{P1V5}}$, match P1V5 at $m_q = \max(1, \text{round}(c_q^{\text{prior}} G_{\text{total}}))$ and define $\Delta r_q = r_q^{\text{prior}} - \mathbb{E}[\text{risk}_{\text{P1V5}}(m_q)]$. Test the mean matched risk difference:
   $$\overline{\Delta r} = \frac{1}{Q_{\text{matched}}} \sum_{q:\; c_q^{\text{prior}} \le c_{\max}^{\text{P1V5}}} \Delta r_q > 0$$
   (Any prior threshold whose coverage exceeds $c_{\max}^{\text{P1V5}}$ is excluded from $\overline{\Delta r}$ and reported separately beside P1V5's full-domain endpoint).

- **Contrast-wise decision rule (RQ1):**
  - If **all 3** contrasts exceed 0 at their one-sided 98.33% lower bound $\rightarrow$ claim P1V5 improves selective risk over all three primary comparators on Cell A.
  - If a **strict subset** passes $\rightarrow$ claim improvement **strictly over the passing comparator(s)** and explicitly report non-superiority/inconclusiveness on the non-passing comparator(s).
  - If **zero** contrasts pass $\rightarrow$ report a null/negative primary RQ1 outcome.
- **Compelled vs. Reversible Stratification & Verified CPDAG Behavior:**
  - Direct inspection of `src/fourgraph/causalds_scd.py:285` (`OUTPUT_CPDAG = True`) and `src/fourgraph/bootstrap_boss.py` (`_STATES = ("absent", "undirected", "A_to_B", "B_to_A")`) confirms that `Bootstrap-BOSS` aggregates **CPDAGs**, not individual DAGs. On truly reversible edges, most bootstrap resamples are `undirected`, yielding $f_{i\to j} \approx 0$ (abstained or ranked last, lower $c_{\max}$).
  - Consequently, Contrast 1 evaluates the statistically orientable shared domain; P1V5's advantage beyond $c_{\max}^{\text{Boot-CPDAG}}$ in the **reversible** regime is evaluated via Contrasts 2 and 3 (`LLM-only`, `LLM-as-prior`), the single-point `Naive hybrid` comparator, explicit Compelled vs. Reversible stratified tables, and $\Delta c_{\max}$.

### RQ2 — Two-Axis Error Protection & Primary Endpoint (Bonferroni-2)

Aggregate summaries such as *"abstention protects x% of errors"* are **explicitly forbidden**.

- **Axis A — NLP Contribution (RQ2 Primary Endpoint on Cell A + non-supported strata):**
  - Define the directed improvement sign explicitly as:
    $$\Delta\text{UDR} = \text{UDR}(\text{baseline}) - \text{UDR}(\text{P1V5})$$
    (where $\text{UDR}$ is the pooled unsupported-direction rate across the 5 non-supported linguistic strata: *negation/retraction, hypothesis/uncertain, association/temporal/indirect/common-cause, internal source conflict, absent evidence*; positive $\Delta\text{UDR} > 0$ favors P1V5).
  - **RQ2 Primary Endpoint (Bonferroni-2, one-sided 97.5% CI lower bound $> 0$):** $\Delta\text{UDR}$ evaluated **at matched supported-group coverage** (the lower comparator's supported-group coverage using tie-group thresholding) for exactly two contrasts:
    1. `P1V5 vs. LLM-only`
    2. `P1V5 vs. Parser/rule`
  - Uses the exact same contrast-wise decision rule as RQ1 (`Naive hybrid` never abstains and stays in RQ1 only).
  - Secondary descriptive breakdown: report precision, abstention, supported recall, and UDR separately across all 7 Axis A strata (*direct paraphrase/passive, multi-sentence, negation/retraction, hypothesis/uncertain, association/indirect, internal conflict, absent*).
- **Axis B — Graph–Text Interaction under Injected Factual Errors (Cell B; Descriptive Only):**
  - Separate **Insertion Class** (ground-truth CPDAG, governing Cell B quotas) from **Outcome Class** (estimated parent CPDAG, governing runtime safeguards) in a **3 × 4 cross-tabulation**:
    - *Insertion rows:* `GT-i` (contradicts ground-truth compelled edge), `GT-ii` (reverses ground-truth reversible edge incompatible with covered true neighbor orientations), `GT-iii` (reverses ground-truth reversible edge Markov-compatible with full ground-truth CPDAG).
    - *Outcome columns:* `Est-compelled` (**the only architectural by-design confirmation safeguard**), `Est-reversible-conflict` (**empirically measured rate**, dependent on score order and neighbor text coverage), `Est-reversible-compatible` (unidentifiable error floor), `Not-queried` (missed by statistical skeleton).
  - Sparse cells (e.g., `Est-reversible-conflict` or `Not-queried` with ~5–15 edges) are explicitly reported descriptively without population claims.

### RQ3 — Nominal Cost and Robustness (Descriptive)

- Report **nominal market cost per correct published direction** (current public API rate card $\times$ preflight input/output/reasoning token mix; never reported as `$0` despite free daily quota).
- Report **Tier 2(b) secondary-family reader** results (unconditional) and **Tier 2(a) continuous real-data case studies** (contingent on Gate 1).

---

## 2. P1V5 Method & Comparator Specifications (Frozen Design)

### Pinned Continuity Manifests and Statistical Engines

Continuity with CausalArena tranche 50 is verified via SHA-256 hashes (checked by `scripts/verify_p1_v5_preregistration_hashes.py`):
- `configs/p1v3_algorithm_manifest.yaml` — `4444709F243050BF14D3B48E20D253286EEBF70958BD851533F6C28AA98A7B28`
- `configs/p1_v4_causalarena_tranche50_incremental38_runner.yaml` — `7DBC276CEB2CB9C27B300AB38956480D651699C3733E363DDE9C27B73275FADF`
- `data/raw/t05/py-tetrad/pytetrad/resources/tetrad-current.jar` — `5A3BA56ADECE35DA8A209B39DB8B8BF29D4037FB79ED56C4B63F8D3B4C1A7051`

Statistical engines (continuous/binary data):
- **Tetrad JAR:** `Single-BOSS` (`BOSS` + `BasisFunctionBicScore`, `penalty_discount=1.0`, `truncation_limit=3`, `num_starts=1`, `use_bes=false`, `use_data_order=true`, `OUTPUT_CPDAG=true`); `PC` (`FisherZ`, `alpha=0.01`, `depth=-1`, `stable_fas=true`); `FGES` (`SemBicScore`, `penalty_discount=1.0`, `max_degree=-1`); `Constrained-BOSS` (`BOSS` + `BasisFunctionBicScore` restricted to the P1V4 3/5 majority skeleton mask over `{Single-BOSS, Bootstrap-BOSS, PC, MMPC, FGES}`).
- **R / `bnlearn` (NOT Tetrad JAR):** `MMPC` via **R 4.4.3**, `bnlearn 5.3-20260901`, `bnlearn::mmpc(d, test="zf", alpha=0.01, max.sx=NULL, undirected=TRUE)`; fail-closed on asymmetric output.
- **`Bootstrap-BOSS` (`B = 200` default; deterministic wall-clock fallback):**
  - Default **`B = 200`** resamples per independent SCM scene ($120 \text{ scenes} \rightarrow 24{,}000 \text{ fits}$), vote threshold **`method_level_bootstrap_adjacency_stability = 0.80`**.
  - **Deterministic fallback:** During preflight on 3 synthetic 20-node scenes, project total 120-scene runtime at concurrency 2. If projected wall-clock time **exceeds 16.0 hours** (>32 worker-hours), deterministically switch to `B = 100` (retaining `0.80` threshold) prior to DEV; otherwise retain `B = 200`.
  - Adjacency stability $s_{ij} \in [0,1]$ is a **shared `Bootstrap-BOSS` stability feature** applied to both `Single-BOSS` and `Constrained-BOSS` (not a separate bootstrap of `Constrained-BOSS`).
- **`Bootstrap-BOSS CPDAG directional frequency` baseline:**
  - Uses unconditional CPDAG orientation frequency $f_{i\to j} = c_{i\to j}/B = s_{ij} \cdot d_{i\to j}^{\text{cond}}$ (`src/fourgraph/bootstrap_boss.py`).
  - For every edge in the parent skeleton, orients toward $\arg\max(f_{i\to j}, f_{j\to i})$ if $f_{i\to j} \ne f_{j\to i}$ (abstains if equal), ranks candidates by $\max(f_{i\to j}, f_{j\to i})$, and filters through the identical simultaneous tie-group global consistency checker.

### P1V5 Selective Orientation, Lexicographic Scoring, and Comparators

- **Immutable CPDAG + Publication Overlay:** Parent CPDAG stays immutable; compelled confirmation retained; queries restricted to skeleton edges across **8–20 nodes**.
- **`P1` Semantic Extractor:** Snapshot `gpt-5.4-mini-2026-03-17`, `reasoning=medium` (within active 2.5M/day free token quota; `$18` cash reserve held for Tier 2(b) and contingencies). Mechanical Tier-1 validation only; **Tier-2 regex/rule verifier removed**.
- **Zero-weight lexicographic score & tie-group greedy consistency:**
  - $\text{score}(e) = (\text{LLM\_tier}(e),\; s_{ij}(e))$.
  - Process tie groups in descending score order simultaneously: accept the full tie group if joint addition preserves a valid DAG extension in the parent CPDAG's Markov equivalence class; otherwise abstain the conflicting subset (or full group if minimal conflict resolution among exact ties is non-unique).
  - **Explicit Meek distinction:** Dor–Tarsi / Meek closure is executed **strictly as a feasibility check**, NEVER to propagate Meek-inferred edges into the published overlay.
  - Exact discrete expected-tie scoring (Section 1) operates strictly on **post-feasibility accepted edges**. Log `blocked_correct_coverage`.
- **`LLM-only` specification (parity with P1V5):**
  - Runs on passage text alone using the **exact same DEV-locked sample count $m^*$**, snapshot (`gpt-5.4-mini-2026-03-17`), and `reasoning=medium`.
  - Schema includes the **5-level verbalized confidence tier** $v \in \{1..5\}$ per predicted directed edge.
  - Ranking key: $v$ (if $m^* = 1$) or lexicographic `(agreement/majority tier, mean verbalized tier across agreeing samples)` (if $m^* \in \{2, 3\}$), evaluated with the same cycle-free tie-group feasibility check and exact discrete tie expectation.
- **`LLM-as-prior` specification (5 cumulative thresholds):**
  - Extract directed edges from the frozen `LLM-only` cache at 5 cumulative confidence levels:
    - If $m^* = 1$: $v \ge 5,\; v \ge 4,\; v \ge 3,\; v \ge 2,\; v \ge 1$.
    - If $m^* \in \{2, 3\}$: `(unanimous & mean_v >= 4.5)`, `(unanimous)`, `(majority & mean_v >= 4.0)`, `(majority & mean_v >= 2.5)`, `(all-directed)`.
  - Enforce acyclicity via the same **simultaneous tie-group consistency rule** as P1V5, pass edges as Tetrad `Knowledge` (`setRequired(u, v)` and `setForbidden(v, u)`), and execute **new constrained `BOSS` fits** (`BasisFunctionBicScore`; ~800 CPU fits $\approx$ 36 CPU min, 0 new API calls—explicitly not a 0-CPU replay).
- **Remaining comparators:** `Single-BOSS`, `Constrained-BOSS` (3/5 mask), `PC`, `FGES`, `Parser/rule`, `Naive hybrid` (single non-abstaining operating point in RQ1), `P1V4 frozen` (comparable subset/policy).

---

## 3. Offline Feasibility Check, Micro-Preflight, and DEV Protocol

### Step 3.1 — Offline SCM Density Feasibility Check & Node Strata (0 API)

Before locking Cell B quotas or generating DEV/TEST corpora, run a **0-API generator sweep** across candidate average degrees (e.g., 2.0, 2.5, 3.0) over 80 simulated scenes (8–20 nodes, 4 equal node-count strata of 20 scenes each: `[8–10]`, `[11–13]`, `[14–16]`, `[17–20]`) at 60% text coverage. Lock the single density parameter achieving **$\ge 60$ eligible scenes** (i.e., $\ge 60$ injected edges under `1 GT-i + 1 GT-ii + 1 GT-iii` per scene) for every insertion class. Disclose this density calibration in Limitations.

### Step 3.2 — Micro-Preflight (Separate Authorization Required)

1. **Statistical timing preflight:** Run `Single-BOSS`, `Bootstrap-BOSS` (sample resamples), `PC`, `MMPC` (R/`bnlearn`), and `FGES` on **3 synthetic 20-node scenes** at locked sample size $N$ to resolve the `B = 200` vs. `B = 100` (>16.0 h concurrency-2) rule.
2. **API token & rate-card preflight:** Run 5 synthetic scenes (10–20 nodes) with `gpt-5.4-mini-2026-03-17` (`reasoning=medium`) to measure input/output/reasoning token mixes and pin public pricing weights for RQ3.
3. **Secondary reader preflight:** Run 3–5 representative scenes on the candidate Tier 2(b) OpenRouter model/snapshot to verify structured JSON conformance and exact spend fit within the `$18` reserve before locking in the OSF Post-DEV Amendment.
4. **Local paraphrase calibration:** Run 20 statements on laptop RTX 4050 (6GB VRAM, 16GB RAM) with `Qwen2.5-7B-Instruct` (`Q4_K_M`, Ollama, no thinking block) to verify throughput/VRAM and finalize few-shot paraphrase prompt + temperature (`0.4–0.5`).
5. **Human audit timing pilot:** Time 20 statement blocks under the keyboard-shortcut 6-label audit interface.

### Step 3.3 — DEV Selection (40 Scenes, 3 Candidates, Paired 1-SE Rule)

- **DEV cohort:** 40 independent synthetic SCM scenes (10 per node stratum, continuous data, `neutral_aliases`).
- Run `P1` (`reasoning=medium`) **3 times** once on DEV; simulate 1-sample and 2-sample subsets from cache, restricting selection to **3 preregistered candidates**:
  1. `1-sample + verbalized 5-level tier` + `Bootstrap-BOSS` $s_{ij}$ tie-break
  2. `2-sample agreement` + `Bootstrap-BOSS` $s_{ij}$ tie-break
  3. `3-sample majority` + `Bootstrap-BOSS` $s_{ij}$ tie-break
- **Mandatory DEV diagnostics:**
  - Distinct score values, residual tie rate, and **`s_ij = 1.0` saturation check (`max_tie_group_fraction` warning threshold `> 0.30`)**.
  - **`Bootstrap-BOSS CPDAG directional` vs. `Bootstrap + LLM`** ablation on DEV.
- **Paired 1-SE rule (one-sided / paired SE):** Select the fewest-sample candidate $c$ satisfying $\text{pAURC}_{\text{norm}}(c) - \text{pAURC}_{\text{norm}}(c^*) \le 1 \times \text{SE}_{\text{paired}}(\text{pAURC}_{\text{norm}}(c) - \text{pAURC}_{\text{norm}}(c^*))$. Lock **exactly ONE $m^*$** for TEST (and apply the same $m^*$ to `LLM-only`).
- **Gate 1 (Internal Resource-Allocation Gate — Not Scientific Evidence):**
  - Criterion: on DEV Cell A shared domains, **one-sided 95% scene-clustered paired bootstrap lower bound $> 0$** (5th percentile $> 0$) for $\Delta\text{pAURC}$ against **both** `Bootstrap-BOSS CPDAG directional` and `LLM-only`.
  - Status: purely an internal investment gate (governs Tier 2(a) activation), never scientific evidence.

---

## 4. Synthetic TEST Benchmark, Mechanical Pre-Filter, Pure 2-Human Audit, and Tipping-Point Sensitivity

### TEST Cohort, Quotas, and Isolation

- **Cohort:** 80 independent SCM scenes (20 per node stratum, continuous data, `neutral_aliases` primary) $\times$ **2 paired cells = 160 scene-conditions**:
  - **Cell A (Clean Partial):** 60% edge coverage, 0% factual contradiction, all 7 Axis A strata.
  - **Cell B (Controlled Error Injection):** 60% edge coverage, target quota **`1 GT-i + 1 GT-ii + 1 GT-iii` per scene** ($\ge 60$ eligible scenes per insertion class verified by Step 3.1; scenes lacking a valid `GT-ii` geometry logged as `ineligible_for_GT_ii` and excluded only from the `GT-ii` denominator).
- **Sealed post-publication TEST seed:** 1 additional independent TEST seed hash-sealed and **never** transmitted via OpenAI's free data-sharing tier; designated strictly as a post-publication external audit artifact.
- **Prompt query isolation:** Primary TEST queries run strictly on the **statistical parent union (`Single-BOSS ∪ Constrained-BOSS`)**; `Skeleton Oracle` executes as a separate isolated pass.

### Local Paraphrasing & Strict Mechanical Pre-Freeze Filter (Zero LLM Filter)

- **Paraphraser:** `Qwen2.5-7B-Instruct` (`Q4_K_M`, Ollama; few-shot prompt + temperature `0.4–0.5` finalized on 20 preflight statements; record GGUF SHA-256, Ollama version, prompt, seed; release frozen public text bytes; disclose distillation-overlap limitation).
- **Pre-freeze filter (100% mechanical; NO `Llama-3.1-8B` LLM filter):** Verify exact preservation of canonical variable aliases, required negation/hypothesis/association linguistic cue markers, and absence of stray boilerplate/formatting failures; log exact mechanical rejection/regeneration rate. Compute and report **`distinct-n` and `self-BLEU`** lexical/syntactic diversity metrics on the post-filter corpus.

### Pure Two-Human Audit Protocol (Zero LLM Suggestions or Third-Rater LLM)

- **Annotator provenance & UI:** Two causal-inference researchers with a high-level overview of the project, working **blind** to construction-time labels, each other's labels, and all LLM predictions. Supported by a fast keyboard-only annotation script (highlights pair A/B, single-key labels `1–6`, auto-advance; zero LLM label hints). Pre-schedule annotator availability upfront for up to `K_max = 3` rounds. Disagreements resolved by human discussion or a third human, never an LLM.
- **Exact Flip Definition:** A unit is a **flip** iff the **post-adjudication 2-human consensus label** differs from `construction-time label` (also report *"at least one annotator differed"* as a conservative diagnostic).
- **Audit unit & exact 1–1 mapping to 7 Axis A strata:**
  - Audit unit = **statement block** (single sentence for single-sentence strata; **multi-sentence passage** for *multi-sentence* and *internal source conflict*).
  - The 7th Axis A stratum (*absent*) emits 0 relational statements and is verified mechanically.
  - The 6 relational strata map 1-to-1 to **150 audited blocks** from post-filter text: **35 blocks $\times$ 3 high-risk strata** (*negation/retraction*, *hypothesis/uncertain*, *association/indirect*) + **15 blocks $\times$ 3 remaining strata** (*direct paraphrase/passive*, *multi-sentence*, *internal source conflict*). Report exact audited fraction of total TEST blocks.
- **6 Directed Relational Labels:** `A_TO_B_DIRECT`, `B_TO_A_DIRECT`, `NEGATED`, `HYPOTHETICAL_UNCERTAIN`, `ASSOCIATION_OR_INDIRECT`, `CONFLICT_OR_ABSENT`.
- **Coarse screen (`K_max = 3` rounds) & SINGLE locked fallback:**
  - Thresholds: `<= 1/35` flips per high-risk stratum and `0/15` per remaining stratum. Maximum `K_max = 3` rounds; report all rounds transparently.
  - **Locked fallback after Round 3 failure:** Flag failing stratum as **`AUDIT_SCREEN_FAILED`**, freeze the lowest-flip round's text unchanged (no manual rewrite), disclose prominently in Limitations, and rely on sensitivity analysis.
- **Agreement & Screen Interpretation:**
  - Per stratum: **raw human–human agreement %** + 95% Clopper–Pearson CI (no per-stratum $\kappa$).
  - Pooled 6×6 confusion matrix: **unweighted Cohen's $\kappa$ AND Gwet's AC1** with oversampling disclosure.
  - Coarse screen disclosure: explicitly state `<=1/35` and `0/15` have ~47% / ~46% pass probability under a 5% true flip rate; report per-stratum **95% Clopper–Pearson upper bounds**.

### Preregistered 3-Part Sensitivity Analysis (Tipping-Point Bound)

1. **Human-verified subset:** Recompute RQ1 & RQ2 primary endpoints on the 150 audited blocks using post-adjudication human consensus labels.
2. **Audited-flip correction & exclusion:** Recompute on audited scenes with flipped blocks (a) corrected to consensus and (b) excluded.
3. **Tipping-point flip rate $\rho^*$:** Compute the minimum flip rate $\rho^*$ among non-audited statements (worst-case adversarial flip assignment favoring baselines) required to push each passing contrast's one-sided Bonferroni CI lower bound to `0`, and compare $\rho^*$ directly against the observed audit flip rates and their 95% Clopper–Pearson intervals.

---

## 5. Tier 2(b) Unconditional Secondary-Family Reader Specification

Tier 2(b) executes unconditionally (whether Gate 1 passes or pivots to a benchmark paper):
- **Stratified 40-scene TEST subset (deterministic):** Partition the 80 TEST scenes into the 4 node strata (`[8–10]`, `[11–13]`, `[14–16]`, `[17–20]`, 20 scenes each), deterministically shuffle each stratum using SHA-256 seed `P1V5_TIER2B_40_SEED_20261121`, and select the first 10 scenes per stratum (40 scenes total).
- **Evaluated conditions:** Run **both `P1V5` and `LLM-only`** at DEV-locked $m^*$ across both cells (`40 scenes × 2 cells × m*` per method), gated on the Step 3.2 preflight cost verification fitting within the `$18` cash reserve.
- **Model, snapshot & provider lock slot:**
  - `TIER_2B_MODEL_AND_SNAPSHOT = [PENDING_LOCK_IN_OSF_POST_DEV_AMENDMENT]`
  - Locked eligibility constraints: (1) non-OpenAI model family, (2) mini/flash cost tier comparable to `gpt-5.4-mini`, (3) pinned exact snapshot ID and single pinned upstream provider route (if routed via OpenRouter or direct API), (4) structured JSON output conformance, (5) documented provider data-retention policy, and (6) preflight-verified budget within `$18` reserve. Locked explicitly in the **OSF Post-DEV Amendment prior to any TEST call**.

---

## 6. Three-Tier Scope and Decompressed 13-Week Schedule

| Tier | Scope | Activation Rule |
|---|---|---|
| **Tier 1 (Mandatory — TMLR Core)** | Core P1V5 (`Single-BOSS` + 3/5 `Constrained-BOSS` with R/`bnlearn` MMPC, `B=200` default / `>16h` fallback `B=100`, shared $s_{ij}$, `P1` only, Tier-1 only, tie-group greedy feasibility check with non-propagated Meek, exact discrete tie expectation on accepted edges); offline density sweep; micro-preflight; DEV 40 scenes; pure 2-human audit (150 blocks, `K_max=3`); Two-stage OSF registration; TEST 80 scenes $\times$ 2 cells (statistical parent union only) + sealed post-pub seed; isolated `Skeleton Oracle`; `Bootstrap-BOSS CPDAG directional`, `LLM-only` (matched $m^*$), 5-threshold `LLM-as-prior`, `PC`, `FGES`, `Parser/rule`, `Naive hybrid`, cache-replay ablations. | Always executed |
| **Tier 2(b) (Unconditional Robustness)** | Secondary-family LLM reader on deterministic stratified 40 TEST scenes (running both `P1V5` and `LLM-only` at $m^*$ from `$18` reserve). | **Always executed** |
| **Tier 2(a) (Contingent Case Studies)** | Continuous real-data **case studies** (row/edge bootstrap only, never scene-level statistics): **Causal Chambers** (`lt_interventions_standard_v1/uniform_reference.csv`, pre-registered physical subset, human-authored mechanism text) and **Sachs** (11 nodes, 17 edges, continuous protein data; `name-only` interpreted as memorization upper bound + anonymized check). Discrete multi-state BNLearn networks excluded. | Executed **only if Gate 1 passes** |
| **Tier 3 (Optional Surplus)** | Exploratory coverage sweep (30% / 90% on 40 scenes), tabular $N$ sweep, synthetic `anti-prior` meaningful names, or discrete `BdeuScore` extension. | Executed **only after Tier 1 + Tier 2 complete** |

### Decompressed 13-Week Dependency-Ordered Schedule

Chain: `Code complete → Offline density sweep → Generate DEV/TEST corpora & paraphrase → Human Audit Rounds 1–3 → OSF Post-DEV Amendment & TEST Freeze → Run TEST`. Overnight/idle slots absorb `B = 200` CPU bootstrap batches (~9 h at concurrency 2 for 80 TEST scenes).

| Weeks | Stage & Activities | Gate / Deliverable |
|---|---|---|
| **1** | Literature audit (`LLM-as-prior`, hybrid discovery); B signs off **v3** (verified via hash script); register **OSF #1 (Pre-DEV)**; record P1V4 gold provenance amendment (offline). | Signed `v3` + OSF #1 timestamp |
| **2–3** | Implement P1V5 core, exact discrete tie scorer, tie-group greedy checker, R/`bnlearn` MMPC wrapper, `LLM-as-prior` Knowledge runner, SCM + text generator, `Qwen2.5-7B` local paraphraser, mechanical filter, keyboard audit UI, offline unit tests (`0` API). | All offline conformance tests PASS |
| **4** | Run offline SCM density sweep (`0` API); run micro-preflight (3-scene 20-node BOSS/MMPC timing $\rightarrow$ lock `B`, 5-scene API token mix, Tier 2(b) cost preflight, 20-sentence local paraphrase + temp/few-shot calibration, 20-block human timing); generate DEV + TEST corpora; run **Human Audit Round 1**; overnight DEV CPU bootstrap. | Preflight & density locked; Audit Round 1 complete |
| **5** | Run DEV 3-sample API pass, `s_ij=1.0` tie check, `Boot-CPDAG` vs. `Bootstrap+LLM`, paired 1-SE $\rightarrow$ **Gate 1**; run **Human Audit Round 2** (if triggered); run TEST CPU bootstrap Batch 1 (40 scenes overnight). | **Gate 1** (internal investment decision); Audit Round 2 complete |
| **6** | Complete **Human Audit Round 3** (if triggered, `K_max=3`); run TEST CPU bootstrap Batch 2 (40 scenes overnight); freeze & SHA-256 hash TEST + lock Tier 2(b) model/route in **OSF Amendment (Post-DEV, Pre-TEST)**. | Audit finalized; TEST frozen; **OSF Amendment** registered |
| **7–8** | Execute Tier 1 TEST (80 scenes $\times$ 2 cells on 2.5M/day free quota, isolated `Skeleton Oracle`, `LLM-only` matched $m^*$, constrained `BOSS` fits for `LLM-as-prior`, `Parser/rule`); keep 1 sealed seed unexposed; execute **Tier 2(b)** (40 scenes from `$18` reserve). | Frozen, hash-pinned TEST & Tier 2(b) caches |
| **9** | One-shot TEST scoring (RQ1 Bonferroni-3, RQ2 Bonferroni-2, Axis B 3×4 table, tipping-point $\rho^*$ sensitivity, cache-replay ablations); if Gate 1 passed, execute **Tier 2(a)** (Causal Chambers + Sachs case studies). | **Gate 2:** Lock claim–evidence matrix |
| **10–12** | Draft TMLR manuscript, figures, two-axis & 3×4 tables, reproducibility bundle, incident/limitations appendix; Tier 3 only if surplus remains. | Complete manuscript draft |
| **13** | Internal audit, verify hashes via script, submit to TMLR. | TMLR submission |

---

## 7. Limitations, Disclosures, and Authorization Gates

- **SCM density calibration disclosure:** Average graph degree is selected offline on 80 simulated scenes to ensure sufficient eligible cases for Axis B insertion quotas (`GT-i/ii/iii`); disclosed explicitly in Limitations.
- **Data-sharing & provider retention disclosure:** Transmitting TEST inputs over OpenAI's 2.5M/day free tier permits provider training use; Tier 2(b) provider data-retention terms are documented in the OSF Post-DEV Amendment. Mitigations: P1V4 sealed holdout stays untouched; 1 sealed TEST seed remains unexposed for post-publication verification.
- **Annotator provenance & coarse screen limits:** Both audit annotators are causal-inference researchers aware of the general project overview; the audit pass rule (`<=1/35`, `0/15`) is a coarse screen (~46–47% pass probability at 5% true flip rate), so evidential protection rests on the tipping-point $\rho^*$ sensitivity analysis.
- **Paraphrase distillation overlap:** Open-weight local paraphrasers do not eliminate shared pretraining/distillation lineage; Causal Chambers human-authored mechanism text provides the clean non-LLM check.
- **Strict execution gates:** Every live phase requires separate explicit user authorization. Drafting or signing `v3` executes **0 API calls**, **0 statistical fits**, and **0 holdout reads**.

