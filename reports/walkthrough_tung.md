# Evidence-Selective Hybrid Causal Analysis: walkthrough từ đầu đến hiện tại

## Cách đọc tài liệu này

Đây là bản giải thích tuyến tính dành cho người mới vào project. Nó trả lời bốn câu hỏi:

1. Project đang cố gắng giải quyết vấn đề gì?
2. Graph, SCM, CPDAG, LLM và Oracle phối hợp ra sao?
3. Các thí nghiệm đã làm cho ta biết điều gì?
4. Vì sao một số kết quả được giữ lại như bằng chứng, còn một số kết quả chỉ là diagnostic?

Các con số bên dưới lấy từ report/audit trong repository. “Development”, “validation” và “planning-only” luôn được ghi rõ để không trộn các mức bằng chứng.

# Phần I. Đề tài nói về gì?

## 1. Câu hỏi ngắn gọn

Project không chỉ muốn tạo một causal graph nhìn có vẻ hoàn chỉnh. Mục tiêu là xây một AI hỗ trợ causal analysis biết nói:

> “Cạnh này được dữ liệu hỗ trợ đến đâu, semantic evidence hỗ trợ đến đâu, và tôi nên chắc chắn hay abstain?”

Ví dụ, với `X → Y`, hệ thống cần tách:

- Observational/statistical support: dữ liệu quan sát có tạo ra adjacency này không? Stability của nó qua bootstrap ra sao?
- Semantic support: story hoặc kiến thức miền có mô tả X ảnh hưởng trực tiếp đến Y không?
- Combined conclusion: có đủ bằng chứng để công bố X→Y không, hay giữ X—Y?

## 2. Vì sao không chỉ dùng một LLM?

LLM có thể đọc story rất tốt nhưng cũng có thể dựa vào prior ngữ nghĩa hoặc hallucinate một direction. SCD có thể phát hiện adjacency từ dữ liệu nhưng thường để nhiều cạnh undirected. Nếu ép mọi thứ thành một DAG, ta có thể biến “chưa biết” thành một direction tùy ý.

Vì vậy project dùng nhiều graph view và hai scorer khác nhau.

## 3. Các graph view

| Tên | Nói đơn giản |
|---|---|
| `G_LLM` | LLM đọc story và tự xây graph |
| `G_SCD_RAW` | SCD học graph từ observational data, giữ CPDAG |
| `G_SCD_PROJECTED` | Ép CPDAG thành DAG bằng tie-break deterministic |
| `G_HYBRID` | Giữ skeleton thống kê, dùng semantic evidence để định hướng |
| `G_ORACLE` | Graph đúng dùng để grading, không đưa cho builder/reasoner |

# Phần II. Các khái niệm nền tảng

## 4. SCM là gì?

SCM (Structural Causal Model) gồm các biến, graph và structural equations/noise. Nó mô tả cách dữ liệu được sinh. Nếu có một SCM cố định, ta có thể sinh nhiều observational samples độc lập từ cùng SCM.

P0 CausalDS không cung cấp đầy đủ thông tin này theo per-system resampleable format. P1 vì vậy tự sinh SCM linear non-Gaussian để kiểm soát rõ graph thật, noise và sample size.

## 5. DAG và CPDAG

DAG là graph có hướng và không có cycle. CPDAG là cách ghi một nhóm DAG tương đương nhau. Cạnh `A—B` không có nghĩa là thiếu dữ liệu hoàn toàn; nó có nghĩa là bằng chứng hiện tại chưa phân biệt A→B với B→A.

Ví dụ:

```text
A → B — C
```

Ta biết A→B, nhưng chưa biết B→C hay C→B. Nếu một query có đáp án khác nhau ở hai khả năng đó, reasoner phải trả `undetermined`.

## 6. Bootstrap-BOSS là gì?

Một lần BOSS học một CPDAG từ một dataset. Bootstrap-BOSS lấy N dòng quan sát có hoàn lại để tạo 200 dataset bootstrap, chạy BOSS trên mỗi dataset, rồi đếm:

- cạnh vắng mặt bao nhiêu lần;
- cạnh xuất hiện undirected bao nhiêu lần;
- A→B bao nhiêu lần;
- B→A bao nhiêu lần.

Nếu adjacency xuất hiện ổn định, nó có thể được giữ. Nếu direction dao động, cạnh vẫn nên để undirected. Đây là statistical evidence, không phải causal proof.

## 7. Semantic orientation là gì?

