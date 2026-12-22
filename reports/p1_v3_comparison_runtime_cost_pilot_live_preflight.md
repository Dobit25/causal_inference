# P1-v3 comparison runtime/cost pilot live preflight

## Verdict

`PASS_OFFLINE_EXECUTION_FORBIDDEN`. Runner và dependencies đã được hash-freeze; runner preflight trả đúng 9 pilot plans, 9 Single-BOSS fits, 270 pilot Bootstrap fits và 180 semantic calls. Thử `--execute` bị chặn trước khi tạo raw directory vì chưa có authorization artifact.

## Fresh platform attestation

- Project: `causal_builder`
- Current spend: USD 5.68
- Project limit: USD 15.00
- Headroom: USD 9.32
- Reset dự kiến: 2026-09-30
- Allowed model cần dùng: `gpt-5.4-nano-2026-03-17` — có trong allowlist.
- Hard-limit/prepaid state: `not_attested`; được giữ thành warning, không tự suy đoán.

Project rate limits được pin ở 50,000 TPM và 20 RPM; runner dùng safety limits 45,000 TPM và 15 RPM. B/C dùng chung provider response; semantic-contract errors và invalid pairs không được retry.

## Cost planning

Observed-usage projection vẫn là USD 0.155817 cho 180 calls và USD 0.169983 nếu dùng đủ 200 attempts. Headroom hiện tại lớn hơn projected attempt cost khoảng 54.83 lần. Đây là planning estimate, không phải hard cap hoặc authorization.

## Boundary

Không có pilot/scientific scene nào được materialize; không BOSS/Bootstrap fit, không API call, không token/cost mới và không final-holdout access. Bước tiếp theo phải là một final GO/NO-GO và live authorization riêng.
