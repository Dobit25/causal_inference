# Báo cáo pha `CAL` (49,000 study, lưới `rq1`) — P1V5 v5.6 Amendment 1 (`p1v5-v5.6-amendment1`)

## 1. Tóm tắt điều hành & Kết quả hiệu chuẩn (`CAL_SELECTED_READY_FOR_VERIFY`)

- **Phạm vi thực thi:** Chạy đủ **14/14 ô** (`49,000 / 49,000` study) trên bộ seed pha **`CAL`** độc lập hoàn toàn với pha `NOMINAL`, đánh giá đồng thời 5 hệ số siết chặt ngưỡng cho **riêng họ `rq1`**: $\lambda \in \{0.9, 0.8, 0.7, 0.6, 0.5\}$ (trong khi **`rq2` giữ cố định `1.0`**) trên đúng bản mã đã khóa **Amendment 1** (`https://osf.io/atcsk/overview`, tag `p1v5-v5.6-amendment1` @ `fbb0c515edb747e71ef90cdf797b048f85f5be2b`).
- **Quyết định chọn hệ số theo luật tiền đăng ký (`select_cal_multipliers`):**
  - **Hệ số được chọn (`selected_multipliers`):** **`{"rq1": "9/10", "rq2": "1"}`** (**$\lambda_{\text{cal}} = 0.9$** cho họ `rq1`, giữ `1.0` cho `rq2`).
  - **`disposition`:** **`CAL_SELECTED_READY_FOR_VERIFY`**.
  - **Cả 5/5 ứng viên (`0.9` đến `0.5`) đều ĐẠT toàn bộ 9/9 ô rỗng của `rq1` và `0` vi phạm logic.** Theo quy tắc *"chọn hệ số $\lambda$ lớn nhất vượt qua mọi ô `CAL` của họ bị ảnh hưởng"*, **`0.9` (`9/10`)** được chọn ngay lập tức:
    - Ở $\lambda = 0.9$, hai ô từng vượt ngưỡng trong pha `NOMINAL` đều hạ xuống dưới trần `0.06`: **`J1 = 260/5,000` (`5.20%`, cận trên CP 95% = `0.057462 <= 0.06`)** và **`J5 = 258/5,000` (`5.16%`, cận trên CP 95% = `0.057043 <= 0.06`)**.
  - **Họ `rq2` (mô tả, giữ nguyên `1.0`):** tiếp tục **ĐẠT 9/9 ô** (lớn nhất `J0`: `249/5,000` = `4.98%`, CP 95% upper = **`0.055159 <= 0.06`**).
  - **Bất biến logic (`F1`–`F4` & toàn bộ 14 ô × 5 ứng viên):** **`0` vi phạm** (`logic_violations = 0`).
  - **Điểm cắt nội tại (`J6`):** `19,141 / 25,000` (`76.56%`) thuộc miền nội tại trên `5,000 / 5,000` study (`interpretation = INTERPRETABLE`).
  - **Đối chứng dương (`P1`–`P3`, mô tả tại `0.9`, `NA = 0`):** `P1` `rq1_bootstrap` = **`4,939/5,000` (`98.78%`)**, `P2` `rq2_parser` = **`5,000/5,000` (`100.00%`)**, `P3` `rq1_llm_only` = **`1,975/2,000` (`98.75%`)**, `P3` `rq1_prior` = **`1,998/2,000` (`99.90%`)**, `P3` `rq2_llm_only` = **`2,000/2,000` (`100.00%`)**.
- **Trạng thái dừng theo giao thức:** **CHƯA** chạy pha `VERIFY`, `DEV`, `TEST`, `BOSS` hay bất kỳ lệnh `LLM`/`Ollama` nào — trình kết quả để chủ nghiên cứu duyệt mở pha **`VERIFY`** độc lập với cấu hình **`{"rq1": "9/10", "rq2": "1"}`**.

---

## 2. Xác thực nguồn gốc & Ghi chú sai lệch vận hành được chủ nghiên cứu phê duyệt

