# P1V5 v5.6 — OSF Amendment (Post-DEV, Pre-TEST)

**Status:** `POST_DEV_PRE_TEST_READY_FOR_OSF_REGISTRATION`  
**Date:** `2026-12-09`  
**Protocol Baseline:** `P1_V5_PREREGISTRATION_PROTOCOL_DRAFT_V5_6` (`reports/paper/p1_v5_preregistration_draft_v5_6.md`)  
**Prerequisite Condition Satisfied:** 0 TEST external API calls executed prior to OSF registration of this amendment.

---

## 1. Provenance Anchors (Git Commits & Tags)

| Milestone | Git Tag / Ref | Commit SHA |
|---|---|---|
| Pre-DEV OSF #1 Package | `p1v5-v5.6-predev-osf1` | `5ec4242af5f597eb10c5e982ecd00dc04d1fabe2` |
| Amendment 0 (Scorer & Replay) | `p1v5-v5.6-amendment0` | `32c40d7b8ebb99e474d9ef72bd48d202a2480f1b` |
| Amendment 1 (Optimized Scorer Package) | `p1v5-v5.6-amendment1` | `fbb0c515edb747e71ef90cdf797b048f85f5be2b` |
| Step 3.3 DEV Selection Lock | `dev` (`ff511772`) | `ff511772bfe370d04874c2bab35c5b2835289806` |

Package integrity check prior to freeze: `scripts/verify_p1_v5_6_package.py` -> `PASS_REVIEW_PACKAGE; mutation checks PASS; legacy pins PASS; N replay PASS; NOT SIGNED`; 35/35 Amendment 1 candidate files match `data/manifests/p1_v5_amendment1_candidate.sha256`.

---

## 2. Locked Experimental Parameters (Post-DEV -> TEST)

| Parameter | Locked Value | Evidence Source |
|---|---|---|
| Observational sample size $N$ | `1,000` rows per scene (Cell A & Cell B paired) | `scripts/verify_p1_v5_causalarena_n.py` |
| SCM average degree ($\text{avg\_degree}$) | **`2.5`** (smallest degree in `{2.0, 2.5, 3.0, 3.5}` meeting $\ge 60$ eligible scenes for `GT-i/ii/iii`; `2.0` missed `GT-i` with `49/80`) | `data/manifests/p1_v5_step3_1_density_sweep.json` |
| Actual 80-scene `TEST` Cell B eligibility | `GT-i = 77/80`, `GT-ii = 70/80`, `GT-iii = 80/80` (all $\ge 60$, verified prior to API calls) | `data/manifests/p1_v5_corpora/test_corpus_summary.json` |
| Bootstrap resample count $B$ | **`200`** (preflight 3 × 20-node timing `0.1168s/fit` -> `0.42h` @ concurrency 2 `<< 16.0h`) | `data/manifests/p1_v5_step3_2_stat_timing.json` |
| Primary OpenAI extractor (`P1` & `LLM-only`) | `gpt-5.4-mini-2026-03-17`, `reasoning = medium` (rate card `$0.75 / $4.50` per 1M tokens) | `data/manifests/p1_v5_step3_2_openai_preflight.json` |
| DEV-selected sample count **$m^*$** | **`1`** (3-way paired 1-SE rule over $M_{\text{shared,DEV}} = 119$) | `data/manifests/p1_v5_step3_3_dev_selection/dev_selection_summary.json` |
| Internal Resource-Allocation **Gate 1** | **`GATE_1_FAIL_BENCHMARK_PIVOT`** (Tier 2(a) continuous real-data case studies **not activated**; Tier 1 `TEST` + Tier 2(b) execute unconditionally) | `data/manifests/p1_v5_step3_3_dev_selection/dev_selection_summary.json` |
| Local paraphraser configuration | `Ollama 0.40.18`, `qwen2.5:7b-instruct-q4_K_M`, `temperature = 0.45`, `num_ctx = 2048`, `reject_verbatim_copy = true` | `data/manifests/p1_v5_corpora/test_corpus_summary.json` |

---

## 3. Locked Tier 2(b) Secondary-Family Reader Slot (`TIER_2B_MODEL_AND_SNAPSHOT`)

