# Amendment 0 — quyết định trình chủ nghiên cứu, 23/11/2026

## Quyết định hiện hành — READY_FOR_OWNER_SIGNOFF (34 file)

Manifest `p1_v5_amendment0_j6_candidate.sha256`: `d4aa2b65f8361a69f65158d7975c4f6bd57a222778bfc8f22becbcb0b4c5a8f7`. Biên nhận riêng `p1_v5_amendment0_j6_replay_receipt.json`: `b91ca1f1c1a803aced961631c0c6dd0fc5a1da1caeb17180a2377ce316cd199c`. Replay offline 45/45 PASS trên prefix đã khóa. Test `test_p1_v5_null_diagnostics.py` kiểm hai bác bỏ trong một study chỉ tính một lần cho họ, phân biệt cutoff nội nhóm với cutoff tại biên hoặc không match, và đưa fixture J6 qua đường scorer–phase report. Không có cutoff nội nhóm thì không diễn giải nhánh đó; không thay gate. Quyết định chỉ để chủ nghiên cứu duyệt đúng gói này, chưa ký hoặc cho chạy. Các yêu cầu về artifact thật trước TEST giữ nguyên.

## Lịch sử — ứng viên 33 file: NOT_READY

Mục này thay thế đánh giá ứng viên 27 file bên dưới (giữ nguyên làm lịch sử). Không có sai lệch hash. Manifest `p1_v5_amendment0_naive_candidate.sha256`: `163f8cbdecd8fdeca3d49c9f438cad282bd8b9e401358140a4dabfcb30e3e7ba`; biên nhận riêng `p1_v5_amendment0_naive_replay_receipt.json`: `e067199c4b6ee9d6c25b91d4e51cced14ca30c5159fa016763e841bba1e0b621`. 33/33 checkout, 28/28 byte nguồn/test/schema trong staging, và hash python.exe khớp receipt. Replay gốc 43/43; lượt review chạy lại đúng ba test trên staging với prefix đã pin: 3 PASS; cả ba digest naive/primary report/phase trace đều khớp receipt nguyên vẹn.

| Hạng mục | Kết quả kiểm trên fixture |
|---|---|
| RQ binding, 5 positive controls, fallback và F | paired_rq, simulation_harness, f_invariants: hai payload, cùng draws; năm quyết định tách riêng, NA trong mẫu số, pha quyết định và bound nominal/selected. |
| Sensitivity, draw rỗng | signoff_boundaries: nominal rho* không đạt điểm lật, selected rho*=1; hai lý do rỗng bổ sung có 123/234 lượt. f_invariants kiểm riêng zero-match. |
| Cell A | signoff_boundaries: Δc_max=1/2, naïve risk=1/2, từ chối điểm baseline thiếu cạnh. naive_hybrid: per-edge source/hash, proposal, parent, coin và cycle; schema trong manifest. Không suy từ ledger naïve rằng mọi trace của engine TEST đã được xác thực. |
| Cell B | descriptive_report: bảng 3×4, graph và prefix trên fixture; không phải chứng nhận log thật. |
| Giới hạn DEV/TEST | Xác minh nguồn cấp alias thật, graph/reader artifacts thật và chạy đánh giá thật đúng giai đoạn sau; không yêu cầu mở bây giờ. |

**Mục chặn tìm thấy khi rà ngược phụ lục v5.6 (đoạn “J6 exact-null construction” và đoạn kế):** phải log số cutoff nội nhóm/đủ điều kiện, số study có cutoff nội nhóm, chặn diễn giải khi bằng 0, và báo cho từng contrast null số đủ điều kiện/NA/bác bỏ (cả mẫu số đầy đủ lẫn điều kiện estimable). `classify_study` và `assess_counts` hiện thu null theo phép OR mỗi họ; NA breakdown dành cho positive controls. `_score_phase_fixture_tallies` không chuyển số đếm J6 hoặc null breakdown từng contrast sang phase report. Family counts không thể phục hồi các số này. Fixture tie chứng minh phép tính tại một cutoff, không chứng minh đường tổng hợp này. Cần khóa đường xuất trước simulation, không cần số liệu simulation thật: fixture có/không có interior cutoff và hai contrast cùng bác bỏ trong một study; kiểm bảng và trạng thái không diễn giải được, giữ nguyên gate FWER. Sau thay đổi cần manifest/receipt mới và rà lại, không ký ứng viên này.

## Hồ sơ lịch sử — ứng viên 27 file

**NOT_READY.** Đây là rà soát ngược từ §1–§8 của đặc tả scorer, phụ lục mô phỏng và protocol v5.6; không phải phê duyệt thiết kế mới. PASS dưới đây chỉ có nghĩa là có bằng chứng fixture cho yêu cầu được nêu. Báo cáo này là trạng thái hiện hành; các cập nhật theo thời gian trong readiness vẫn là lịch sử.

## Kiểm tra hiện vật

SHA-256 manifest ứng viên: `111c41a5a0db963fd11cc0e7710d8167fd5e25481e9c435f7932907341265bf2`. Băm lại: 27/27 checkout; 23/23 file source/test trong thư mục replay cuối `p1v5-large-final-b2b0fbcf-7e09-4eb6-86e3-7c5633b195ba` khớp cùng manifest. Bốn file còn lại là ba bản khóa và script staging, không phải bốn file đã import trong test. Script staging nhắm cau; lượt replay 35/35 đã ghi nhận dùng prefix tái dựng qua lệnh riêng. Không đồng nhất hash source với chứng thực lịch sử thực thi. Không chạy lại 35 test trong lần rà soát này.

