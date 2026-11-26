# Báo cáo pha `VERIFY` độc lập (49,000 study) — P1V5 v5.6 Amendment 1 (`p1v5-v5.6-amendment1`)

## 1. Tóm tắt điều hành & Phán quyết cổng cuối cùng (`PASS_VERIFY`)

- **Phạm vi thực thi:** Chạy trọn vẹn **14/14 ô** (`49,000 / 49,000` study) trên bộ seed pha **`VERIFY`** độc lập hoàn toàn với cả `NOMINAL` và `CAL`, sử dụng cặp hệ số đã chốt từ pha `CAL`: **`{"rq1": "9/10", "rq2": "1"}`** (`rq1` siết `0.9`, `rq2` giữ nguyên `1.0`), trên đúng bản mã đã khóa **Amendment 1** (`https://osf.io/atcsk/overview`, tag `p1v5-v5.6-amendment1` @ `fbb0c515edb747e71ef90cdf797b048f85f5be2b`).
- **Phán quyết cổng cuối cùng (`disposition`):** **`PASS_VERIFY`** — đạt **100% toàn bộ các cổng định lượng và logic** quy định trong [p1_v5_6_null_simulation_appendix.md](file:///D:/Coding/Project/causal_inference/reports/paper/p1_v5_6_null_simulation_appendix.md) và [p1_v5_simulation_harness.py](file:///D:/Coding/Project/causal_inference/src/fourgraph/p1_v5_simulation_harness.py):
  - **Null FWER họ `RQ1` (`alpha_selected = 3/200`):** **Đạt 9/9 ô** (`J0`–`J6`, `P1`, `P2` đều có cận trên Clopper–Pearson 95% `<= 0.06`; lớn nhất `P2 = 0.058717`, hai ô khó `J1 = 0.052433` và `J5 = 0.051593` đều nằm dưới trần rất an toàn).
  - **Null FWER họ `RQ2` (`alpha_selected = 1/40`):** **Đạt 9/9 ô** (lớn nhất `J5 = 0.055578 <= 0.06`).
  - **Đối chứng dương (`P1`–`P3`, tính trên quyết định cuối cùng đã hiệu chuẩn, `NA = 0`):** **Đạt 5/5 contrast (`>= 80%`)**, độ nhạy thực đạt **`98.78%`–`100.00%`**:
    - `P1` (`rq1_bootstrap`): **`4,939 / 5,000` (`98.78%`)**, 95% CI `[0.984356, 0.990655]` (ngưỡng `>= 4,000`).
    - `P2` (`rq2_parser`): **`5,000 / 5,000` (`100.00%`)**, 95% CI `[0.999262, 1.000000]` (ngưỡng `>= 4,000`).
    - `P3` (`rq1_llm_only`): **`1,976 / 2,000` (`98.80%`)**, 95% CI `[0.982197, 0.992297]` (ngưỡng `>= 1,600`).
    - `P3` (`rq1_prior`): **`2,000 / 2,000` (`100.00%`)**, 95% CI `[0.998157, 1.000000]` (ngưỡng `>= 1,600`).
    - `P3` (`rq2_llm_only`): **`2,000 / 2,000` (`100.00%`)**, 95% CI `[0.998157, 1.000000]` (ngưỡng `>= 1,600`).
  - **Điểm cắt nội tại (`J6`):** **`19,125 / 25,000`** (`76.50%`) thuộc miền nội tại trên **`5,000 / 5,000` study** (`interpretation = INTERPRETABLE`).
  - **Bất biến logic (`F1`–`F4` và toàn bộ 14 ô):** **`0` vi phạm** (`logic_violations = 0`, `passed: true`).
- **Tổng ngân sách cả 4 pha (`TIME + NOMINAL + CAL + VERIFY`):** **`67.82 / 168.00 worker-h`** (**`40.37%`** trần ngân sách — còn dư **`100.18 worker-h`**).
- **Trạng thái dừng theo giao thức:** **CHƯA** chạy `DEV`, `TEST`, `BOSS` hay bất kỳ lệnh `LLM`/`Ollama` nào — trình kết quả **`PASS_VERIFY`** để chủ nghiên cứu quyết định bước mở khóa thực nghiệm dữ liệu thật (`DEV` $\rightarrow$ `TEST`).

---

## 2. Xác thực nguồn gốc, sai lệch vận hành & tổng hợp tài nguyên 4 pha

| Thành phần | Giá trị xác thực từ [verify_summary.json](file:///D:/Coding/Project/causal_inference/data/manifests/p1_v5_verify_phase/verify_summary.json) |
|---|---|
| OSF Amendment 1 | `https://osf.io/atcsk/overview` (Registered) |
| Đầu vào hiệu chuẩn từ `CAL` | [cal_summary.json](file:///D:/Coding/Project/causal_inference/data/manifests/p1_v5_cal_phase/cal_summary.json) (SHA-256 `1d7fe7cfa5b09d88fa8ceba71238661aea606665e3e88bfec985695a9b67ecdb`, `disposition = CAL_SELECTED_READY_FOR_VERIFY`, `{"rq1": "9/10", "rq2": "1"}`) |
| Git tag / commit | `p1v5-v5.6-amendment1` @ `fbb0c515edb747e71ef90cdf797b048f85f5be2b` (`35/35` manifest `c6411547…`) |
| Python & thư viện | `D:\Coding\Anaconda\envs\cau\python.exe` (`5812759bdd07062547301f59c2aaffeb4b4f50618601238380fcf3c9928ee6bb`), `numpy 1.26.4`, `scipy 1.13.1` |
| Runner & kiểm chứng 1:1 | [scripts/run_p1_v5_verify_phase.py](file:///D:/Coding/Project/causal_inference/scripts/run_p1_v5_verify_phase.py) (`chunk_size=20`, khóa `.phase.lock`, `--smoke --workers 6` khớp 1:1 6 ô bao gồm `bound_reports`) |
| **Ghi chú sai lệch vận hành (*Minor Operational Deviation*)** | Chủ nghiên cứu phê duyệt nâng song song cục bộ từ **`2` worker** lên **`6` worker** (ghim `1` luồng BLAS/OMP/MKL/OpenBLAS/NumExpr mỗi worker). **0 thay đổi** mã nguồn đã neo, khóa RNG `PCG64`, bootstrap draws hay công thức thống kê; bộ nhớ đỉnh **`107.38 MiB` / worker** (`<< 6,144 MiB`). |

### Bảng tổng hợp ngân sách đã dùng qua 4 pha (`168.00 worker-h` trần cứng)

| Pha | Số study | Worker | Wall-clock | Worker-hours | CPU-hours | Peak RSS / worker | Kết luận |
|---|---:|---:|---:|---:|---:|---:|---|
| `TIME` | 98 | 1 & 2 | `204.85s` | `0.0534h` | `0.0404h` | `101.04 MiB` | `GO_READY_FOR_OSF_AMENDMENT1_AND_NOMINAL` |
| `NOMINAL` | 49,000 | 2 | `~7.79h` *(phiên chính)* | `16.5953h` | `15.2455h` | `105.59 MiB` | `TRIGGER_CAL_REQUIRED` (`["rq1"]`) |
| `CAL` | 49,000 | 6 | `6.30h` (`22,687.13s`) | `37.7292h` | `20.1715h` | `106.21 MiB` | `CAL_SELECTED_READY_FOR_VERIFY` (`rq1=9/10`) |
| **`VERIFY`** | **49,000** | **6** | **`2.25h` (`8,092.78s`)** | **`13.4423h`** | **`13.2767h`** | **`107.38 MiB`** | **`PASS_VERIFY`** |
| **Tổng lũy kế** | **147,098** | **<= 6** | — | **`67.8202h`** (**`40.37%`**) | **`48.7341h`** | **`107.38 MiB`** | **Dư `100.18 worker-h` dưới trần `168h`** |

---

## 3. Kết quả kiểm định Null FWER & tỷ lệ từng contrast trên pha `VERIFY` (`J0`–`J6`, `P1`, `P2`)

### 3.1. Cổng Null FWER theo họ (`count / 5,000`, cận trên Clopper–Pearson 95% `<= 0.06`)

| Ô | Số study | `RQ1` (`9/10`) count | `RQ1` tỷ lệ | `RQ1` CP 95% upper | Cổng `RQ1` | `RQ2` (`1`) count | `RQ2` tỷ lệ | `RQ2` CP 95% upper | Cổng `RQ2` | Kết luận ô |
|---|---:|---:|---:|---:|:---:|---:|---:|---:|:---:|:---:|
| `J0` | 5,000 | 210 | 4.20% | 0.046969 | PASS | 223 | 4.46% | 0.049703 | PASS | PASS |
| `J1` | 5,000 | 236 | 4.72% | 0.052433 | PASS | 229 | 4.58% | 0.050963 | PASS | PASS |
| `J2` | 5,000 | 220 | 4.40% | 0.049072 | PASS | 250 | 5.00% | 0.055368 | PASS | PASS |
| `J3` | 5,000 | 208 | 4.16% | 0.046548 | PASS | 229 | 4.58% | 0.050963 | PASS | PASS |
| `J4` | 5,000 | 234 | 4.68% | 0.052013 | PASS | 245 | 4.90% | 0.054320 | PASS | PASS |
| `J5` | 5,000 | 232 | 4.64% | 0.051593 | PASS | 251 | 5.02% | 0.055578 | PASS | PASS |
| `J6` | 5,000 | 210 | 4.20% | 0.046969 | PASS | 239 | 4.78% | 0.053062 | PASS | PASS |
| `P1` | 5,000 | 187 | 3.74% | 0.042119 | PASS | 231 | 4.62% | 0.051383 | PASS | PASS |
| `P2` | 5,000 | 266 | 5.32% | 0.058717 | PASS | 134 | 2.68% | 0.030868 | PASS | PASS |

### 3.2. Chi tiết bác bỏ từng contrast null (`na = 0` trên toàn bộ 9 ô & 5 contrast)

| Ô | `rq1_bootstrap` | `rq1_llm_only` | `rq1_prior` | `rq2_llm_only` | `rq2_parser` |
|---|---:|---:|---:|---:|---:|
| `J0` | 89 (1.78%) | 84 (1.68%) | 75 (1.50%) | 129 (2.58%) | 117 (2.34%) |
| `J1` | 100 (2.00%) | 87 (1.74%) | 79 (1.58%) | 119 (2.38%) | 134 (2.68%) |
| `J2` | 74 (1.48%) | 89 (1.78%) | 83 (1.66%) | 143 (2.86%) | 130 (2.60%) |
| `J3` | 84 (1.68%) | 67 (1.34%) | 87 (1.74%) | 135 (2.70%) | 124 (2.48%) |
| `J4` | 76 (1.52%) | 100 (2.00%) | 85 (1.70%) | 143 (2.86%) | 126 (2.52%) |
| `J5` | 85 (1.70%) | 86 (1.72%) | 88 (1.76%) | 156 (3.12%) | 128 (2.56%) |
| `J6` | 75 (1.50%) | 82 (1.64%) | 82 (1.64%) | 130 (2.60%) | 133 (2.66%) |
| `P1` | *(positive)* | 102 (2.04%) | 95 (1.90%) | 122 (2.44%) | 130 (2.60%) |
| `P2` | 99 (1.98%) | 106 (2.12%) | 103 (2.06%) | 134 (2.68%) | *(positive)* |

---

## 4. Đối chứng dương (`P1`–`P3`), nội tại `J6` & bất biến logic (`F1`–`F4`)

### 4.1. Đối chứng dương (`P1`–`P3`, tại `rq1 = 9/10`, `rq2 = 1`)

| Ô | Contrast | Detected / Denominator | Detection rate | CP 95% CI | `NA` | Kết luận |
|---|---|---:|---:|---|---:|:---:|
| `P1` | `rq1_bootstrap` | 4,939 / 5,000 | 98.78% | `[0.984356, 0.990655]` | 0 | PASS |
| `P2` | `rq2_parser` | 5,000 / 5,000 | 100.00% | `[0.999262, 1.000000]` | 0 | PASS |
| `P3` | `rq1_llm_only` | 1,976 / 2,000 | 98.80% | `[0.982197, 0.992297]` | 0 | PASS |
| `P3` | `rq1_prior` | 2,000 / 2,000 | 100.00% | `[0.998157, 1.000000]` | 0 | PASS |
| `P3` | `rq2_llm_only` | 2,000 / 2,000 | 100.00% | `[0.998157, 1.000000]` | 0 | PASS |

### 4.2. Điểm cắt nội tại `J6` & bất biến logic `F1`–`F4`

- **`J6` (`eligible=25,000`, `studies=5,000`):** `interior = 19,125` (`76.50%`), `studies_with_interior = 5,000`, `interpretation = INTERPRETABLE`.
- **`F1`–`F4` (`500` study/ô):** **`0` vi phạm** trên mọi bất biến (`matched_clone = 5,000,000` ở `F1`–`F3`, `4,997,730` ở `F4`; `empty_zero = 2,270` ở `F4`; `observed_clone = 16 / 250 / 468` ở `F1/F2/F3`; `no_na_claim = 484 / 250 / 32 / 500`; `availability` & `fixed_tail` = `500/500`).

---

## 5. Đối chiếu `bound_reports`: Biên danh nghĩa (`rq1=1`) vs Biên siết chặt (`rq1=9/10`)

- Với họ **`RQ2`** (`alpha_nominal = alpha_selected = 1/40`), mọi study giữ nguyên quyết định (`0` study đảo trạng thái, dịch chuyển `lower = 0.0`).
- Với họ **`RQ1`** (`alpha_nominal = 1/60` $\rightarrow$ `alpha_selected = 3/200`), bảng dưới tổng hợp tác động siết biên trên các ô suy luận & đối chứng dương (toàn bộ `49,000` bản ghi chi tiết từng study được lưu trong 14 file `verify_*.jsonl`):

| Ô | Contrast (`RQ1`) | `nominal` (`1/60`) | `selected` (`3/200`) | Đảo trạng thái | Dịch chuyển `lower` TB | Dịch chuyển `lower` trung vị | Dịch chuyển max |
|---|---|---:|---:|---:|---:|---:|---:|
| `J0` | `rq1_bootstrap` / `llm_only` / `prior` | 98 / 94 / 83 | 89 / 84 / 75 | 9 / 10 / 8 | 0.001535 / 0.001531 / 0.001373 | 0.001494 / 0.001487 / 0.001340 | 0.003761 / 0.003826 / 0.003492 |
| `J1` | `rq1_bootstrap` / `llm_only` / `prior` | 109 / 97 / 85 | 100 / 87 / 79 | 9 / 10 / 6 | 0.001243 / 0.001235 / 0.000931 | 0.001209 / 0.001202 / 0.000902 | 0.002970 / 0.003247 / 0.002402 |
| `J2` | `rq1_bootstrap` / `llm_only` / `prior` | 80 / 96 / 96 | 74 / 89 / 83 | 6 / 7 / 13 | 0.000959 / 0.000957 / 0.000704 | 0.000931 / 0.000925 / 0.000686 | 0.002089 / 0.002254 / 0.001923 |
| `J3` | `rq1_bootstrap` / `llm_only` / `prior` | 93 / 81 / 93 | 84 / 67 / 87 | 9 / 14 / 6 | 0.001088 / 0.001101 / 0.000912 | 0.001058 / 0.001068 / 0.000887 | 0.002455 / 0.002468 / 0.002439 |
| `J4` | `rq1_bootstrap` / `llm_only` / `prior` | 86 / 110 / 97 | 76 / 100 / 85 | 10 / 10 / 12 | 0.001287 / 0.001289 / 0.001019 | 0.001257 / 0.001260 / 0.000992 | 0.003054 / 0.002823 / 0.002240 |
| `J5` | `rq1_bootstrap` / `llm_only` / `prior` | 96 / 92 / 98 | 85 / 86 / 88 | 11 / 6 / 10 | 0.001064 / 0.001061 / 0.000795 | 0.001034 / 0.001027 / 0.000773 | 0.002468 / 0.002451 / 0.001839 |
| `J6` | `rq1_bootstrap` / `llm_only` / `prior` | 86 / 96 / 88 | 75 / 82 / 82 | 11 / 14 / 6 | 0.001101 / 0.001098 / 0.000909 | 0.001071 / 0.001058 / 0.000877 | 0.002719 / 0.002650 / 0.002021 |
| **`P1`** | **`rq1_bootstrap` *(positive)*** | **4,943** | **4,939** | **4** (`-0.08%`) | **0.001402** | **0.001365** | **0.003437** |
| `P1` | `rq1_llm_only` / `prior` *(null)* | 108 / 106 | 102 / 95 | 6 / 11 | 0.001241 / 0.000924 | 0.001204 / 0.000896 | 0.003001 / 0.002358 |
| `P2` | `rq1_bootstrap` / `llm_only` / `prior` | 106 / 122 / 113 | 99 / 106 / 103 | 7 / 16 / 10 | 0.001242 / 0.001231 / 0.000927 | 0.001210 / 0.001200 / 0.000901 | 0.003092 / 0.002872 / 0.002252 |
| **`P3`** | **`rq1_llm_only` / `prior` *(positive)*** | **1,980 / 2,000** | **1,976 / 2,000** | **4 / 0** | **0.001408 / 0.001062** | **0.001369 / 0.001040** | **0.003266 / 0.002440** |
| `P3` | `rq1_bootstrap` *(descriptive)* | 39 | 34 | 5 | 0.001234 | 0.001210 | 0.002708 |

---

## 6. Tài liệu đầu ra & SHA-256

- Tổng hợp JSON pha `VERIFY`: [verify_summary.json](file:///D:/Coding/Project/causal_inference/data/manifests/p1_v5_verify_phase/verify_summary.json)
- Bản chốt 17 file hiện vật pha `VERIFY`: [data/manifests/p1_v5_verify_phase_artifacts.sha256](file:///D:/Coding/Project/causal_inference/data/manifests/p1_v5_verify_phase_artifacts.sha256)
- Nhật ký 14 ô `.jsonl` (`data/manifests/p1_v5_verify_phase/verify_*.jsonl`):
  - `verify_F1.jsonl`: `2609ecda127778e13bbd12f6a6f09e1cdfd39eb4a663f7dac442915f9784888d`
  - `verify_F2.jsonl`: `930e0785376a0bc69d9b0bc421acc48f967cf07f3c24334cf191b5e8388fdda3`
  - `verify_F3.jsonl`: `a3be5729b298c13a384825342441442630109eb450525991ce3979a45f63150e`
  - `verify_F4.jsonl`: `0df6795ae31a9b2c2919bc7a23214d8990e456564ff8921f463a82411d1eda38`
  - `verify_J0.jsonl`: `c78589da7f127ea9a8129a41189baa94516018c1bd8ed91057f4d4533d26c34c`
  - `verify_J1.jsonl`: `8ac9ac9b66717ec2802727a2f25375d9eb1002aa239225d2dbc901dcfefebe21`
  - `verify_J2.jsonl`: `f011b6007e908058fb183dba1a4b163a8810af92e6c7efeb23e6910ebd5e4776`
  - `verify_J3.jsonl`: `7390171337a36fe8130022c69c94f82a9c578f12ed94bf2759197f0831d01b38`
  - `verify_J4.jsonl`: `6249928f4df11507fcd841e7108e32631964c4a2049f15a6bd31e5ccdf99ec22`
  - `verify_J5.jsonl`: `0775ba9f925394bc0e4a2f459e85f7ac05d62d2542f490412bb230162b627e09`
  - `verify_J6.jsonl`: `6629e72761072f035ac8212a1c8abdf9a12191d87a1198db6b84cbf4e4a72a1e`
  - `verify_P1.jsonl`: `925213433d73f69ca61d976d25553b05e63f08cb458c6e39b00e0d496dd42bb0`
  - `verify_P2.jsonl`: `16f080f5b6b0d2b0fa5ff31110d276c4f1a18110fd6791618ffe98f758eeece4`
  - `verify_P3.jsonl`: `0f0f17b8ff69a6e75b9e2da4762882e1b63a4983d8a0fc2b5a1e1408da3618be`

---

## 7. Đề xuất bước tiếp theo (chờ chủ nghiên cứu quyết định)

- Giai đoạn thẩm định mô phỏng rỗng 4 pha (`TIME` $\rightarrow$ `NOMINAL` $\rightarrow$ `CAL` $\rightarrow$ `VERIFY`) đã **hoàn tất và đạt chuẩn `PASS_VERIFY`** tại cấu hình hiệu chuẩn **`{"rq1": "9/10", "rq2": "1"}`** (`alpha_rq1 = 3/200`, `alpha_rq2 = 1/40`).
- **Tùy chọn sạch cho chủ nghiên cứu trước khi chạy thực nghiệm thật:**
  1. Đóng gói/commit cục bộ + neo kết quả 3 vòng (`NOMINAL` / `CAL` / `VERIFY`) nếu muốn lưu vết trước khi mở pha **`DEV`**; và/hoặc
  2. Cấp phép bắt đầu thiết kế & chạy thực nghiệm trên tập **`DEV`** (`CausalDS`, sử dụng đúng cấu hình ngưỡng đã hiệu chuẩn `{"rq1": "9/10", "rq2": "1"}` và báo cáo song song biên danh nghĩa lẫn biên siết chặt).

