# Báo cáo Pha `TIME` chính thức (đủ 14/14 ô) — P1V5 Amendment 1 (`p1v5-v5.6-amendment1`)

## 1. Kết luận & Phán quyết (`Disposition`)

- **Phán quyết chính thức:** **`GO_READY_FOR_OSF_AMENDMENT1_AND_NOMINAL`**
- **Đối tượng đo:** Mã đã đóng băng tại commit `fbb0c515edb747e71ef90cdf797b048f85f5be2b`, GPG tag `p1v5-v5.6-amendment1` (chữ ký `Good signature` bởi khóa EDDSA `D911C7C674A3601C8D8B5581E1E142367875A81A`), manifest 35/35 file [`p1_v5_amendment1_candidate.sha256`](../../data/manifests/p1_v5_amendment1_candidate.sha256) (`SHA-256: c6411547…`), biên nhận replay `68/68 PASS` [`p1_v5_amendment1_replay_receipt.json`](../../data/manifests/p1_v5_amendment1_replay_receipt.json) (`SHA-256: 56eaa5e5…`).
- **Tổng thời lượng thực đo của pha `TIME`:** `204.8456s` elapsed wall (`192.3275s` tổng worker-seconds, `145.5313s` CPU), gồm **98 study `10,000` draws thật** trên **đủ 14/14 ô (`0` ô proxy chưa đo)** + kiểm `CAL` grid 5 ô. Tỷ lệ `cpu / worker` nhỏ nhất là `0.6365` (không có hiện tượng sleep bất thường).

---

## 2. Những gì ĐÃ THỰC ĐO (Measured Facts)

### A. Kiểm chứng cấu trúc & toàn vẹn trên 98 study pha `TIME`
- **Độ phủ mẫu bootstrap:** `98/98` study đều có `unique_draw_patterns == 10,000` (`draws_shape = [10000, 80]`).
- **Khớp byte-level Amendment 0:** `5/5` golden `tally_digest_sha256` tại `index=0` của `J0`, `J2`, `J5`, `J6`, `F1` khớp chính xác 100% với bản Amendment 0 đã ký.
- **Bất biến logic (`F1–F4` & toàn bộ 98 study):** `logic_violations == 0` trên mọi study (`all_logic_violations_zero = true`).
- **Cutoff nội nhóm của `J6`:** Trên 7 study `J6` thực đo (`index=0..6`), có `35` threshold đủ điều kiện, **`27` cutoff nội nhóm**, `7/7` study có cutoff nội nhóm $\rightarrow$ **`INTERPRETABLE`**.
- **Bộ nhớ RAM (Windows `GetProcessMemoryInfo` 64-bit):**
  - Đỉnh 1-worker: **`101.04 MiB`** (`<= 6,144 MiB` giới hạn `6 GiB/worker`).
  - Đỉnh song song 2-worker: **`98.30 MiB`** trên mỗi worker.

### B. Bảng thực đo theo từng ô (14/14 ô × 5 seed `index=0..4` = 70 study đơn luồng + 28 study song song 2-worker `index=5,6`)

| Ô | Số study / vòng | `mean_worker_s` (1w, 5 seed) | `min..max_worker_s` (1w) | `mean_cpu_s` (1w) | `mean_score_s` (1w) | `mean_worker_s` (2w, 2 seed) | Trực tiếp 1 vòng 1w (`worker-s`) |
|---|---:|---:|---:|---:|---:|---:|---:|
| `J0` | 5,000 | 2.2069 | 2.0334–2.3810 | 1.7500 | 1.7170 | 1.0903 | 11,034.35 |
| `J1` | 5,000 | 2.3650 | 1.9967–2.7541 | 1.7219 | 1.7556 | 1.1040 | 11,824.79 |
| `J2` | 5,000 | 1.7811 | 1.4333–1.9317 | 1.5000 | 1.3366 | 0.7348 | 8,905.70 |
| `J3` | 5,000 | 2.4145 | 2.1367–2.6377 | 1.9625 | 1.9059 | 0.8818 | 12,072.59 |
| `J4` | 5,000 | 2.0574 | 1.5203–2.5206 | 1.6563 | 1.6468 | 0.9392 | 10,287.03 |
| `J5` (`G=35`) | 5,000 | 2.4234 | 2.0734–2.9008 | 2.1125 | 1.9195 | 1.1275 | 12,117.08 |
| `J6` (`ties`) | 5,000 | 1.6630 | 1.5419–1.8170 | 1.4406 | 1.3564 | 0.9025 | 8,315.05 |
| `P1` | 5,000 | 1.6088 | 1.5599–1.6606 | 1.3531 | 1.2660 | 0.9087 | 8,044.11 |
| `P2` | 5,000 | 1.8201 | 1.6624–2.0144 | 1.5375 | 1.4263 | 0.9363 | 9,100.33 |
| `P3` | 2,000 | 1.8314 | 1.6213–2.1045 | 1.5438 | 1.4625 | 1.0522 | 3,662.80 |
| `F1` | 500 | 2.7043 | 2.3930–3.0641 | 2.2156 | 2.2315 | 1.0733 | 1,352.13 |
| `F2` | 500 | 2.3524 | 1.9670–2.8800 | 2.0000 | 1.9344 | 1.1780 | 1,176.19 |
| `F3` | 500 | 2.2608 | 1.7955–2.6847 | 1.8375 | 1.8262 | 1.1748 | 1,130.38 |
| `F4` | 500 | 1.5318 | 1.2331–1.6895 | 1.3438 | 1.2243 | 0.9695 | 765.89 |