- **`TIER_2B_MODEL_AND_SNAPSHOT`:** `anthropic/claude-haiku-5.5` (provider-resolved snapshot `anthropic/claude-haiku-5.5-20261007`)
- **Provider & Routing Constraints (OpenRouter):**
  - Single pinned upstream provider route: **`Google`** (`google-vertex/global`)
  - Fallback disabled: **`allow_fallbacks = false`**
  - Zero Data Retention enforced: **`zdr = true`**
  - Provider training/collection disabled: **`data_collection = "deny"`** (first-party Anthropic disabled under account ZDR policy; Vertex `google-vertex/global` supports ZDR + strict `structured_outputs`)
  - Nominal public rate card (OpenRouter): **`$0.10 / 1M` input tokens**, **`$0.50 / 1M` output tokens** (including reasoning tokens)
- **Step 3.2 Preflight Verification (5 DEV scenes × 2 methods = 10 calls):**
  - `10/10` Tier-1 schema valid (`status = "completed"`, `provider_used = "Google"`), actual spend `$0.005023`.
  - Linear projection $P_{\text{proj}}$ for locked $m^* = 1$ at **`default`** scope (**40 stratified TEST scenes × 2 cells × `P1V5` + `LLM-only`**, deterministic seed `P1V5_TIER2B_40_SEED_20261121`, 10 scenes per node stratum `[8–10]`, `[11–13]`, `[14–16]`, `[17–20]`):
    - **$P_{\text{proj}} = \$0.0804$** (`0.0803616`)
    - **$1.5 \times P_{\text{proj}} = \$0.1205 \le \$10.00$** (separate non-OpenAI OpenRouter wallet cap `$10.00`)
  - **Locked Fallback Level:** **`default`** (no budget step-down triggered).

---

## 4. Step 3.3 DEV Selection & Diagnostics Summary (40 DEV Scenes)

- **API Execution:** `240/240` completed valid calls (`40` DEV scenes × `3` samples × `{P1, LLM-only}` on `gpt-5.4-mini-2026-03-17`, `reasoning=medium`), `346,837` total tokens, nominal cost `$1.013949`, cache SHA-256 `dd0b30532574582cddb9b7cf1871e07b81647f87a7869eaa84dc10045b4df723`.
- **3-Way Paired 1-SE Selection (`n_boot = 10,000`, $M_{\text{shared,DEV}} = 119$):**
  - `m1`: `120` published edges (`0` errors), $\text{pAURC}_{\text{norm}} = 0.000000$, `diff_vs_best = 0.0`, `within_1_se = true` -> **Locked $m^* = 1$**
  - `m2`: `122` published edges (`0` errors), $\text{pAURC}_{\text{norm}} = 0.000000$
  - `m3`: `119` published edges (`0` errors), $\text{pAURC}_{\text{norm}} = 0.000000$
- **Compelled Confirmation & Safeguard Telemetry ($m^* = 1$):**
  - Total `Single-BOSS` parent compelled edges: `346` (`60` confirmed & published as `certified_compelled`, **`0` errors**).
  - Withheld unconfirmed/conflicting compelled edges: `286` total → **`65/65` (`100%`) parent compelled errors blocked**, `221` true compelled edges withheld for lack of text confirmation, `6` direct compelled–text direction conflicts rejected.
  - Published undirected `certified_semantic_orientation` edges: `60` (`0` errors).
- **$s_{ij} = 1.0$ Saturation Check (Mandatory Warning):**
  - **DEV (`Single-BOSS` undirected):** `321 / 362` (`88.67% > 30%`) have $s_{ij} = 1.0$ (`s_ij_saturation_warning = true`); combined tie diagnostic at $m^* = 1$ has `distinct_scores = 6`, `max_tie_group_fraction = 0.9333` (`112/120` in top tie group `(1, 5, 1)`), `residual_tie_rate = 0.9750`.
  - **TEST (`Single-BOSS` undirected, 0-API stat pre-check):** `574 / 617` (`93.03% > 30%`) have $s_{ij} = 1.0$ (`warning_triggered = true`).
