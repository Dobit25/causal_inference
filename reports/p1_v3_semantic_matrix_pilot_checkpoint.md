# P1-v3 — Frozen semantic pilot matrix

Checkpoint này đóng băng toàn bộ thí nghiệm `Nano/Mini × none/medium` trên đúng sáu pilot scenes. Đây là development diagnostic, không phải bằng chứng xác nhận độc lập.

| Cell | Pair validity | Automatic coverage | Correct | Cost (USD) | Median latency |
|---|---:|---:|---:|---:|---:|
| nano_none | 47.58% | 19.66% | 23/23 | $0.046985 | 2390 ms |
| mini_none | 61.68% | 31.62% | 37/37 | $0.169420 | 1638 ms |
| nano_medium | 91.17% | 28.21% | 33/33 | $0.118280 | 5212 ms |
| mini_medium | 95.01% | 42.74% | 50/50 | $0.425466 | 3643 ms |

## Frozen decisions

- `mini_medium` là `primary_semantic_candidate`.
- `nano_medium` là `cost_sensitive_comparator`.
- Prompt, schema, hai validator và six-vote rules không được chỉnh tiếp dựa trên sáu scenes này.
- Hai incident được giữ nguyên: Mini-medium v1 gửi tham số không tương thích trước inference; Nano-medium scorer v1 gặp lỗi wiring offline. Cả hai đều không bị xóa hay che giấu.
- Tổng chi phí đã ghi nhận của bốn cells: $0.760152.

Không có API call, BOSS fit, cohort generation hoặc holdout access trong checkpoint này.