Scorer core `291da9618cc423283d3c1e26f49066c6a946e2d476530b7cefb8619b67a4a224`; harness chứa CONFIG/seed `90f38fdd095f1f617591f3d2e14c3269a26a5ed97491798be837581814e73562`. Lock Conda, wheel và phiên bản Python đã đối chiếu theo ba dòng đầu manifest. Git verify-tag cho Good signature của chủ nghiên cứu; diff bốn file v5.6 so với tag trống. Verifier v5.6 PASS, gồm legacy pins, mutation và N replay. Dòng NOT SIGNED của verifier không phải kết quả xác minh Git tag.

## Ma trận quyết định

Tên rút gọn bên dưới tương ứng module `src/fourgraph/p1_v5_*` và test `tests/test_p1_v5_*` trong manifest.

| Yêu cầu | Mã | Bằng chứng | Kết quả | Thiếu / cách đóng |
|---|---|---|---|---|
| RQ1 Bootstrap: pAURC, miền chung | scoring_core, scoring_math | scoring_core, scoring_math | PASS fixture | Có biên 39/40 và liệt kê tie cỡ 1–6. |
| RQ1 LLM-only: off-parent đúng/sai | scoring_scope, scoring_core | llm_only_expected | PASS fixture | Không giới hạn RQ1 theo skeleton chính. |
| RQ1 prior: năm threshold, dedup và rematch | scoring_core | scoring_core, prior_cutoff_scope | PASS fixture | Có 166/167 draw rỗng và mất match khi resample. |
| RQ2 Parser: yield floor, matched ΔUDR | scoring_math, scoring_core | scoring_math, f_invariants | PASS fixture | Đúng bằng sàn vẫn đủ điều kiện. |
| RQ2 LLM-only: queried pairs, α cố định | scoring_scope, scoring_core | llm_only_expected | PASS fixture | Bốn tổ hợp availability. |
| Bootstrap scene, NA gốc, replay hai adapter | scoring_core, scoring_replay | scoring_core, scoring_replay | PASS fixture | Đếm scene lặp, batched/scalar, lower-order statistic. |
| Provenance, prior và human audit; sensitivity | fixture_provenance, provenance_contract, scoring_sensitivity | provenance_contract, scoring_core | Có bằng chứng fixture | Bổ sung replay qua đường fallback thực tế cho cả nominal/selected bounds và tipping report trước khi khóa schema. |
| Seed, null/positive gate, CAL/VERIFY | simulation_harness | simulation_harness, simulation_fixture_dgp | PASS điều phối fixture; **thiếu tích hợp** | DGP có tham số rq nhưng fixture_study mang một payload và score_fixture_tally lấy cả hai RQ từ payload đó. Khóa binding hai đầu vào RQ cùng study/scene/draw; kiểm P3 và F4 không truyền perturbation sang RQ khác, thiếu/tráo phải dừng. |
| F1–F4 | scoring_core, simulation_harness | f_invariants, simulation_harness | PASS các ca fixture | Khi đóng binding trên, lặp kiểm trên đúng stream RQ2. |
| Báo cáo kết quả mô phỏng | simulation_harness.assess_counts | simulation_harness | **Thiếu** | Positive reports hiện lưu count/pass, không đủ NA fraction và CI nhị thức chính xác hai phía 95% đã đăng ký. Giữ count NA khác non-detection còn lại, kiểm cả hai đầu CI; test báo cáo fallback theo họ. |
| Báo cáo Cell A | scoring_core, descriptive_report | scoring_core, descriptive_report | **Một phần** | Đã có endpoints, bảy strata, CI reversible. Đối chiếu trường theo schema: tách lý do draw zero-match/empty denominator, Δc_max, baseline naive đơn điểm và bản ghi từng cạnh; đóng bằng golden report hoặc nêu rõ nguồn downstream đã pin. |
| Cell B | descriptive_report, partial_graph | descriptive_report; digest bảng 77a8a97f… | PASS fixture | Bảng 3×4, path 8–20, prefix trước proposal. Không chứng minh log của engine thật. |
| Gói tái lập | lock Conda/wheel, script replay, manifest | hồ sơ rebuild + readiness, hash staging đối chiếu lại | **Một phần** | Gói cuối phải neo schema, golden outputs và lệnh replay prefix khóa; 27 dòng hiện chủ yếu là code/test/lock, không phải manifest ký cuối. |
| Sau Amendment 0 | TIME, NOMINAL/CAL/VERIFY thật, DEV/TEST | protocol + phụ lục | **Chưa đến hạn** | Không dùng runtime/power/FWER thật hoặc kết quả TEST làm điều kiện ký trước. |

**Ưu tiên:** (1) đúng binding theo RQ; (2) đủ trường báo cáo, fixture đáp án biết trước và schema; (3) sau thay đổi mới replay sạch, lưu biên nhận máy đọc được gồm prefix, hash source/seed/config/lock, golden digests và exit code, rồi trình lại. Không sửa v5.6 đã ký; không ký, không mở quyền chạy.
