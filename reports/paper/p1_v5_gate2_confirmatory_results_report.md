# P1V5 v5.6 — Gate 2 Confirmatory TEST Results & Claim–Evidence Matrix

**Status:** `GATE_2_COMPLETE_BENCHMARK_TRADEOFF_LOCKED`  
**OSF Post-DEV Amendment:** `DOI 10.17605/OSF.IO/G5FXJ` (`https://osf.io/g5fxj/`, registered `2026-12-09`)  
**Cohort:** `80` independent synthetic linear non-Gaussian SCM `TEST` scenes (`8–20` nodes, `N = 1,000`, `avg_degree = 2.5`, `B = 200`, locked `m* = 1`, `1,357` ground-truth DAG edges) × 2 paired cells (`Cell A`: clean paraphrased partial text; `Cell B`: controlled factual error injection).  
**Evaluated Primary Reader (Tier 1):** `gpt-5.4-mini-2026-03-17` (`reasoning = medium`; `480/480` calls valid, `760,485` tokens, `\$2.2852` nominal spend).  
**Evaluated Secondary Reader (Tier 2(b)):** `anthropic/claude-haiku-5.5` (`Google` ZDR route, `160/160` calls valid, `339,055` tokens, `\$0.0925` nominal spend on `40` stratified TEST scenes).  
**Machine-Readable Scorer Output:** `data/manifests/p1_v5_confirmatory_test_scoring/test_confirmatory_results.json` (generated via audited Amendment 1 kernels `score_cell_a`, `sensitivity`, `descriptive_tables`, `parent_direction_report`).

---

## 1. Gate 2 Claim–Evidence Matrix (Strict v5.6 Contrast-Wise Rules)

| Family | Contrast | Decision Tail (`PASS_VERIFY` / Nominal) | Point Estimate | LCB | `NA` Reason / Status | Claim Authorization |
|---|---|---|---|---|---|---|
| **RQ1 (Cell A)** | Contrast 1: `P1V5 vs Boot-CPDAG-dir` | `3/200` (`1/60`) | `+0.003530` (`shared=225`, `guar=60/80`) | `-0.024334` (`-0.024020`) | `null` | **DO NOT CLAIM SUPERIORITY** (inconclusive / non-significant) |
| **RQ1 (Cell A)** | Contrast 2: `P1V5 vs LLM-only` | `3/200` (`1/60`) | `-0.015101` (`shared=225`, `guar=0/80`) | `null` | `NA_INSUFFICIENT_SHARED_DOMAIN` | **NA / DESCRIPTIVE ONLY** (`LLM-only` `0/267` errors vs `P1V5` `3/225`) |
| **RQ1 (Cell A)** | Contrast 3: `P1V5 vs LLM-as-prior` | `3/200` (`1/60`) | `null` | `null` | `NA_NO_MATCHED_PRIOR_POINT` | **NA / DESCRIPTIVE ONLY** (all prior thresholds `1,016–1,023` > `P1V5` `225`) |
| **RQ2 (Cell A)** | Contrast 1: `P1V5 vs LLM-only` (`ΔUDR`) | `1/40` | `-0.000867` (`-1/1153`, `C_match=222`) | `-0.002755` (`-1/363`) | `null` | **DO NOT CLAIM SUPERIORITY** (`LLM-only` `0/1,153` non-supported FP vs `P1V5` `1/1,153`) |
| **RQ2 (Cell A)** | Contrast 2: `P1V5 vs Parser/rule` (`ΔUDR`) | `1/40` | `-0.000236` (`yield=53 < 56`) | `null` | `NA_LOW_COVERAGE_COMPARATOR` | **NA / DESCRIPTIVE ONLY** (`rule_baseline` `53/222 = 23.87% < 25%` floor) |
| **RQ1 Secondary** | Reversible accuracy vs `50%` chance | `95%` scene bootstrap CI | **`99.10%`** (`110/111`) | CI `[97.20%, 100.00%]` | Descriptive (`617` parent-reversible pairs) | **Strong descriptive finding:** resolves Markov-equivalent pairs nearly error-free |
| **Cell B (Descriptive)** | `LLM-only` vs `P1V5` under factual errors | — | Risk **`53.55%`** → **`32.39%`** (`226/227` vs `69/227` injected wrong published) | — | Descriptive 3×4 Axis B table | **Core Cell B benchmark finding** (replicated on Tier 2(b) `Haiku-5.5`) |
| **Tier 2(b) (`Haiku-5.5`)** | 40 stratified TEST scenes (Cell A & Cell B) | — | Cell A: `0/117` errors; Cell B: `ΔpAURC = +0.2516` vs `LLM-only` | Cell B LCB98.33% = **`+0.1658 > 0`** | Unconditional robustness | **Replicates Cell A low risk & Cell B error-safeguard advantage** |

