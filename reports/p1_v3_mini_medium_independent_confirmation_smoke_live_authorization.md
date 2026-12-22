# Mini-medium independent-confirmation smoke authorization

Fresh attestation `$5.87 / $18.00` (hard limit; headroom `$12.13`) đã qua budget gate.

## Phạm vi được cấp quyền

- Đúng 12 frozen smoke call IDs; tối đa 16 provider attempts.
- GPT-5.4 Mini snapshot, reasoning medium, output cap 8.192; 4 RPM / 45k TPM.
- Projected cost `$0.047274`; internal smoke stop `$0.10`.

Checkpoint chỉ cấp quyền; chưa gọi API. Full 348 calls còn lại, Nano comparator, Oracle scoring, threshold selection và holdout access vẫn bị khóa.

Bước kế tiếp cần một execution order riêng: `P1_V3_MINI_MEDIUM_INDEPENDENT_CONFIRMATION_SMOKE_EXECUTION`.