LLM nhìn story và pair cần xét, rồi tìm câu hỗ trợ. Ví dụ story nói “Smoking directly increases lung cancer risk”, model có thể đề xuất Smoking→Lung cancer. Code kiểm tra evidence quote, cause/effect và mapping sang IDs.

Trong thiết kế mới, model có thể trả:

- `VERY_HIGH` hoặc `HIGH`: automatic candidate;
- `MEDIUM`: review required;
- `UNCERTAIN` hoặc `CONFLICT`: abstain.

Điểm quan trọng: direction LLM đề xuất không được tự động xem là đúng. Nó phải so với Oracle trên calibration/validation, hoặc đi qua risk-controlled gate.

# Phần III. Project đã được xây như thế nào?

## 8. T00–T04: xác định substrate và cohort

T01 audit artifact CausalDS và phát hiện một giới hạn quan trọng: benchmark có QA instances và graph information, nhưng không phải complete resampleable SCM dataset. Project không giả vờ gộp các QA rows thành repeated observations.

T02–T04 đóng băng nested P0 cohorts:

- Graph cohort: 33 scenes.
- Primary downstream: 27 scenes × 5 tasks.
- Supplementary: 6 scenes exploratory-only.

P0 graph holdout có 25 scenes; downstream primary holdout có 20 scenes.

## 9. T05–T07: graph contract và chống leakage

T05 chọn CPDAG làm graph representation chính; DAG projection chỉ là sensitivity analysis.

T06 xây canonical graph contract:

- node universe cố định;
- canonical JSON edge list;
- deterministic serialization/hash;
- DAG/CPDAG validators;
- provenance metadata;
- reasoner view loại bỏ provenance.

T07 xây Oracle loader grading-only. Oracle graph chỉ được mở sau khi output model đã freeze và chỉ dùng để chấm.

## 10. T08–T10: bốn graph conditions

T08 xây public-story-only LLM graph builder. T09 xây SCD graph builder. T10 xây H1 Hybrid: giữ skeleton/compelled directions của raw CPDAG rồi dùng semantic orientation cho cạnh unresolved.

Không graph builder nào được đọc Oracle edges. Hướng semantic thêm vào Hybrid phải có audit riêng.

# Phần IV. P0: từ development đến holdout

## 11. T11: graph metrics development

Trên 8 development scenes:

| Condition | Skeleton F1 | Directed F1 |
|---|---:|---:|
| G_LLM | 1,000 | 0,975 |
| G_SCD_RAW | 0,959 | — |
| G_SCD_PROJECTED | 0,959 | 0,225 |
| G_HYBRID | 0,959 | 0,918 |
| G_ORACLE | 1,000 | 1,000 |

Raw SCD có unresolved rate khoảng 0,900. Trên 24 unresolved edges có thể đánh giá, Hybrid đúng 23; projection chỉ đúng 5. Đây là tín hiệu đầu tiên rằng semantic orientation có thể bổ sung direction, nhưng development stories có thể khá dễ.

## 12. T12: fixed reasoner

Reasoner chỉ nhận canonical graph, query, X000 glossary và schema. Nó không nhận graph provenance, story semantic names hay gold answer.

Hai scorer:

1. Official Oracle-answer accuracy: có khớp answer benchmark không?
2. Uncertainty-aware correctness: graph đang cung cấp có thực sự xác định answer không; nếu không thì `undetermined` có thể là đúng.

Gemma development result thấp, đặc biệt G_ORACLE chỉ `19/35`. Điều này cho thấy measurement instrument chưa đủ mạnh; không được dùng ranking đó làm claim chính.

## 13. T13–T15: mở holdout có kiểm soát

T13 freeze toàn bộ scene IDs, tasks, model, prompt, graph builders, cache, retry và scorer. T14 mở holdout đúng một lần. T15 phân tích offline, không retune.

### P0 holdout metrics

| Condition | Directed F1 | Official accuracy | Uncertainty-aware |
|---|---:|---:|---:|
| G_LLM | 0,949 | 0,820 | 0,910 |
| G_SCD_RAW | — | 0,080 | 0,940 |
| G_SCD_PROJECTED | 0,296 | 0,110 | 0,980 |
| G_HYBRID | 0,918 | 0,710 | 0,910 |
| G_ORACLE | 1,000 | 0,930 | 0,940 |

