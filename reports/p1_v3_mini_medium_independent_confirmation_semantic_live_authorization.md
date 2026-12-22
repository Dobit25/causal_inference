# P1-v3 — Mini-medium independent-confirmation semantic live authorization

Checkpoint đã pin runner, exact 360 inputs, 12 smoke IDs, Mini-medium/medium, prompt/schema/validators, cache/retry/rate-limit và official Standard rate card.

## Quyết định

`DENY_PENDING_FRESH_SPEND_AND_LIMIT_ATTESTATION`

API key tồn tại nhưng giá trị không được ghi hoặc hiển thị. Attestation gần nhất `$5.68 / $15.00` đã quá 24 giờ, vì vậy checkpoint không cấp live permission.

- Registered smoke: 12 calls, tối đa 16 attempts.
- Projected smoke cost: $0.047274; internal stop: $0.10.
- Full 360 calls, Nano comparator, Oracle scoring, threshold selection và holdout access đều chưa được phép.

Bước kế tiếp là cung cấp current project spend và spend limit mới từ Platform; không gửi API key.
