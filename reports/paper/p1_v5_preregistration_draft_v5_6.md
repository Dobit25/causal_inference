# P1V5 Selective Causal Orientation — Preregistration Protocol (Draft v5.6)

Checkpoint: `P1_V5_PREREGISTRATION_PROTOCOL_DRAFT_V5_6`

Status: **DRAFT_V5_6_FOR_SIGN_OFF — NO EXECUTION, NO API CALLS, NO HOLDOUT ACCESS**

Supersedes (without overwriting):
- `reports/paper/p1_v5_preregistration_draft.md` (v1 SHA-256: `1657AB699266034B45597AD352827A12FFB9D81651963856662C72C69CAEA8FE`)
- `reports/paper/p1_v5_preregistration_draft_v2.md` (v2 SHA-256: `CEE663A3F7903E62BADA82B45FEF048337505BFD87949CC119DF1B07A8F792C0`)
- `reports/paper/p1_v5_preregistration_draft_v3.md` (v3 SHA-256: `1D467B45CF629ABE714AB3031115DD0883097DC3322D5E24EF7E95E3D9F4814D`)
- `reports/paper/p1_v5_preregistration_draft_v4.md` (v4 SHA-256: `D1A6AA3A52A8C8A891BF7C8A32FAEFFF565A388ABBFEE3FD8AF00CF8EB061CC3` — note: IDE save at `16:31:52` appended 1 extra trailing `\n` byte over the `16:31:29` hash `30B4A6F5…`)
- `reports/paper/p1_v5_preregistration_draft_v5.md` (v5 SHA-256: `A710BB4F7F6907E8C7E080214AFB1E55665AB809007E7B7AB2D15416C014413E`)

This draft supersedes reviewed v5.5 (manifest CFD851382B047CAACA0022E2FAF58B2DEC054D78138D33D5B729681437FA0CD5). Historical lineage: v5.5 supersedes the archived v5.4 package (manifest FE6275B91C15247C428415A39DC1BCA3C28E5D96BC96DD805F6154B0698F181C), which superseded the reviewed v5.3 package (historical manifest SHA-256 C6E5A51AC4FC812DEC542E66B6BF7F2CE1845B0F0EF4CC4FD4A9A884645FC251). P1V4 frozen is historical context only: no cross-size TEST comparator.

Registration checklist: signed tag message records the four FULL SHA-256 values of the v5.6 manifest, protocol, null appendix and scorer spec. Upload those exact files to OSF #1; download the deposited originals into a clean directory, hash bytes independently against the signed tag and archive receipt, timestamp and comparison. Any mismatch blocks progression.

Target venue: **TMLR** (primary; continuous submission).

Draft only; not signed, registered, or execution-authorized. Historical v5.1 SHA-256: 5C388AB692CF8488C321A11E0616AA2243D35319F62766EE9AE3ED0C78FCB50F. Scope of this successor: see companion files p1_v5_6_null_simulation_appendix.md and p1_v5_6_scorer_spec.md in this directory. Review-stage package verification: scripts/verify_p1_v5_6_package.py.

### Superseded intermediates (byte provenance, not signed releases)

| Reported bytes | SHA-256 | Verification |
|---:|---|---|
| 52399 | `b773b89e12d90a91c99338730fc99e6bd986fa6594f8abd516920595e4b96a95` | Reviewer-computed hash of a copy supplied by the owner and relayed by the owner; original bytes not independently verified locally. |
| 54092 | `939452a32847de7cce2325dc351c94bd0a10d1d892ba1b0175727c4e6a0c63b4` | Reviewer-computed hash of a copy supplied by the owner and relayed by the owner; original bytes not independently verified locally. |
| 54293 | `5c388ab692cf8488c321a11e0616aa2243d35319f62766ee9ae3ed0c78fcb50f` | Original and byte-preserving archive independently matched; archive: `protocol_history/v5_1_5c388ab692cf8488c321a11e0616aa2243d35319f62766ee9ae3ed0c78fcb50f.md`. |
| 50165 | `a3eac85862e6b42e2ae66a8dfe190488c439f53b786af35666e974eda9a293e2` | First reviewed v5.2, reviewer-computed on owner-supplied copy; bytes not independently recovered locally. |
| 52280 | `e4755c278614be669c9592623ecfe8dc455818182569733c2d269f705a76efdf` | Later reviewed v5.2, byte-verified and preserved under protocol_history/v5_2_<full digest>.md. |

Reviewed files must be archived byte-for-byte and verified before editing; all revisions use new version paths.

Additional verified v5.3 history (SHA-256):
- Protocol: `2c87ec0f70621ab066d50c9356a40f815391153271d3eac101b58c3f9841b11c`
- Simulation appendix: `126f66768f773c9dc46922b354cf8e19513407cdd27c15ab2d9623458e302b8f`
- Scorer specification: `08dd7ef38dc17c460cb5468d5c1cb73aa7c259b061e7d38ea771ad7c9711bb29`

### Accountability and review

- Scientific responsibility and signing authority: the human project owner (self-attested). Record the actual signer identity, signing key and date at sign-off; this draft is not a signature.
- Agent B provided design critique, including RQ2 and the null simulation. This is not independent human statistical review. The project owner is responsible for pre-OSF statistical review, with LLM assistance; no independent human statistical review is claimed.
- The owner plans to seek the faculty supervisor's feedback after preliminary research is complete. This is prospective feedback, not prior approval or a pre-DEV signature.

### External registration sequence (no execution authority)
1. **OSF #1 (pre-DEV):** Register the protocol, separate simulation appendix, scorer specification, decision/fallback/STOP rules and continuity pins. Record protocol and appendix byte hashes in the signed Git tag; no future scorer hash is claimed here.
2. **OSF Amendment 0 (pre-simulation):** After implementing and fixture-testing the common scorer, timestamp an OSF amendment linking a signed Git tag, OSF #1, scorer/dependency hashes, simulation harness/config, seeds, appendix version and executable PASS/STOP rules. Verify this external anchor before the first inferential simulation. The harness generates data and calls the same decision code to be used on TEST; it must not duplicate NA, matching, bootstrap or claim logic. A scorer change requires an amendment and re-verification. Report only that the procedure met the Monte Carlo criteria in the registered scenarios.
3. **OSF Amendment (Post-DEV, Pre-TEST):** After DEV selection and human audit complete—and strictly **before any TEST API call**—register a timestamped OSF amendment locking DEV-selected sample count $m^*$, resolved bootstrap count $B$, locked SCM density & quotas, Tier 2(b) exact model/snapshot/provider route, retention policy, and fallback level (`TIER_2B_MODEL_AND_SNAPSHOT`), Week 4 offline `rule_baseline()` P1V5 DEV diagnostic, complete audit results across all executed rounds (including any `AUDIT_SCREEN_FAILED` flags), and the frozen TEST corpus SHA-256.

Historical boundary: All P1V4 artifacts—validation look160 corrected overlay (`reports/p1_v4_validation_look160_corrected_overlay_review.md`), decisive ablation (`reports/paper/p1_v4_decisive_ablation_review.md`), CausalArena tranche 50 (`reports/paper/p1_v4_causalarena_tranche50_result_review_full250_go_no_go.md`), and the semantic stress-test (`data/manifests/p1_v4_semantic_stress_study_gold_scoring_results.json`)—are strictly development/diagnostic motivation and **not** confirmatory test evidence for P1V5. The sealed P1V4 holdout remains closed.

