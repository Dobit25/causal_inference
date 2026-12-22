# Current status 03/11/2026 — đối chiếu `dev` local và `origin/dev`

## 1. Mục đích và phạm vi

Tài liệu này ghi lại trạng thái repository tại:

- Thời điểm kiểm kê: **03/11/2026**, timezone `Asia/Ho_Chi_Minh`.
- Workspace: `D:\Coding\Project\causal_inference`.
- Remote: `https://github.com/Dobit25/causal_inference.git`.
- Nhánh local: `dev`.
- Nhánh remote được đối chiếu: `origin/dev`.

Mục tiêu là giúp một người clone `origin/dev` biết chính xác:

1. phần nào của dự án đã có trên remote;
2. phần nào hiện chỉ tồn tại trong working tree local;
3. giới hạn tái lập và diễn giải của bản remote;
4. cách tự kiểm tra lại chênh lệch trước khi tiếp tục phát triển.

Các số đếm working-tree bên dưới được chụp **ngay trước khi tạo file này**. Vì vậy sau khi file `current_status_0311.md` được tạo, Git sẽ hiển thị thêm chính file này như một file untracked: tổng local-only sẽ tăng từ 835 lên 836 và tổng mục thay đổi tăng từ 849 lên 850.

## 2. Mốc Git được pin

| Hạng mục | Giá trị |
|---|---|
| Local branch | `dev` |
| Local `HEAD` | `08749ab0377271f5146d6810e6485ce3f7702486` |
| Remote `origin/dev` | `08749ab0377271f5146d6810e6485ce3f7702486` |
| Latest commit | `08749ab0 Freeze and rescore P1V4 validation look160 responses` |
| Local commits ahead/behind | `0/0` tại thời điểm kiểm kê |
| Tracked files trên `origin/dev` | 16.109 |

Kết luận quan trọng: local và remote đang trỏ tới **cùng một commit**. Không có commit local nào chưa push. Toàn bộ khác biệt hiện nay là các thay đổi chưa commit trong working tree.

Fingerprint hỗ trợ đối chiếu tại thời điểm kiểm kê:

- Git hash của tracked binary diff so với `origin/dev`: `2b295f0b0e6f140d271b8db510cfb92238ab3209`.
- Git hash của danh sách 835 đường dẫn untracked đã sort: `c38aea40b0507caab9cca5b0906767b3f503ff99`.

Fingerprint thứ hai chỉ định danh **danh sách đường dẫn**, không phải hash nội dung của 835 file.

## 3. Tóm tắt chênh lệch

Trước khi tạo tài liệu này, working tree có:

| Loại khác biệt | Số file | Trạng thái trên remote |
|---|---:|---|
| Tracked files đã sửa | 14 | Remote có phiên bản cũ tại commit `08749ab0` |
| File untracked/local-only | 835 | Hoàn toàn không có trong cây Git của `origin/dev` |
| Tổng | 849 | Chưa được push |

Dung lượng cộng dồn của 835 file local-only khoảng **81,42 MB**. Không có file nào trong nhóm này vượt giới hạn 100 MB của GitHub, nhưng một số JSONL lớn sẽ làm lịch sử Git phình nhanh nếu commit không chọn lọc.

Lệnh `git status` mặc định trước đó chỉ hiển thị khoảng 587 dòng vì Git gộp một số thư mục untracked. Khi dùng `git status --porcelain=v1 -uall` hoặc `git ls-files --others --exclude-standard`, số file thật là 835.

## 4. Những gì đồng nghiệp nhận được khi clone `origin/dev`

### 4.1. Mã nguồn và protocol

Bản remote có:

- mã nguồn `src/`, runner trong `scripts/`, test trong `tests/`;
- prompt, schema, config và protocol freeze;
- implementation statistical discovery, Bootstrap-BOSS, ensemble, semantic validation, six-vote aggregation và evidence-selective output;
- audit, authorization checkpoint, incident/retry record và nhiều artifact tái lập;
- environment specification cho `cau`, Java/Tetrad và R/bnlearn;
- lịch sử P0, P1, P1-v3 và P1-v4 trong commit history, reports và manifests.

Remote hiện theo dõi 16.109 file, phân bố chính:

| Thư mục | Số file tracked trên remote |
|---|---:|
| `results/` | 12.421 |
| `data/` | 2.771 |
| `scripts/` | 275 |
| `configs/` | 225 |
| `reports/` | 206 |
| `tests/` | 86 |
| `src/` | 56 |
| `schemas/` | 33 |
| `prompts/` | 15 |

### 4.2. Checkpoint khoa học mới nhất có trên remote

Commit mới nhất đóng băng và re-score validation look 160 ở cấp response/pair, với:

- 2.640 effective semantic responses;
- 28/28 raw provider errors được thay bằng immutable retry overlays;
- 18.252 pair records;
- 17.053/18.252 pair records hợp lệ;
- 3.042 six-vote groups;
- `VERY_HIGH = 1.477`;
- `HIGH = 168`;
- `MEDIUM = 7`;
- `UNCERTAIN = 1.390`;
- `CONFLICT = 0`;
- production/reference validator agreement 100%;
- Ambiguous automatic-candidate rate 0% trước parent filtering.

Ranh giới khoa học tại commit này:

- response freeze và re-score đã PASS;
- chưa đọc Oracle cho validation look 160;
- chưa tính validation precision/coverage chính thức;
- chưa mở holdout;
- chưa chạy downstream reasoner ở checkpoint này.

Do các effective responses, pair records, six-vote groups, scripts và tests tương ứng đã được commit, đồng nghiệp có thể review hoặc replay phần response-freeze offline nếu cài đúng environment.

### 4.3. Hạn chế onboarding của bản remote

`README.md` trên remote vẫn mở đầu bằng hướng cũ **Four-Graph Causal Reasoning** và phần tổng quan chính chưa trình bày ngắn gọn trạng thái P1-v4 hiện tại. Thông tin mới nằm rải rác trong commit log, `reports/`, `configs/` và `data/manifests/`.

Vì vậy người mới clone repo có thể đọc được bằng chứng chi tiết nhưng vẫn dễ hiểu sai rằng Four-Graph là mục tiêu chính hiện tại, hoặc không nhận ra rằng bước khoa học tiếp theo phải là Oracle-scoring authorization/execution cho independent validation look 160.

## 5. Mười bốn tracked files đã sửa ở local

Các file dưới đây đã tồn tại trên remote nhưng local có nội dung mới chưa commit:

| File | Nội dung thay đổi local chưa có trên remote |
|---|---|
| `05_CODING_AGENT_PLAN.md` | Bổ sung các bước P1-v3 A1/B/C, exact split, comparison pilot và successor preflight. |
| `CausalDS.md` | Bổ sung lịch sử pilot, pair-level rescore, controlled diagnostics và các checkpoint P1-v3. |
| `README.md` | Bổ sung khoảng 46 dòng mô tả các checkpoint P1-v3; vẫn cần một bản cập nhật onboarding P1-v4 riêng. |
| `codinglog.md` | Bổ sung 471 dòng nhật ký thực thi và quyết định nghiên cứu. |
| `configs/p1v3_statistical_ensemble_phase_c_verification.yaml` | Pin R 4.4.3, semantic model, exact worst-case token preflight và phân biệt offline diagnostic với provider-authoritative usage. |
| `data/MANIFEST.json` | Bổ sung chỉ mục/provenance cho nhiều artifact P1-v3 chưa được remote index. |
| `data/manifests/p1_v3_nano_medium_calibration_look120_semantic_execution_audit.json` | Local có revision audit của live semantic execution/retry state. |
| `data/manifests/p1v3_statistical_ensemble_phase_c_verification_audit.json` | Local có revision audit Phase C. |
| `reports/p1v3_statistical_ensemble_phase_c_readiness.md` | Cập nhật trạng thái readiness/environment/token-preflight. |
| `scripts/adapters/tetrad_adapter.py` | Thêm `run_constrained` cho BOSS/FGES, dùng forbidden-edge mask và fail-closed nếu backend vượt mask. |
| `scripts/run_p1_v3_nano_medium_calibration_look120_live.py` | Thêm retry amendments, targeted retry, batch stop, max-new-call guard và billing-error exclusion. |
| `scripts/verify_p1v3_statistical_ensemble_phase_c.py` | Chuẩn hóa version bnlearn, kiểm R/CRAN, token preflight diagnostic và tách Phase D readiness khỏi Phase E authorization. |
| `tests/test_p1v3_statistical_ensemble_phase_c.py` | Cập nhật test theo Phase C execution-ready nhưng Phase E vẫn forbidden. |
| `timeline.md` | Bổ sung 238 dòng timeline P1-v3. |

Tổng tracked diff của 14 file là khoảng **1.633 dòng thêm và 71 dòng xóa**. File `reports/p1v3_statistical_ensemble_phase_c_readiness.md` còn có cảnh báo CRLF/LF; cần chuẩn hóa line ending trước khi commit để tránh diff nhiễu.

## 6. Tám trăm ba mươi lăm file local-only

### 6.1. Phân bố theo thư mục