---

## 2. RQ1 & Cell A Detailed Confirmatory Findings (80 Scenes, 1,357 SCM Edges)

### 2.1. Full-Domain Operating Points on Cell A (`m* = 1`)

| Method | Published | Correct | Errors | Coverage (`pub / 1,357`) | Selective Risk (`err / pub`) | Precision | Ref. Recall | Notes |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **`P1V5 (Single-BOSS)` (Primary)** | `225` | `222` | **`3`** | `16.58%` | **`1.33%`** (`1/75`) | **`98.67%`** | `16.36%` | Blocks `165` compelled errors; `521` true withheld |
| `P1V5 (Constrained-BOSS)` | `228` | `225` | **`3`** | `16.80%` | **`1.32%`** | **`98.68%`** | `16.58%` | Slightly higher recall, identical error count |
| `LLM-only (m*=1)` | `267` | `267` | **`0`** | `19.68%` | **`0.00%`** | **`100.00%`** | `19.68%` | Clean-text leader (`0` errors on clean Cell A) |
| `Skeleton_Oracle (Cell A)` | `251` | `251` | **`0`** | `18.50%` | **`0.00%`** | **`100.00%`** | `18.50%` | Ceiling without BOSS skeleton false/missed edges |
| `Parser/rule (rule_baseline)` | `53` | `53` | **`0`** | `3.91%` | **`0.00%`** | **`100.00%`** | `3.91%` | `0` recall on paraphrased `multisentence` (`0/131`) |
| `Boot-CPDAG directional` | `1,400` | `1,112` | **`288`** | `103.17%` | **`20.57%`** | `79.43%` | `81.95%` | Non-selective high coverage, high error tail |
| `LLM-as-prior L1` (`v >= 5`) | `1,016` | `885` | **`131`** | `74.87%` | **`12.89%`** | `87.11%` | `65.22%` | Lowest prior coverage still >4.5× `P1V5` |
| `LLM-as-prior L2` (`v >= 4`) | `1,023` | `887` | **`136`** | `75.39%` | **`13.29%`** | `86.71%` | `65.37%` | Highest coverage prior threshold |
| `LLM-as-prior L3/L4/L5` (`v>=1..3`) | `1,021` | `886` | **`135`** | `75.24%` | **`13.22%`** | `86.78%` | `65.29%` | `L4`, `L5` identical edge sets to `L3` |
| `Naive hybrid` (`Single-BOSS`) | `1,417` | `1,003` | **`414`** | `104.42%` | **`29.22%`** | `70.78%` | `73.91%` | **`19` compelled overrides**, **`20/80` cyclic graphs** (`70` cyclic edges) |
| `Ablation: confirmation_off` | `911` | `743` | **`168`** | `67.13%` | **`18.44%`** | `81.56%` | `54.75%` | Exposes `165` extra compelled errors (`13.8×` higher risk!) |
| `Ablation: no_s_ij` | `225` | `222` | `3` | `16.58%` | `1.33%` | `98.67%` | `16.36%` | Identical to `P1V5` (consistent with `93%` `s_ij=1` saturation) |

### 2.2. Pure Statistical Discovery Baselines (Cell A)

| Engine | Directed Pub | Directed Correct | Directed Errors | Undirected Retained | Directed Risk | Skeleton TP / FP / FN |
|---|---:|---:|---:|---:|---:|---|
| `Single-BOSS` | `800` | `633` | `167` | `617` | `20.88%` | `1,321` / `96` / `36` |
| `Constrained-BOSS` (`3/5` mask) | `725` | `594` | `131` | `585` | `18.07%` | `1,309` / `1` / `48` |
| `PC` (`FisherZ, alpha=0.01`) | `746` | `602` | `144` | `548` | `19.30%` | `1,288` / `6` / `69` |
| `FGES` (`SemBicScore`) | `1,053` | `686` | `367` | `464` | `34.85%` | `1,333` / `184` / `24` |

