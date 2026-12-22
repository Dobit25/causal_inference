# P1V5 Phase TIME — Biên bản tiếp quản và Kế hoạch Timing Pilot

Ngày lập: 2026-11-24 (giờ Việt Nam)  
Mục tiêu: Ghi nhận tiếp quản gói P1V5 Amendment 0 đã ký và khóa kế hoạch đo thời gian/RAM pha `TIME` trước lệnh chạy `TIME` đầu tiên.

---

## Phần A — Biên bản tiếp quản (trước khi chạy `TIME`)

### 1. Tag, commit, manifest, biên nhận và môi trường đã xác minh

#### Đã xác minh trực tiếp tại workspace local (`D:\Coding\Project\causal_inference`)
- **Nhánh và HEAD:** `dev` tại commit `32c40d7b8ebb99e474d9ef72bd48d202a2480f1b`.
- **Signed tag OSF #1 (`p1v5-v5.6-predev-osf1`):**
  - Trỏ tới commit `5ec4242af5f597eb10c5e982ecd00dc04d1fabe2`.
  - `git verify-tag p1v5-v5.6-predev-osf1` (chạy bên ngoài sandbox để GPG truy cập key local): `Good signature from "Tung Hoang Truong <truonghoangtung25@gmail.com>" [ultimate]`, key EDDSA `D911C7C674A3601C8D8B5581E1E142367875A81A`, ký lúc `Sun Nov 22 23:51:13 2026 SEAST`.
  - Đối chiếu 4/4 file trong thông điệp tag (`data/manifests/p1_v5_6_review_package.json`, `reports/paper/p1_v5_preregistration_draft_v5_6.md`, `reports/paper/p1_v5_6_null_simulation_appendix.md`, `reports/paper/p1_v5_6_scorer_spec.md`): cả 4 SHA-256 trên đĩa khớp nguyên vẹn, `git diff p1v5-v5.6-predev-osf1` cho 4 file rỗng.
  - Script `scripts/verify_p1_v5_6_package.py` chạy bằng Python `cau` trả `PASS_REVIEW_PACKAGE; mutation checks PASS; legacy pins PASS; N replay PASS; NOT SIGNED` (`NOT SIGNED` là phản hồi của script Python do script không chạy `gpg`, chữ ký GPG đã được xác minh riêng qua `git verify-tag`).
- **Signed tag Amendment 0 (`p1v5-v5.6-amendment0`):**
  - Trỏ tới commit `32c40d7b8ebb99e474d9ef72bd48d202a2480f1b` (khớp `HEAD`).
  - `git verify-tag p1v5-v5.6-amendment0`: `Good signature from "Tung Hoang Truong <truonghoangtung25@gmail.com>" [ultimate]`, key EDDSA `D911C7C674A3601C8D8B5581E1E142367875A81A`, ký lúc `Mon Nov 23 20:40:24 2026 SEAST`.
  - `data/manifests/p1_v5_amendment0_j6_candidate.sha256` có SHA-256 `d4aa2b65f8361a69f65158d7975c4f6bd57a222778bfc8f22becbcb0b4c5a8f7` (khớp tag); đối chiếu trên đĩa **34/34 file khớp SHA-256** (`0` sai lệch).
  - `data/manifests/p1_v5_amendment0_j6_replay_receipt.json` có SHA-256 `b91ca1f1c1a803aced961631c0c6dd0fc5a1da1caeb17180a2377ce316cd199c` (khớp tag); `git diff p1v5-v5.6-amendment0` trên toàn bộ 34 file + manifest + biên nhận rỗng.
- **Python & gói khóa:**
  - `D:\Coding\Anaconda\envs\cau\python.exe` có SHA-256 `5812759bdd07062547301f59c2aaffeb4b4f50618601238380fcf3c9928ee6bb`, khớp trường `python_exe_sha256` trong `p1_v5_amendment0_j6_replay_receipt.json`.
  - Thư mục staging/prefix rebuild trong `%TEMP%\p1v5-amendment0-rebuild-20261123\runtime-9ff5199f-a87c-42d4-817e-8a9f4486ea90\python.exe` tồn tại và cũng có cùng SHA-256.
  - Phiên bản runtime đã khóa: Python `3.10.21`, `numpy==1.26.4`, `scipy==1.13.1`, `pytest==8.4.2` (khớp `configs/p1_v5_amendment0_fixture_requirements.txt`).
