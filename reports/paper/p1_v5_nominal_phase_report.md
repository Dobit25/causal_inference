# Báo cáo pha `NOMINAL` (49,000 study) — P1V5 v5.6 Amendment 1 (`p1v5-v5.6-amendment1`)

## 1. Tóm tắt điều hành & Quyết định cổng (`TRIGGER_CAL_REQUIRED`)

- **Phạm vi thực thi:** Chạy đủ **14/14 ô** (`49,000 / 49,000` study) của pha `NOMINAL` theo đúng giao thức đã đăng ký trên OSF `cjby9` và bản tối ưu kỹ thuật **Amendment 1** (`https://osf.io/atcsk/overview`, tag `p1v5-v5.6-amendment1` @ `fbb0c515edb747e71ef90cdf797b048f85f5be2b`).
- **Quyết định cổng tự động (`assess_counts`):** **`TRIGGER_CAL_REQUIRED`** — nhóm giả thuyết cần hiệu chuẩn: **`["rq1"]`**.
  - **Nhóm `RQ2`:** **Đạt 9/9 ô** (`J0`–`J6`, `P1`, `P2` đều có cận trên Clopper–Pearson 95% `<= 0.06`; lớn nhất là `J2` = `0.05830`).
  - **Nhóm `RQ1`:** **Đạt 7/9 ô, vượt ngưỡng ở 2 ô** với cận trên Clopper–Pearson 95% `> 0.06`:
    - `J1`: `282 / 5,000` (`5.64%`), cận trên CP 95% = **`0.062061`** (`FAIL`).
    - `J5`: `293 / 5,000` (`5.86%`), cận trên CP 95% = **`0.064358`** (`FAIL`).
  - **Bất biến logic (`F1`–`F4` và toàn bộ 14 ô):** **`0` vi phạm** trên tất cả `49,000` study (`passed: true`).
  - **Điểm cắt nội tại (`J6`):** `19,122 / 25,000` (`76.49%`) thuộc miền nội tại trên `5,000 / 5,000` study (`interpretation = INTERPRETABLE`).
  - **Đối chứng dương (`P1`–`P3`):** **Đạt 100% tiêu chí (`>= 80%`)**, độ nhạy thực đạt **`98.80%`–`100.00%`**, `0` trường hợp `NA`.
- **Tài nguyên thực tế:** `59,743.03s` = **`16.60 worker-h`** (`15.25 CPU-h`), phiên chính 2 worker chạy liên tục `28,045.47s` (`7.79 giờ` wall-clock), bộ nhớ đỉnh **`105.59 MiB` / worker** (`<= 6,144 MiB`). Cộng dồn với pha `TIME` (`0.0534 worker-h`) mới sử dụng **`16.65 / 168.00 worker-h`** (`9.91%` trần ngân sách).
- **Trạng thái dừng theo giao thức:** **CHƯA** chạy pha `CAL`, `VERIFY`, `DEV`, `TEST`, `BOSS` hay bất kỳ lệnh `LLM`/`Ollama` nào — trình kết quả để chủ nghiên cứu duyệt mở pha `CAL` cho riêng họ `rq1` (hoặc giữ quyết định dừng/chỉ định khác).

---

## 2. Xác thực nguồn gốc & điều kiện preflight

