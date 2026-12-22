# P1-v3 — Frozen protocol: Single-BOSS versus Bootstrap-BOSS

## Trạng thái

Protocol đã được đóng băng hoàn toàn offline. Không cohort nào được sinh, không dữ liệu quan sát nào được tải, không BOSS/Bootstrap-BOSS nào được chạy và không API semantic nào được gọi trong checkpoint này.

- Protocol SHA-256: `106DAB215D85BD6837DDB34263FF26DD05EA4AEDC35BD5D164A7099A2144C209`
- Final holdout cũ: **80 scene, tiếp tục sealed**
- Bước kế tiếp được phép: **offline implementation và synthetic conformance**

## Câu hỏi và bốn nhánh

Câu hỏi chính là Bootstrap-BOSS có tạo statistical parent tốt hơn Single-BOSS và nhờ đó cải thiện Hybrid hay không, khi cả hai dùng đúng cùng một semantic pipeline.

- **A0 — historical H2:** mốc mô tả, không dùng để quy nguyên nhân. Kết quả đã ghi nhận là 83/97 = 85.57% precision, coverage 45.54%.
- **A1 — reproduced H2:** chạy lại old semantic H2 trên cohort mới, Single-BOSS cố định; so A1–B để cô lập ảnh hưởng của semantic pipeline.
- **B — Single-BOSS + new semantic:** nhánh control chính.
- **C — Bootstrap-BOSS + new semantic:** nhánh treatment chính. So B–C để cô lập ảnh hưởng của statistical parent.

## Thiết kế đã khóa

- Cohort độc lập theo scene: development 40, calibration 400, validation 400; holdout cũ 80 chưa mở.
- Bootstrap-BOSS: 200 resamples/scene, mỗi resample N=2000 có hoàn lại; lưới 5 adjacency thresholds × 3 direction thresholds = 15 candidates.
- Model semantic: `gpt-5.4-nano-2026-03-17`; full story; sáu prompt cân bằng; 18 whole-scene calls/scene.
- Chỉ hỏi union các cạnh undirected mà B hoặc một Bootstrap candidate có thể dùng. Response được cache một lần và tái sử dụng cho B/C.
- Pair invalid chỉ loại pair đó, không làm mất các pair hợp lệ khác trong cùng response.
- Non-edge diagnostic là nhánh riêng để đo hallucination; không sửa graph và không tham gia chọn threshold.

## Risk tiers

- **Certified-auto:** lower confidence bound của orientation precision ≥95%, lower bound của common-universe coverage ≥20%, graph validity 100% và đủ answered edges.
- **Review-required:** point precision ≥90%; chỉ đưa suggestion, chưa tự sửa graph.
- **Sensitivity-only:** point precision ≥85%; chỉ báo mô tả.

Không có certified candidate thì dừng trước final holdout; không hạ gate sau khi đã xem validation.

## Resource ceiling đã đăng ký

- Single-BOSS fits dùng chung A1/B: 840
- Bootstrap-BOSS fits của C: 168,000
- Semantic logical calls tối đa: 18,240

Đây là ceiling thiết kế, **không phải tài nguyên đã tiêu thụ**. Mỗi live phase sau này cần authorization riêng, cost projection trước chạy và usage report sau chạy.

## Evidence boundary tại freeze

`0 API calls · 0 Single-BOSS fits · 0 Bootstrap-BOSS fits · 0 cohorts generated · 0 observations loaded · holdout not accessed`