| Vị trí | Số file | Nội dung chính |
|---|---:|---|
| `data/` | 487 | 247 manifest/audit/metric records và 240 public story files |
| `scripts/` | 96 | Freeze, authorization, execution, replay, rescore và review scripts |
| `reports/` | 75 | Báo cáo protocol, pilot, incident, metrics và scientific review |
| `configs/` | 66 | Protocol/config/threshold/cohort/retry/authorization artifacts |
| `tests/` | 55 | Unit, conformance, determinism, replay và fail-closed tests |
| `results/` | 25 | Runtime stdout/stderr logs, request metadata và token ledgers |
| `src/` | 15 | Semantic contracts, validators, comparison/reference modules |
| `schemas/` | 10 | JSON response/output contracts |
| `prompts/` | 4 | Semantic prompt variants |
| Root | 2 | `experiment.md` và `research_progress_slides.html` |

### 6.2. Phân bố theo định dạng

| Extension | Số file |
|---|---:|
| `.json` | 412 |
| `.py` | 166 |
| `.jsonl` | 94 |
| `.md` | 78 |
| `.yaml` | 60 |
| `.log` | 22 |
| `.html` | 2 |
| `.pdf` | 1 |

### 6.3. Hai nhóm dữ liệu local-only quan trọng

#### A. P1-v4 supplemental public stories

Local có đúng **240 story artifacts** tại:

```text
data/public/p1_v4_partial_high_supplemental80/
```

Chúng tương ứng với:

```text
80 supplemental scenes × 3 variants
= 240 files
```

Mỗi scene `P1V4SH000–079` có:

- `story_full.json`;
- `story_partial.json`;
- `story_ambiguous.json`.

Remote có reports/manifests mô tả supplemental study nhưng **không chứa 240 public story files này**. Người clone remote không thể trực tiếp kiểm tra byte-for-byte exact story text nếu không tái materialize bằng generator hoặc được cung cấp artifacts này.

Ngoài ra local còn có bốn P1-v4 manifest liên quan batch/retry và 20 runtime/log artifacts P1-v4 chưa commit.

#### B. P1-v3 historical and diagnostic artifacts

Phần lớn 835 file là P1-v3 artifacts chưa từng được đưa vào Git, gồm:

- runtime/cost pilots;
- A1/B/C and Single-BOSS versus Bootstrap-BOSS comparisons;
- sentence-ID and cause/effect contracts;
- Nano/Mini none/medium ablations;
- independent-confirmation artifacts;
- pair-level validators and six-vote aggregation;
- successor power/cohort/generator/runtime preflights;
- Oracle diagnostic datasets;
- authorization, incident and audit files.

Đây không đồng nghĩa tất cả đều là kết quả khoa học mới hơn commit remote. Nhiều file là **historical evidence, diagnostic, failed checkpoint hoặc intermediate artifact** đã được mô tả một phần trong reports/commits khác. Không nên commit hàng loạt mà không phân loại official, historical, incident và disposable runtime output.

### 6.4. Các file local-only lớn nhất

| File | Dung lượng gần đúng | Nội dung |
|---|---:|---|
| `data/manifests/p1_v3_nano_medium_calibration_look120_pair_records_alias_mapping_amendment.jsonl` | 22,78 MB | Pair records sau alias-mapping amendment |
| `data/manifests/p1_v3_nano_medium_calibration_look120_pair_records.jsonl` | 19,33 MB | Pair records trước amendment |
| `data/manifests/p1_v3_nano_medium_calibration_look120_six_vote_groups_alias_mapping_amendment.jsonl` | 2,71 MB | Six-vote groups sau amendment |
| `data/manifests/p1_v3_nano_medium_calibration_look120_six_vote_groups.jsonl` | 2,58 MB | Six-vote groups trước amendment |
| `results/runtime/p1_v3_nano_medium_calibration_look120/token_ledger_batch360.jsonl` | 2,16 MB | Token ledger runtime |
| `data/manifests/p1_v3_mini_medium_independent_confirmation_semantic_inputs.jsonl` | 2,10 MB | Independent-confirmation semantic inputs |
| `data/manifests/p1_v3_mini_medium_independent_confirmation_candidate_parents.jsonl` | 2,09 MB | Candidate parent graphs |
| `data/manifests/p1_v3_nano_medium_calibration_look120_oracle_metric_dataset_alias_mapping_amendment.jsonl` | 2,00 MB | Oracle metric dataset sau amendment |

## 7. Remote biết gì và không biết gì