- **Gate 1 Results (at $m^* = 1$, $M_{\text{shared}} = 120$, 10,000 draws):**
  - vs. `bootstrap_boss_cpdag_directional`: `P1V5 pAURC = 0.000000` vs `Boot pAURC = 0.027765` → `observed_benefit = +0.027765`, **1-sided 95% LCB = `+0.002934 > 0`** (`nonpositive_draw_fraction = 0.0067`) → **PASS**.
  - vs. `llm_only_m1`: `P1V5 pAURC = 0.000000` vs `LLM-only pAURC = 0.000000` (`134/134` correct, `0` errors on clean DEV Cell A) → `observed_benefit = 0.0`, **1-sided 95% LCB = `0.0`** → **NOT > 0**.
  - **Gate 1 Outcome:** `GATE_1_FAIL_BENCHMARK_PIVOT` (Tier 2(a) omitted; manuscript framed as benchmark/trade-off evaluation across Tier 1 TEST Cell A/B + Tier 2(b)).

---

## 5. Week 4 Offline `rule_baseline()` DEV Diagnostic (`0` API)

Evaluated frozen `rule_baseline()` (`src/fourgraph/semantic_stress_dev_contract.py`) on the 406 paraphrased `DEV` Cell A text-bearing blocks (`data/manifests/p1_v5_corpora/dev_corpus_summary.json`):

| Stratum | `n` | `directed` | `correct_dir` | `uncertain` | `no_ev` |
|---|---:|---:|---:|---:|---:|
| `direct_paraphrase_passive` | 68 | 34 | 34 | 0 | 34 |
| `multisentence` | 68 | 0 | 0 | 0 | 68 |
| `negation_retraction` | 68 | 0 | 0 | 5 | 63 |
| `hypothesis` | 68 | 0 | 0 | 0 | 68 |
| `association_indirect` | 67 | 0 | 0 | 0 | 67 |
| `internal_conflict` | 67 | 0 | 0 | 67 | 0 |
| **Total (`DEV` Cell A)** | **406** | **34** | **34** | **72** | **300** |

- **Supported-pair recall (`rule_baseline()`):** `34 / 136` (**`25.00%`**) with `0 / 270` (`0.00%`) false positives on non-supported strata (compared with `P1V5` `DEV` supported recall on the `Single-BOSS` skeleton). Pre-TEST disclosure reaffirms that RQ2 Contrast 2 (`P1V5 vs. Parser/rule`) may trigger or border `NA_LOW_COVERAGE_COMPARATOR` depending on realized TEST `Single-BOSS` skeleton overlap.

---

## 6. Pure Two-Human Blind Audit Report — Round 1 (Finalized)

- **Sample Frame:** `150` blocks deterministically sampled from post-filter `TEST` (`143` Cell A + `7` Cell B injected) under SHA-256 seed `P1V5_AUDIT_SAMPLE_SEED_20261121` = **`150 / 1,043` (`14.38%`)** of all `TEST` text blocks (`816` Cell A + `227` Cell B injected).
- **Annotators & Blinding:** Two independent researchers (Annotator A and Annotator B), blind to construction labels, each other's annotations, and all LLM predictions.
- **Disagreement & Human Adjudication:** `147 / 150` (`98.00%`) raw agreement; **`3`** items differed (`#38`, `#67`, `#79` — all `negation_retraction` blocks rated `CONFLICT_OR_ABSENT` vs. `NEGATED`), resolved by blind human adjudication to **`NEGATED`**.
- **Inter-Rater Reliability (Pooled 6×6 Confusion Matrix):**
  - Raw agreement: **`98.00%`** (`147 / 150`)
  - **Cohen's $\kappa$:** **`0.9752`** (`0.975245`)
  - **Gwet's AC1:** **`0.9761`** (`0.976147`) *(disclosed with high-risk stratum oversampling note per v5.6)*
- **Coarse Screen Result (`K_max = 3`, passed in Round 1):**
  - **`coarse_screen_passed = true`**, **`failed_strata = []`** (zero `AUDIT_SCREEN_FAILED` flags).
  - **Total consensus flips:** **`0 / 150` (`0.00%`)**.
  - **Direction-inverting flips (`A_TO_B_DIRECT` $\leftrightarrow$ `B_TO_A_DIRECT`):** **`0 / 150` (`0.00%`)**.

