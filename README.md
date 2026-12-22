# P1V5 v5.6 — Selective Causal Orientation with Immutable CPDAG & Semantic Evidence

This `dev-clean` branch provides a **clean, self-contained, reproducible snapshot** of the preregistered **P1V5 v5.6** study (pruned from the full archival history on `dev`, while preserving byte-exact OSF SHA-256 anchors and all P1V5 code, tests, caches, and reports).

- **OSF Post-DEV Amendment:** [`DOI 10.17605/OSF.IO/G5FXJ`](https://osf.io/g5fxj/) (`2026-12-09`)
- **Preregistration Chain (Git tags on `dev`):** `p1v5-v5.6-predev-osf1` → `p1v5-v5.6-amendment0` → `p1v5-v5.6-amendment1` → `p1v5-v5.6-postdev-amendment`
- **Confirmatory Status:** `GATE_2_COMPLETE_BENCHMARK_TRADEOFF_LOCKED` (`80` independent `TEST` scenes, `1,357` ground-truth DAG edges)
- **Reports & Drafts:**
  - Confirmatory Gate 2 Report (EN): `reports/paper/p1_v5_gate2_confirmatory_results_report.md`
  - OSF Post-DEV Amendment (EN): `reports/paper/p1_v5_osf_post_dev_amendment.md`
  - TMLR Manuscript Draft for Mentor Review (VI): `reports/paper/report_draft.pdf` (`report_draft.html`, `p1_v5_fig1..3_vi.svg`)
  - Standalone Markdown Walkthrough of the Draft (VI): `explain_report.md`

---

## Headline Confirmatory Results (`TEST`, 80 Scenes, 1,357 Edges)

| Condition / Model | Method | Published | Errors | Selective Risk | Key Finding |
|---|---|---:|---:|---:|---|
| **Cell A (Clean Text)** — `gpt-5.4-mini` | `P1V5 (Single-BOSS)` | 225 | 3 | **1.33%** | Blocks 165/167 compelled errors; reversible acc **99.10%** (`110/111`) |
| **Cell A (Clean Text)** — `gpt-5.4-mini` | `LLM-only (m*=1)` | 267 | 0 | **0.00%** | Clean-text leader (`0%` UDR); 0/5 primary Cell A contrasts favor P1V5 |
| **Cell A (Clean Text)** — Ablation | `confirmation_off` | 911 | 168 | **18.44%** | **13.8×** higher risk without compelled confirmation |
| **Cell A (Clean Text)** — Baseline | `Naive hybrid` | 1,417 | 414 | **29.22%** | 19 compelled overrides; **20/80 (25%) cyclic graphs** |
| **Cell B (227 Injected Errors)** — `gpt-5.4-mini` | `LLM-only` | 422 | 226 | **53.55%** | Publishes **226/227 (99.6%)** injected false claims |
| **Cell B (227 Injected Errors)** — `gpt-5.4-mini` | **`P1V5 (Single-BOSS)`** | **213** | **69** | **32.39%** | Cuts injected wrongs to **69/227 (30.4%)**; blocks **42/42 (100%)** tie-group conflicts |
| **Tier 2(b) Cell B (40 Scenes)** — `claude-haiku-5.5` (ZDR) | `LLM-only` → **`P1V5`** | 218 → **107** | 115 → **34** | 52.75% → **31.78%** | **ΔpAURC = +0.2516** (LCB 98.33% = **+0.1658 > 0**); total Tier 2(b) spend `$0.0925` |

---

## Quick Start — 3-Level Reproducibility Guide

### Environment Setup

For **Level 1 (Offline Verification & Replay)**, only Python 3.12 with standard scientific packages (`numpy`, `scipy`, `matplotlib`, `pytest`) is required:

```bash
# Option A: Use the locked Conda environment (Windows)
conda create -n cau --file configs/p1_v5_amendment0_cau_win64.explicit.txt

# Option B: Lightweight pip install for Level 1 offline verification & replay
pip install -r configs/p1_v5_amendment0_fixture_requirements.txt matplotlib
```

### Level 1 — Offline Verification & Replay (`0 USD`, Python-only)

Verifies all OSF SHA-256 manifests (`35/35` Amendment 1, `24/24` Post-DEV OSF including `SEALED_POSTPUB`, `25/25` v5.6 review package, and all frozen TEST caches), runs the complete P1V5 `pytest` suite (`22` test files), replays one-shot Gate 2 confirmatory scoring from frozen caches confirming **bit-exact SHA-256 identity** with `test_confirmatory_results.json`, and runs offline dry-runs of the Tier 1 and Tier 2(b) runners:

```bash
# Full Level 1 verification (~6–7 minutes due to 10,000-draw equivalence checks)
python scripts/reproduce_p1_v5.py --level 1

# Quick Level 1 verification (~20–30 seconds; skips the slow 10,000-draw equivalence file)
python scripts/reproduce_p1_v5.py --level 1 --fast

# Strict check including optional local data/raw/ binaries (Tetrad JAR + 50 CausalArena .npz)
python scripts/reproduce_p1_v5.py --level 1 --require-raw
```

### Level 2 — Offline Statistical Discovery & Local Corpus Re-run (`0 USD`)

Re-computes the zero-API statistical parents (`Single-BOSS`, `Bootstrap-BOSS B=200`, `PC`, `FGES`, `MMPC`, `Constrained-BOSS`) and/or local paraphrased corpora. Requires:
1. Pinned Tetrad JAR at `data/raw/t05/py-tetrad/pytetrad/resources/tetrad-current.jar` (`SHA-256: 5A3BA56A...C1A7051`) and JVM (`JPype1`).
2. `R 4.4.3` with `bnlearn 5.3-20260901`.
3. Local Ollama (`0.40.18+`) serving `qwen2.5:7b-instruct-q4_K_M` (for corpus paraphrasing).

```bash
# Inspect prerequisites and print exact commands (does not modify frozen manifests)
python scripts/reproduce_p1_v5.py --level 2

# Execute into an isolated directory (never overwrites frozen OSF manifests)
python scripts/reproduce_p1_v5.py --level 2 --execute --out-root repro_runs/level2
```

### Level 3 — Full Live API Re-run (User API Keys Required)

Copy `.env.example` to `.env` and fill in `OPENAI_API_KEY` and/or `OPENROUTER_API_KEY` (never commit `.env`):

```bash
# Check key presence, validate all 480 + 160 payloads offline (0 API), and print gated commands
python scripts/reproduce_p1_v5.py --level 3 --out-root repro_runs/level3
```

> **Sealed Post-Publication Seed:** `data/manifests/p1_v5_sealed_postpub_seed_freeze.json` (`P1V5_POSTPUB_SEALED_SEED_20261209`) is pinned in the 24-file OSF Post-DEV manifest for hash verification only and is strictly excluded from all live API scripts.

---

## Clean Repository Layout

```text
.
├── configs/                 # P1V5 environment locks, schemas, and 2 OSF-pinned legacy configs
├── data/manifests/          # Frozen DEV/TEST stat parents, corpora, human audit, Tier 1/2(b) caches,
│                            # Gate 2 results, OSF SHA-256 registries, and compact phase summaries
├── reports/paper/           # Preregistration v5.1–v5.6, OSF amendments, Gate 2 report, TMLR draft (VI)
├── scripts/                 # Unified `reproduce_p1_v5.py`, OSF verifiers, runners, and draft builder
├── src/fourgraph/           # P1V5 core modules (`p1_v5_*.py`) + pinned/shared graph & Tetrad modules
├── tests/                   # Complete P1V5 unit, conformance, provenance, and equivalence tests (22 files)
├── explain_report.md        # Complete readable Markdown walkthrough of `reports/paper/report_draft.pdf`
├── p1v5_build_process.md    # Detailed engineering & sign-off log through PASS_VERIFY
├── .env.example             # API key template for Level 3 live re-runs
└── pyproject.toml / environment.yml / environment.lock
```

> **Note on Simulation Raw Logs & Archival History:**
> - Raw `.jsonl` logs from the 147,098 null-simulation studies (`~293 MB`) are intentionally omitted from Git; the compact verified summaries (`nominal_summary.json`, `cal_summary.json`, `verify_summary.json`), simulation harness code, and phase reports are included so the simulation remains fully reproducible from `PCG64` seeds.
> - Historical P0 / P1 / P1-v3 / P1-v4 artifacts are preserved untouched on the `dev` branch along with all signed OSF Git tags; only minimal files strictly required by `scripts/verify_p1_v5_6_package.py` or imported by `p1_v5_*.py` are retained here.
> - To export a double-blind TMLR submission archive from this branch without commit history or author metadata, create an orphan export from `dev-clean` and strip identifying links/names in `README.md` and manuscript metadata.
