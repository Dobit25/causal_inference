# CausalArena statistical-only smoke incident

The separately authorized 618-fit smoke started and stopped fail-closed on its first execution identity. No retry was performed and the remaining 617 identities were not launched.

The failed identity was the first `Single-BOSS` fit (`1065C1186423C10E5DDA2903B2267FCD1147304B339846CD77F68EDDC8EBD5D2`). The runner registered the scientific method as `Single-BOSS`, but the existing Tetrad adapter dispatch accepts the backend name `BOSS`. The worker passed the registered label through unchanged, so the adapter rejected it as unsupported before returning any graph. This is a deterministic implementation wiring defect, not a discovery failure, invalid CPDAG, timeout, memory exhaustion, or property of CausalArena.

Observed resource data from the failed attempt: 0.6742 seconds wall time and 918,265,856 bytes peak job memory. These values are incident diagnostics only and cannot be used to infer normal BOSS runtime or memory. The 6 GiB/600-second guard did not trigger.

Boundary audit: 1 attempt, 0 successful fits, 617 unattempted; no reference graph read, semantic API call, P1V4 validation Oracle access, or holdout access. The original attempt, resource log, and error artifact remain immutable. Automatic retry is forbidden by the frozen smoke contract.

Before execution can continue, a small implementation amendment must explicitly map the registered label `Single-BOSS` to backend `BOSS`, add a dispatch fixture, regenerate/hash-freeze the plan because the adapter dependency changes, and issue a new authorization that disposes the existing failed identity and permits exactly one replacement attempt plus the 617 unattempted identities. The current authorization cannot be reused.
