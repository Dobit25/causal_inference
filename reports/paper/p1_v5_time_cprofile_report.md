# P1V5 Amendment 0 — Báo cáo Profiling Thực Tế Trên 1 Study `TIME` (`J6:0`)

Ngày lập: 2026-11-24 (giờ Việt Nam)  
Mục tiêu: Đo chính xác tỷ trọng từng hàm và phép toán bên trong 1 study đầy đủ `phase="TIME"` (`J6:0`, 80 scenes, `10,000` paired bootstrap draws PCG64) **không sửa bất kỳ byte nào** trong 34 file Amendment 0, 4 file OSF #1 hay 7 artifact `TIME` đã ghim, trước khi thiết kế phương án tối ưu implementation.

---

## 1. Phương pháp đo & truy vết lần chạy `cProfile` đầy đủ bị dừng (`task-543`)

1. **Lần thử đầu (`task-543`, `cProfile` trên đủ 10,000 unique draws):** chạy > 25 phút chưa xong (không tạo file đầu ra) do CPython gắn hook `cProfile` lên hàng trăm triệu–hơn một tỷ lời gọi hàm/toán tử `fractions.Fraction`. Đã dừng `task-543` để giữ cửa sổ làm việc sạch và chuyển sang chiến lược hai phần bù trừ cho nhau trong [profile_p1_v5_time_study.py](file:///D:/Coding/Project/causal_inference/scripts/profile_p1_v5_time_study.py):
   - **Part A (đo ranh giới hàm trên đủ `10,000` unique draws thật của `J6:0`):** bọc in-memory (khôi phục ngay trong `finally`) ở biên các hàm DGP/harness/scorer để đo chính xác tỷ trọng cấp hàm **trên đầy đủ `10,000` draws thật**, tách riêng Lượt 1 (`parts["rq1"]`) vs Lượt 2 (`parts["rq2"]`) và tách lời gọi `expected_prefix_risks` từ `evaluate` (pAURC) vs từ `_prior`. Kiểm tra đầu ra khớp từng bit **`tally_digest_sha256 = 08c96bca66ac96eb4ad5cf0ccdbad71be64c5961e63b2acc0bd79bfdcf400067`** với Batch A `J6:0`, `unique_draw_patterns = 10000`, `j6_cutoffs = {"eligible": 5, "interior": 4, "interpretation": "INTERPRETABLE", "studies": 1, "studies_with_interior": 1}`, `logic_violations = 0`.
   - **Part B (`cProfile` chi tiết trên `200` unique draws thật đầu tiên của `J6:0`, lát `50×` thành 10,000 dòng):** chỉ dùng để đo **tỷ trọng các hàm nội tại nguyên thủy** (`fractions.Fraction`, `builtins.sum`, `math.gcd`, `isinstance`, `digest_draw`, `_decision`). **Không dùng làm số đo thời gian study hay bằng chứng ngân sách** (vì `evaluate`/`_prior` chỉ chạy `402` lần thay vì `20,002` lần, còn `digest_draw` vẫn chạy đủ `20,000` lần).

- **Lệnh thực thi (`task-573`, exit code `0`):**
  `D:\Coding\Anaconda\envs\cau\python.exe scripts\profile_p1_v5_time_study.py --cell J6 --index 0 --prof-out data\manifests\p1_v5_time_cprofile_j6_0_200unique.prof --json-out data\manifests\p1_v5_time_cprofile_j6_0_summary.json`
- **Lưu ý overhead đo:** Part A đo trên đủ 10,000 draws với `~180,018` vòng bọc hàm đạt `wall_s = 899.8015s`, `cpu_s = 722.0781s` (so với `379.0938s` CPU chưa bọc của `J6:0` trong Batch A), nên phần lớn độ chênh CPU đến từ chi phí wrapper ở ~180k–260k lượt gọi; tuy vậy **tỷ trọng tương đối giữa các khối tính nặng trong Part A nhất quán hoàn toàn với Part B (`cProfile`)**.

---

## 2. Kết quả Part A — Tỷ trọng cấp hàm trên đủ `10,000` unique draws (`J6:0`)

Dữ liệu trích trực tiếp từ [p1_v5_time_cprofile_j6_0_summary.json](file:///D:/Coding/Project/causal_inference/data/manifests/p1_v5_time_cprofile_j6_0_summary.json) (`wall_s = 899.8015s`, `cpu_s = 722.0781s`):

| Hàm / Khối công việc | Số lần gọi | Tổng thời gian (s) | Tỷ trọng `% wall` | Ý nghĩa tối ưu |
|---|---:|---:|---:|---|
| **`core.score_cell_a` (Tổng 2 lượt gọi)** | **2** | **898.9956** | **99.91%** | Toàn bộ thời gian thực chất nằm ở đây |
| $\hookrightarrow$ Lượt 1 (`parts["rq1"]`) | 1 | 447.1017 | **49.69%** | Tính cả RQ1 + RQ2 rồi chỉ lấy `RQ1` |
| $\hookrightarrow$ Lượt 2 (`parts["rq2"]`) | 1 | 451.8939 | **50.22%** | Tính lại toàn bộ RQ1 pAURC & prior rồi **bỏ**, chỉ lấy `RQ2` |
| **`math.expected_prefix_risks` (Tổng)** | **180,018** | **689.9611** | **76.68%** | Tạo tuple `~300–450` đối tượng `Fraction` mỗi lần |
| $\hookrightarrow$ Gọi từ `evaluate` (RQ1 pAURC) | 80,008 | 390.5123 | **43.40%** | Gọi 4 đường/draw (`primary` + `bootstrap` + `primary` + `llm_only`) |
| $\hookrightarrow$ Gọi từ `core._prior` (RQ1 prior cutoff) | 100,010 | 299.4488 | **33.28%** | Sinh cả tuple hàng trăm `Fraction` chỉ để lấy phần tử cuối `[-1]` |
| **Phần dư trong `score_cell_a`** (chủ yếu `builtins.sum` trên `Fraction` trong `evaluate`) | — | **189.5440** | **21.07%** | Phép cộng `sum()` dồn mẫu số chung `lcm(...)` cỡ lớn trong `Fraction` |
| `core._prior` ngoài `expected_prefix_risks` | 20,002 | 11.2186 | 1.25% | Vòng khớp ngưỡng & `key in seen` |
| `core._decision` | 10 | 3.2374 | 0.36% | Sắp xếp `10,000` giá trị `Fraction` & lấy lower-order statistic |
| `core._batched_counts_iter` | 20,002 | 2.7214 | 0.30% | Nhân ma trận NumPy & dựng nhóm đủ theo pattern |
| **`math.matched_prefix_counts`** (RQ2 thực chất) | **80,008** | **2.2974** | **0.26%** | Chỉ `O(T)` nhóm hòa, 1 phép chia `Fraction` — nhanh gấp ~380× so với phần pAURC/prior của RQ1 |
| `replay._score_fixture` (ngoài `score_cell_a`) | 2 | 0.1412 | 0.016% | Tổng hợp metadata & `prior` index |
| `harness.paired_fixture_study` | 1 | 0.1431 | 0.016% | `paired_draws` + SHA-256 `digest` payload |
| `dgp.fixture_dgp` (`rq1` + `rq2`) | 2 | 0.0748 | 0.008% | Sinh 80 scenes & 400 priors mỗi RQ |
| `replay._normalize` (kể cả `classify_publication`) | 2 | 0.0740 | 0.008% | Kiểm scope & chu trình LLM-only |
| `core._guaranteed` | 8 | 0.0158 | 0.002% | Sàng 40 guaranteed scenes (observed only) |

---

## 3. Kết quả Part B — `cProfile` nội tại trên `200` unique draws (`J6:0` diagnostic)

File raw: [p1_v5_time_cprofile_j6_0_200unique.prof](file:///D:/Coding/Project/causal_inference/data/manifests/p1_v5_time_cprofile_j6_0_200unique.prof) (`wall_s = 43.7540s`, `cpu_s = 32.5000s`, `total_tt = 43.7533s`, `46,772,538` calls):

### Bảng 3.1 — Top hàm theo `tottime` (thời gian tự thân) & `cumtime`

| Hàm (vị trí) | `ncalls` | `tottime` (s) | `% tot` | `cumtime` (s) | `% cum` |
|---|---:|---:|---:|---:|---:|
| `fractions.py:62:__new__` | 4,498,902 | 9.6939 | **22.16%** | 11.3835 | 26.02% |
| `fractions.py:451:_add` | 1,971,624 | 7.3407 | **16.78%** | 13.7899 | 31.52% |
| `fractions.py:499:_div` | 1,258,420 | 4.5490 | **10.40%** | 8.1776 | 18.69% |
| `p1_v5_scoring_math.py:5:expected_prefix_risks` | 3,618 | 3.7654 | **8.61%** | **29.5672** | **67.58%** |
| `builtins.isinstance` | 5,382,467 | 2.0190 | **4.61%** | 3.5585 | 8.13% |
| `math.gcd` | 6,454,235 | 1.9272 | **4.40%** | 1.9272 | 4.40% |
| `fractions.py:356:forward` | 1,972,036 | 1.8489 | **4.23%** | 16.4979 | 37.71% |
| `fractions.py:368:reverse` | 1,261,632 | 1.3886 | **3.17%** | 11.6429 | 26.61% |
| `object.__new__` (`Fraction`) | 4,498,902 | 1.3189 | **3.01%** | 1.3189 | 3.01% |
| `json/encoder.py:204:iterencode` | 3,531 | 1.0336 | **2.36%** | 1.0336 | 2.36% |
| `p1_v5_scoring_core.py:145:<genexpr>` (`digest_draw`) | 1,620,000 | 0.9783 | **2.24%** | 1.3394 | 3.06% |
| `_abc._abc_instancecheck` + `abc.py:__instancecheck__` | 1,696,206 | 1.5395 | **3.52%** | 1.5395 | 3.52% |
| `fractions.py:denominator` & `numerator` | 8,322,742 | 1.2992 | **2.97%** | 1.2992 | 2.97% |
| `builtins.sum` (cộng `Fraction` trong `evaluate`) | 11,372 | 0.4312 | 0.99% | **7.2825** | **16.64%** |
| `_collections._count_elements` (`digest_draw`) | 20,003 | 0.5695 | 1.30% | 3.1168 | 7.12% |

- **Xác thực chia nhánh callers của `expected_prefix_risks` trong Part B:** `evaluate` gọi `1,608` lần (`16.4583s` cum), `_prior` gọi `2,010` lần (`13.1089s` cum) — tỷ lệ `55.7% / 44.3%`, khớp sát tỷ lệ `56.6% / 43.4%` (`43.40% / 33.28%` tổng wall) của Part A!
- **Xác nhận nguyên nhân gốc đã được chứng minh bằng số đo:**
  - `expected_prefix_risks` + `sum(Fraction)` chiếm **`97.7%`** thời gian Part A (`76.68% + 21.07%`), và trong Part B chi phí bên trong hoàn toàn là **tạo & cộng/chia `fractions.Fraction`** (`__new__`, `_add`, `_div`, `forward`, `reverse`, `math.gcd`, `isinstance`).
  - Lượt 2 của `score_cell_a` (dành cho `parts["rq2"]`) đang chiếm **50.22%** tổng thời gian chỉ để chạy lại toàn bộ phép tính RQ1 rồi bỏ đi, trong khi bản thân phần RQ2 (`matched_prefix_counts`) chỉ tốn **0.26%**!

---

## 4. Đề xuất thiết kế tối ưu tầng hiện thực (đợi chủ nghiên cứu duyệt trước khi viết code)

Dựa trên số đo profiling thực tế, toàn bộ 4 đòn bẩy dưới đây **chỉ tối ưu thuật toán/cách tính bên trong implementation**, giữ nguyên 100% đặc tả `v5.6` (`49,000` study/vòng, `10,000` draws, endpoint, $\alpha$, NA, matching, gate):

1. **Đòn bẩy 1 — Chỉ chấm họ RQ được yêu cầu (`~2×` ngay lập tức, 0 thay đổi số học):**
   - Trong `score_fixture_tally` (hay đường simulation cho `parts["rq1"]` / `parts["rq2"]`), truyền tham số hoặc chia luồng để lượt `rq1` chỉ tính `RQ1` và lượt `rq2` chỉ tính `RQ2`.
   - Loại bỏ hoàn toàn **50.22%** chi phí tính thừa RQ1 bên trong lượt `rq2` (đồng thời bỏ tính thừa RQ2 trong lượt `rq1`, tức cắt từ `~379s` CPU ở `J6:0` xuống còn `~190s` chỉ với 1 thay đổi nhỏ).
2. **Đòn bẩy 2 — Đánh giá điểm cắt `_prior` bằng phép đi nhóm hòa $O(T)$ thay vì gọi `expected_prefix_risks` (`-33.3%` trong 99.9% tổng ban đầu $\Rightarrow$ `-66%` trên lượt RQ1):**
   - Hiện tại `_prior` gọi `expected_prefix_risks(primary, published)[-1]`, tạo ~300–450 `Fraction` rồi vứt hết trừ phần tử cuối. Thay bằng hàm scalar `expected_risk_at_rank(groups, rank)` (giống `matched_prefix_counts`, chỉ $O(T)$ với $T \le 10$ nhóm hòa và **1 phép chia `Fraction` duy nhất**). Kết quả toán học **giống hệt từng bit phân số** với `expected_prefix_risks(primary, published)[-1]`, nhưng giảm ~`33%` thời gian gốc (xuống còn `~2.5s` thay vì `~299.4s` ở Part A).
3. **Đòn bẩy 3 — Công thức nhóm hòa không vòng lặp theo từng cạnh cho `partial_aurc` (giảm chi phí từ `~280s` còn `~1–2s` ở `J6:0`):**
   - Trong mỗi nhóm hòa $(n, e)$ tại tiền tố $(\text{seen}, \text{errors})$ với $k = \min(n, \text{limit} - \text{seen})$:
     $$\sum_{j=1}^{k} \frac{\text{errors} + j \cdot (e/n)}{\text{seen} + j} = k \cdot \frac{e}{n} + \left(\text{errors} - \text{seen} \cdot \frac{e}{n}\right) \cdot \left(H_{\text{seen}+k} - H_{\text{seen}}\right)$$
     trong đó $H_m = \sum_{i=1}^{m} \frac{1}{i}$ chỉ phụ thuộc chỉ số nguyên $m \le G_{\text{total}}$.
   - **Hai lựa chọn cài đặt cho đòn bẩy này để chủ nghiên cứu chọn:**
     - *Phương án 3A (Lai `float64` + kiểm chứng `Fraction` chính xác tại biên quyết định):* Tính toàn bộ các lượt bằng `float64` (NumPy/Python C-speed với bảng `H[m]` dựng sẵn — ~`< 0.2s/study` cho cả `J6:0`!) **VÀ** với bất kỳ study nào có độ lệch $|\text{lower} - 0| \le 10^{-9}$ (hoặc cho các test kiểm toán đối chứng), tự động tính lại đúng hạng tử phân vị bằng `Fraction` chính xác — vừa đạt tốc độ cực nhanh (ước tính `< 1s/study`), vừa bảo đảm quyết định `favorable` khớp 100% với số học hữu tỷ chính xác.
     - *Phương án 3B (Số học hữu tỷ chính xác hoàn toàn, không dùng `float64`):* Dựng trước bảng `Fraction` cho $H_m$ một lần (vẫn có bùng nổ độ dài bit của $H_m$ nếu tính tổng ~440–1000 số, nhưng cộng dồn theo nhóm $O(T)$ giảm số lần cộng `Fraction` từ ~440 xuống ~10 lần/đường, tuy vẫn có mẫu số ~630 bit — cần đo thực tế xem giảm được mấy chục lần).
4. **Đòn bẩy 4 — Tái sử dụng kết quả bootstrap giữa 5 ứng viên `CAL` trên cùng dữ liệu/draw:**
   - Trong `_run_phases`, nếu `NOMINAL` trượt FWER và vào `CAL`, `5` ứng viên $\lambda \in \{0.9, 0.8, 0.7, 0.6, 0.5\}$ hiện chạy lại `score_cell_a` `5×` mỗi họ trên **cùng dữ liệu và cùng `paired_draws`**. Có thể tính phân phối `10,000` hiệu ứng `samples` 1 lần cho pha `CAL` và đọc ra đồng thời 5 quyết định $\lambda$ (tuyệt đối **không** dùng chung giữa `NOMINAL`, `CAL`, `VERIFY`), tránh nhân `5×–10×` chi phí nếu kích hoạt fallback.
5. **Tối ưu phụ nhẹ (`digest_draw` trong `score_cell_a`):**
   - Trong `score_cell_a:144`, `digest_draw` hiện dùng `collections.Counter` thuần Python + biểu thức sinh trên `10,000 × 80` phần tử (tốn ~`2.99s` ở Part B `cProfile`, ~`15%` thời gian sau khi các đòn bẩy 1–3 hạ chi phí lõi). Có thể thay bằng đếm hàng NumPy đã vector hóa (giống `paired_count_batches`) cho ra đúng các trọng số cặp scene y hệt.

### Yêu cầu kiểm tương đương bắt buộc cho phiên bản kế nhiệm
- Mọi bản tối ưu **không chỉ chạy lại 45 test cũ**, mà phải chạy suite **kiểm đối chiếu trực tiếp với scorer Amendment 0 gốc** trên: (i) tất cả 14 kịch bản (`J0..J6, P1..P3, F1..F4`), (ii) ca biên `NA`, `eligible`, cận dưới, ca sát `lower = 0`, (iii) `J6` interior cutoffs, (iv) `F1–F4` matched clones (`<= 1e-12`), và (v) các `tally_digest_sha256` đã ghi ở `TIME` (`J0:0`, `J5:0`, `J6:0`, `J2:0`, `F1:0`), trước khi đóng gói manifest mới và chạy lại pha `TIME`.