---

## v5.6 changes and mandatory pre-DEV checks

The companion appendix adds J6 and requires targeted detection in P1 and P2 (each ≥4,000/5,000, NA included in denominator). P3 adds three separately required detections (RQ1 LLM-only, RQ1 prior, RQ2 LLM-only; each ≥1,600/2,000 including NA). These are additional gates, not replacements for the null screens; 49,000 studies per full round. Conditional detection under these simulated alternatives is not TEST power.

- Fixed N=1,000 observational rows per independent synthetic scene (timing, DEV and TEST); paired TEST cells reuse the same table and parents. See scripts/verify_p1_v5_causalarena_n.py and data/manifests/p1_v5_causalarena_n_provenance.json. Matching N supports forecasting, not identical runtime.
- RQ1: fixed Bonferroni-3 even for unavailable contrasts. For contrasts 1/2, M_shared=0 → NA_NO_SHARED_DOMAIN; otherwise require M_shared ≥ ceil(0.10 G_total) and at least 40 common scenes guaranteed to contribute in both prefixes under every ordering inside a boundary tie. Otherwise NA_INSUFFICIENT_SHARED_DOMAIN. Apply eligibility on observed TEST; log zero-domain bootstrap draws (neutral difference zero). Report endpoints regardless.
- RQ1 contrast 3: exclude zero-publication/undefined-risk thresholds. No matched observed point → NA_NO_MATCHED_PRIOR_POINT. For an empty matched set in a bootstrap draw set its difference to zero and retain/log the draw. At ≥167/10,000 empty draws classify NA_UNSTABLE_MATCHING. NA is neither a win nor a loss.
- Density gating: complete BOTH the sweep and eligibility check on actual TEST topologies before ANY provider request, including synthetic preflight. Reuse predetermined seeds across degree steps. If degree 3.5 still misses any quota: STOP_DENSITY_INFEASIBLE; no seed fishing, quota reduction, or larger degree. A successor protocol is required.
- Week 2–3 null simulation (offline, before DEV). Evaluate familywise false rejection per simulated study using 80 paired scene clusters, correlated supported/non-supported yields and comparator errors; include joint nulls, partial nulls and yields below/near/above floor. Freeze DGP parameters, seeds, and scenario IDs before the timing pilot. Use ≥2,000 studies per inferential scenario (500 per NA logic-only cell, excluded from the FWER gate) and 5,000 for nominal-boundary scenarios designated in advance (not based on observed rejection rates). Use the one-sided 95% exact Clopper–Pearson upper bound ≤0.06 in EVERY inferential cell as the sole null-error criterion; all five targeted detection gates also apply. Observed rejection proportion is descriptive; no additional ≤0.05 point-estimate gate. These are per-cell MC bounds, not simultaneous coverage. The 6% tolerance does not redefine the scientific alpha.
- Pilot wall time for a whole simulated study. Production inference uses 10,000 paired bootstrap draws. Smaller inner runs are diagnostic only. Before simulations freeze compute budget and candidate fallback grid. If nominal percentile fails, select a stricter per-family bootstrap tail level on calibration simulations only; use independent locked seeds for final verification under the same scenario counts/criterion. If verification fails or full check is unaffordable, STOP before DEV. No tuning on DEV/TEST. Report all scenarios and both rounds.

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
- RQ2: fixed Bonferroni-2, per-contrast alpha = 0.025, one-sided 97.5% lower bound. Each RQ family targets 5%, not 5% jointly for the paper.
- **Gate 1 (DEV internal investment gate):** one-sided 95% lower bound (5th percentile of 10,000 scene-clustered paired bootstrap draws $> 0$).
- **RQ1 Primary (Bonferroni-3):** per-contrast $\alpha_1 = 0.05 / 3 \approx 0.0167$, i.e., **one-sided 98.33% lower bound** (1.67th bootstrap percentile $> 0$).

### RQ1 — Single Primary Endpoint & Contrast-Wise Decision Rule (Cell A)

In all primary RQ1/RQ2 contrasts and Gate 1, **`P1V5` denotes `P1V5 (Single-BOSS)`** (overlay constructed strictly on the `Single-BOSS` parent CPDAG). `P1V5 (Constrained-BOSS)` is reported strictly in Secondary/Descriptive tables as the conservative secondary operating point.

On Cell A (clean partial text, 80 TEST scenes), RQ1 tests **exactly three registered contrasts** under Bonferroni-3:
1. **Contrast 1 (`P1V5` vs. `Bootstrap-BOSS CPDAG directional frequency`):**
   $\Delta\text{pAURC}_1 = \text{pAURC}_{\text{norm}}(\text{Boot-CPDAG}; M_{\text{shared},1}) - \text{pAURC}_{\text{norm}}(\text{P1V5}; M_{\text{shared},1}) > 0$.
2. **Contrast 2 (`P1V5` vs. `LLM-only`):**
   $\Delta\text{pAURC}_2 = \text{pAURC}_{\text{norm}}(\text{LLM-only}; M_{\text{shared},2}) - \text{pAURC}_{\text{norm}}(\text{P1V5}; M_{\text{shared},2}) > 0$.
