# CausalArena baseline concurrency-2 smoke incident

Status: **STOP_CONCURRENCY2_NOT_CERTIFIED**

The serial runner was suspended only after its current FoundCause job completed. The study cache remains 35 records.

The two-job parallel smoke did not pass: one FoundCause job completed and exactly matched its frozen serial adjacency and raw probability matrix; the second returned non-zero without an output. The first smoke implementation failed to persist stderr before stopping, so the second failure cannot yet be classified as RAM, launch, or model failure.

No study prediction was replaced, no reference graph was read, and concurrency-2 resume was not authorized. A separate incident disposition and one corrected two-job smoke retry are required; otherwise execution must resume at concurrency 1.