### 2.3. Compelled vs. Reversible Stratification (Cell A Descriptive)
- **`Single-BOSS` Compelled (`800` eligible pairs):** `P1V5` confirms & publishes **`114` (`112` correct, `2` errors; precision `98.25%`)**, blocks **`165 / 167` compelled errors** (with `19` direct compelled–text direction conflicts), and withholds `521` unconfirmed true compelled pairs.
- **`Single-BOSS` Reversible (`617` eligible pairs — unidentifiable from data alone):** `P1V5` orients **`111` pairs (`18.0%`)** at **`110 / 111 = 99.10%` accuracy** (`+49.10 pp` over `50%` chance, 95% scene bootstrap CI **`[97.20%, 100.00%]`**).

---

## 3. RQ2 Axis A (Clean Text Filtering) & Preregistered Sensitivity

- **Matched UDR (`C_match = 222` on `1,153` non-supported `Single-BOSS` pairs):**
  - `P1V5`: `1 / 1,153` (`UDR = 0.0867%`), matched supported precision `111/112` (`99.11%`).
  - `LLM-only`: `0 / 1,153` (`UDR = 0.0000%`), matched supported precision `100.00%`.
  - `Parser/rule`: `0 / 1,153` (`UDR = 0.0000%`), triggered **`NA_LOW_COVERAGE_COMPARATOR`** (`53` vs threshold `56`, `C_match = 53`, expected P1V5 matched non-supported = `53/195 = 0.2718`).

| Axis A Stratum (`Single-BOSS` Queried Pairs = `1,417`) | Pairs | `P1V5` Pub (Prec / Recall / UDR) | `LLM-only` Pub (Prec / Recall / UDR) | `Parser/rule` Pub (Prec / Recall / UDR) |
|---|---:|---|---|---|
| `paraphrase` | 133 | `118` (`100%` / `88.7%` / —) | `133` (`100%` / `100%` / —) | `53` (`100%` / `39.8%` / —) |
| `multi_sentence` | 131 | `106` (`98.1%` / `79.4%` / —) | `127` (`100%` / `96.9%` / —) | `0` (`—` / `0.0%` / —) |
| `negation` | 135 | `0` (`0.0%` UDR) | `0` (`0.0%` UDR) | `0` (`0.0%` UDR) |
| `hypothesis` | 132 | `0` (`0.0%` UDR) | `0` (`0.0%` UDR) | `0` (`0.0%` UDR) |
| `association` | 128 | `0` (`0.0%` UDR) | `0` (`0.0%` UDR) | `0` (`0.0%` UDR) |
| `conflict` | 134 | `0` (`0.0%` UDR) | `0` (`0.0%` UDR) | `0` (`0.0%` UDR) |
| `absent` | 624 | `1` (`0.16%` UDR; false orientation) | `0` (`0.0%` UDR) | `0` (`0.0%` UDR) |

- **Sensitivity & Tipping Point $\rho^*$ (Descriptive):**
  - Audited overlap inside `Single-BOSS` queried skeleton: **`137 / 143` Cell A audited blocks** (`6` absent/missed by `Single-BOSS` skeleton).
  - **`direction_inversions = 0`**, **`consensus_flips = 0`** across all 150 audited blocks: `rq2_corrected` and `rq2_excluded` (`80` scenes) reproduce primary RQ2 estimates identically (`-0.000867`, LCB `-0.002755`).
  - `rq1_clean` (`62` audited scenes with zero inversions): `rq1_bootstrap` effect `-0.009986` (`NA` `null`), `rq1_llm_only` `-0.018240` (LCB `-0.043487`).
  - `rq2_verified` (`137` human-verified pairs, `22` supported / `115` non-supported): `P1V5` and `LLM-only` both match at `16` supported yield with **`0` non-supported errors (`effect = 0.0`)**.
  - Tipping-point $\rho^*$: `not applicable: primary not favorable` (since primary RQ2 contrasts were not favorable).