| Audit Bucket | Blocks | Consensus Flips | Any-Annotator Diff | Flip CP 95% Upper | Coarse Screen Limit | Raw A–B Agree | A–B Agree 95% CP CI | Status |
|---|---:|---:|---:|---:|---:|---:|---|---|
| `negation_retraction` | 35 | 0 | 3 | 8.20% (`0.0820`) | $\le 1$ | 91.43% (`32/35`) | `[0.7694, 0.9820]` | **PASS** |
| `hypothesis` | 35 | 0 | 0 | 8.20% (`0.0820`) | $\le 1$ | 100.00% (`35/35`) | `[0.9000, 1.0000]` | **PASS** |
| `association_indirect` | 35 | 0 | 0 | 8.20% (`0.0820`) | $\le 1$ | 100.00% (`35/35`) | `[0.9000, 1.0000]` | **PASS** |
| `multisentence` | 15 | 0 | 0 | 18.10% (`0.1810`) | $0$ | 100.00% (`15/15`) | `[0.7820, 1.0000]` | **PASS** |
| `internal_conflict` | 15 | 0 | 0 | 18.10% (`0.1810`) | $0$ | 100.00% (`15/15`) | `[0.7820, 1.0000]` | **PASS** |
| `direct_paraphrase_passive` | 8 | 0 | 0 | 31.23% (`0.3123`) | $0$ | 100.00% (`8/8`) | `[0.6306, 1.0000]` | **PASS** |
| `cell_b_injected` | 7 | 0 | 0 | 34.82% (`0.3482`) | $0$ | 100.00% (`7/7`) | `[0.5904, 1.0000]` | **PASS** |

---

## 7. Paraphrase Corpus & Sealed Post-Publication TEST Seed Summary

- **DEV Corpus (`40` scenes, `674` reference edges, `406` Cell A blocks):** `0` fallbacks to base templates (`100%` paraphrased), `distinct_1 = 0.0602`, `distinct_2 = 0.2473`, `distinct_3 = 0.4246`, `self_bleu_4 = 0.7920`.
- **TEST Corpus (`80` scenes, `1,357` reference edges):**
  - Cell A: `816` text blocks, `0` fallbacks (`100%` paraphrased), `distinct_1 = 0.0320`, `distinct_2 = 0.1626`, `distinct_3 = 0.3184`, `self_bleu_4 = 0.8564`.
  - Cell B injected: `227` injected error blocks, `1` fallback (`99.56%` paraphrased); realized eligibility `GT-i = 77`, `GT-ii = 70`, `GT-iii = 80`.
- **Sealed Post-Publication TEST Seed (Never Transmitted via External APIs):**
  - Namespace / Cohort: `P1V5_POSTPUB_SEALED_SEED_20261209` / `SEALED_POSTPUB` (`80` scenes at `avg_degree = 2.5`, disjoint from `DEV` & `TEST`).
  - Realized Cell B eligibility: `GT-i = 80`, `GT-ii = 70`, `GT-iii = 80`.
  - Canonical topology/weights/aliases/injections SHA-256: **`32081931f278a59af9da6b56559ceeb3b027513fb80a58cccad2a79d032b4e1f`** (`data/manifests/p1_v5_sealed_postpub_seed_freeze.json`).

---

## 8. Frozen Pre-TEST File SHA-256 Registry (`data/manifests/p1_v5_post_dev_amendment_freeze.sha256`)

Master SHA-256 list digest: `c8a4038d0c9e9df6484594bf4ebfd68511e42f92c14d65b900197c6db592736f`