- **Tài nguyên máy lúc tiếp quản:** `16` CPU logic, `15.78 GiB` RAM vật lý (`2.04 GiB` trống, tải 87% tại thời điểm preflight), không có tiến trình `java`, `ollama`, `tetrad`, `Rscript` đang chạy. Các thay đổi cục bộ chưa commit ngoài gói Amendment 0 (như `README.md`, `CausalDS.md`, `p1v5_build_process.md`, các file P1V3/P1V4) được giữ nguyên không đụng tới.

#### Được chủ nghiên cứu xác nhận (chưa kiểm chứng trực tiếp bằng gọi mạng OSF trong phiên này)
- OSF #1 (`https://osf.io/cjby9/overview`) và Amendment 0 (`https://osf.io/wcfr6/overview`) đã hết trạng thái *Pending approval*.
- ZIP tải lại từ OSF của Amendment 0 khớp: `34/34` file trong manifest và `38/38` file toàn gói (`b062737615c20bdab871399400f1b4928aaa07828515506a1d914fb764227686`) khớp commit đã ký.
- `45/45` pytest trong `p1_v5_amendment0_j6_replay_receipt.json` (`144.6` giây) là test phần mềm trên fixture, không phải timing pilot hay bằng chứng FWER/power.

---

### 2. Tham chiếu chính xác các quy định trong phụ lục & protocol đã ký

1. **Tải công việc (Workload):**
   - `reports/paper/p1_v5_6_null_simulation_appendix.md` bảng dòng 15–28 và dòng 36:
     - 9 kịch bản suy luận (`J0, J1, J2, J3, J4, J5, J6, P1, P2`) × `5,000` studies = `45,000`
     - 4 kịch bản logic (`F1, F2, F3, F4`) × `500` studies = `2,000`
     - `P3` (positive-only) = `2,000`
     - Tổng một vòng đầy đủ = **`49,000` studies/vòng**, mỗi study gồm 80 scene ghép cặp (`G = 8+2j` cho tầng `j=0..3`, trừ `J5` dùng `G = 8, 16, 24, 35`) và `10,000` paired bootstrap inner draws (dòng 3, 11, 27, 36).
     - Giao thức v5.6 dòng 56 xác nhận: `"49,000 studies per full round"`.
2. **RNG và tách pha `TIME`:**
   - Phụ lục dòng 9: `"Use NumPy PCG64, independently keyed by SHA-256 of UTF-8 'P1V5.4|phase|scenario|study|stream' (first 16 digest bytes unsigned big-endian); phases TIME, NOMINAL, CAL, VERIFY. Number studies from 0."`
   - Hiện thực trong `src/fourgraph/p1_v5_simulation_harness.py` dòng 13 (`PHASES`), dòng 33 (`CONFIG["namespace"] = "P1V5.4"`), dòng 37–46 (`seed_for`, `rng_for`).
   - Do đó, chạy với `phase="TIME"` hoàn toàn không tiêu thụ stream seed của `NOMINAL`, `CAL`, `VERIFY`.
3. **Giới hạn tài nguyên phần cứng & cô lập môi trường:**
   - Phụ lục dòng 36: `"At most two workers, 6 GiB each, no concurrent BOSS batches or Ollama on the 16 GiB laptop."`
   - Giao thức v5.6 dòng 317: dành cửa sổ tính toán riêng, không chạy đồng thời `BOSS`, `Ollama` hay tác vụ nặng cạnh tranh.
4. **Ngân sách & phép ngoại suy:**
   - Phụ lục dòng 36: `"Upper-bound budget uses 49,000 studies for each of up to three rounds. Hard ceiling 168 worker-hours TOTAL across timing, nominal, calibration and verification, not per round. Gross ceiling 4.11 worker-seconds/study for three rounds; with 1.5× safety factor at most 2.74 measured worker-seconds/study before other overhead. Time each regime (including G=35 and interior ties) end-to-end; project using measured per-cell costs × counts and include overhead. If unaffordable stop before inferential runs."`
   - Phụ lục dòng 40: `"Timing gate uses unrounded budget arithmetic (168 × 3600 seconds across all rounds including overhead); exclusive window scheduled in protocol."`
   - `2.74` worker-s/study chỉ là mốc tham chiếu tính từ trần trước overhead; phép quyết định dùng **tổng số học chưa làm tròn** (`168 × 3600 = 604,800` worker-seconds), cộng chi phí từng ô $\sum_c (\bar{t}_c \times N_c)$, nhân hệ số an toàn `1.5×`, cộng overhead thực tế của `TIME` (không tính trùng), và tách riêng **worker-hours** với **wall-clock hours**.
