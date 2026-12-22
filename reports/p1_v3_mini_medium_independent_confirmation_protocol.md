# P1-v3 — Mini-medium independent-confirmation protocol freeze

Protocol này khóa trước một cohort xác nhận độc lập gồm 20 fresh synthetic SCMs. Cohort không trùng sáu pilot scenes, T18 P1S hoặc T21-v3C P1V.

- Exact scenes: 20/20 (`P1IC000–P1IC019`, `scene_130000–scene_130019`).
- Exact public stories: 60/60 (full/partial/ambiguous).
- SCM commitments và seed records: 20/20; Oracle graph không được ghi vào versioned artifacts.
- Primary semantic candidate: `gpt-5.4-mini-2026-03-17`, reasoning `medium`.
- Optional cost comparator: `gpt-5.4-nano-2026-03-17`, reasoning `medium`.
- Prompt, sentence-ID schema, validators và six-vote aggregation được giữ nguyên từ pilot.

## Evidence boundary

Generator dùng SCM truth trong bộ nhớ chỉ để tạo deterministic story và hash commitment. Không Oracle edge nào nằm trong public/versioned story artifacts; không chấm điểm, chọn threshold hoặc xem kết quả Oracle trước khi toàn bộ responses đã được hash-freeze và có checkpoint unseal riêng.

Checkpoint này không gọi API, không materialize observations, không chạy Single-BOSS/Bootstrap-BOSS và không truy cập P1 holdout. Live execution vẫn bị khóa.