### C. Lô song song 2-worker (28 study thật, `index=5,6`), `CAL` grid & Overhead thực đo
- **Lô 2 worker (`28` study = 14 ô × 2 seed):**
  - `joint_wall_s = 16.6171s` (`0.5935s` wall/study), `sum_worker_s = 28.1458s` (`1.0052s` worker/study), `sum_cpu_s = 27.7969s`.
  - **`effective_parallelism` (CPU/wall) = `1.6728×`**, **`wall_speedup` (worker/wall) = `1.6938×`**.
  - Khởi tạo + import + preflight mỗi worker: `0.2202s` và `0.2204s` (`8.99e-6s/study` khi chia trên 49,000 study).
- **Overhead ghi JSONL thực đo:** bình quân `0.000152s/study` $\rightarrow$ tổng overhead ghi đĩa + startup quy đổi là **`0.000161s/study`** (`7.90s` cho 49,000 study).
- **`CAL` 5-multiplier grid (`score_fixture_tally_grid` trên `J0, J5, J6, P3, F1`, `index=0`):**
  - Tỷ lệ bình quân 5 multiplier so với 1 multiplier: `rq1 = 1.0247×`, `rq2 = 1.0096×`, bình quân 1 family = **`1.0172×`**.

---

## 3. Những gì LÀ DỰ BÁO NGÂN SÁCH (Extrapolated Projections, `49,000` study/vòng)

Theo quy tắc không làm tròn trong [`p1_v5_6_null_simulation_appendix.md`](p1_v5_6_null_simulation_appendix.md#L36), trần cứng cho **tổng cộng cả `TIME + NOMINAL + CAL + VERIFY` (kể cả hệ số an toàn `1.5×`)** là **`168.00 worker-hours` (`604,800.0s`)**, tương ứng mốc tham chiếu **`2.74 worker-s/study`**:

| Kịch bản dự toán (đã cộng `TIME = 192.33s` + overhead thực đo) | Chiếu từ 1-worker 5 seed (`2.0367s/study`) | Chiếu từ 2-worker thực đo (`0.9681s/study`) | Trần 168h | Đạt? |
|---|---:|---:|---:|---|
| **1 vòng (`49,000` study)** | **27.72 worker-h** | **13.18 worker-h** | — | — |
| **3 vòng gross (`TIME + NOMINAL + CAL_1 + VERIFY`)** | 83.22 worker-h | 39.58 worker-h | 168.00h | PASS |
| **3 vòng với hệ số an toàn `1.5×`** | **124.80 worker-h** | **59.35 worker-h** | 168.00h | **PASS** |
| **Kịch bản xấu nhất `CAL` grid 2 họ + hệ số `1.5×`** *(chạy cả 5+5 multiplier qua `CAL` grid trên từng family, tổng `~4.03` vòng × `1.5`)* | **167.81 worker-h** (`66.06h` wall 2w trước `1.5×`) | **79.79 worker-h** (`31.42h` wall 2w trước `1.5×`) | 168.00h | **PASS** |

- Cả hai đường chiếu (`1-worker` bảo thủ lẫn `2-worker` thực tế ở chế độ chạy batch) đều đạt bình quân dưới `2.74 worker-s/study` (`2.04s` và `0.97s`) và nằm dưới trần `168 worker-hours` kể cả khi áp hệ số an toàn `1.5×` cho kịch bản xấu nhất hai họ cùng kích hoạt `CAL`. Lưu ý nhẹ: ở nhánh cực bảo thủ (tính đơn 1-worker không tính lợi thế chạy batch 2-worker), mức `167.81h` cho `CAL` 2 họ sát `168.00h` vì `score_fixture_tally_grid` chấm dư phần family còn lại; trong vận hành thực tế 2 worker trên laptop, tốc độ đo được là `0.968s/study` (`79.79 worker-h` sau nhân `1.5×`, wall thực tế `~31.4h`).

---

## 4. Cổng tiếp theo theo Phương án B

1. **Neo Amendment 1 lên OSF** (kèm tag `p1v5-v5.6-amendment1`, manifest 35 file, replay receipt `68/68`, và báo cáo `TIME` 14/14 ô này) **trước khi chạy bất kỳ study nào của pha `NOMINAL`**.
2. Chưa động `NOMINAL`/`CAL`/`VERIFY` cho tới khi chủ nghiên cứu hoàn tất bước OSF và ra lệnh mở pha suy luận.