5. **Quy tắc scorer chung & không rút gọn:**
   - `reports/paper/p1_v5_6_scorer_spec.md` dòng 12–14 và `v5.6` dòng 63: mô phỏng và TEST dùng chung một lõi scorer (`score_cell_a`, `batch_size=64`, đủ `10,000` paired draws thật; mọi chạy ít draw hơn chỉ là debug, không dùng làm bằng chứng timing).

---

### 3. Entrypoint thực sự end-to-end và bằng chứng không dùng mock/fixture rút gọn

- **Đường chạy end-to-end thật dưới các module đã ký (0 sửa đổi byte đã ký):**
  1. **Sinh dữ liệu hai RQ cho một study tại `phase="TIME"`:**
     - `fourgraph.p1_v5_simulation_fixture_dgp.fixture_dgp(cell, rq=1, index=i, phase="TIME")`
     - `fourgraph.p1_v5_simulation_fixture_dgp.fixture_dgp(cell, rq=2, index=i, phase="TIME")`
     (`src/fourgraph/p1_v5_simulation_fixture_dgp.py:18-98`) — dùng `rng_for("TIME", cell, i, ...)` tạo đủ 320 cặp context/prediction cho 4 method × 80 scene và 400 prior fit (`5 threshold × 80 scene`), bao gồm `G=35` ở tầng 3 của `J5` và cơ chế cắt trong nhóm hòa toàn cục ở `J4`/`J6`.
  2. **Ràng buộc 2 payload RQ + sinh ma trận `10,000 × 80` bootstrap draw thật:**
     - `fourgraph.p1_v5_simulation_harness.paired_fixture_study("TIME", cell, i, rq1, rq2)`
     (`src/fourgraph/p1_v5_simulation_harness.py:99-108`) — gọi `paired_draws("TIME", cell, i, scenes=80, draws=10000)` (PCG64) và băm SHA-256 kiểm toàn vẹn.
  3. **Chấm điểm qua scorer chung + thống kê phase/chẩn đoán J6/bất biến F1–F4:**
     - `fourgraph.p1_v5_simulation_harness._score_phase_fixture_tallies(("TIME", {cell: [item]}), dict(rq1=Fraction(1), rq2=Fraction(1)))`
     (`src/fourgraph/p1_v5_simulation_harness.py:299-346` $\rightarrow$ `score_fixture_tally` dòng 175–238 $\rightarrow$ `score_simulation_fixture` (`src/fourgraph/p1_v5_scoring_replay.py:157-159`) $\rightarrow$ `_score_fixture` (dòng 77–148) $\rightarrow$ `score_cell_a` (`src/fourgraph/p1_v5_scoring_core.py:129-275`, `batch_size=64`)).
- **Bằng chứng không dùng mock hay fixture rút gọn của pytest:**
  - Trong bộ 45 test của Amendment 0, các test chạy scorer nhanh vì dùng chỉ số lặp giả:
    - `tests/test_p1_v5_paired_rq.py:13-14`: `monkeypatch.setattr(h, "paired_draws", lambda *args: np.tile(np.arange(80), (10000, 1)))` (tất cả 10,000 draw giống hệt nhau $\Rightarrow$ `Counter(patterns)` chỉ có **1 mẫu duy nhất**).
    - `tests/test_p1_v5_null_diagnostics.py:29` và `tests/test_p1_v5_simulation_fixture_dgp.py:54`: tương tự dùng `[list(range(80))] * 10000` (chỉ 1 mẫu duy nhất).
    - `tests/test_p1_v5_simulation_harness.py:194-195`: dùng `[list(range(80))] * 9999 + [[79] * 80]` (chỉ 2 mẫu duy nhất).
  - Ngược lại, gọi trực tiếp ba hàm nêu trên ở `phase="TIME"` **không hề monkeypatch `paired_draws`**, khiến `score_cell_a` phải băm và tính số học `Fraction` trên xấp xỉ **~10,000 mẫu bootstrap duy nhất × 2 lần gọi scorer (RQ1 + RQ2)** cho mỗi study — phản ánh đúng chi phí tính toán thực của `NOMINAL`/`CAL`/`VERIFY`.

---

### 4. Điều còn chưa xác định trước khi chạy `TIME`

