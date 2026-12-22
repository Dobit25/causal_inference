# Rà soát ứng viên 28 file trước Amendment 0

**Quyết định: NOT_READY.** Đối tượng là `data/manifests/p1_v5_amendment0_positive_report_candidate.sha256` (SHA-256 `2bfaf0f8e5eee40e94612d1d6d983d9eee707cadd1fff32aecc054d2f7503b86`). Đây là cập nhật cho các mục còn mở của `p1_v5_amendment0_owner_decision_review.md`, không thay thế các artifact trước.

Đã băm lại 28/28 file checkout và 24/24 file source/test ở staging `p1v5-positive-final-9d8b861e-003b-4c3f-963e-f62d69f26b4c`. Bốn file còn lại là script và ba lock. Lượt trước chạy 38/38 test; lượt rà soát này không chạy lại suite. Tag v5.6 có Good signature, verifier byte/mutation/legacy/N PASS. Không ký hoặc cấp quyền thực thi.

| Mục trước đây còn mở | Bằng chứng trong ứng viên | Kết luận / điều kiện đóng |
|---|---|---|
| Binding study theo RQ | simulation_harness, test_p1_v5_paired_rq: tách hai payload, chung scene/draw, chặn thiếu/tráo, đối chiếu năm quyết định | Đóng ở mức fixture P3/F4. |
| F-invariants sau binding | paired path chuyển clone audit cho lần chấm RQ2; test_p1_v5_simulation_harness kiểm F1–F4 và STOP trên vi phạm | Có bằng chứng từng thành phần; bổ sung xác nhận counters/STOP qua paired path khi kiểm hồi quy cuối. |
| Năm positive controls | assess_counts + test_p1_v5_simulation_harness: ba số đếm, mẫu số, NA rate, CP 95%, biên 80%, pha quyết định | Đóng ở mức fixture; không suy ra power thật. |
| Fallback bounds và tipping sensitivity | bound_report giữ hai bound VERIFY; test_p1_v5_paired_rq kiểm RQ1; test_sensitivity_replay_and_known_tipping kiểm tipping riêng | Chưa có fixture nối fallback RQ2 với sensitivity và kiểm tipping ở tail thực dùng. Cần oracle độc lập phân biệt nominal và selected trên cùng draws. |
| RQ2 empty reasons | scoring_core phân ba lý do; test_p1_v5_f_invariants kiểm 5.000 zero_match, hai ô khác bằng 0 | Có schema; bổ sung ô empty_non_supported và both có số đếm dương, đối chiếu tổng/rate với empty_draws. |
| Báo cáo Cell A còn lại | descriptive_report, scoring_core và test_descriptive_report có endpoint, Axis A, CI reversible. naive_hybrid có tên trong scoring_scope. | Chưa có bằng chứng đầu ra hoàn chỉnh cho Δc_max, điểm naïve hybrid và sổ từng cạnh (đề xuất/điểm/từ chối/công bố/SCM/stratum). Gắn nguồn đã pin hoặc xuất trực tiếp; kiểm denominator, ví dụ tay và hash golden. |
| Cell B | Fixture quy mô 8–20, prefix và bảng 3×4 giữ bằng chứng từ lần trước | Không mở lại ở vòng này. |
| Bàn giao tái lập | Hash staging khớp; script trong manifest vẫn gọi conda theo tên cau. Manifest chưa chứa schema kết quả hoặc biên nhận replay máy đọc được. | Pin schema và golden outputs; replay bằng prefix khóa, ghi rõ executable, hashes, seed/config và exit code; tạo manifest cuối sau khi sửa. |

**Thứ tự:** đóng fixture fallback RQ2 và các biên rỗng → hoàn chỉnh Cell A và schema → replay sạch, pin biên nhận → rà lại để trình ký. Timing pilot, 49.000 nghiên cứu/vòng, DEV/TEST và API không thuộc điều kiện PASS của lần rà soát này.
