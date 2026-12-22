# P1-v3 comparison-specific runtime/cost pilot checkpoint

## Kết luận

Checkpoint đã được đăng ký nhưng **chưa cấp quyền chạy**. Quyết định fail-closed là
`DENY_PENDING_FRESH_BALANCE_AND_LIVE_PREFLIGHT` vì xác nhận spend/limit ngày 19/09 đã quá cửa sổ 24 giờ và live preflight riêng chưa tồn tại.

## Phạm vi pilot đã khóa

- 9 synthetic pilot identities riêng (`CMPILOT000`–`CMPILOT008`), không thuộc 840 scientific scenes.
- 9 Single-BOSS fits.
- 3 warmups và 270 Bootstrap-BOSS measured fits (30/scene); **không phải** 200 repetitions khoa học.
- 135 stability-parent constructions cho 15 threshold candidates.
- 180 semantic logical calls: 18 A1, 108 B/C dùng chung cache, 54 non-edge diagnostic.
- Tối đa 200 provider attempts; semantic-error retry bị cấm.

## Rate và cost planning

- Official Standard/default rate ngày 24/09/2026: input $0.2/M, cached input $0.02/M, output $1.25/M.
- Ngoại suy từ pilot v4: khoảng $0.155817 cho 180 logical calls; khoảng $0.169983 nếu dùng đủ 200 attempts.
- Reserve 2× để planning: $0.339965. Đây không phải hard cap và không phải cam kết hóa đơn.

## Evidence boundary

Checkpoint này chỉ tạo identity plan và workload registry. Nó không sinh graph, observations hoặc story; không chạy Single-BOSS/Bootstrap-BOSS; không gọi API; không truy cập 80 holdout scenes; không materialize 840 scenes.

## Điều kiện trước bước live tiếp theo

1. Xây và hash-pin comparison pilot runner/live adapter.
2. Chạy offline preflight cho dependencies, environment, disk/RAM/JVM và cache policy.
3. Người dùng cung cấp lại current project spend/limit trong cửa sổ 24 giờ, không gửi API key.
4. Tạo một authorization riêng; checkpoint này tự nó không cấp GO.