| Thành phần | Giá trị xác thực từ [cal_summary.json](file:///D:/Coding/Project/causal_inference/data/manifests/p1_v5_cal_phase/cal_summary.json) |
|---|---|
| OSF Amendment 1 | `https://osf.io/atcsk/overview` (Registered) |
| Đầu vào kích hoạt từ `NOMINAL` | [nominal_summary.json](file:///D:/Coding/Project/causal_inference/data/manifests/p1_v5_nominal_phase/nominal_summary.json) (SHA-256 `f7cef30aec28c1dcd17c2a9f5a77f4401caec239bf18a26fd2686f69ab2e12bc`, `disposition = TRIGGER_CAL_REQUIRED`, `["rq1"]`) |
| Git tag / commit | `p1v5-v5.6-amendment1` @ `fbb0c515edb747e71ef90cdf797b048f85f5be2b` |
| Manifest 35 file | `data/manifests/p1_v5_amendment1_candidate.sha256` (`35/35` khớp; SHA-256 `c64115478132e520458b8f21fc9cba165c61d128d4d50c378717aed903e13610`) |
| Python & thư viện | `D:\Coding\Anaconda\envs\cau\python.exe` (`5812759bdd07062547301f59c2aaffeb4b4f50618601238380fcf3c9928ee6bb`), `numpy 1.26.4`, `scipy 1.13.1` |
| Runner | [scripts/run_p1_v5_cal_phase.py](file:///D:/Coding/Project/causal_inference/scripts/run_p1_v5_cal_phase.py) (`chunk_size=20`, khóa `.phase.lock`, kiểm chứng `--smoke --workers 6` khớp 1:1 6 ô × 5 ứng viên) |
| **Ghi chú sai lệch vận hành (*Minor Operational Deviation*)** | Chủ nghiên cứu phê duyệt nâng song song cục bộ từ **`2` worker** (mức thận trọng trong phụ lục bảo vệ RAM laptop 16 GiB) lên **`6` worker** (ghim `1` luồng BLAS/OMP/MKL/OpenBLAS/NumExpr mỗi worker). **0 thay đổi** đối với mã nguồn đã neo, khóa RNG `PCG64`, bootstrap draws hay công thức thống kê; bộ nhớ đỉnh thực đo **`106.21 MiB` / worker** (`<< 6,144 MiB`). |

### Tài nguyên & ngân sách lũy kế

- **Riêng pha `CAL`:** **`135,825.11s` (`37.73 worker-h`)**, **`72,617.34s` (`20.17 CPU-h`)**, thời gian thực tế (`wall-clock` 6 worker) = **`22,687.13s` (`6.30 giờ`)**, bộ nhớ đỉnh **`106.21 MiB` / worker** (`within_6gib_worker_limit: true`).
- **Lũy kế `TIME + NOMINAL + CAL`:** `0.0534 + 16.5953 + 37.7292` = **`54.38 / 168.00 worker-h`** (**`32.37%`** trần ngân sách; còn dư **`113.62 worker-h`** cho pha `VERIFY`).

---

## 3. Kết quả lưới 5 hệ số $\lambda \in \{0.9, 0.8, 0.7, 0.6, 0.5\}$ cho họ `rq1` (`rq2 = 1.0`)

### 3.1. Cổng Null FWER họ `RQ1` (`count / 5,000` và cận trên Clopper–Pearson 95% — ngưỡng `<= 0.06`)

| Ô | $\lambda = 0.9$ *(Chọn)* | $\lambda = 0.8$ | $\lambda = 0.7$ | $\lambda = 0.6$ | $\lambda = 0.5$ | `RQ2` ($\lambda = 1.0$, mô tả) |
|---|---:|---:|---:|---:|---:|---:|
| `J0` | 205 (`0.045916`) | 186 (`0.041908`) | 160 (`0.036402`) | 148 (`0.033852`) | 123 (`0.028516`) | 249 (`0.055159` PASS) |
| **`J1`** | **260 (`0.057462` PASS)** | 234 (`0.052013`) | 214 (`0.047810`) | 188 (`0.042330`) | 172 (`0.038946`) | 225 (`0.050123` PASS) |
| `J2` | 248 (`0.054949`) | 229 (`0.050963`) | 202 (`0.045284`) | 185 (`0.041696`) | 162 (`0.036827`) | 223 (`0.049703` PASS) |
| `J3` | 234 (`0.052013`) | 216 (`0.048231`) | 192 (`0.043175`) | 167 (`0.037887`) | 145 (`0.033214`) | 226 (`0.050333` PASS) |
| `J4` | 215 (`0.048021`) | 197 (`0.044230`) | 179 (`0.040428`) | 146 (`0.033427`) | 124 (`0.028730`) | 243 (`0.053901` PASS) |
| **`J5`** | **258 (`0.057043` PASS)** | 233 (`0.051803`) | 211 (`0.047179`) | 194 (`0.043597`) | 161 (`0.036615`) | 226 (`0.050333` PASS) |
| `J6` | 233 (`0.051803`) | 216 (`0.048231`) | 190 (`0.042752`) | 163 (`0.037039`) | 146 (`0.033427`) | 221 (`0.049283` PASS) |
| `P1` | 182 (`0.041062`) | 172 (`0.038946`) | 154 (`0.035128`) | 138 (`0.031722`) | 118 (`0.027445`) | 236 (`0.052433` PASS) |
| `P2` | 255 (`0.056415`) | 236 (`0.052433`) | 214 (`0.047810`) | 189 (`0.042541`) | 157 (`0.035765`) | 137 (`0.031509` PASS) |
| **Tổng `RQ1`** | **PASS (9/9)** | PASS (9/9) | PASS (9/9) | PASS (9/9) | PASS (9/9) | **PASS (9/9)** |

### 3.2. Theo dõi mô tả đối chứng dương (`P1`–`P3`) qua lưới $\lambda$ (`NA = 0` ở mọi mức)

| Ô / Contrast | $\lambda = 0.9$ *(Chọn)* | $\lambda = 0.8$ | $\lambda = 0.7$ | $\lambda = 0.6$ | $\lambda = 0.5$ |
|---|---:|---:|---:|---:|---:|
| `P1` `rq1_bootstrap` (`/5,000`) | **4,939 (`98.78%`)** | 4,933 (`98.66%`) | 4,929 (`98.58%`) | 4,914 (`98.28%`) | 4,898 (`97.96%`) |
| `P2` `rq2_parser` (`/5,000`, `rq2=1.0`) | **5,000 (`100.00%`)** | 5,000 (`100.00%`) | 5,000 (`100.00%`) | 5,000 (`100.00%`) | 5,000 (`100.00%`) |
| `P3` `rq1_llm_only` (`/2,000`) | **1,975 (`98.75%`)** | 1,972 (`98.60%`) | 1,968 (`98.40%`) | 1,964 (`98.20%`) | 1,956 (`97.80%`) |
| `P3` `rq1_prior` (`/2,000`) | **1,998 (`99.90%`)** | 1,998 (`99.90%`) | 1,998 (`99.90%`) | 1,998 (`99.90%`) | 1,997 (`99.85%`) |
| `P3` `rq2_llm_only` (`/2,000`, `rq2=1.0`) | **2,000 (`100.00%`)** | 2,000 (`100.00%`) | 2,000 (`100.00%`) | 2,000 (`100.00%`) | 2,000 (`100.00%`) |

- Độ nhạy ở cấu hình được chọn (`0.9` cho `rq1`, `1.0` cho `rq2`) giữ mức **`98.75%`–`100.00%`** (`P1` CI 95%: `[0.984356, 0.990655]`; `P3` `rq1_llm_only`: `[0.981603, 0.991895]`; `P3` `rq1_prior`: `[0.996392, 0.999879]`).

### 3.3. Điểm cắt nội tại `J6` & bất biến logic `F1`–`F4`

- **`J6` (`eligible=25,000`, `studies=5,000`):** `interior = 19,141` (`76.56%`), `studies_with_interior = 5,000`, `interpretation = INTERPRETABLE`.
- **`F1`–`F4` (`500` study/ô):** **`0` vi phạm** across all invariants (`matched_clone = 5,000,000` ở `F1`–`F3`, `4,997,853` ở `F4`; `empty_zero = 2,147` ở `F4`; `observed_clone = 11 / 242 / 477` ở `F1/F2/F3`; `no_na_claim = 489 / 258 / 23 / 500`).

---

## 4. Tài liệu đầu ra & SHA-256

- Báo cáo tổng hợp JSON: [cal_summary.json](file:///D:/Coding/Project/causal_inference/data/manifests/p1_v5_cal_phase/cal_summary.json) (SHA-256 `1d7fe7cfa5b09d88fa8ceba71238661aea606665e3e88bfec985695a9b67ecdb`)
- Bản chốt 17 file hiện vật pha `CAL`: [data/manifests/p1_v5_cal_phase_artifacts.sha256](file:///D:/Coding/Project/causal_inference/data/manifests/p1_v5_cal_phase_artifacts.sha256)
- Nhật ký 14 ô `.jsonl` (`data/manifests/p1_v5_cal_phase/cal_*.jsonl`):
  - `cal_F1.jsonl`: `44c0dd1664a67d51ae1e53e9f189af10a6d9b1e357b1616f6df6e04b5212a38f`
  - `cal_F2.jsonl`: `4366ab90be7e4f355db8932a1e52f52c4dd33be4317ef2e82b030d30924902a9`
  - `cal_F3.jsonl`: `50fb57abd702ac4cedbf7040550d0d764f81cd9d5b53b94142fcb36583037d5e`
  - `cal_F4.jsonl`: `eb27173024fdf4af9106cbed87aed7e85a76e4b35e96cc7c7b38dc3f62e0852d`
  - `cal_J0.jsonl`: `326f93962ad537dca2f30bb48279315a29b8b25926463df08fe18c786b0547cb`
  - `cal_J1.jsonl`: `b60b2baf750328e66635ba9f7afc0a0f183fe3dc8417a0122ec3c60706938c49`
  - `cal_J2.jsonl`: `88e7baaf758917af2c6b9ce42c6927b91988424d444580a52696753b8836af52`
  - `cal_J3.jsonl`: `e2e4db4d14f16ba9aedc1e91e55a760755efa29f4392b16694e7faef9e44aa65`
  - `cal_J4.jsonl`: `8592d7736e7c4ee33976b9babfdb0a4bf8b94c1d5451ef77b23f82008b0f01a0`
  - `cal_J5.jsonl`: `cc3ff7789dd18001aedf1c5350d492f75e273310745d6cb95d5b88bb54b9609e`
  - `cal_J6.jsonl`: `4fb1f41604dd61a8249624a4bc2cc0354d55ba2f10dc9da05c51c108b70f6ac0`
  - `cal_P1.jsonl`: `d4231cc40e7a062b59d30d1034edae4da1887c258ecef66b85507e817899e6e7`
  - `cal_P2.jsonl`: `8554bc14a8eada925c48296632d600d9206eee7280f8d09e12969bd7502d7b0d`
  - `cal_P3.jsonl`: `071b0874c24d6bc2e2548d9dcded22026c955204ab825ee3f4c70509a4242d19`

---

## 5. Bước tiếp theo (chờ chủ nghiên cứu duyệt)

- **Chạy pha `VERIFY` độc lập (`49,000` study mới)** với cặp hệ số đã chốt **`{"rq1": "9/10", "rq2": "1"}`** (`rq1 = 0.9`, `rq2 = 1.0`), kiểm định lại đầy đủ cả 9 ô FWER (`<= 0.06`), đối chứng dương `P1`–`P3` (`>= 80%`), `J6` `INTERPRETABLE`, `F1`–`F4` (`0` vi phạm), và xuất `bound_reports` so sánh biên danh nghĩa vs biên siết chặt.
- **Thời gian dự kiến cho pha `VERIFY`:** khoảng **`~7.5–8 giờ`** ở 2 worker (`~16.6 worker-h`), hoặc **`~3.5–4 giờ`** nếu tiếp tục dùng 6 worker (ngân sách còn dư `113.62 worker-h`, hoàn toàn an toàn dưới trần `168 worker-h`).
- **Chỉ triển khai khi chủ nghiên cứu xác nhận mở pha `VERIFY` (và chốt số worker).**

