# Amendment 1 — Quyết định đóng băng & ký tag local (Phương án B), 25/11/2026

## Trạng thái hiện hành — `SIGNED_LOCAL_PENDING_FORMAL_TIME_AND_OSF` (35 file)

- **Manifest 35 file:** [`data/manifests/p1_v5_amendment1_candidate.sha256`](../manifests/p1_v5_amendment1_candidate.sha256) (`SHA-256: c64115478132e520458b8f21fc9cba165c61d128d4d50c378717aed903e13610`).
- **Biên nhận replay sạch:** [`data/manifests/p1_v5_amendment1_replay_receipt.json`](../manifests/p1_v5_amendment1_replay_receipt.json) (`SHA-256: 56eaa5e582d3fbbbf8ce83f856ae3646daf33e9bcdd21c57ad202750c58d9c51`).
- **Môi trường:** `D:\Coding\Anaconda\envs\cau\python.exe` (`5812759bdd07062547301f59c2aaffeb4b4f50618601238380fcf3c9928ee6bb`), `PYTHONNOUSERSITE=1`, `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, staged 30/30 source/test/schema byte-verified, `verify_p1_v5_6_package.py` PASS (`0` thay đổi OSF #1).
- **Quyết định của chủ nghiên cứu (Phương án B):** Đóng băng + ký GPG tag local `p1v5-v5.6-amendment1` trước, chạy pha `TIME` chính thức đủ **14/14 ô** trên đúng tag đã ký, rồi mới neo **Amendment 1** lên OSF khi `TIME` đạt `GO` và **trước** mọi study của `NOMINAL`/`CAL`/`VERIFY`.

## Phạm vi thay đổi so với Amendment 0 (`32c40d7b`, 34 file)

- **Giữ nguyên 100% (30/34 file cũ + quy tắc `v5.6`):** Toàn bộ protocol v5.6, phụ lục mô phỏng, đặc tả scorer, lock/wheels, schema naive hybrid, RNG namespace `P1V5.4`, các endpoint, ngưỡng `α` (`1/60`, `1/40`, lưới fallback `{0.9..0.5}`), quy tắc `NA`, khớp `matched_prefix_counts`, khối lượng `49,000` study/vòng × `10,000` draws, và cổng Clopper–Pearson / `P1–P3` / `F1–F4` giữ nguyên tuyệt đối. Manifest & receipt Amendment 0 giữ nguyên vẹn.
- **4 file tối ưu implementation trong `src/fourgraph/`:**
  1. `p1_v5_scoring_math.py`: giữ nguyên `expected_prefix_risks`, `partial_aurc`, `matched_prefix_counts`; bổ sung `expected_risk_at_rank` ($O(T)$ trả đúng `Fraction` bằng `[-1]`), `harmonic_table` (bảng $H_m$ cộng bù Kahan `float64`), và `partial_aurc_float64`.
  2. `p1_v5_scoring_core.py`: thêm `families`, `tail_sets` (mặc định tương thích ngược), vector hóa gộp pattern & đếm tần suất, `_prior` dùng `expected_risk_at_rank` + ma trận `d_prior`, RQ2 dùng tỷ số nguyên `int64` chính xác (fallback `Fraction` khi vượt $2^{60}$), và RQ1 sàng nhanh `float64` kèm **chứng nhận khoảng biên chính xác `Fraction`** (`_select_certified_lower`, dải $2.5\cdot\varepsilon$, $\varepsilon \ge 10^{-9}$) và chứng nhận `nonpositive_fraction` tại `|approx| <= bnd`; gom `_build_descriptive_report` giữ đủ 4 phương pháp gồm `"parser"`.
  3. `p1_v5_scoring_sensitivity.py`: truyền `families=(prefix,)` cho từng vòng sensitivity.
  4. `p1_v5_simulation_harness.py`: `score_fixture_tally` tách `families=("rq1",)` / `families=("rq2",)` trên hai payload, bỏ lặp `paired_draws`/digest dư thừa, gộp `VERIFY` `bound_report` qua `tail_sets`; bổ sung `score_fixture_tally_grid`, `_score_phase_fixture_tallies_grid` và `_make_cal_cached_tally` (chỉ tái sử dụng cùng tập draws giữa 5 fallback ứng viên trong đúng 1 object `frozen` của pha `CAL`, cách ly tuyệt đối khỏi `NOMINAL`/`VERIFY`).
- **1 file test bổ sung (file thứ 35):** `tests/test_p1_v5_successor_equivalence.py` (23 test đối chiếu 1:1 với `reference=True`, biên `float64` đối kháng, fallback `safe_int64 = False`, invalid draws/settings, đủ 14/14 ô, đủ nhánh `NA`, `CAL` grid, `VERIFY` `bound_report`, `sensitivity`, `primary_report_sha256`, và 5/5 golden `tally_digest_sha256` Amendment 0).

## Bằng chứng kiểm thử & review trước khi ký tag

| Hạng mục | Bằng chứng | Kết quả |
|---|---|---|
| Replay sạch toàn suite (68 test) | `p1v5-amendment1-review-523ceb0f…` (`387.57s`, exit `0`) | **68/68 PASS** (`45` gốc + `23` mới) |
| Khớp 4/4 golden receipt Amendment 0 | `naive`, `primary_report`, `phase_trace`, `j6_phase_fixture` | **4/4 MATCH** (`0debf230…`, `1f579db5…`, `0465a58c…`, `83b11ff0…`) |
| Khớp 5/5 full-10k `TIME` digest Amendment 0 | `test_five_amendment0_golden_full_10k_digests` (`J0, J2, J5, J6, F1`) | **5/5 MATCH** |
| Kiểm toán diff độc lập (read-only) | Subagent `68f19ac9…` (đối chiếu 6 chiều rủi ro vs Amendment 0 & spec v5.6) | **`READY_FOR_AMENDMENT1_PACKAGING`** (`0` Blocker, `0` Important, `2` Minor đã vá & re-verify) |
| Bảo toàn OSF #1 `v5.6` | `scripts/verify_p1_v5_6_package.py` | **`PASS_REVIEW_PACKAGE`** |

## Cổng tiếp theo theo Phương án B
1. Commit sạch 8 file Amendment 1 và ký GPG tag `p1v5-v5.6-amendment1`.
2. Chạy pha `TIME` chính thức đủ **14/14 ô** (`1-worker` × 5 seed + `2-worker` song song + `CAL` grid + đo overhead & RAM) trên đúng tag `p1v5-v5.6-amendment1`.
3. Đạt **`GO`** ở `TIME` $\rightarrow$ neo **Amendment 1** lên OSF $\rightarrow$ mới mở pha `NOMINAL` (`CAL`/`VERIFY` nếu cần).
