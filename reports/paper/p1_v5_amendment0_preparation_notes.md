# Amendment 0 preparation — candidate clarification, not an amendment

Owner-approved pre-simulation interpretation of the signed v5.6 protocol (OSF cjby9). This note does not create or submit Amendment 0 or authorize execution. If the scorer specification and protocol conflict, the signed protocol controls. No endpoint, denominator, threshold or comparator input is changed.

| Method | Bound to prescribed parent for RQ1? | Publication handling |
|---|---|---|
| P1V5 | Yes, designated Single-BOSS primary or Constrained-BOSS secondary | Block outside its own parent |
| Bootstrap directional | Yes, Single-BOSS | Block outside parent |
| Parser/rule | Yes, Single-BOSS | Block outside parent |
| Naive hybrid | Yes, Single-BOSS | Block outside parent |
| LLM-only | No | Check valid scene endpoints and acyclicity; score against SCM without a parent MEC check |
| LLM-as-prior | No Single-BOSS skeleton restriction | Validate its own constrained-fit output and threshold identity; score against SCM |

All admissible RQ1 outputs are scored against SCM, including false adjacencies as errors. RQ2 projects eligible comparator outputs onto the same queried primary skeleton pairs in Cell A before matched-yield scoring; this does not make an unbound RQ1 output invalid. LLM-as-prior is not an RQ2 primary contrast.

Protocol anchors in p1_v5_preregistration_draft_v5_6.md: §1 defines errors to include “wrong direction or off-skeleton false adjacency” and uses total ground-truth directed edges for coverage. §2 says LLM-only runs on “passage text alone” and uses a “cycle-free tie-group feasibility check”; the prior uses “new constrained `BOSS` fits.” The scorer specification’s out-of-parent rejection is therefore applied only where a parent is prescribed. §1 RQ2 scopes the comparison to queried Single-BOSS skeleton edges.

Boundary fixture: B→C is in SCM but not in the primary skeleton, so it earns credit for LLM-only and prior in RQ1 and is outside RQ2. A→C is absent from SCM, so it counts as an RQ1 error for those methods. Publishing B→C from a parent-bound method blocks scoring. A separate fixture exercises acyclic and cyclic LLM-only publications.