| Thành phần | Giá trị xác thực từ [nominal_summary.json](file:///D:/Coding/Project/causal_inference/data/manifests/p1_v5_nominal_phase/nominal_summary.json) |
|---|---|
| OSF Amendment 1 | `https://osf.io/atcsk/overview` (Registered) |
| Git tag / commit | `p1v5-v5.6-amendment1` @ `fbb0c515edb747e71ef90cdf797b048f85f5be2b` |
| Manifest 35 file | `data/manifests/p1_v5_amendment1_candidate.sha256` (`35/35` khớp; SHA-256 `c64115478132e520458b8f21fc9cba165c61d128d4d50c378717aed903e13610`) |
| Python | `D:\Coding\Anaconda\envs\cau\python.exe` (SHA-256 `5812759bdd07062547301f59c2aaffeb4b4f50618601238380fcf3c9928ee6bb`) |
| Thư viện lõi | `numpy 1.26.4`, `scipy 1.13.1` (`PYTHONNOUSERSITE=1`, `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`) |
| Runner | [scripts/run_p1_v5_nominal_phase.py](file:///D:/Coding/Project/causal_inference/scripts/run_p1_v5_nominal_phase.py) (`2` worker, `chunk_size=20`, khóa đơn tiến trình `.phase.lock`) |

---

## 3. Kết quả kiểm tra Null FWER (`J0`–`J6`, `P1`, `P2`)

Ngưỡng cổng pha `NOMINAL`: cận trên khoảng tin cậy chính xác Clopper–Pearson 95% của xác suất bác bỏ giả theo họ (`family-wise`) phải `<= 0.06`.

| Ô | Số study | `RQ1` count / 5,000 | `RQ1` tỷ lệ | `RQ1` CP 95% upper | Cổng `RQ1` | `RQ2` count / 5,000 | `RQ2` tỷ lệ | `RQ2` CP 95% upper | Cổng `RQ2` | Kết luận ô |
|---|---:|---:|---:|---:|:---:|---:|---:|---:|:---:|:---:|
| `J0` | 5,000 | 244 | 4.88% | 0.054111 | PASS | 231 | 4.62% | 0.051383 | PASS | PASS |
| **`J1`** | **5,000** | **282** | **5.64%** | **0.062061** | **FAIL** | 222 | 4.44% | 0.049493 | PASS | **FAIL (`rq1`)** |
| `J2` | 5,000 | 269 | 5.38% | 0.059345 | PASS | 264 | 5.28% | 0.058299 | PASS | PASS |
| `J3` | 5,000 | 235 | 4.70% | 0.052223 | PASS | 253 | 5.06% | 0.055997 | PASS | PASS |
| `J4` | 5,000 | 250 | 5.00% | 0.055368 | PASS | 226 | 4.52% | 0.050333 | PASS | PASS |
| **`J5`** | **5,000** | **293** | **5.86%** | **0.064358** | **FAIL** | 239 | 4.78% | 0.053062 | PASS | **FAIL (`rq1`)** |
| `J6` | 5,000 | 260 | 5.20% | 0.057462 | PASS | 247 | 4.94% | 0.054740 | PASS | PASS |
| `P1` | 5,000 | 190 | 3.80% | 0.042752 | PASS | 221 | 4.42% | 0.049283 | PASS | PASS |
| `P2` | 5,000 | 255 | 5.10% | 0.056415 | PASS | 138 | 2.76% | 0.031722 | PASS | PASS |

### Chi tiết tỷ lệ bác bỏ từng contrast null (`na = 0` trên toàn bộ các ô và contrast)

| Ô | `rq1_bootstrap` | `rq1_llm_only` | `rq1_prior` | `rq2_llm_only` | `rq2_parser` |
|---|---:|---:|---:|---:|---:|
| `J0` | 100 (2.00%) | 91 (1.82%) | 90 (1.80%) | 126 (2.52%) | 132 (2.64%) |
| `J1` | 112 (2.24%) | 117 (2.34%) | 104 (2.08%) | 117 (2.34%) | 134 (2.68%) |
| `J2` | 99 (1.98%) | 106 (2.12%) | 111 (2.22%) | 151 (3.02%) | 134 (2.68%) |
| `J3` | 89 (1.78%) | 85 (1.70%) | 100 (2.00%) | 140 (2.80%) | 133 (2.66%) |
| `J4` | 103 (2.06%) | 103 (2.06%) | 86 (1.72%) | 123 (2.46%) | 126 (2.52%) |
| `J5` | 96 (1.92%) | 105 (2.10%) | 125 (2.50%) | 130 (2.60%) | 135 (2.70%) |
| `J6` | 115 (2.30%) | 95 (1.90%) | 96 (1.92%) | 132 (2.64%) | 143 (2.86%) |
| `P1` | *(positive control)* | 102 (2.04%) | 99 (1.98%) | 124 (2.48%) | 119 (2.38%) |
| `P2` | 101 (2.02%) | 87 (1.74%) | 105 (2.10%) | 138 (2.76%) | *(positive control)* |

---

## 4. Kết quả đối chứng dương (`P1`–`P3`), nội tại `J6` và bất biến logic (`F1`–`F4`)

### 4.1. Đối chứng dương (`P1`, `P2`, `P3`)

| Ô | Contrast | Detected / Denominator | Detection rate | CP 95% CI | `NA` | Kết luận |
|---|---|---:|---:|---|---:|:---:|
| `P1` | `rq1_bootstrap` | 4,940 / 5,000 | 98.80% | `[0.984580, 0.990831]` | 0 | PASS |
| `P2` | `rq2_parser` | 5,000 / 5,000 | 100.00% | `[0.999262, 1.000000]` | 0 | PASS |
| `P3` | `rq1_llm_only` | 1,982 / 2,000 | 99.10% | `[0.985813, 0.994658]` | 0 | PASS |
| `P3` | `rq1_prior` | 2,000 / 2,000 | 100.00% | `[0.998157, 1.000000]` | 0 | PASS |
| `P3` | `rq2_llm_only` | 2,000 / 2,000 | 100.00% | `[0.998157, 1.000000]` | 0 | PASS |

### 4.2. Điểm cắt nội tại (`J6`)

- `studies`: `5,000` | `studies_with_interior`: `5,000`
- `interior / eligible`: `19,122 / 25,000` (`76.49%`)
- `interpretation`: **`INTERPRETABLE`**

### 4.3. Bất biến logic (`F1`–`F4` và toàn bộ 14 ô)

Tất cả 14 ô đều đạt `logic_violations = 0` (`passed: true` cho `F1`–`F4`). Tổng số cơ hội kiểm tra trên `F1`–`F4` (`500` study/ô):

| Ô | `availability` (`parser`/`llm_only`) | `fixed_tail` (`parser`/`llm_only`) | `matched_clone` (`parser` / `llm_only`) | `empty_zero` (`parser` / `llm_only`) | `no_na_claim` (`parser` / `llm_only`) | `observed_clone` (`parser`) | Vi phạm |
|---|---:|---:|---:|---:|---:|---:|---:|
| `F1` | 500 / 500 | 500 / 500 | 5,000,000 / — | 0 / — | 481 / — | 19 | **0** |
| `F2` | 500 / 500 | 500 / 500 | 5,000,000 / — | 0 / — | 250 / — | 250 | **0** |
| `F3` | 500 / 500 | 500 / 500 | 5,000,000 / — | 0 / — | 18 / — | 482 | **0** |
| `F4` | 500 / 500 | 500 / 500 | 4,997,876 / 4,997,876 | 2,124 / 2,124 | 500 / 500 | — | **0** |

---

## 5. Tài liệu đầu ra & SHA-256

- Báo cáo tổng hợp JSON: [nominal_summary.json](file:///D:/Coding/Project/causal_inference/data/manifests/p1_v5_nominal_phase/nominal_summary.json)
- Nhật ký từng study (14 file `.jsonl` trong `data/manifests/p1_v5_nominal_phase/`):
  - `nominal_F1.jsonl`: `ca99f14d8894d93b5c2863c4c4d001269ff885a9f3fb1600e584fc8b8ac61bb1`
  - `nominal_F2.jsonl`: `26b8dc1f28593be1dcaab6c2fb1a96e63272aa14c087543dd02cc7d9160ed3ad`
  - `nominal_F3.jsonl`: `6b9b13799fda3106bc404399d4ee69e426da7bc48d8f965856a045c4d179870c`
  - `nominal_F4.jsonl`: `ff21adbd2e9cc54e8c6c86b220e9b8b8b4e80de34bc512effa9a792116ef6b91`
  - `nominal_J0.jsonl`: `a583055428ba5c40e292221a51967fced5f3b0729515479964efe845eb455f6f`
  - `nominal_J1.jsonl`: `f837bd8bfa385bc55c82865c861e09433b8cea5dd673531014688a0199010690`
  - `nominal_J2.jsonl`: `10a4aabfda716d3115acd6ea31b04f2c1ae795be3e14aaf987f48368671272ac`
  - `nominal_J3.jsonl`: `a22fac8f63df3b8b607e98a417c66195eca53462638dbe490f40b590de9af90e`
  - `nominal_J4.jsonl`: `865a6cc4a6f71cff8cec34404bbe4adc7572e3f3a1667e8a67497689278dc1a6`
  - `nominal_J5.jsonl`: `471b72142084d76103b28ead143bd4615d59b01e72b2494f9d03e365e839c2f7`
  - `nominal_J6.jsonl`: `cbb9711d0fb864337dc0ccc1587802792b51084fd9dcf2a3dd338ea78b79583e`
  - `nominal_P1.jsonl`: `ca105024566777a2eb2ad26e39ab89381cee7e12a61d6793330326d90edc45c6`
  - `nominal_P2.jsonl`: `14e8bb14e45e59d44e6c36b2dc528f7259f10927dbe05e4513837befd3e70c17`
  - `nominal_P3.jsonl`: `2f9c501de3f01f9c169c39b0889df5942eba4b60f9319741add0814f184076e7`
- Bản chốt SHA-256 hiện vật pha `NOMINAL`: [data/manifests/p1_v5_nominal_phase_artifacts.sha256](file:///D:/Coding/Project/causal_inference/data/manifests/p1_v5_nominal_phase_artifacts.sha256)

---

## 6. Đề xuất bước tiếp theo (chờ chủ nghiên cứu duyệt)

1. Kết luận pha `NOMINAL` là **`TRIGGER_CAL_REQUIRED`** với duy nhất họ **`rq1`** (vượt nhẹ ngưỡng 0.06 ở `J1 = 0.062061` và `J5 = 0.064358`), trong khi **`rq2` đã đạt 9/9 ô**, **`P1`–`P3` đạt `98.80%`–`100.00%`**, **`J6` `INTERPRETABLE`**, và **`F1`–`F4` có `0` vi phạm**.
2. Theo thiết kế đã đăng ký (`p1_v5_6_null_simulation_appendix.md` & `p1_v5_simulation_harness.py`), bước tiếp theo hợp lệ là chạy pha **`CAL`** (`B_family_grid` cho riêng họ `rq1`, trên đúng `p1v5-v5.6-amendment1`, sau đó nếu tìm được `alpha_cal` đạt tất cả tiêu chí `NOMINAL` thì chạy **`VERIFY`** độc lập; ngân sách còn lại `168 - 16.65 = 151.35 worker-h` hoàn toàn dư cho `CAL` + `VERIFY` dựa trên ước lượng từ pha `TIME`).
3. Chỉ tiến hành viết runner và mở pha `CAL` khi chủ nghiên cứu xác nhận bằng văn bản.