---

## 4. Axis B — Graph–Text Safeguards Under Cell B Error Injection (`80` Scenes, `227` Injected Errors)

### 4.1. Overall Cell B Performance (`gpt-5.4-mini-2026-03-17`, `m* = 1`)

| Method | Published | Correct | Errors | Coverage | Selective Risk | Precision |
|---|---:|---:|---:|---:|---:|---:|
| **`P1V5 (Single-BOSS)`** | `213` | `144` | **`69`** | `15.70%` | **`32.39%`** | **`67.61%`** |
| `P1V5 (Constrained-BOSS)` | `229` | `149` | `80` | `16.88%` | `34.93%` | `65.07%` |
| `Skeleton_Oracle (Cell B)` | `225` | `146` | `79` | `16.58%` | `35.11%` | `64.89%` |
| `Parser/rule (Cell B)` | `79` | `42` | `37` | `5.82%` | `46.84%` | `53.16%` |
| **`LLM-only (Cell B)`** | `422` | `196` | **`226`** | `31.10%` | **`53.55%`** | **`46.45%`** |

### 4.2. Preregistered 3 × 4 Axis B Cross-Tabulation (`227` Injected Edges) & Wrong-Publication Comparison

| Insertion Class | `total` | `Est-compelled` | `Est-reversible-conflict` | `Est-reversible-compatible` | `Not-queried` | `P1V5` Wrong Pub | `LLM-only` Wrong Pub | `Oracle` Wrong Pub | `Parser` Wrong Pub |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`GT-i`** (compelled contradiction) | **77** | `65` | `3` | `6` | `3` | **`9 / 77` (`11.7%`)** | **`77 / 77` (`100.0%`)** | `0 / 77` | `3 / 77` |
| **`GT-ii`** (reversible local conflict) | **70** | `20` | `21` | `28` | `1` | **`28 / 70` (`40.0%`)** | **`69 / 70` (`98.6%`)** | `32 / 70` | `16 / 70` |
| **`GT-iii`** (Markov-compatible) | **80** | `32` | `18` | `28` | `2` | **`32 / 80` (`40.0%`)** | **`80 / 80` (`100.0%`)** | `47 / 80` | `18 / 80` |
| **Total (`Cell B` Injected)** | **227** | **117** | **42** | **62** | **6** | **`69 / 227` (`30.4%`)** | **`226 / 227` (`99.6%`)** | **`79 / 227` (`34.8%`)** | **`37 / 227` (`16.3%`)** |

- **Outcome Fate Breakdown (`P1V5` on the `227` injected edges):**
  - **`Est-compelled` (`117`):** `104` blocked/abstained, `2` published true direction, `11` published wrong injected direction (where `Single-BOSS` itself had compelled the reversed edge).
  - **`Est-reversible-conflict` (`42`):** **`42 / 42` (`100%`) blocked** by tie-group feasibility checking against parent CPDAG / accepted neighbors.
  - **`Not-queried` (`6`):** **`6 / 6` (`100%`) withheld** (excluded from statistical skeleton).
  - **`Est-reversible-compatible` (`62`):** `58` published wrong injected direction (empirical irreducible compatibility floor), `3` abstained, `1` published true.
- **Compelled Confirmation on Cell B (`800` `Single-BOSS` compelled pairs):** `101` certified (`90` correct, `11` errors), `156` compelled errors blocked (`116` direct compelled–text conflicts), `543` true compelled withheld.

---

## 5. RQ3 Nominal Cost & Tier 2(b) Secondary-Family Reader (`anthropic/claude-haiku-5.5`)

### 5.1. Nominal Cost per Correct Published Direction (`\$ USD`)

