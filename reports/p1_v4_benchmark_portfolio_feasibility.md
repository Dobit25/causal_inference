# P1V4 benchmark portfolio: offline feasibility checkpoint

Checkpoint: `P1_V4_BENCHMARK_PORTFOLIO_FEASIBILITY_FREEZE`.

**Audit verdict: PASS for classifying feasibility; no benchmark is execution-ready.** The machine-readable [configuration](../configs/p1_v4_benchmark_portfolio_feasibility.yaml) and [audit](../data/manifests/p1_v4_benchmark_portfolio_feasibility_audit.json) deliberately separate source identity from content-hash and exact-scene freezes. This checkpoint did not download datasets, generate scenes, run fits, call a semantic provider, or change P1V4 validation/holdout.

## Contract and baselines

The frozen P1V4 contract remains Mini-medium, six sentence-ID prompts, pair-level evidence validation, `VERY_HIGH/HIGH` automatic, `MEDIUM` review-only, `UNCERTAIN/CONFLICT` abstain, Constrained-BOSS primary, Constrained-FGES robustness, and no primary Meek closure. The tested semantic limit is seven nodes and 21 candidate pairs. A benchmark with more nodes or different prose cannot silently inherit this contract. Compare parent-only, Mini-only, naïve hybrid and selective hybrid on the same inputs and scoring denominator. The exact naïve-hybrid rule remains pending amendment, so no full-pipeline comparison is authorized.

| Benchmark | What is fixed now | Feasibility result | Required before any run |
| --- | --- | --- | --- |
| **CausalDS fresh** | Existing archived code commit `c74671d0…`, dataset manifest and archive hashes. All 100 released scene IDs are inventoried. | Of the released scenes, exactly **33** meet the previously used clean/no-latent/≤7-node graph subset, and **all 33 already belong to P0**. Thus there are **zero unexposed released scenes under this subset**; a supposedly fresh released test would be misleading. The story is generator-grounded, not an independent real-world document. | Audit the pinned generator on genuinely new seeds, register exact new IDs/seeds before generation, check source/story duplication and P1V4 sentence-ID conformance. Do not relabel old P0 scenes. |
| **CausalArena** | Candidate source and public semantic-operational, observation-only slice are identified. | No local release bytes/revision, exact scene list, node/pair inventory, observation-only mapping, or graph/input separation has been audited. Its node/edge semantics are not automatically a public story independent of the scoring graph. | Pin an immutable release and file hashes, register exact eligible scene IDs before scoring, audit node count/data type and public semantic input separately. Start statistical-only unless a legitimate non-leaking text contract passes. |
| **Causal Chambers light tunnel** | Candidate dataset `lt_interventions_standard_v1` and observational-only intent are identified. | No exact artifact/revision, experiment subset, node/pair inventory or local hash is pinned. It has no ready-made independent P1V4 story. | Pin source files and observational experiment IDs, exclude interventional rows from discovery, check graph size, data assumptions and adapter; initial scope is statistical-only. Any semantic study requires a separate independent-text amendment. |

These are **three feasibility candidates, not three passed benchmarks**. CausalDS is the closest full-pipeline substrate but its released compatible scenes are already exposed. CausalArena offers cross-generator testing if its input and reference roles can be separated. Causal Chambers provides real physical data without a biology-specific corpus, initially for statistical discovery. A single physical system cannot supply a scene-clustered precision certificate.

## Next gate

The next checkpoint should acquire and hash-pin *one* source release at a time and freeze exact eligibility/IDs **without running the framework**. Start with a fresh CausalDS generator/identity audit if the goal is an end-to-end benchmark; otherwise start with CausalArena or Causal Chambers as a statistical-only external check. Only after source, scope, text and baseline audits pass may a separate execution protocol be registered. The corrected P1V4 validation look160 remains descriptive, and the P1V4 holdout remains sealed.

Read-only replay: `D:\Coding\Anaconda\envs\cau\python.exe scripts\check_p1_v4_benchmark_portfolio_feasibility.py --check`.