Hybrid tốt hơn projection trên directed graph quality và official downstream, nhưng chưa đạt Oracle. Raw CPDAG có official accuracy thấp vì nhiều answer là `undetermined`, trong khi uncertainty-aware correctness cao. Đây là lý do không nên chỉ báo một ranking.

P0 cũng cho thấy Oracle reasoner sai 7/100 official tasks. Graph đúng không tự động biến reasoner thành oracle.

# Phần V. P1: synthetic SCM và H2

## 14. T17–T20: xây substrate có thể resample

P1 tạo 100 SCM scenes linear non-Gaussian, N=2.000 observational samples và sensitivity N=500/10.000. Có 20 development và 80 holdout. Hai solver độc lập khớp 500/500 tasks.

T19 sinh 300 stories:

- full: 684 directional claims;
- partial: 367 directional claims;
- ambiguous: không đưa claim direction sai.

T20 kiểm thử H2 offline: 150 valid cases, 30 invalid; production/reference khớp 150/150 forced cases và 3.000/3.000 selective decisions.

## 15. H2 Edge-Selective làm gì?

H2 nhận raw BOSS CPDAG. Nó không sửa adjacency. Nó chỉ thử định hướng cạnh undirected dựa trên semantic probability và global consistency.

Ví dụ:

```text
A — B, semantic confidence 0.99  → có thể chọn A → B
B — C, confidence 0.50          → giữ B — C
```

Nhưng nhiều local directions có thể tạo cycle hoặc collider không hợp lệ. Vì vậy H2 dùng credible extensions, consistency checks và Meek closure.

## 16. T21 negative result

Gate đã đăng ký:

- graph validity: 100%;
- precision: ít nhất 95%;
- answered edges: ít nhất 20;
- coverage: ít nhất 20%.

Candidate tốt nhất:

- 83 directions đúng trên 97 directions công bố;
- precision `85,57%`;
- coverage `45,54%`.

Coverage đạt nhưng precision fail. Vì vậy không threshold nào được chọn và 80-scene final holdout không mở. Đây là một kết quả hợp lệ, không phải lỗi quy trình: nó cho thấy BOSS parent graph có thể đưa false adjacency/compelled errors vào semantic stage.

# Phần VI. Semantic contract và Mini-medium

## 17. Vì sao chuyển từ whole-response validity sang pair-level?

Trong pilot 9 scenes, 180 responses chỉ có 80 response hoàn toàn sạch (`44,44%`), nhưng 684/957 pair judgments hợp lệ (`71,47%`). Một lỗi ở một pair không nên tự động làm mất tất cả pair còn lại trong response.

Successor contract vì vậy tách:

- response-level validity để chẩn đoán;
- pair-level validity/coverage để đánh giá;
- invalid pair → abstain riêng pair đó.

## 18. Mini-medium independent confirmation

Một thí nghiệm độc lập khác dùng Mini-medium, six-vote sentence-ID contract và 360 calls:

- 2.142 pair records;
- 2.004 valid (`93,56%`);
- 357 six-vote groups;
- 153 automatic candidates (`42,86%` coverage);
- Full `99/99` đúng;
- Partial `54/54` đúng;
- Ambiguous công bố 0 directions;
- Wilson lower bound một phía 95%: `98,26%`.

Đây là bằng chứng rằng semantic contract có thể hoạt động tốt trong cohort synthetic confirmation. Nó chưa phải là bằng chứng Bootstrap-BOSS cải thiện graph hay bằng chứng real-world.

# Phần VII. Hướng nghiên cứu hiện tại

## 19. Evidence-Selective Hybrid

Protocol successor dùng:

1. Bootstrap-BOSS 200 repetitions/scene.
2. Sáu threshold candidates: adjacency `0,60/0,80/0,95` × direction `0,80/0,90`.
3. GPT-5.4 Nano whole-graph semantic calls.
4. Hai certification policies: Full và Partial.
5. Ambiguous/non-edge/A1 diagnostic subsets.
6. Confidence sequence cấp scene và sequential stopping.

Hai nguồn bằng chứng không bị gộp thành một score mơ hồ. Statistical stability làm veto cho adjacency yếu; semantic contract chỉ đề xuất direction. Kết quả partial graph ghi rõ source của từng hướng và giữ unresolved khi evidence không đủ.

## 20. Vì sao cần 30/440/480 scenes?

Power simulation cho thấy compact design 30/240/280 có power thấp. Sau khi giữ gate và familywise risk, maxima được nâng lên:

- development: 30;
- calibration: tối đa 440;
- validation: tối đa 480.