| Chủ đề | Người clone `origin/dev` biết được | Phần còn thiếu so với local |
|---|---|---|
| Mục tiêu nghiên cứu | Có thể đọc lịch sử và framework từ docs/reports | README chưa tóm tắt hướng P1-v4 hiện tại một cách trực tiếp |
| Pipeline | Có statistical, semantic, validators, six-vote và response-freeze code | Chưa có một số constrained/retry/Phase-C revisions đang nằm trong 14 tracked modifications |
| Latest scientific checkpoint | Biết validation look160 response freeze đã PASS | Chưa có Oracle scoring look160 vì bước đó chưa được thực hiện/commit |
| Raw/effective validation records | Có 2.640 effective responses, pair records và vote groups | Không có các local-only runtime/incident artifacts chưa commit |
| Supplemental80 study | Có reports và policy artifacts | Thiếu exact 240 public Full/Partial/Ambiguous stories local |
| P1-v3 history | Có rất nhiều reports, commits và artifacts | Thiếu hàng trăm historical diagnostic/config/script/test files chưa commit |
| Reproducibility | Có thể replay nhiều checkpoint offline | Một số replay cần external Tetrad JAR, R/bnlearn, conda packages hoặc local-only/raw artifacts |
| Live API | Có execution code và audits | Không có `.env`, API key, account state hoặc provider cache cục bộ |
| Current next action | Có thể suy ra từ latest report/commit | Không có một current-status document tập trung trước file này |

## 8. Environment và dữ liệu không đi theo Git

Ngay cả sau khi clone remote, đồng nghiệp không tự động nhận được:

- `.env` hoặc OpenAI API key;
- conda environment `cau` đã được cài sẵn;
- Java/R runtime thực tế trên máy hiện tại;
- Tetrad JAR nếu artifact đó không được version trong Git;
- package cache, provider cache hoặc process state;
- file bị `.gitignore` loại bỏ;
- raw benchmark/source archive bên ngoài repo.

Remote có environment/config/hash specifications, nhưng người clone vẫn phải cài đúng dependency và lấy các external artifacts theo protocol. Không nên gửi `.env` hoặc credential qua Git.

## 9. Kiểm tra credential và rủi ro công khai

Tại thời điểm kiểm kê:

- không phát hiện literal OpenAI API key, Bearer token hoặc credential pattern rõ ràng trong 835 file untracked;
- `.env` không nằm trong danh sách untracked do đã được ignore;
- hai file có chữ `token` trong tên là token ledgers, không phải API key files.

Tuy nhiên trước khi public/push vẫn phải review riêng:

- request IDs và provider metadata;
- token/cost ledgers;
- Oracle-scored records;
- raw/effective model responses;
- absolute local paths trong logs;
- incident logs và stdout/stderr;
- dữ liệu có policy không được công khai.

Kết quả quét pattern không phải là bảo đảm tuyệt đối rằng mọi artifact đều phù hợp để public.

## 10. Cách đồng nghiệp tự đối chiếu

Sau khi clone hoặc fetch:

```powershell
git switch dev
git fetch origin
git rev-parse HEAD
git rev-parse origin/dev
git status --short
```

Trên máy local đang chứa working tree này:

```powershell
# Tracked modifications so với remote
git diff --stat origin/dev
git diff --name-status origin/dev

# Bung đầy đủ mọi file local-only, không gộp thư mục
git -c core.quotePath=false ls-files --others --exclude-standard

# Đếm chính xác
$trackedModified = @(git diff --name-only origin/dev)
$untracked = @(git -c core.quotePath=false ls-files --others --exclude-standard)
"tracked modified: $($trackedModified.Count)"
"untracked: $($untracked.Count)"
```

Người chỉ clone `origin/dev` sẽ không thể tạo lại diff local-only này nếu chưa được cung cấp các file chưa commit; tài liệu hiện tại là bản mô tả snapshot để giải thích khoảng trống đó.

## 11. Khuyến nghị trước lần push tiếp theo

Không nên chạy `git add .` trên toàn bộ working tree. Nên review và commit thành các nhóm độc lập:

1. **Current status/handoff**
   - tài liệu này;
   - README/current scientific state;
   - next authorized checkpoint.

2. **Code, protocol và tests**
   - `src/`, `scripts/`, `configs/`, `schemas/`, `prompts/`, `tests/`;
   - chỉ giữ bản official và historical artifacts thực sự cần tái lập.

3. **Scientific manifests và reports**
   - audit, hashes, metric summaries và provenance;
   - phân biệt rõ official result, incident evidence và deprecated diagnostic.

4. **Public datasets/stories**
   - quyết định commit 240 supplemental stories, tái sinh bằng generator, hoặc phát hành ngoài Git kèm checksum.

5. **Không commit hoặc lưu ngoài Git**
   - runtime stdout/stderr không cần thiết;
   - duplicate intermediate JSONL;
   - provider cache;
   - token ledger chi tiết nếu audit summary đã đủ;
   - credential và `.env`.

Mỗi commit nên chạy test/replay tương ứng và cập nhật `data/MANIFEST.json`. Remote `dev` hiện vẫn là mốc an toàn `08749ab0`; chưa có nội dung local nào trong tài liệu này được push tự động.
