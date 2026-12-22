# P1-v3 — independent confirmation statistical-parent preflight

Checkpoint offline đã tái sinh đúng 20 SCM commitments, materialize N=2.000 và chạy statistical parents đã đăng ký.

- Single-BOSS: 20/20 fits; Bootstrap-BOSS: 4.000/4.000 fits.
- Candidate parents: 200/300 valid completed PDAGs; 100 fail-closed, không sửa tự động.
- Shared oracle-blind pair groups: 119; exact semantic inputs/model: 360; smoke: 12.
- Planning-only Mini-medium cost: $1.4182.

Runtime incident được giữ nguyên: 1 fit vượt 60 giây; không rerun hay chọn kết quả thay thế.

Không semantic API call nào được thực hiện. Oracle không tham gia chọn pair, chấm graph hay chọn threshold; 80-scene holdout cũ không được truy cập.
