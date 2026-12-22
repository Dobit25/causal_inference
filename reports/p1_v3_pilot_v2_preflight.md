# P1-v3 runtime/cost pilot v2 preflight freeze

The preflight freezes six synthetic pilot scenes, 18 story inputs, immutable stable-pair tables and exactly 108 whole-graph prompts. It also freezes 12 smoke calls: all P1–P6 prompts for `SYNPILOT004/full` (5 nodes) and `SYNPILOT006/ambiguous` (7 nodes). Smoke responses must be reused by the later full-108 run.

The runner uses GPT-5.4 Nano snapshot `gpt-5.4-nano-2026-03-17`, Structured Outputs, reasoning effort `none`, temperature 0, default service tier, no storage and 2,000 maximum output tokens. SDK retries are disabled. Only 429/5xx/connection/timeout failures may receive up to two logged application retries; parsed pair/quote/direction failures are terminal and receive no corrective prompt. The global ceiling is 120 provider attempts, pacing is 18 RPM and the hard internal cost cap remains USD 1.50.

The existing rate card is pinned, but the previous project-spend attestation is stale. A fresh balance attestation and separate live-authorization checkpoint are mandatory before smoke. This freeze called no API/model, ran no BOSS/bootstrap, generated no successor scene and accessed no historical cohort or final holdout.
