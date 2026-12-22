# P1V5 Amendment 0 — Báo cáo Partial Timing Pilot Pha `TIME` (Early Stop)

Ngày lập: 2026-11-24 (giờ Việt Nam)  
Phạm vi: **Partial TIME / early stop (đo 5/14 ô, 1 seed `index=0`/ô)** trên gói **Amendment 0** đã ký (`p1v5-v5.6-amendment0` @ `32c40d7b8ebb99e474d9ef72bd48d202a2480f1b`) theo giao thức `v5.6` (`p1v5-v5.6-predev-osf1` @ `5ec4242af5f597eb10c5e982ecd00dc04d1fabe2`).  
Trạng thái kết luận: **`STOP_BEFORE_INFERENTIAL_RUNS (BUDGET_EXCEEDED)`** — phản ánh **chi phí của implementation hiện tại** (đủ bằng chứng để dừng trước mọi mô phỏng suy luận, **không phải** kết quả khoa học âm tính của P1V5, **không phải** completed 14-cell protocol TIME và **không** thể dùng để cấp `GO`). Không khởi chạy `NOMINAL`/`CAL`/`VERIFY`, không sửa gói đã ký.

---

## 1. Xác minh preflight, đường chạy thật và phạm vi overhead

- **Chữ ký & toàn vẹn:** `34/34` file trong `data/manifests/p1_v5_amendment0_j6_candidate.sha256` khớp SHA-256 (`0` sai lệch); `4/4` file OSF #1 khớp tag; `scripts/verify_p1_v5_6_package.py` PASS; `git verify-tag` cho Good signature của chủ nghiên cứu trên cả hai tag.
- **Môi trường & cấu hình:** `D:\Coding\Anaconda\envs\cau\python.exe` (SHA-256 `5812759bdd07062547301f59c2aaffeb4b4f50618601238380fcf3c9928ee6bb` khớp replay receipt), `numpy==1.26.4`, `scipy==1.13.1`, `PYTHONNOUSERSITE=1`, `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`, `PYTHONPATH=D:\Coding\Project\causal_inference\src`.
- **Entrypoint đo thật (`scripts/run_p1_v5_time_pilot.py` — wrapper đo bên ngoài, không sửa 34 file Amendment 0 đã ký; có ghi log/JSON đầu ra vào `data/manifests/`):**
  1. `fixture_dgp(cell, rq=1|2, index=0, phase="TIME")`
  2. `paired_fixture_study("TIME", cell, 0, rq1, rq2)` (gọi `paired_draws("TIME", cell, 0, scenes=80, draws=10000)`)
  3. `_score_phase_fixture_tallies(("TIME", {cell: [item]}), {"rq1": Fraction(1), "rq2": Fraction(1)})` (gọi `score_fixture_tally` $\rightarrow$ `score_simulation_fixture` $\rightarrow$ `score_cell_a` với `batch_size=64`).
- **Xác thực không phải fixture rút gọn:** cả 5 study thực đo hợp lệ đều có `draws_shape = [10000, 80]` và **`unique_draw_patterns = 10000`** (không dùng hằng số lặp `1` hay `2` mẫu như các unit test pytest).
- **Lý do dừng sớm (ngoài lịch ban đầu):** Bản kế hoạch lưu trước khi chạy chỉ ghi mốc `10s / 60s` cho số lần lặp Giai đoạn 2; sau khi `J0:0` thực đo mất `620.9510s` (`total_cpu_s = 564.2188s`), pilot được **dừng sớm ngoài lịch ban đầu** ở `5/14` ô (1 seed/ô) thay vì chạy tuần tự 14 ô.
- **Phạm vi overhead đã đo vs chưa tính trong đồng hồ từng study:**
  - *Đã tính trong `total_worker_s`:* `dgp_rq1_s + dgp_rq2_s`, `pair_bind_s`, toàn bộ `_score_phase_fixture_tallies` (`phase_tally_s`), và `serialize_s` (`json.dumps` trong RAM).
  - *Nằm ngoài đồng hồ từng study:* khởi động tiến trình Python, import module, preflight hash 34 file, kiểm đếm `_count_unique_draw_patterns` sau study, I/O ghi file JSONL xuống đĩa, và các lệnh chẩn đoán ngắn.