Sequential design cho phép dừng sớm nếu đạt gate hoặc dừng vì futility nếu không thể đạt. Exact identity plan đã khóa IDs/seeds/batches trước khi sinh data.

Runtime preflight dự báo:

| Kịch bản | API calls | Bootstrap fits | Cost point |
|---|---:|---:|---:|
| Development | 630 | 6.000 | $2,41 |
| Expected stopping | 7.969 | 82.200 | $30,50 |
| Worst case | 14.430 | 190.000 | $55,23 |

Đây chỉ là planning estimate. Mỗi phase/look cần spend attestation và live authorization mới.

# Phần VIII. Điều project đã biết và chưa biết

## 21. Những gì đã biết

- Semantic orientation có thể cải thiện direction so với deterministic projection trên P0.
- CPDAG conservative semantics có thể đúng hơn forced DAG khi graph chưa xác định direction.
- Oracle graph không loại bỏ toàn bộ lỗi reasoner.
- Evidence quote, pair-level validator và abstention làm measurement minh bạch hơn.
- H2 hiện tại chưa đạt precision safety gate.

## 22. Những gì chưa được phép kết luận

- Bootstrap-BOSS chưa được chạy trên successor scientific cohort.
- Chưa biết Bootstrap-BOSS có tốt hơn Single-BOSS không.
- Chưa chứng minh coverage/precision trên dữ liệu thực hoặc đa lĩnh vực.
- Chưa được dùng 80 final holdout của successor.
- Chưa thể gọi hệ thống là causal effect estimator tự động.

# Phần IX. Đọc repo và chạy lại

## 23. Các file nên đọc trước

| Mục đích | File |
|---|---|
| Bối cảnh và decision log | `CausalDS.md` |
| Lịch trình | `timeline.md` |
| Lịch sử contract/schema | `experiment.md` |
| P0 graph metrics | `reports/t11_graph_metrics.md` |
| P0 holdout | `reports/t15_p0_holdout_analysis.md` |
| P1 generation | `reports/t18_p1_generation.md` |
| P1 H2 negative result | `reports/t21_v3e_terminal_decision.md` |
| Mini confirmation | `data/manifests/p1_v3_mini_medium_independent_confirmation_oracle_scoring_audit.json` |
| Successor preflight | `reports/p1_v3_successor_runtime_cost_budget_preflight.md` |

## 24. Tái lập an toàn

Các script có cờ `--check` để replay artifact từ cache mà không gọi API. Trước live execution phải kiểm tra model snapshot, prompt/schema hashes, API budget, holdout guard và quyền phase tương ứng. Không commit `.env`, API key hoặc raw logs có secret.

# Phần X. Thuật ngữ nhanh

| Term | Giải thích |
|---|---|
| SCM | Công thức/mô hình sinh dữ liệu có cấu trúc nhân quả |
| DAG | Graph có hướng, không cycle |
| CPDAG | Biểu diễn nhiều DAG tương đương; cạnh undirected là uncertainty |
| SCD | Statistical causal discovery từ observational data |
| BOSS | Thuật toán học cấu trúc được dùng làm statistical parent |
| Bootstrap | Lấy mẫu có hoàn lại để đo stability |
| Skeleton | Tập adjacency không xét direction |
| Compelled edge | Hướng đã bị CPDAG bắt buộc |
| Semantic orientation | Dùng story/LLM để đề xuất hướng cạnh |
| Selective prediction | Chỉ trả lời khi đủ confidence, còn lại abstain |
| Coverage | Tỷ lệ candidate directions được công bố |
| Precision | Tỷ lệ directions công bố đúng |
| Oracle | Graph/gold truth chỉ dùng để grading |
| Scene cluster | Scene là đơn vị độc lập; các cạnh trong scene không độc lập |

## 25. Kết luận dễ nhớ

Project đã đi từ câu hỏi “graph nào giúp LLM tốt hơn?” tới câu hỏi chặt chẽ hơn:

> “Một causal conclusion được hỗ trợ bởi loại bằng chứng nào, mạnh đến đâu, và khi nào hệ thống nên không kết luận?”

P0 cho thấy giá trị của semantic orientation và CPDAG uncertainty. P1 H2 cho thấy không thể chỉ dựa vào một graph có vẻ hợp lý hoặc một confidence threshold. Bước tiếp theo là kiểm tra Bootstrap-BOSS + semantic evidence trên development cohort đã được khóa trước, với quyền abstain và gate precision rõ ràng.
