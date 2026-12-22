# Mini-medium independent-confirmation full-348 live authorization

Status: **ELIGIBLE_WAITING_FOR_FULL_348_EXECUTION_ORDER**.

- Exact scope: 348 call IDs = 360 frozen inputs − 12 completed smoke IDs.
- New provider-attempt ceiling: 464; maximum two transport-only retries/call. Semantic/schema invalidity is retained as pair-level abstention and is not retried.
- Cache is append-only; terminal calls are reused, duplicate terminals/unexpected IDs/non-contiguous attempts fail closed.
- Cumulative 360-call internal stop: `$2.00`; smoke used `$0.037656`; remaining cap `$1.962344`; reserve `$0.05` before each next call.
- Authorization expires with the spend attestation at `2026-09-29T10:34:48.271143+07:00`.

This checkpoint called no API and did not start execution. A separate execution order is required. Oracle scoring, threshold selection, Nano comparator and holdout access remain blocked.