- **Lệnh thực thi hợp lệ:**
  - `python scripts/run_p1_v5_time_pilot.py --mode single --cells J0 --indices 0 --out data/manifests/p1_v5_time_pilot_measurements.jsonl`
  - `python scripts/run_p1_v5_time_pilot.py --mode parallel2 --pairs J5:0,J6:0 --out data/manifests/p1_v5_time_pilot_parallel2_j5_j6.json`
  - `python scripts/run_p1_v5_time_pilot.py --mode parallel2 --pairs J2:0,F1:0 --out data/manifests/p1_v5_time_pilot_parallel2_j2_f1.json`
  - `python scripts/run_p1_v5_time_pilot.py --mode summarize --in data/manifests/p1_v5_time_pilot_measurements.jsonl --parallel-list data/manifests/p1_v5_time_pilot_parallel2_j5_j6.json,data/manifests/p1_v5_time_pilot_parallel2_j2_f1.json --out data/manifests/p1_v5_time_pilot_summary.json`

---

## 2. Kết quả thực đo end-to-end (5/14 ô, `index=0`, đủ 10,000 draws)

### Bảng 2.1 — Số liệu từng study pha `TIME` (`index=0`)

| Ô (`kind`) | Luồng | `G` max | `total_cpu_s` (s) | `total_worker_s` (s) | `dgp` (s) | `bind` (s) | `_score_phase_fixture_tallies` (s) | `unique_draw_patterns` | Peak RSS (MiB) | Peak Commit (MiB) | Ghi chú đặc thù |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **`J0`** (`inference`) | 1 worker | 14 | **564.2188** | 620.9510 | 0.0695 | 0.1319 | 620.7494 | 10,000 | 130.02 | 1072.77 | Tham chiếu chuẩn (90.9% CPU/wall) |
| **`J5`** (`inference`) | 2 worker (Batch A) | **35** | **583.6563** | 4865.3997* | 0.0766 | 0.1427 | 4865.1802* | 10,000 | **132.86** | 1075.87 | `max_scm_edges = 35` xác nhận; *elapsed bất thường |
| **`J6`** (`inference`) | 2 worker (Batch A) | 14 | **379.0938** | 4649.9078* | 0.0529 | 0.1272 | 4649.7275* | 10,000 | 129.71 | 1072.63 | `cutoffs`: `eligible=5, interior=4` (`INTERPRETABLE`); *elapsed bất thường |
| **`J2`** (`inference`) | 2 worker (Batch B) | 14 | **328.9063** | **332.2922** | 0.0611 | 0.1152 | 332.1157 | 10,000 | 129.61 | 1071.67 | 2-bin tie dày (`L=2`, 99.0% CPU/wall, không bất thường) |
| **`F1`** (`logic`) | 2 worker (Batch B) | 14 | **398.7500** | **402.9726** | 0.0630 | 0.1122 | 402.7972 | 10,000 | 129.80 | 1072.87 | `logic_violations=0` (`matched_clone=9999`, `empty_zero=1`), không bất thường |

> \* **Lưu ý đo đồng hồ Batch A:** Trong khoảng ~11:05–12:08 khi `Batch A` (`J5:0, J6:0`) chạy nền, `perf_counter()` (`total_worker_s`) tăng bất thường lên `~4,650–4,865s` trong khi `total_cpu_s` (`time.process_time()`) là `583.6563s` (`J5:0`) và `379.0938s` (`J6:0`), **nghi do hệ điều hành vào chế độ nghỉ/sleep (chưa xác minh bằng Windows Event Log)**. Do đó các bảng tổng hợp dùng cả `total_cpu_s` lẫn mốc Batch B không bất thường (`J2:0`) để đối chiếu độc lập.

### Bảng 2.2 — Đo song song 2 worker & RAM

| Lô 2 worker | Cặp chạy | `joint_wall_s` (s) | `sum_worker_s` (s) | `sum_cpu_s` (s) | Tỷ lệ `sum_cpu/wall` | Max Peak RSS / worker | Sum Peak RSS 2 workers | Đạt trần `<= 6 GiB/worker`? |
|---|---|---:|---:|---:|---:|---:|---:|---|
| **Batch A** | `J5:0, J6:0` | 4866.9010* | 9515.3075* | 962.7500 | 0.1978* (nghi do OS sleep) | 132.86 MiB | 262.57 MiB | **Đạt** (~0.13 GiB) |
| **Batch B** | `J2:0, F1:0` | **415.5715** | **735.2648** | **727.6563** | **1.7510×** (`worker/wall = 1.7693×`) | 129.80 MiB | 259.42 MiB | **Đạt** (~0.13 GiB) |

**Tổng thời gian trong đồng hồ study của 5 study `TIME` (chưa gồm startup/import/preflight/I/O đĩa ngoài study):** `2,254.625 CPU-s` (`0.6263 CPU-hours`); `10,871.5232 worker-s` (`3.0199 worker-hours`); tổng wall-clock 3 lệnh `5,903.4234s` (`1.6398h`).