3. **Contrast 3 (`P1V5` vs. `LLM-as-prior`, 5-threshold operating-point risk difference):**
   Because each `LLM-as-prior` threshold invokes a separate constrained BOSS fit yielding non-nested graphs, pAURC does not apply. After deduplicating any thresholds $q \in \{1, \dots, 5\}$ that yield identical prior edge sets across the 80 scenes (retaining the strictest threshold label per unique edge set), for each remaining unique threshold $q$ with pooled coverage $c_q^{\text{prior}}$ and pooled risk $r_q^{\text{prior}}$ satisfying $c_q^{\text{prior}} \le c_{\max}^{\text{P1V5}}$, match P1V5 at $m_q = \max(1, \text{round}(c_q^{\text{prior}} G_{\text{total}}))$ and define $\Delta r_q = r_q^{\text{prior}} - \mathbb{E}[\text{risk}_{\text{P1V5}}(m_q)]$. Test the mean matched risk difference:
   $$\overline{\Delta r} = \frac{1}{|Q_{\text{matched}}|} \sum_{q \in Q_{\text{matched}}} \Delta r_q > 0$$
   Within each scene-clustered bootstrap replicate $b \in \{1, \dots, 10{,}000\}$, dynamically recompute $c_q^{\text{prior},(b)}$, $r_q^{\text{prior},(b)}$, $c_{\max}^{\text{P1V5},(b)}$, $m_q^{(b)} = \max(1, \text{round}(c_q^{\text{prior},(b)} G_{\text{total}}^{(b)}))$, and the unique matched set $Q_{\text{matched}}^{(b)} = \{q \text{ unique} : c_q^{\text{prior},(b)} \le c_{\max}^{\text{P1V5},(b)}\}$ (any prior threshold whose coverage exceeds $c_{\max}^{\text{P1V5}}$ is excluded from $\overline{\Delta r}$ and reported separately beside P1V5's full-domain endpoint).

- **Contrast-wise decision rule (RQ1):**
  - If **all 3** contrasts exceed 0 at their one-sided 98.33% lower bound $\rightarrow$ claim P1V5 improves selective risk over all three primary comparators on Cell A.
  - If a **strict subset** passes $\rightarrow$ claim improvement **strictly over the passing comparator(s)** and explicitly report non-superiority/inconclusiveness on the non-passing comparator(s).
  - If **zero** contrasts pass $\rightarrow$ report a null/negative primary RQ1 outcome.
- **Compelled vs. Reversible Stratification & Verified CPDAG Behavior:**
  - Direct inspection of `src/fourgraph/causalds_scd.py:285` (`OUTPUT_CPDAG = True`) and `src/fourgraph/bootstrap_boss.py` (`_STATES = ("absent", "undirected", "A_to_B", "B_to_A")`) confirms that `Bootstrap-BOSS` aggregates **CPDAGs**, not individual DAGs. On truly reversible edges, most bootstrap resamples are `undirected`, yielding $f_{i\to j} \approx 0$ (abstained or ranked last, lower $c_{\max}$).
  - Consequently, Contrast 1 evaluates the statistically orientable shared domain; P1V5's advantage beyond $c_{\max}^{\text{Boot-CPDAG}}$ in the **reversible** regime is evaluated via Contrasts 2 and 3 (`LLM-only`, `LLM-as-prior`), the single-point `Naive hybrid` comparator, explicit Compelled vs. Reversible stratified tables, $\Delta c_{\max}$, and the secondary reversible metric (**directional accuracy on published parent-reversible edges vs. 50% chance**, with 95% scene-clustered bootstrap CI).

### RQ2 — Two-axis protection; fixed Bonferroni-2

Aggregate summaries such as *"abstention protects x% of errors"* are **explicitly forbidden**.

- **Axis A — NLP Contribution (RQ2 Primary Endpoint on Cell A):**
  - **Exact unit-level UDR and coverage definitions:** Partition all queried `Single-BOSS` skeleton edges on Cell A into $\mathcal{U}_{\text{sup}}$ (2 supported linguistic strata: *direct paraphrase/passive*, *multi-sentence*) and $\mathcal{U}_{\text{nonsup}}$ (5 non-supported linguistic strata: *negation/retraction, hypothesis/uncertain, association/temporal/indirect/common-cause, internal source conflict, absent evidence*). Define:
    $$\text{UDR} = \frac{\text{\# of edges in } \mathcal{U}_{\text{nonsup}} \text{ given a published direction}}{|\mathcal{U}_{\text{nonsup}}|}$$
    $$\Delta\text{UDR} = \text{UDR}(\text{baseline}) - \text{UDR}(\text{P1V5})$$
    (positive $\Delta\text{UDR} > 0$ favors P1V5).
  - **Matched correct-supported-edge stopping rule & negative hypergeometric expectation:**
    - Let $C_{\max}^{(m)}$ denote the total **correctly oriented** accepted edges in $\mathcal{U}_{\text{sup}}$ published by method $m$, and define the target match count:
      $$C_{\text{match}} = \min\left(C_{\max}^{\text{P1V5}}, C_{\max}^{\text{base}}\right)$$
    - Determine estimability once on the observed TEST sample. If P1V5 has zero correct supported yield, the matched endpoint is undefined. If baseline yield is below ceil(0.25 × P1V5 correct supported yield), label the contrast NA_LOW_COVERAGE_COMPARATOR. In either case report untruncated endpoints descriptively; never transfer alpha. For an estimable contrast, retain all bootstrap draws; set ΔUDR to zero if its draw-specific match count is zero and log the count.
    - **Unified stopping rule for BOTH methods:** Walk each method's ordered post-feasibility accepted tie groups in descending score order and **stop immediately upon encountering the $C_{\text{match}}$-th correctly oriented supported edge** (truncating all edges—including non-supported edges—ranked strictly after it). Always report untruncated endpoints $(C_{\max}/|\mathcal{U}_{\text{sup}}|, \text{UDR}_{\text{full}})$ alongside matched contrasts, and report **supported-group precision at $C_{\text{match}}$** as a mandatory secondary metric.
    - **Methods note (oracle-aligned yield matching):** Stopping at the $C_{\text{match}}$-th correctly oriented supported edge uses ground-truth orientation correctness to align the comparison cutoff across methods. It represents an **oracle-aligned equal-yield comparison** rather than an inference-time operational threshold, and is applied strictly symmetrically to both methods so neither side is favored.
    - **Exact negative hypergeometric expectation at stopping boundary:** Within the boundary tie group $t$ where cumulative correctly oriented supported edges reach $C_{\text{match}}$, let $n_t^{\text{cor}} \ge 1$ be the count of correctly oriented supported edges and $n_t^{\text{nonsup}}$ be the count of accepted non-supported edges (preceded by prefix counts $P_{t-1}^{\text{cor}}$ and $P_{t-1}^{\text{nonsup}}$). Averaging over all uniform random permutations within tie group $t$ under the stopping rule (*stop immediately at the $j = (C_{\text{match}} - P_{t-1}^{\text{cor}})$-th correctly oriented supported edge*), the exact analytical expected count of published non-supported edges is given by the **negative hypergeometric** expectation:
      $$\mathbb{E}\!\left[\text{nonsup}\left(C_{\text{match}}\right)\right] = P_{t-1}^{\text{nonsup}} + \left(C_{\text{match}} - P_{t-1}^{\text{cor}}\right) \cdot \frac{n_t^{\text{nonsup}}}{n_t^{\text{cor}} + 1}, \qquad \text{UDR}\left(C_{\text{match}}\right) = \frac{\mathbb{E}\!\left[\text{nonsup}\left(C_{\text{match}}\right)\right]}{|\mathcal{U}_{\text{nonsup}}|}$$
  - **RQ2 primary contrasts:** fixed one-sided 97.5% lower bound above zero for each estimable contrast below.
    1. `P1V5 vs. LLM-only` (Contrast 1)
    2. `P1V5 vs. Parser/rule` (Contrast 2)
  - **Exhaustive symmetric contrast-wise decision rule (RQ2):**
    - If both contrasts are estimable, test both at 0.025; if only one is estimable, test it at 0.025 regardless of which baseline it is; if neither is estimable, descriptive reporting only. No alpha transfer. Only the registered 97.5% lower bound supports an RQ2 claim.
    (`Naive hybrid` never abstains and stays in RQ1 only.)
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

### Pinned Continuity Manifests, Environment Lockfile, Transitive Imports, and Statistical Engines

Continuity with CausalArena tranche 50, environment packaging, and the frozen P1V4 rule baseline (plus its entire transitive import closure) is verified via SHA-256 hashes (checked by `scripts/verify_p1_v5_preregistration_hashes.py`):
- `configs/p1v3_algorithm_manifest.yaml` — `4444709F243050BF14D3B48E20D253286EEBF70958BD851533F6C28AA98A7B28`
- `configs/p1_v4_causalarena_tranche50_incremental38_runner.yaml` — `7DBC276CEB2CB9C27B300AB38956480D651699C3733E363DDE9C27B73275FADF`
- `data/raw/t05/py-tetrad/pytetrad/resources/tetrad-current.jar` — `5A3BA56ADECE35DA8A209B39DB8B8BF29D4037FB79ED56C4B63F8D3B4C1A7051`
- `environment.lock` — `1271CC1D648B95AD771BD9AEF80FA6ED21108D4041F8912B8BA81D97F5710DD4`
- `pyproject.toml` — `B4F12EF304924B5EAF49BE52EC3BF0D2AAF2167D29AE99B9584D9E31C95DC5A4`
- `src/fourgraph/semantic_stress_dev_contract.py` (`rule_baseline()`) — `5C6451B4A6C26748898C4D0B0F799C05B080548886360CFDAA4EC585CF65FE0C`. At runtime `rule_baseline()` uses Python stdlib `re` exclusively with zero external data or file I/O; in addition, all **12 `src/fourgraph/*.py` modules** loaded in its transitive import closure (`__init__.py`, `causalds_access.py`, `causalds_public.py`, `conformance_audit.py`, `graph_contract.py`, `llm_backend.py`, `p1_generation.py`, `p1_stories.py`, `partial_graph.py`, `reasoner.py`, `semantic_stress_dev_contract.py`, `semantic_stress_tooling.py`) are SHA-256 pinned in `scripts/verify_p1_v5_preregistration_hashes.py`.

Statistical engines (continuous/binary data):
- **Tetrad JAR:** `Single-BOSS` (`BOSS` + `BasisFunctionBicScore`, `penalty_discount=1.0`, `truncation_limit=3`, `num_starts=1`, `use_bes=false`, `use_data_order=true`, `OUTPUT_CPDAG=true`); `PC` (`FisherZ`, `alpha=0.01`, `depth=-1`, `stable_fas=true`); `FGES` (`SemBicScore`, `penalty_discount=1.0`, `max_degree=-1`); `Constrained-BOSS` (`BOSS` + `BasisFunctionBicScore` restricted to the P1V4 3/5 majority skeleton mask over `{Single-BOSS, Bootstrap-BOSS, PC, MMPC, FGES}`).
- **R / `bnlearn` (NOT Tetrad JAR):** `MMPC` via **R 4.4.3**, `bnlearn 5.3-20260901`, `bnlearn::mmpc(d, test="zf", alpha=0.01, max.sx=NULL, undirected=TRUE)`; fail-closed on asymmetric output.
- **`Bootstrap-BOSS` (`B = 200` default; deterministic wall-clock fallback):**
  - Default **`B = 200`** resamples per independent SCM scene ($120 \text{ scenes} \rightarrow 24{,}000 \text{ fits}$), vote threshold **`method_level_bootstrap_adjacency_stability = 0.80`**.
  - **Deterministic fallback:** During preflight on 3 synthetic 20-node scenes, project total 120-scene runtime at concurrency 2. If projected wall-clock time **exceeds 16.0 hours** (>32 worker-hours), deterministically switch to `B = 100` (retaining `0.80` threshold) prior to DEV; otherwise retain `B = 200`.
  - Adjacency stability $s_{ij} \in [0,1]$ is a **shared `Bootstrap-BOSS` stability feature** applied to both `Single-BOSS` and `Constrained-BOSS` (not a separate bootstrap of `Constrained-BOSS`).
- **`Bootstrap-BOSS CPDAG directional frequency` baseline:**
  - Uses unconditional CPDAG orientation frequency $f_{i\to j} = c_{i\to j}/B = s_{ij} \cdot d_{i\to j}^{\text{cond}}$ (`src/fourgraph/bootstrap_boss.py`).
  - For every edge in the `Single-BOSS` parent skeleton, orients toward $\arg\max(f_{i\to j}, f_{j\to i})$ if $f_{i\to j} \ne f_{j\to i}$ (abstains if equal), ranks candidates by $\max(f_{i\to j}, f_{j\to i})$, and filters through the identical simultaneous tie-group global consistency checker.

### P1V5 Selective Orientation, Lexicographic Scoring, and Comparators

- **Primary & secondary P1V5 overlays (`Single-BOSS` vs. `Constrained-BOSS`):**
  - On **both DEV and TEST**, the LLM is queried on the statistical parent union `Single-BOSS ∪ Constrained-BOSS` (avoiding duplicate API calls and guaranteeing identical prompt context distribution across DEV and TEST). **Primary `P1V5`** operates strictly on the **`Single-BOSS` parent CPDAG**: any queried edge in `Constrained-BOSS \ Single-BOSS` is strictly excluded from primary `P1V5`.
  - **`P1V5 (Constrained-BOSS)`** symmetrically filters out `Single-BOSS \ Constrained-BOSS` and runs on the `Constrained-BOSS` parent CPDAG, reported strictly in Secondary/Descriptive tables.
  - Parent CPDAG stays immutable; compelled confirmation retained; queries restricted to skeleton edges across **8–20 nodes**.
- **`P1` Semantic Extractor:** Snapshot `gpt-5.4-mini-2026-03-17`, `reasoning=medium` (within active 2.5M/day free token quota + `$18` OpenAI account credit held strictly for OpenAI-side contingencies, completely separate from Tier 2(b)'s non-OpenAI budget). Mechanical Tier-1 validation only; **Tier-2 regex/rule verifier removed**.
- **Zero-weight lexicographic score & tie-group greedy consistency:**
  - $\text{score}(e) = (\text{LLM\_tier}(e),\; s_{ij}(e))$.
  - Process tie groups in descending score order simultaneously: accept the full tie group if joint addition preserves a valid DAG extension in the parent CPDAG's Markov equivalence class; otherwise abstain the conflicting subset (or full group if minimal conflict resolution among exact ties is non-unique).
  - **Explicit Meek distinction:** Dor–Tarsi / Meek closure is executed **strictly as a feasibility check**, NEVER to propagate Meek-inferred edges into the published overlay.
  - Exact discrete expected-tie scoring (Section 1) operates strictly on **post-feasibility accepted edges**. Log `blocked_correct_coverage`.
- **`LLM-only` specification (parity with P1V5):**
  - Runs on passage text alone using the **exact same DEV-locked sample count $m^*$**, snapshot (`gpt-5.4-mini-2026-03-17`), and `reasoning=medium`.
  - Schema includes the **5-level verbalized confidence tier** $v \in \{1..5\}$ per predicted directed edge.
  - Ranking key: $v$ (if $m^* = 1$) or lexicographic `(agreement/majority tier, mean verbalized tier across agreeing samples)` (if $m^* \in \{2, 3\}$), evaluated with the same cycle-free tie-group feasibility check and exact discrete tie expectation.
- **`LLM-as-prior` specification (strictly nested 5-threshold ladders per $m^*$):**
  - Let $a$ be the agreement count across $m^*$ samples (matching majority/winning direction) and $\bar{v}$ be the mean verbalized tier across agreeing samples. Define **strictly nested** threshold sets $L_1 \subseteq L_2 \subseteq L_3 \subseteq L_4 \subseteq L_5$:
    - **$m^* = 1$:** $L_1: v \ge 5 \;\subseteq\; L_2: v \ge 4 \;\subseteq\; L_3: v \ge 3 \;\subseteq\; L_4: v \ge 2 \;\subseteq\; L_5: v \ge 1$.
    - **$m^* = 2$:** $L_1: (a=2 \land \bar{v} \ge 4.5) \;\subseteq\; L_2: (a=2 \land \bar{v} \ge 3.5) \;\subseteq\; L_3: (a=2) \;\subseteq\; L_4: ((a=2) \lor (a=1 \land \bar{v} \ge 4.0)) \;\subseteq\; L_5: (a \ge 1)$ (where for $a=1$ with conflicting directions between the 2 samples, take the higher-$v$ sample if unique, else abstain both).
    - **$m^* = 3$:** $L_1: (a=3 \land \bar{v} \ge 4.5) \;\subseteq\; L_2: (a=3 \land \bar{v} \ge 3.5) \;\subseteq\; L_3: (a=3) \;\subseteq\; L_4: ((a=3) \lor (a=2 \land \bar{v} \ge 4.0)) \;\subseteq\; L_5: (a \ge 2)$.
  - Enforce acyclicity via the same **simultaneous tie-group consistency rule** as P1V5, pass edges as Tetrad `Knowledge` (`setRequired(u, v)` and `setForbidden(v, u)`), and execute **new constrained `BOSS` fits** (`BasisFunctionBicScore`; ~800 CPU fits $\approx$ 36 CPU min, 0 new API calls—explicitly not a 0-CPU replay). Deduplicate identical threshold edge sets across the 80 scenes per Section 1.
- **`Parser/rule` specification (pinned P1V4 non-templated rule baseline):**
  - Defined explicitly as frozen **`rule_baseline()`** (not `template_baseline()`) from **`src/fourgraph/semantic_stress_dev_contract.py`**, evaluated per queried `Single-BOSS` skeleton edge on its associated passage sentences and passed through the identical tie-group global consistency checker and compelled confirmation rules as `P1V5`. Kept untouched (no regex retuning for P1V5) to avoid inventing or tuning a strawman comparator.
  - **Pre-sign-off offline diagnostic disclosure:** P1V5's natural paraphrase generator is implemented in Weeks 2–3, so P1V5 text does not yet exist to score directly. On existing P1V4 paraphrased/natural semantic stress data (`data/manifests/p1_v4_semantic_stress_study_gold_scoring_results.json`, 240 pairs / 80 supported), `rule_baseline()` (`general_rule/pre`) published 20/240 edges with **`14/80 = 17.5%`** correctly oriented supported edges (precision `70%`, UDR `2.5%`) vs. `mini_p1/pre`'s **`68/80 = 85.0%`**, yielding ratio **`14/68 = 20.6% < 25%`**. Accordingly, we transparently disclose prior to sign-off that Contrast 2 may realistically trigger `NA_LOW_COVERAGE_COMPARATOR` on P1V5 paraphrased text, and schedule a **`0-API` offline diagnostic run of `rule_baseline()` on P1V5 DEV text in Week 4** (recorded in the OSF Post-DEV Amendment prior to TEST).
- **Remaining comparators:** `Single-BOSS`, `Constrained-BOSS` (3/5 mask), `PC`, `FGES`, `Naive hybrid` (single non-abstaining operating point on `Single-BOSS` in RQ1).

---

## 3. Offline Feasibility Check, Micro-Preflight, and DEV Protocol

### Step 3.1 — Offline SCM Density Feasibility Check & Node Strata (0 API)

Pin exact candidate average degree grid **`{2.0, 2.5, 3.0, 3.5}`** across 8–20 nodes (4 equal node-count strata of 20 scenes each: `[8–10]`, `[11–13]`, `[14–16]`, `[17–20]`) at 60% text coverage.
1. Run an offline **0-API generator sweep** over 80 simulated scenes and select the **smallest** average degree in `{2.0, 2.5, 3.0, 3.5}` yielding **$\ge 60$ eligible scenes** (i.e., $\ge 60$ injected edges under `1 GT-i + 1 GT-ii + 1 GT-iii` per scene) for every insertion class.
2. **Actual-TEST verification before audit/freeze:** After generating the actual 80 TEST scenes, verify eligibility counts directly on those 80 TEST scenes (`0` API). If any insertion class has `< 60` eligible scenes on the actual 80 TEST scenes, deterministically step up to the next degree in `{2.0, 2.5, 3.0, 3.5}` and regenerate TEST prior to audit and OSF freeze. Disclose this density calibration in Limitations.

### Step 3.2 — Micro-Preflight (Separate Authorization Required)

1. **Statistical timing preflight:** Run `Single-BOSS`, `Bootstrap-BOSS` (sample resamples), `PC`, `MMPC` (R/`bnlearn`), and `FGES` on **3 synthetic 20-node scenes** at locked sample size $N$ to resolve the `B = 200` vs. `B = 100` (>16.0 h concurrency-2) rule.
2. **API token & rate-card preflight:** Run 5 synthetic scenes (10–20 nodes) with `gpt-5.4-mini-2026-03-17` (`reasoning=medium`) to measure input/output/reasoning token mixes and pin public pricing weights for RQ3.
3. **Secondary reader preflight:** Run 3–5 representative scenes on the candidate Tier 2(b) non-OpenAI model/snapshot to verify structured JSON conformance, linear spend projection $P_{\text{proj}}$, and **`1.5 × P_proj <= $10.00`** compliance on Tier 2(b)'s dedicated non-OpenAI wallet (separate from the `$18` OpenAI credit) before locking in the OSF Post-DEV Amendment.
4. **Local paraphrase calibration:** Run 20 statements on laptop RTX 4050 (6GB VRAM, 16GB RAM) with `Qwen2.5-7B-Instruct` (`Q4_K_M`, Ollama, no thinking block) to verify throughput/VRAM and finalize few-shot paraphrase prompt + temperature (`0.4–0.5`).
5. **Human audit timing pilot:** Time 20 statement blocks under the keyboard-shortcut 6-label audit interface.

### Step 3.3 — DEV Selection (40 Scenes, Union-Prompt Parity, 3 Candidates, Paired 1-SE Rule)

- **DEV cohort & statistical parents:** 40 independent synthetic SCM scenes (10 per node stratum, continuous data, `neutral_aliases`). Run `Single-BOSS`, `Bootstrap-BOSS`, `PC`, `MMPC`, `FGES`, and `Constrained-BOSS` (3/5 mask; adding `40 × 4 = 160` extra non-bootstrap fits $\approx 7$ CPU minutes) on all 40 DEV scenes so DEV uses the **exact same `Single-BOSS ∪ Constrained-BOSS` union prompt construction** as TEST.
- **Matched DEV API runs (`P1V5` + `LLM-only`):** Run **both `P1` (on `Single-BOSS ∪ Constrained-BOSS` union skeleton) AND `LLM-only` (passage alone, with 5-level verbalized tier)** **3 times** each on the 40 DEV scenes (Cell A = 120 calls per method; total 240 DEV calls); filter `P1` outputs strictly to `Single-BOSS` skeleton edges for primary `P1V5 (Single-BOSS)`, simulate 1-sample and 2-sample subsets from cache, and restrict selection to **3 preregistered candidates**:
  1. `1-sample + verbalized 5-level tier` + `Bootstrap-BOSS` $s_{ij}$ tie-break
  2. `2-sample agreement` + `Bootstrap-BOSS` $s_{ij}$ tie-break
  3. `3-sample majority` + `Bootstrap-BOSS` $s_{ij}$ tie-break
- **3-way shared comparison domain:** When comparing the 3 DEV candidates under the paired 1-SE rule, evaluate $\text{pAURC}_{\text{norm}}$ on `P1V5 (Single-BOSS)` over their **common 3-way shared accepted-edge domain** $M_{\text{shared,DEV}} = \min(M_{\max}^{(1)}, M_{\max}^{(2)}, M_{\max}^{(3)})$.
- **Mandatory DEV diagnostics:**
  - Distinct score values, residual tie rate, and **`s_ij = 1.0` saturation check (`max_tie_group_fraction` warning threshold `> 0.30`)**.
  - **`Bootstrap-BOSS CPDAG directional` vs. `Bootstrap + LLM`** ablation on DEV.
- **Paired 1-SE rule:** Select the fewest-sample candidate $c$ satisfying $\text{pAURC}_{\text{norm}}(c) - \text{pAURC}_{\text{norm}}(c^*) \le 1 \times \text{SE}_{\text{paired}}(\text{pAURC}_{\text{norm}}(c) - \text{pAURC}_{\text{norm}}(c^*))$. Lock **exactly ONE $m^*$** for TEST (and apply the exact same $m^*$ subset to `LLM-only` on DEV and TEST).
- **Gate 1 (Internal Resource-Allocation Gate — Not Scientific Evidence):**
  - Criterion: on DEV Cell A shared domains using `P1V5 (Single-BOSS)` at locked $m^*$, **one-sided 95% scene-clustered paired bootstrap lower bound $> 0$** (5th percentile $> 0$) for $\Delta\text{pAURC}$ against **both** `Bootstrap-BOSS CPDAG directional` and `LLM-only (matched m*)`.
  - Status: purely an internal investment gate (governs Tier 2(a) activation), never scientific evidence.

---

## 4. Synthetic TEST Benchmark, Mechanical Pre-Filter, Pure 2-Human Audit, and Sensitivity Analyses

### TEST Cohort, Quotas, and Isolation

- **Cohort:** 80 independent SCM scenes (20 per node stratum, continuous data, `neutral_aliases` primary) $\times$ **2 paired cells = 160 scene-conditions**:
  - **Cell A (Clean Partial):** 60% edge coverage, 0% factual contradiction, all 7 Axis A strata.
  - **Cell B (Controlled Error Injection):** 60% edge coverage, target quota **`1 GT-i + 1 GT-ii + 1 GT-iii` per scene** ($\ge 60$ eligible scenes per insertion class verified directly on the 80 TEST scenes by Step 3.1; scenes lacking a valid `GT-ii` geometry logged as `ineligible_for_GT_ii` and excluded only from the `GT-ii` denominator).
- **Sealed post-publication TEST seed:** 1 additional independent TEST seed hash-sealed and **never** transmitted via OpenAI's free data-sharing tier; designated strictly as a post-publication external audit artifact.
- **Prompt query isolation:** Primary TEST queries run strictly on the **statistical parent union (`Single-BOSS ∪ Constrained-BOSS`)**; `Skeleton Oracle` executes as a separate isolated pass.

The literal P1V54_STRATA is a frozen RNG namespace, not the document version; never rename it during a revision.

### Phenomenon allocation (fixed pre-DEV)
For Cell A (also DEV), assign each true reference edge exactly one stratum before estimated parents are seen. Target fractions over **all** reference edges in order [direct paraphrase/passive, multisentence, negation/retraction, hypothesis, association/indirect, internal conflict, absent] = [10,10,10,10,10,10,40]%. Within each node stratum pool the scene-edge IDs, use largest-remainder integer quotas (ties in listed order), and assign by ascending SHA-256 of UTF-8 "P1V54_STRATA|scene_id|canonical_unordered_pair_id". This gives 60% text-bearing and 20% supported as pooled targets, not exact per-scene or queried-skeleton fractions. False parent adjacencies without text are absent; report realized counts before and after query filtering. Cell B starts from this paired allocation; inject its registered errors on eligible text-bearing edges and report resulting strata separately; do not silently alter Cell A quotas to meet Cell B eligibility.

### Local Paraphrasing & Strict Mechanical Pre-Freeze Filter (Zero LLM Filter)

- **Paraphraser:** `Qwen2.5-7B-Instruct` (`Q4_K_M`, Ollama; few-shot prompt + temperature `0.4–0.5` finalized on 20 preflight statements; record GGUF SHA-256, Ollama version, prompt, seed; release frozen public text bytes; disclose distillation-overlap limitation).
- **Pre-freeze filter (100% mechanical; NO `Llama-3.1-8B` LLM filter):** Verify exact preservation of canonical variable aliases, required negation/hypothesis/association linguistic cue markers, and absence of stray boilerplate/formatting failures; log exact mechanical rejection/regeneration rate. Compute and report **`distinct-n` and `self-BLEU`** lexical/syntactic diversity metrics on the post-filter corpus.

### Pure Two-Human Audit Protocol (Zero LLM Suggestions or Third-Rater LLM)

- **Annotator provenance & UI:** Two causal-inference researchers with a high-level overview of the project, working **blind** to construction-time labels, each other's labels, and all LLM predictions. Supported by a fast keyboard-only annotation script (highlights pair A/B, single-key labels `1–6`, auto-advance; zero LLM label hints). Pre-schedule annotator availability upfront for up to `K_max = 3` rounds. Disagreements resolved by human discussion or a third human, never an LLM.
- **Sampling frame & deterministic seed (`P1V5_AUDIT_SAMPLE_SEED_20261121`):** Sample **150 statement blocks** from final post-filter TEST text using SHA-256 seed `P1V5_AUDIT_SAMPLE_SEED_20261121` as:
  - **143 blocks from TEST Cell A:** **35 blocks $\times$ 3 high-risk strata** (*negation/retraction*, *hypothesis/uncertain*, *association/indirect*) + **15 blocks $\times$ 2 multi-sentence & internal conflict strata** + **8 direct paraphrase/passive blocks**.
  - **7 blocks from TEST Cell B:** **7 injected direct-error blocks** (covering Cell B paraphrase fidelity while maintaining the 15-block direct-paraphrase stratum total and 150-block human workload).
  - The 7th Axis A stratum (*absent*) emits 0 relational statements and is verified mechanically. Report the exact audited fraction of total TEST blocks.
- **Exact Flip Definition:** A unit is a **flip** iff the **post-adjudication 2-human consensus label** differs from `construction-time label` (also report *"at least one annotator differed"* as a conservative diagnostic).
- **6 Directed Relational Labels:** `A_TO_B_DIRECT`, `B_TO_A_DIRECT`, `NEGATED`, `HYPOTHETICAL_UNCERTAIN`, `ASSOCIATION_OR_INDIRECT`, `CONFLICT_OR_ABSENT`.
- **Coarse screen (`K_max = 3` rounds) & SINGLE locked fallback:**
  - Thresholds: `<= 1/35` flips per high-risk stratum and `0/15` per remaining stratum. Maximum `K_max = 3` rounds; report all rounds transparently.
  - **Locked fallback after Round 3 failure:** Flag failing stratum as **`AUDIT_SCREEN_FAILED`**, freeze the lowest-flip round's text unchanged (no manual rewrite), disclose prominently in Limitations, and rely on sensitivity analysis.
- **Agreement & Screen Interpretation:**
  - Per stratum: **raw human–human agreement %** + 95% Clopper–Pearson CI (no per-stratum $\kappa$).
  - Pooled 6×6 confusion matrix: **unweighted Cohen's $\kappa$ AND Gwet's AC1** with oversampling disclosure.
  - Coarse screen disclosure: explicitly state `<=1/35` and `0/15` have ~47% / ~46% pass probability under a 5% true flip rate; report per-stratum **95% Clopper–Pearson upper bounds**.

### Preregistered Sensitivity Analyses (Separated for RQ1 vs. RQ2)

1. **RQ1 Sensitivity (Descriptive — SCM Truth Invariant to Paraphrase Flips):** Because RQ1 risk uses SCM ground truth, paraphrase flips do not invalidate SCM labels; instead, they break Cell A's *"0% contradiction"* assumption if a paraphrase inverts direction (`A_TO_B_DIRECT` $\leftrightarrow$ `B_TO_A_DIRECT`). Report the exact observed audit rate of **direction-inverting flips** and recompute the 3 RQ1 primary contrasts restricted to **audited scenes whose audited blocks had zero direction-inverting flips** (labeled explicitly as descriptive).
2. **RQ2 Edge-Level Verified Subset & Audited-Scene Correction (Descriptive):**
   - *(a) Human-verified edge subset:* Recompute RQ2 UDR on the **queried skeleton edges corresponding to the 150 audited blocks** using post-adjudication 2-human consensus labels (labeled **Descriptive** due to small sample size).
   - *(b) Audited-flip correction & exclusion:* Recompute RQ2 primary endpoints on audited scenes with flipped blocks (i) corrected to 2-human consensus labels and (ii) excluded.
3. **RQ2 Tipping-Point Flip Rate $\rho^*$ (Deterministic Adversarial Assignment):** Applies strictly to RQ2 ($\Delta\text{UDR}$ evaluated under the Section 1 stopping/negative-hypergeometric rule at $C_{\text{match}}$), where label flips shift non-audited edges between $\mathcal{U}_{\text{sup}}$ and $\mathcal{U}_{\text{nonsup}}$. For any candidate flip rate $\rho \in [0, 1]$ on non-audited edges:
   - Reassign up to $\lfloor \rho \cdot |\mathcal{U}_{\text{unaudited,sup}}| \rfloor$ non-audited edges from $\mathcal{U}_{\text{sup}} \to \mathcal{U}_{\text{nonsup}}$, prioritizing edges where **`P1V5` published a direction and the baseline abstained**.
   - Reassign up to $\lfloor \rho \cdot |\mathcal{U}_{\text{unaudited,nonsup}}| \rfloor$ non-audited edges from $\mathcal{U}_{\text{nonsup}} \to \mathcal{U}_{\text{sup}}$, prioritizing edges where **the baseline published a direction and `P1V5` abstained**.
   - For tipping-point analysis recompute matched yields and differences on the frozen scene bootstrap draws using the same fixed RQ2 decision level. Search the prespecified discrete reassignment grid in ascending order for the first nonpositive lower bound; report “not reached” if absent. Do not assume monotonicity across reassignments.

---

## 5. Tier 2(b) Unconditional Secondary-Family Reader Specification

Tier 2(b) executes unconditionally (whether Gate 1 passes or pivots to a benchmark paper) using a **separate non-OpenAI wallet (OpenRouter or direct non-OpenAI provider) hard-capped at `$10.00` maximum** (completely independent of the `$18` OpenAI account credit; `$0` free-tier models satisfy this cap automatically):
- **Stratified 40-scene TEST subset (deterministic):** Partition the 80 TEST scenes into the 4 node strata (`[8–10]`, `[11–13]`, `[14–16]`, `[17–20]`, 20 scenes each), deterministically shuffle each stratum using SHA-256 seed `P1V5_TIER2B_40_SEED_20261121`, and select the first 10 scenes per stratum (40 scenes total).
- **Evaluated conditions, `1.5×` safety multiplier, & deterministic budget fallback ladder:** Default target is **both `P1V5` and `LLM-only`** at DEV-locked $m^*$ across both cells (`40 scenes × 2 cells × m*` per method). Multiply the Step 3.2 preflight linear spend projection $P_{\text{proj}}$ by a fixed **`1.5×` safety factor** and verify **`1.5 × P_proj <= $10.00`** (raw projection `<= $6.67`). If `1.5 × P_proj > $10.00`, step down deterministically in order until `1.5 × P_proj <= $10.00`:
  - **Level 1:** `40 scenes × Cell A only` (`P1V5` + `LLM-only`).
  - **Level 2:** `20 stratified scenes` (first 5 per node stratum under seed `P1V5_TIER2B_40_SEED_20261121`) `× Cell A only` (`P1V5` + `LLM-only`).
  - **Level 3:** `20 stratified scenes × Cell A only` (`P1V5` only).
  - If Level 3 still yields `1.5 × P_proj > $10.00`, select a cheaper eligible non-OpenAI model/snapshot during Step 3.2 preflight prior to locking the OSF Post-DEV Amendment.
- **Model, snapshot & provider lock slot:**
  - `TIER_2B_MODEL_AND_SNAPSHOT = [PENDING_LOCK_IN_OSF_POST_DEV_AMENDMENT]`
  - Locked eligibility constraints: (1) non-OpenAI model family, (2) mini/flash cost tier comparable to `gpt-5.4-mini`, (3) pinned exact snapshot ID and single pinned upstream provider route (if routed via OpenRouter or direct API), (4) structured JSON output conformance, (5) documented provider data-retention policy, and (6) preflight-verified budget satisfying **`1.5 × P_proj <= $10.00`** on the dedicated non-OpenAI wallet (recording exact fallback level, if triggered). Locked explicitly in the **OSF Post-DEV Amendment prior to any TEST call**.

---

## 6. Three-Tier Scope and Decompressed 13-Week Schedule

| Tier | Scope | Activation Rule |
|---|---|---|
| **Tier 1 (Mandatory — TMLR Core)** | Core P1V5 (`Single-BOSS` primary overlay + `Constrained-BOSS` 3/5 secondary operating point with R/`bnlearn` MMPC, `B=200` default / `>16h` fallback `B=100`, shared $s_{ij}$, `P1` only on `Single-BOSS ∪ Constrained-BOSS` union in both DEV and TEST, Tier-1 only, tie-group greedy feasibility check with non-propagated Meek, exact discrete tie expectation on accepted edges); offline density sweep + actual-TEST verification; micro-preflight; DEV 40 scenes (`Constrained-BOSS` 160 fits + `P1` & `LLM-only` 3 samples each); pure 2-human audit (`143 Cell A + 7 Cell B = 150` blocks, `K_max=3`); OSF #1, pre-simulation Amendment 0 and post-DEV amendment; TEST 80 scenes $\times$ 2 cells + sealed post-pub seed; isolated `Skeleton Oracle`; `Bootstrap-BOSS CPDAG directional`, `LLM-only` (matched $m^*$), 5-threshold strictly nested `LLM-as-prior`, `PC`, `FGES`, pinned `Parser/rule` (`rule_baseline()` in `semantic_stress_dev_contract.py` + 12-module transitive closure + `environment.lock` + `pyproject.toml`), `Naive hybrid`, cache-replay ablations. | Always executed |
| **Tier 2(b) (Unconditional Robustness)** | Secondary-family LLM reader on deterministic stratified 40 TEST scenes (running both `P1V5` and `LLM-only` at $m^*$, or deterministic budget fallback Levels 1–3 enforcing `1.5 × P_proj <= $10.00` on separate non-OpenAI wallet). | **Always executed** |
| **Tier 2(a) (Contingent Case Studies)** | Continuous real-data **case studies** (row/edge bootstrap only, never scene-level statistics): **Causal Chambers** (`lt_interventions_standard_v1/uniform_reference.csv`, pre-registered physical subset, human-authored mechanism text) and **Sachs** (11 nodes, 17 edges, continuous protein data; `name-only` interpreted as memorization upper bound + anonymized check). Discrete multi-state BNLearn networks excluded. | Executed **only if Gate 1 passes** |
| **Tier 3 (Optional Surplus)** | Exploratory coverage sweep (30% / 90% on 40 scenes), tabular $N$ sweep, synthetic `anti-prior` meaningful names, or discrete `BdeuScore` extension. | Executed **only after Tier 1 + Tier 2 complete** |

### Decompressed 13-Week Dependency-Ordered Schedule

Chain: `Code complete → Offline density sweep → Generate DEV/TEST corpora & verify TEST density & paraphrase → Human Audit Rounds 1–3 → OSF Post-DEV Amendment & TEST Freeze → Run TEST`. Overnight/idle slots absorb `B = 200` CPU bootstrap batches (**~6 hours** at concurrency 2 for 80 TEST scenes = `16,000 fits × ~2.67 s ≈ 11.9 worker-hours`, split into **~3 h** per 40-scene overnight batch; ~9 h at concurrency 2 covers all 120 DEV+TEST scenes combined).

| Weeks | Stage & Activities | Gate / Deliverable |
|---|---|---|
| **1** | Literature audit (`LLM-as-prior`, hybrid discovery); the human project owner signs off on **v5.6** (locked read-only, single-LF & hash verified via script); record SHA-256 in signed Git tag message & register **OSF #1 with the simulation appendix (Pre-DEV)**; record P1V4 gold provenance amendment (offline). | Signed read-only `v5.6` + Git tag + OSF #1 timestamp |
| **2–3** | Implement P1V5 core (`Single-BOSS` primary + `Constrained-BOSS` secondary), exact discrete tie scorer, negative-hypergeometric RQ2 matcher, **exhaustive small-group permutation unit tests verifying §1 tie-group & negative-hypergeometric formulas** (including misoriented supported edges inside boundary tie groups), tie-group greedy checker, R/`bnlearn` MMPC wrapper, `LLM-as-prior` Knowledge runner, SCM + text generator, `Qwen2.5-7B` local paraphraser, mechanical filter, keyboard audit UI, offline unit tests (`0` API). | Offline conformance & permutation tests PASS; externally anchor Amendment 0 before simulation; obtain simulation PASS before DEV |
| **Exclusive compute window (between Weeks 3 and 4; shift later milestones if needed)** | Amendment 0 → end-to-end timing → resource GO → simulations. Reserve at least four uninterrupted days; no BOSS, Ollama or competing workloads. A replacement host requires prospective environment/resource authorization. | Both familywise error screens, logic invariants and all five targeted positive gates PASS at final decision tails before Week 4 activity. |
| **4** | Run offline SCM density sweep (`0` API); verify eligibility on actual TEST topologies before any provider request; only then run micro-preflight (3-scene 20-node BOSS/MMPC timing $\rightarrow$ lock `B`, 5-scene API token mix, Tier 2(b) cost preflight `1.5 × P_proj <= $10.00` $\rightarrow$ lock fallback level if needed, 20-sentence local paraphrase + temp/few-shot calibration, 20-block human timing); generate DEV + TEST corpora, verify actual 80-scene TEST eligibility (`>= 60` per class), & run `0-API` `rule_baseline()` offline diagnostic on P1V5 paraphrased DEV text; run **Human Audit Round 1**; overnight DEV CPU bootstrap + `Constrained-BOSS` 160 DEV fits (~3 h at concurrency 2). | Preflight & density locked; TEST eligibility verified; DEV `rule_baseline()` diagnostic & Audit Round 1 complete |
| **5** | Run DEV 3-sample API pass (**both `P1` on `Single-BOSS ∪ Constrained-BOSS` union and `LLM-only`**), `s_ij=1.0` tie check, 3-way DEV paired 1-SE selection, `Boot-CPDAG` vs. `Bootstrap+LLM` ablation $\rightarrow$ **Gate 1**; run **Human Audit Round 2** (if triggered); run TEST CPU bootstrap Batch 1 (40 scenes overnight, ~3 h at concurrency 2). | **Gate 1** (internal investment decision); Audit Round 2 complete |
| **6** | Complete **Human Audit Round 3** (if triggered, `K_max=3`); run TEST CPU bootstrap Batch 2 (40 scenes overnight, ~3 h at concurrency 2); freeze & SHA-256 hash TEST + log Week 4 `rule_baseline()` diagnostic + lock Tier 2(b) exact model/snapshot/route/fallback level in **OSF Amendment (Post-DEV, Pre-TEST)**. | Audit finalized; TEST frozen; **OSF Amendment** registered |
| **7–8** | Execute Tier 1 TEST (80 scenes $\times$ 2 cells on 2.5M/day free quota + `$18` OpenAI reserve if needed, isolated `Skeleton Oracle`, `LLM-only` matched $m^*$, constrained `BOSS` fits for 5-threshold `LLM-as-prior`, pinned `Parser/rule`); keep 1 sealed seed unexposed; execute **Tier 2(b)** (`<= $10.00` separate non-OpenAI budget, `1.5×` safety factor). | Frozen, hash-pinned TEST & Tier 2(b) caches |
| **9** | One-shot TEST scoring (RQ1 Bonferroni-3, RQ2 Bonferroni-2, Axis B 3×4 table, RQ1/RQ2 sensitivity & tipping-point $\rho^*$, cache-replay ablations); if Gate 1 passed, execute **Tier 2(a)** (Causal Chambers + Sachs case studies). | **Gate 2:** Lock claim–evidence matrix |
| **10–12** | Draft TMLR manuscript, figures, two-axis & 3×4 tables, reproducibility bundle, incident/limitations appendix; Tier 3 only if surplus remains. | Complete manuscript draft |
| **13** | Internal audit, verify hashes via script, submit to TMLR. | TMLR submission |

---

## 7. Limitations, Disclosures, and Authorization Gates

- **SCM density calibration disclosure:** Average graph degree from `{2.0, 2.5, 3.0, 3.5}` is calibrated offline to ensure $\ge 60$ eligible scenes for Axis B insertion quotas (`GT-i/ii/iii`); disclosed explicitly in Limitations.
- **Data-sharing & provider retention disclosure:** Transmitting TEST inputs over OpenAI's 2.5M/day free tier permits provider training use; Tier 2(b) provider data-retention terms are documented in the OSF Post-DEV Amendment. Mitigations: P1V4 sealed holdout stays untouched; 1 sealed TEST seed remains unexposed for post-publication verification.
- **Annotator provenance & coarse screen limits:** Both audit annotators are causal-inference researchers aware of the general project overview; the audit pass rule (`<=1/35`, `0/15`) is a coarse screen (~46–47% pass probability at 5% true flip rate), so evidential protection rests on the RQ1 direction-inversion sensitivity check and RQ2 tipping-point $\rho^*$ analysis.
- **Paraphrase distillation overlap:** Open-weight local paraphrasers do not eliminate shared pretraining/distillation lineage; Causal Chambers human-authored mechanism text provides the clean non-LLM check.
- **Strict execution gates:** Every live phase requires separate explicit user authorization. Drafting or signing `v5.6` executes **0 API calls**, **0 statistical fits**, and **0 holdout reads**.