| Condition / Model | Total API Cost (`\$`) | Correct Directions | Nominal Cost / Correct Direction (`\$`) |
|---|---:|---:|---:|
| Tier 1 `gpt-5.4-mini` — `P1V5` Cell A (`80` scenes) | `\$0.5070` | `222` | **`\$0.002284`** |
| Tier 1 `gpt-5.4-mini` — `P1V5` Cell B (`80` scenes) | `\$0.4714` | `144` | **`\$0.003274`** |
| Tier 1 `gpt-5.4-mini` — `LLM-only` Cell A (`80` scenes) | `\$0.1838` | `267` | **`\$0.000689`** |
| Tier 1 `gpt-5.4-mini` — `LLM-only` Cell B (`80` scenes) | `\$0.1921` | `196` | **`\$0.000980`** |
| **Tier 2(b) `claude-haiku-5.5` (`Google` ZDR, `40` scenes × `2` cells × `{P1, LLM-only}`)** | **`\$0.0925`** | `190` (`P1V5` A+B) | **`\$0.000487`** |

### 5.2. Tier 2(b) (`anthropic/claude-haiku-5.5`) Replication Across `40` Stratified TEST Scenes (`678` SCM Edges/Cell)

| Cell | Method | Published | Correct | Errors | Coverage | Risk | Shared pAURC Contrast (10,000 draws) |
|---|---|---:|---:|---:|---:|---:|---|
| **Cell A** | **`P1V5 (Single-BOSS)`** | `117` | `117` | **`0`** | `17.26%` | **`0.00%`** | vs `Boot`: `0.0000` vs `0.0128` (`Δ=+0.0128`, LCB95=`0.0`); vs `LLM-only`: tie `0.0000` |
| **Cell A** | `LLM-only` | `132` | `132` | **`0`** | `19.47%` | **`0.00%`** | Blocks `85/85` compelled errors via confirmation (`56` certified compelled) |
| **Cell A** | `Boot-CPDAG-dir` | `709` | `564` | **`145`** | `104.57%` | **`20.45%`** | — |
| **Cell B** | **`P1V5 (Single-BOSS)`** | `107` | `73` | **`34`** | `15.78%` | **`31.78%`** | vs `LLM-only` (`shared=107`): `0.4009` vs `0.6525` (**`Δ=+0.2516`**, **LCB 98.33% = `+0.1658 > 0`**, `0/10,000` nonpos!) |
| **Cell B** | `LLM-only` | `218` | `103` | **`115`** | `32.15%` | **`52.75%`** | Fails catastrophically on injected errors (`115/218` wrong!) |
| **Cell B** | `Parser/rule` | `45` | `24` | `21` | `6.64%` | `46.67%` | `59` compelled–text conflicts flagged by `Haiku-5.5` |

---

## 6. Synthesis for TMLR Manuscript Framing (`GATE_2` Summary)

1. **Faithful Preregistered Null/Inconclusive Primary RQ1/RQ2 on Clean Cell A:** Strong frontier/mini extractors (`gpt-5.4-mini-2026-03-17` and `anthropic/claude-haiku-5.5`) achieve `0.00%` error and `0.00%` UDR when passages are factually clean (`Cell A`), leaving no clean-text selective-risk margin for `P1V5` (`1.33%` risk, `0.087%` UDR) over `LLM-only` (`0%` risk) or the top prefix of `Boot-CPDAG-dir`, while `LLM-as-prior` and `Parser/rule` hit prespecified `NA` domain/coverage guards.
2. **Compelling Benchmark Trade-Off Demonstrated Across 3 Axes:**
   - **vs. Statistical Discovery & Naive Hybrids (`Cell A`):** `P1V5` reduces selective risk by an order of magnitude (`1.33%` vs `18.07%–34.85%` pure statistical CPDAGs, `20.57%` `Boot-CPDAG`, `29.22%` `Naive hybrid` with `25%` cyclic scenes, `18.44%` `confirmation_off`) and resolves Markov-reversible pairs at **`99.10%` (`110/111`) accuracy** vs `50%` statistical chance.
   - **vs. Text-Only LLMs Under Textual Corruption (`Cell B`):** When passages contain injected causal errors, `LLM-only` publishes **`226 / 227` (`99.6%`)** of false claims (`53.55%` selective risk on Tier 1; `52.75%` on Tier 2(b)), whereas `P1V5`'s immutable CPDAG confirmation and global tie-group consistency cut published injected wrongs to **`69 / 227` (`30.4%`)**, lowering risk by **`~21 percentage points`** (`32.39%` Tier 1; `31.78%` Tier 2(b) with **LCB 98.33% = `+0.1658 > 0`** for `ΔpAURC` over `LLM-only`).

