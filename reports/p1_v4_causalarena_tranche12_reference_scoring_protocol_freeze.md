# P1V4 CausalArena tranche-12 reference-scoring protocol freeze

Status: **PASS — protocol frozen; reference scoring remains locked**.

- Exact inputs/reference containers: **12/12**, mapped by frozen node order.
- Frozen framework conditions: **8**.
- Reference member `g` decoded: **0**; metric rows computed: **0**.
- Primary metrics: skeleton precision/recall/F1 and graph validity.
- Explicit-direction precision/recall/F1 are reported separately; undirected CPDAG edges are not treated as direction claims.
- SHD after deterministic consistent-DAG extension is sensitivity-only.
- Pooled and equal-weight file-macro results use a registered 10,000-replicate paired file-cluster bootstrap CI.
- External PC, DAGMA, FoundCause and TabCausal must be rerun and prediction-frozen on these same 12 inputs before reference access. Published aggregate scores cannot be substituted.
- No tuning, condition selection, API calls, new fits, P1V4 Oracle or holdout access occurred.

Next gate: freeze matched-baseline predictions, then create a separate authorization to decode exactly these 12 reference graphs and score offline.