---

## 3. Ngoại suy chưa làm tròn & đối chiếu trần `168 worker-hours` (`604,800s`)

**Bằng chứng đơn ô sạch để giữ `STOP` (không phụ thuộc giả thuyết sleep ở Batch A hay proxy 49k):** riêng `J2:0` ở Batch B (không bất thường đồng hồ) đo được **`332.2922 worker-s` (`328.9063 CPU-s`)**. Nếu `5,000` study `J2` của 1 vòng có chi phí tương đương 1 seed này, riêng `J2` đã tốn **`1,661,461 worker-s` (~`461.52 worker-hours`)**, vượt trần `168 worker-hours` của toàn chương trình ngay trong một kịch bản đơn lẻ.

Bảng dưới đây trình bày số học chưa làm tròn từ [p1_v5_time_pilot_summary.json](file:///D:/Coding/Project/causal_inference/data/manifests/p1_v5_time_pilot_summary.json) dựa trên `total_cpu_s` (khóa JSON thô `zero_assumption_measured_cells_lower_bound` trong file JSON được giữ nguyên để khớp log, và được diễn giải đúng bản chất như sau):
- Cột 1 là **ngoại suy một phần từ 5 study đã đo (`index=0`), bỏ qua chi phí 9 ô còn lại** (gán `0s` cho 9 ô chưa đo — không phải cận dưới toán học tuyệt đối vì vẫn giả định 1 seed đại diện cho `5,000`/`500` study và `process_time()` cộng CPU mọi luồng trong tiến trình).
- Cột 2 là **ngoại suy 49,000 study/vòng theo proxy cấu trúc** (`J1, J3, P1, P2, P3 → J0`; `J4 → J6`; `F2, F3, F4 → F1`).

| Chỉ tiêu (theo `total_cpu_s` từng tiến trình) | Ngoại suy một phần từ **5 study đã đo** (`20,500` study của 5 ô được đại diện; 9 ô kia đặt = `0s`) | Ngoại suy **49,000 study/vòng** (dùng proxy cấu trúc cho 9 ô chưa đo) | Trần / So sánh |
|---|---:|---:|---|
| Bình quân gia quyền trên mẫu số tương ứng | **462.3780s** (trên **20,500** study của 5 ô) | **497.6563s** (trên **49,000** study) | Mốc tham chiếu phụ lục: `2.7429s` |
| 1 vòng (`NOMINAL` đơn lẻ) | **9,478,750.0s** (**2,632.9861h**) | **24,385,156.25s** (**6,773.6545h**) | **Vượt `168h` ngay từ 1 vòng** (`15.68×` / `40.32×`) |
| 1 vòng + tổng `total_cpu_s` của 5 study `TIME` | 9,481,004.625s (2,633.6124h) | 24,387,410.875s (6,774.2808h) | Quá trần `168h` |
| 3 vòng gộp + 5 study `TIME` (chưa × 1.5) | 28,438,504.625s (7,899.5846h) | 73,157,723.375s (20,321.5898h) | Quá trần `168h` |
| **3 vòng × `1.5×` + 5 study `TIME`** | **42,656,629.625s** (**11,849.0638h**) | **109,735,457.75s** (**30,482.0716h**) | Trần `604,800.0s` (`168h`) — **VƯỢT 70.53× / 181.44×** |
| Thời gian chờ ước tính ở 2 worker (`÷ 1.7510` từ Batch B) | ~6,767.1 wall-hours | ~17,408.6 wall-hours | Bất khả thi |
| Kịch bản vào `CAL` không cache trong `_run_phases` đã ký (`8×` / `13×`) | 21,064.5h (`8×`) / 34,229.4h (`13×`) | 54,189.9h (`8×`) / 88,058.1h (`13×`) | Chưa nhân hệ số `1.5×` |

---

## 4. Nghi phạm tối ưu hóa từ mã nguồn & truy vết lỗi kỹ thuật trong phiên

### 4.1. Nghi phạm tối ưu hóa có căn cứ từ mã nguồn (chưa chạy profiler riêng từng hàm)
Đồng hồ ở `J0:0` đo quanh toàn bộ `_score_phase_fixture_tallies` (`620.7494s / 620.9510s`), chưa chạy profiler chi tiết để phân tách tỷ trọng chính xác cho từng dòng mã. Từ đọc mã nguồn gói đã ký (`0` sửa đổi), các nghi phạm chính gồm:
1. **Số học `fractions.Fraction` trên ~10,000 unique draw pattern:** `score_cell_a` gọi `expected_prefix_risks` (`src/fourgraph/p1_v5_scoring_math.py:5-21`) trả về hàng trăm đối tượng `Fraction` rồi cộng `sum(...)`, làm mẫu số chung tăng lớn (kiểm tra độc lập 5 lượt trên cấu hình mẫu `J0` 440 cạnh ở 10 bin gợi ý `~0.015s/5 lượt`, nhưng chưa profile đầy đủ bên trong hàm tổng).
2. **Chấm cả hai họ RQ ở mỗi lượt gọi `score_cell_a`:** `score_fixture_tally` gọi `score_simulation_fixture` 2 lần (một cho `parts["rq1"]`, một cho `parts["rq2"]`), trong khi mỗi lượt `score_cell_a` vẫn chạy nhánh tính cả RQ1 và RQ2 (và trên `VERIFY` khi `multiplier != 1` chạy lại `nominal`).
3. **Tính cả chuỗi `expected_prefix_risks` khi `_prior` chỉ dùng `[-1]`, và không tái sử dụng kết quả bootstrap giữa 5 ứng viên `CAL` trên cùng dữ liệu/draw.**

### 4.2. Truy vết sự cố & lỗi lệnh kỹ thuật trong phiên
1. **Lỗi truy vấn RAM qua `Get-CimInstance Win32_OperatingSystem` (`exit code 1`):** bị sandbox chặn truy cập CIM (`Access to a CIM resource was not available to the client`); khắc phục bằng `ctypes.windll.kernel32.GlobalMemoryStatusEx` (chỉ đọc).
2. **Lỗi xác minh GPG tag trong PowerShell (`exit code 1`):** `git tag -v` trong sandbox báo lỗi MSYS2 (`0xC0000022`); khi chạy `git verify-tag ... 2>&1` ngoài sandbox, `gpg` xuất chữ ký hợp lệ (`Good signature`) ra `stderr` khiến PowerShell bắt `NativeCommandError` trả `exit code 1` dù cả hai tag đều xác nhận `Good signature`.
3. **Lỗi probe `J0:0` đầu tiên (`task-416`, `exit code 1`):** ném `OSError: [WinError -1073741816] (0xc0000008)` tại `GetProcessMemoryInfo` do thiếu khai báo `argtypes`/`restype` 64-bit cho `HANDLE`. Đã sửa trong `scripts/run_p1_v5_time_pilot.py` và chạy lại thành công ở `task-422`; lượt lỗi `task-416` không sinh dòng đo nào và không tính vào 5 study hợp lệ.

---

## 5. Kết luận & Lộ trình đề xuất

- **Quyết định hiện tại:** **`STOP_BEFORE_INFERENTIAL_RUNS (BUDGET_EXCEEDED)`** đối với implementation hiện tại. Theo phụ lục dòng 36, **không khởi chạy `NOMINAL`, `CAL`, `VERIFY`, `DEV`, `TEST` hay bất kỳ lệnh `BOSS`/LLM nào**.
- **Trình tự bước tiếp theo (chờ chủ nghiên cứu duyệt từng bước):**
  1. **Bước 2 (sau khi duyệt disposition này):** chạy một bước **profiling thực tế (`cProfile` / thống kê hàm)** trên 1 study `TIME` để đo chính xác tỷ trọng từng điểm nghẽn trước khi thiết kế bản vá.
  2. **Thiết kế bản tối ưu implementation (chỉ tối ưu hiện thực, không đổi endpoint/$\alpha$/NA/gate/số draw/số study):** ưu tiên tách không chấm thừa họ RQ còn lại khi chấm payload riêng, tránh tính cả dãy prefix khi chỉ cần risk tại 1 điểm cắt, tối ưu vòng tính toán trên 10,000 draw, và tái sử dụng phân phối mẫu bootstrap giữa các ứng viên `CAL` *trên cùng dữ liệu/draw* (không chia sẻ giữa các pha độc lập).
  3. **Kiểm tương đương nghiêm ngặt & khóa phiên bản kế nhiệm:** ngoài 45 test cũ, kiểm đối chiếu tương đương trực tiếp với scorer Amendment 0 gốc trên từng contrast, NA, cận dưới, ca sát ngưỡng, `J6` và `F1–F4`, replay sạch, ký bản kế nhiệm, neo OSF, rồi chạy lại `TIME` với lịch và quy tắc dừng viết sẵn **trước** khi đo.