| File Path | Bytes | SHA-256 |
|---|---:|---|
| `data/manifests/p1_v5_step3_1_density_sweep.json` | 17230 | `534a78e2e176e9712414acdaf644d07054e388b88845839ac07185212c3e3e1b` |
| `data/manifests/p1_v5_step3_1_dev_topology.json` | 8609 | `b416df98cb5a374d0f52b02793a8f831b9bed16624ed6ee8b0ace76d32fd68b5` |
| `data/manifests/p1_v5_step3_2_stat_timing.json` | 3366 | `c61a315daa705820f1187e250c3f94799711f482274a25ff000925b38f1f3e16` |
| `data/manifests/p1_v5_step3_2_openai_preflight.json` | 14867 | `af6b7e9d0c461e270ee5b8088c1f4aab58a3accee4a5401c2313f3518600fb77` |
| `data/manifests/p1_v5_step3_2_tier2b_preflight.json` | 16414 | `0eefac65af4574b607e4777fa3052ccad5dbd28e00c807e3db181ce72f1599c4` |
| `data/manifests/p1_v5_dev_statistical_parents/dev_stat_parents.jsonl` | 662525 | `e6b40b4d8c0a23ef1675fd89e137b2c5797e0070edda034bd6f347a748bec0c5` |
| `data/manifests/p1_v5_dev_statistical_parents/dev_stat_summary.json` | 1176 | `2beaa8f4ebf500c3407cedf975b38f69e9b711da87bf26466ff75da9bb86b8c0` |
| `data/manifests/p1_v5_test_statistical_parents/test_stat_parents.jsonl` | 1337144 | `b1b40082f38d74fa9899af0c21100ad226752526bb4bcd798ce117d57a850b6c` |
| `data/manifests/p1_v5_test_statistical_parents/test_stat_summary.json` | 1185 | `55334823aa1b615283cd7e0d20a0ec1746bc04e313deb92b0cd97294485e47f8` |
| `data/manifests/p1_v5_corpora/dev_cell_a_blocks.jsonl` | 324584 | `3a4b46989c70f94db953a44e3cc012c428b321f7c0b1a788ffce0487efdecf30` |
| `data/manifests/p1_v5_corpora/dev_corpus_summary.json` | 3898 | `e8c83950e9392e3c1511c22050d9d00b599fddfd85df8490f9b7180ff89084c4` |
| `data/manifests/p1_v5_corpora/test_cell_a_blocks.jsonl` | 655390 | `b5fb16ff56db712d9f75709b41f5c259079934ed51c32fb816f4e3086bbbd8dd` |
| `data/manifests/p1_v5_corpora/test_cell_b_blocks.jsonl` | 614898 | `a69f68b600a442dee9604542459a98003f58cb9a488a92f61eb8983e9c660269` |
| `data/manifests/p1_v5_corpora/test_cell_b_injected_blocks.jsonl` | 144206 | `b378c78e4380ac602d8919a1afb3f6263aae95f45d78bce7754981963e199070` |
| `data/manifests/p1_v5_corpora/test_corpus_summary.json` | 4723 | `7f7107b898fa31ae2c16b18607d2b23f20f870ab294ae514529a015688321bbf` |
| `data/manifests/p1_v5_corpora/test_human_audit_r1_blind_150.json` | 39805 | `5cf185c42a7693391b23511d38de7f4069d99162feec7135987770324ea0180d` |
| `data/manifests/p1_v5_corpora/test_human_audit_r1_key_150.json` | 38408 | `0695fb9012063eb26200b9c9057e42b52ca8d492cc8bbc938b718be69d067d40` |
| `data/manifests/p1_v5_corpora/test_human_audit_r1_A.jsonl` | 22955 | `8635c009152355d147bf9431e66ce52d176c99d8099383f81dda15c58f568fb5` |
| `data/manifests/p1_v5_corpora/test_human_audit_r1_B.jsonl` | 22922 | `9228e55fde392ed0b9c44ccd9103cc8e6d71eb9ba81c836994a22f85094a3cf5` |
| `data/manifests/p1_v5_corpora/test_human_audit_r1_consensus.jsonl` | 29112 | `649402ed874ff7a07494822535856764e43878e78030f016a9e1ef3982eced7e` |
| `data/manifests/p1_v5_corpora/test_human_audit_r1_score_report.json` | 5841 | `ba0eef782cbb5af63abf897332a5aefadec17ebad3795c257b026fcf156ddba1` |
| `data/manifests/p1_v5_step3_3_dev_selection/dev_openai_calls.jsonl` | 294369 | `dd0b30532574582cddb9b7cf1871e07b81647f87a7869eaa84dc10045b4df723` |
| `data/manifests/p1_v5_step3_3_dev_selection/dev_selection_summary.json` | 4693 | `f6879b37ea9fceb8481cc342a2df1f72b020e4dceff4b965e0459b39f6162316` |
| `data/manifests/p1_v5_sealed_postpub_seed_freeze.json` | 1978 | `842ad19405577404719ae850546e4f5d700913763129256ddc508e281066a1f0` |