1. **Thời gian worker thực tế (`worker-s/study`) cho từng trong 14 kịch bản** dưới đủ ~10,000 unique draw patterns trên máy này (chưa từng đo end-to-end).
2. **Peak RAM (`PeakWorkingSetSize`) thực tế mỗi worker** khi chạy 1 worker và 2 worker song song, đặc biệt khi máy đang chỉ còn `2.04 GiB` RAM trống ở preflight (`87%` tải hệ thống).
3. **Hệ số tăng tốc và mức tranh chấp khi chạy đồng thời 2 worker** (mức trần là tối đa 2 worker).
4. **Chi phí kiểm toán cắt nội nhóm J6 thực tế** (`interior > 0`) trên các study `TIME` của `J6`.
5. **Lưu ý kiến trúc về `CAL` trong `_run_phases` (`src/fourgraph/p1_v5_simulation_harness.py:380-395`):** trong code đã ký, `_score_phase_fixture_tallies` nhận `multipliers` và với mỗi ứng viên fallback `lambda in {0.9, 0.8, 0.7, 0.6, 0.5}` khi hiệu chỉnh ở pha `CAL` đều gọi lại `score_cell_a` từ đầu cho toàn bộ 49,000 studies (không tái sử dụng mảng bootstrap đã tính từ `NOMINAL`); ngoài ra `VERIFY` cũng gọi thêm `nominal` khi `multiplier != 1` (dòng 215–222). Điểm này chỉ ảnh hưởng số học nếu cần vào `CAL` (nhân chi phí `CAL` lên 5 lần mỗi họ lỗi), không sửa bất kỳ byte nào đã ký và sẽ được báo cáo rõ cạnh phép tính trần 3 vòng (`3 × 49,000` vs kịch bản vào `CAL`).

---

## Phần B — Kế hoạch chạy pha `TIME`

### 1. Tham số khóa theo protocol vs. lựa chọn đo kỹ thuật

| Hạng mục | Giá trị | Nguồn gốc |
|---|---|---|
| 14 kịch bản (`J0..J6, P1..P3, F1..F4`) & `G=35` (`J5`) | Cố định theo `CELLS` | **Khóa bởi phụ lục & Amendment 0** |
| Namespace & phase RNG (`P1V5.4 \| TIME \| ... \| PCG64`) | `phase="TIME"` | **Khóa bởi phụ lục (dòng 9)** |
| Số scene/study (`80`) & số inner draw (`10,000`) | `80 × 10,000` | **Khóa bởi phụ lục & scorer spec** |
| Số worker tối đa & trần RAM/worker | `<= 2 workers`, `<= 6 GiB/worker`, 0 BOSS/Ollama | **Khóa bởi phụ lục (dòng 36)** |
| Trần ngân sách & hệ số an toàn | `168 worker-hours = 604,800s`, `1.5×` | **Khóa bởi phụ lục (dòng 36, 40)** |
| Driver đo (`scripts/run_p1_v5_time_pilot.py`) | Wrapper đo bên ngoài (không chỉnh sửa 34 file Amendment 0 đã ký; có ghi log/JSON mới vào `data/manifests/`) gọi trực tiếp DGP + `_score_phase_fixture_tallies` | **Lựa chọn đo kỹ thuật (không sửa code ký)** |
| Lịch lặp thích ứng Giai đoạn 1 → Giai đoạn 2 | Chạy probe `J0:0` trước $\rightarrow$ 13 ô còn lại tại `index=0` $\rightarrow$ lặp thêm `index=1,2` nếu `mean <= 10s`, hoặc `index=1` trên 7 ô đại diện nếu `10s < mean <= 60s`, hoặc 0 lặp thêm nếu `mean > 60s`; kèm 1 lượt `parallel2` trên `J5` & `J6` | **Lựa chọn đo kỹ thuật để vừa cửa sổ thời gian pilot** |
| Cách đo thời gian & RAM | `time.perf_counter()` (wall/worker), `time.process_time()` (CPU), Windows `psapi.GetProcessMemoryInfo` (`PeakWorkingSetSize`, `WorkingSetSize`, `PeakPagefileUsage`), không bật `tracemalloc` để tránh làm chậm vòng Python | **Lựa chọn đo kỹ thuật** |

### 2. Lệnh và cấu hình chạy dự kiến

Môi trường cố định giống replay receipt:
- `PYTHONNOUSERSITE=1`
- `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`
- `PYTHONPATH=D:\Coding\Project\causal_inference\src`
- Executable: `D:\Coding\Anaconda\envs\cau\python.exe`

