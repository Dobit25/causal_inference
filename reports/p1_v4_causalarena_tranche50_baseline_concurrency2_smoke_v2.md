# CausalArena baseline concurrency-2 corrected smoke

Status: **FAIL_CONCURRENCY2_RETRY**

The corrected smoke preserved per-job stdout, stderr and resource logs. One FoundCause worker completed in 196.65 seconds, peaked at 4.29 GiB job memory, and reproduced both the frozen adjacency and raw probability matrix exactly. The second worker failed after 1.16 seconds before model execution because two simultaneous `conda run` commands collided on Conda's shared Windows temporary activation file.

This is an environment-launch defect, not a FoundCause, RAM, data or output-determinism failure. Study cache remains 35 predictions; no reference graph was read. Concurrency 2 is not authorized by this checkpoint.