Thứ tự lệnh:
1. **Bước 1 (Probe 1 study đầu):**
   `scripts/run_p1_v5_time_pilot.py --mode single --cells J0 --indices 0 --out data/manifests/p1_v5_time_pilot_measurements.jsonl`
2. **Bước 2 (13 ô còn lại tại `index=0`, `--append`):**
   `scripts/run_p1_v5_time_pilot.py --mode single --cells J1,J2,J3,J4,J5,J6,P1,P2,P3,F1,F2,F3,F4 --indices 0 --append --out data/manifests/p1_v5_time_pilot_measurements.jsonl`
3. **Bước 3 (Lặp Giai đoạn 2 theo tốc độ đo được + kiểm 2 worker song song trên `J5` & `J6`):**
   `scripts/run_p1_v5_time_pilot.py --mode parallel2 --pairs <J5:k,J6:k> --out data/manifests/p1_v5_time_pilot_parallel2.json`
4. **Bước 4 (Tổng hợp số học chưa làm tròn):**
   `scripts/run_p1_v5_time_pilot.py --mode summarize --in data/manifests/p1_v5_time_pilot_measurements.jsonl --parallel data/manifests/p1_v5_time_pilot_parallel2.json --out data/manifests/p1_v5_time_pilot_summary.json`

### 3. Phạm vi overhead được tính và phần nằm ngoài đồng hồ study
- **Đã tính trong số đo từng study (`total_worker_s`):** sinh DGP RQ1 + RQ2, sinh `paired_draws`, băm SHA-256 kiểm contract ở `paired_fixture_study`, toàn bộ `_score_phase_fixture_tallies` (gồm cả `score_cell_a` cho RQ1 và RQ2, kiểm tra bất biến `F1–F4`, chẩn đoán `J6`, tính `_null_diagnostics`), và tuần tự hóa `json.dumps` trong RAM.
- **Không nằm trong đồng hồ từng study:** thời gian khởi động tiến trình Python, import module, kiểm tra SHA-256 preflight 34 file khi bắt đầu lệnh, bước `_count_unique_draw_patterns` sau khi đóng đồng hồ study, I/O ghi file JSONL xuống đĩa, và các lệnh kiểm tra chẩn đoán ngắn riêng lẻ.
- **Tính cộng thêm ngoài vòng:** tổng `total_worker_s` (và `total_cpu_s`) thực chạy của các study pha `TIME` hợp lệ (gồm cả `parallel2`, không tính trùng), cộng vào trần 3 vòng để đối chiếu `604,800` worker-seconds.

---

## Phụ chú đính chính dừng sớm trong khi chạy (24/11/2026)

- **Nguồn gốc quyết định dừng sớm (`partial TIME / early stop`):** Văn bản kế hoạch lưu trước khi chạy ở Phần B trên đây chỉ ghi mốc `10s / 60s` để chọn số lần lặp cho Giai đoạn 2; ngưỡng `> 180s` **không** được ghi thành quy tắc dừng trong bản kế hoạch đã lưu trước phép đo. Việc dừng mở rộng sang đủ 14 ô sau khi `J0:0` đo được **`620.9510s` (`total_cpu_s = 564.21875s`)** là **quyết định dừng sớm phát sinh sau khi quan sát runtime thực tế**, nhằm tránh tiêu tốn nhiều giờ chờ vô ích khi 1 vòng đã vượt trần.
- **Phạm vi đo thực tế:** chỉ đo **5/14 ô cấu trúc (`J0, J5, J6, J2, F1`), mỗi ô 1 study (`index=0`)** qua `J0:0` đơn luồng và 2 lô 2-worker (`J5:0 + J6:0` cho `G=35` và cutoff nội nhóm J6; `J2:0 + F1:0` cho tie 2-bin, F-clone 20-bin và contention 2-worker sạch).
- **Cách gọi ngoại suy:** 9 ô còn lại (`J1, J3, P1, P2, P3, J4, F2, F3, F4`) không đo trực tiếp; hai nhánh tính toán trong báo cáo được tách rõ là **(a) ngoại suy một phần từ 5 study đã đo (1 seed/ô), bỏ qua chi phí 9 ô chưa đo** (đặt bằng `0s`, không phải cận dưới toán học tuyệt đối), và **(b) ngoại suy 49,000 studies theo proxy cấu trúc**. Phép đo 5/14 ô đủ bằng chứng cho **`STOP_BEFORE_INFERENTIAL_RUNS`**, nhưng **không đủ điều kiện để cấp `GO`**.


