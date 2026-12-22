# ĐỀ CƯƠNG NGHIÊN CỨU

## Evidence-Selective Hybrid Causal Analysis: kết hợp bằng chứng thống kê và ngữ nghĩa mà không che giấu bất định

**Tác giả:** Trương Hoàng Tùng  
**Đơn vị:** [Bổ sung đơn vị]  
**Email:** [Bổ sung email]  
**Phiên bản:** 30/09/2026

## 1. Tóm tắt

Các hệ thống AI hỗ trợ phân tích nhân quả thường phải kết hợp hai nguồn thông tin khác nhau. Dữ liệu quan sát có thể gợi ý những biến nào liên hệ trong một cấu trúc nhân quả, nhưng thường không xác định được toàn bộ hướng của các cạnh. Ngược lại, mô hình ngôn ngữ lớn (LLM) có thể đọc tên biến, câu chuyện và kiến thức miền để đề xuất hướng cạnh, nhưng semantic plausibility không đồng nghĩa với bằng chứng thống kê.

Nghiên cứu này xây dựng và đánh giá một framework **Evidence-Selective Hybrid Causal Analysis**. Framework giữ lại CPDAG hoặc partial graph khi dữ liệu chưa đủ để xác định hướng; chỉ công bố các hướng mới khi chúng đồng thời vượt qua kiểm soát về độ ổn định thống kê, bằng chứng ngữ nghĩa và tính nhất quán toàn cục. Mỗi hướng được truy nguyên theo nguồn: compelled từ SCD, semantic-selected từ LLM, closure-propagated từ luật đồ thị, hoặc unresolved do hệ thống abstain.

Dự án được triển khai theo hai phase. P0 dùng artifact CausalDS phát hành để kiểm tra khả năng tái tạo graph và downstream reasoning trong một quy trình holdout đã đóng băng. P1 dùng các SCM tuyến tính phi Gaussian được sinh xác định để kiểm tra có kiểm soát cơ chế kết hợp Bootstrap-BOSS với semantic orientation.

Kết quả P0 cho thấy semantic orientation có thể cải thiện hướng cạnh so với DAG projection tùy ý. Trên 20 primary holdout scenes, G_HYBRID đạt directed F1 `0,918` và official downstream accuracy `0,710`, trong khi G_SCD_PROJECTED đạt lần lượt `0,296` và `0,110`. Tuy nhiên, P1 H2 Edge-Selective chưa đạt gate precision đăng ký trước: candidate tốt nhất đúng `83/97` directions, precision `85,57%`, dưới ngưỡng `95%`. Đây là negative result có giá trị: một hệ thống có coverage tốt chưa đủ an toàn nếu skeleton thống kê còn false adjacency hoặc compelled direction sai.

Một independent confirmation riêng cho semantic contract Mini-medium đạt `153/153` automatic candidates đúng, với coverage `42,86%` và Wilson lower bound một phía 95% là `98,26%`. Kết quả này xác nhận contract semantic trong một setting synthetic có oracle-consistent evidence, nhưng chưa chứng minh Bootstrap-BOSS tốt hơn Single-BOSS hay khả năng khái quát sang dữ liệu thực.

**Từ khóa:** causal discovery, CPDAG, LLM, semantic orientation, Bootstrap-BOSS, uncertainty, selective prediction, evidence provenance.

## 2. Bối cảnh và ý nghĩa

### 2.1. Vấn đề khoa học

Một causal graph có thể được tạo từ nhiều nguồn:

- LLM đọc story và kiến thức miền.
- Statistical causal discovery học từ observational data.
- Hybrid system kết hợp skeleton thống kê với semantic orientation.
- Oracle graph dùng làm chuẩn grading.

Nếu chỉ so sánh một accuracy duy nhất, ta không biết lỗi xuất phát từ đâu. Một directed edge có thể được hỗ trợ bởi observational evidence, semantic evidence, cả hai, hoặc chỉ do thuật toán ép một hướng tùy ý. Ngoài ra, CPDAG chứa bất định định danh; việc biến nó thành DAG hoàn chỉnh có thể làm kết quả trông rõ ràng hơn nhưng không trung thực hơn.

### 2.2. Câu hỏi thực tế

Một nhà nghiên cứu thường không chỉ cần câu trả lời “X có gây ra Y không?”. Họ cần biết:

1. Dữ liệu quan sát hỗ trợ adjacency X–Y đến mức nào?
2. Direction X→Y đến từ dữ liệu, kiến thức miền hay một quy tắc mở rộng tùy ý?
3. Bằng chứng có đủ mạnh để công bố direction không, hay hệ thống nên giữ cạnh chưa định hướng?
4. Kết luận nào có thể dùng để ưu tiên thí nghiệm tiếp theo?

Framework được định vị như **AI-assisted causal analysis và hypothesis prioritization tool**, không phải công cụ tự động chứng minh causal effect.

## 3. Khoảng trống và đóng góp dự kiến

Các nghiên cứu LLM + causal discovery thường báo graph accuracy hoặc downstream answer accuracy. Khoảng trống của đề tài là đo tách biệt và có kiểm soát:

1. Statistical evidence của adjacency và direction.
2. Semantic evidence của từng direction, kèm evidence quote và agreement.
3. Uncertainty do CPDAG và abstention của hệ thống.
4. Giá trị downstream của direction được bổ sung.
5. Rủi ro khi statistical parent graph chứa false adjacency.

Đóng góp dự kiến:

- Một canonical graph contract dùng chung cho LLM, SCD, Hybrid, Oracle, reasoner và graph metrics.
- Một protocol đánh giá CPDAG conservative semantics thay vì luôn ép DAG.
- Một hybrid selective orientation có risk-control, statistical veto và provenance của từng hướng.
- Một thiết kế scene-clustered, paired và preregistered để không coi các cạnh trong cùng scene là các quan sát độc lập.
- Báo cáo negative result một cách có hệ thống khi precision gate không đạt.

## 4. Cơ sở khái niệm

### 4.1. DAG và CPDAG

DAG là đồ thị có hướng không chu trình. CPDAG biểu diễn một lớp các DAG tương đương Markov. Cạnh `A—B` trong CPDAG có nghĩa là dữ liệu hiện tại chưa quyết định A→B hay B→A. Vì vậy, nếu các DAG tương thích cho các answer khác nhau, reasoner phải được phép trả `undetermined`.

### 4.2. Statistical evidence

Statistical evidence trong nghiên cứu này không phải là một causal proof. Nó gồm:

- adjacency được SCD phát hiện;
- tần suất adjacency qua Bootstrap-BOSS;
- tần suất direction của các bootstrap fits;
- số phương pháp SCD đồng thuận trong các extension sau này;
- các false-positive/false-negative đã quan sát trên synthetic oracle.

### 4.3. Semantic evidence

Semantic evidence là thông tin trong story, glossary và kiến thức miền giúp LLM đề xuất direction. Một quote chỉ là bằng chứng văn bản cho claim, không tự biến thành causal identification. Semantic evidence được lưu riêng với statistical evidence.

### 4.4. Selective prediction

Selective prediction cho phép hệ thống trả direction khi đủ bằng chứng và abstain khi chưa đủ. Precision được tính trên tất cả directions mới được công bố, bao gồm cả direction trên false adjacency. Coverage đo tỷ lệ candidate edges được định hướng. Hai chỉ số phải được báo cùng nhau.

## 5. Câu hỏi nghiên cứu và giả thuyết

### 5.1. Câu hỏi nghiên cứu

- **RQ1:** Semantic orientation tạo thêm giá trị downstream nào trên một statistical skeleton?
- **RQ2:** Khi nào raw CPDAG và conservative uncertainty tốt hơn DAG projection?
- **RQ3:** Bootstrap stability có làm giảm false adjacency và tăng độ tin cậy của semantic orientation không?
- **RQ4:** Có thể đạt precision an toàn với coverage đủ hữu ích bằng selective abstention không?
- **RQ5:** Evidence provenance có giúp phân biệt lỗi statistical parent, semantic model và reasoner không?

### 5.2. Giả thuyết chính

| Mã | Giả thuyết | Đại lượng chính |
|---|---|---|
| H1 | Semantic orientation vượt deterministic projection trên true unresolved edges | directed precision/F1, paired scene contrast |
| H2 | Conservative CPDAG giảm lỗi do ép direction tùy ý | uncertainty-aware correctness và unresolved calibration |
| H3 | Bootstrap-BOSS giảm hướng sai trên các adjacency yếu | false-adjacency rate, orientation precision |
| H4 | Selective orientation đạt precision ≥95% với coverage hữu ích | precision LCB, coverage LCB, risk–coverage curve |
| H5 | Khi gate không đạt, abstention trung thực hơn graph hoàn chỉnh giả tạo | failure provenance và downstream calibration |

## 6. Dữ liệu và cohort

### 6.1. P0: CausalDS released substrate

Audit T01 xác định artifact CausalDS chính thức phù hợp cho benchmark QA và graph evaluation, nhưng không phát hành đầy đủ SCM/CPD/sampler để chứng minh có thể resample nhiều observational samples từ cùng một SCM. Vì vậy P0 không được diễn giải như nghiên cứu SCD resampling.

P0 dùng graph cohort 33 scenes:

| Cohort | Scenes | Vai trò |
|---|---:|---|
| Graph cohort | 33 | Đánh giá graph |
| Primary downstream | 27 | 5 graph-sensitive tasks/scene |
| Supplementary | 6 | Exploratory-only |

Phân hoạch holdout của P0 gồm 25 graph scenes, trong đó 20 primary downstream scenes và 5 supplementary scenes.

### 6.2. P1: fresh synthetic SCM substrate

P1 sinh SCM tuyến tính phi Gaussian, 5–7 nodes, observational sample chính N=2.000 và sensitivity N=500/10.000. Mỗi scene có oracle DAG/CPDAG, task manifest và ba story variants:

- **Full:** mô tả đầy đủ quan hệ nhân quả.
- **Partial:** chỉ tiết lộ một phần direction.
- **Ambiguous:** không nói sai nhưng cố ý không đủ rõ để xác định direction.

T18 đã tạo 100 scene ban đầu, 20 development và 80 holdout, 500 task targets; production/reference solvers khớp 500/500.

### 6.3. Successor P1-v3

Sau power simulation, identity plan kế nhiệm đã khóa 950 IDs nhưng chưa materialize:

| Role | Maximum scenes | Registered looks |
|---|---:|---|
| Method development | 30 | 30 |
| Semantic calibration | 440 | 120, 160, ..., 440 |
| Threshold validation | 480 | 160, 200, ..., 480 |

Ambiguous và non-edge diagnostics được chọn trước; A1 validation dùng subset 120 scenes; không chọn subset theo kết quả.

## 7. Kiến trúc hệ thống

### 7.1. Graph contract

T06 khóa node universe, canonical JSON edge list, deterministic serialization/hash, DAG/CPDAG validator và provenance boundary. Reasoner chỉ nhận graph view, query và non-causal glossary. Graph-source label, Oracle edge list, gold answer và public semantic names không đi vào reasoner prompt.

### 7.2. Four graph views

`G_LLM` là graph từ public story; `G_SCD_RAW` là CPDAG raw; `G_SCD_PROJECTED` là DAG projection chỉ dùng sensitivity; `G_HYBRID` giữ skeleton/compelled directions rồi thêm semantic orientation; `G_ORACLE` chỉ dành cho grading.

### 7.3. Evidence-Selective Hybrid

Bootstrap-BOSS cung cấp parent graph và stability evidence. LLM trả semantic evidence/claim. Statistical veto ngăn việc định hướng adjacency yếu. Credible-extension consensus và Meek closure bảo đảm direction mới không tạo cycle, không đảo compelled edge, không đổi skeleton và vẫn có consistent DAG extension.

Mỗi direction được ghi nguồn:

- `compelled`;
- `semantic_selected`;
- `closure_propagated`;
- `unresolved`.

## 8. Thiết kế thực nghiệm

### 8.1. P0 graph and downstream evaluation

T11 đo graph metrics trên 8 development scenes. T12 xây một reasoner duy nhất cho năm tasks và hai scorer: official Oracle-answer accuracy và uncertainty-aware correctness. T13 freeze holdout; T14 mở holdout một lần; T15 phân tích paired/scene-clustered và BH correction.

### 8.2. P1 H2 Edge-Selective

H2 chỉ định hướng cạnh undirected của BOSS, không thêm/xóa adjacency và không đảo compelled edge. Threshold grid được đăng ký trước. Gate gồm graph validity 100%, orientation precision ≥95%, ít nhất 20 answered edges và coverage ≥20%.

### 8.3. Successor Bootstrap-BOSS

Mỗi scene có 200 bootstrap samples với hoàn lại. Aggregator ghi absent/undirected/A→B/B→A frequency. Sáu candidate thresholds là adjacency stability `0,60/0,80/0,95` × direction stability `0,80/0,90`. Sequential confidence sequence cấp scene, futility rule và familywise budget được khóa trước khi mở cohort.

## 9. Metrics và phân tích

### 9.1. Graph metrics

- Skeleton precision, recall, F1.
- False-positive/false-negative adjacencies.
- Directed F1 cho DAG khi phù hợp.
- CPDAG state SHD và unresolved rate.
- Graph validity: acyclicity/consistent extension/node universe.

### 9.2. Semantic metrics

- Pair validity và response validity.
- Evidence quote validity.
- Very High/High/Medium/Uncertain agreement.
- Semantic-selected precision và coverage.
- False-no-evidence, mapping error và contradiction rate.

### 9.3. Hybrid metrics

- End-to-end orientation precision, tính cả false adjacency được định hướng là sai.
- Coverage trên toàn candidate unresolved universe.
- Abstention rate và risk–coverage curve.
- Direct semantic precision và closure-propagated precision.
- Precision lower confidence bound 95%.

### 9.4. Downstream metrics

- Official Oracle-answer accuracy.
- Uncertainty-aware correctness.
- Answered/undetermined rate.
- Scene-clustered paired contrasts.
- Confidence intervals và Benjamini–Hochberg correction trong metric family.

## 10. Kết quả hiện tại

### 10.1. P0 development graph metrics

| Condition | Skeleton F1 | Directed F1 |
|---|---:|---:|
| G_LLM | 1,000 | 0,975 |
| G_SCD_RAW | 0,959 | — |
| G_SCD_PROJECTED | 0,959 | 0,225 |
| G_HYBRID | 0,959 | 0,918 |
| G_ORACLE | 1,000 | 1,000 |

Hybrid đúng 23/24 unresolved edges đánh giá được; projection đúng 5/24.

### 10.2. P0 holdout downstream

| Condition | Official accuracy | Uncertainty-aware |
|---|---:|---:|
| G_LLM | 0,820 | 0,910 |
| G_SCD_RAW | 0,080 | 0,940 |
| G_SCD_PROJECTED | 0,110 | 0,980 |
| G_HYBRID | 0,710 | 0,910 |
| G_ORACLE | 0,930 | 0,940 |

Hybrid đạt directed F1 `0,918`; G_SCD_PROJECTED chỉ `0,296`. Tuy nhiên Oracle reasoner vẫn sai 7/100 tasks, nên graph đúng không đồng nghĩa measurement instrument hoàn hảo.

### 10.3. P1 H2 negative result

Candidate tốt nhất trên 20 validation scenes:

- answered directions: 97;
- đúng: 83;
- precision: `85,57%`;
- coverage: `45,54%`;
- gate precision `95%`: không đạt.

Không threshold nào được chọn; final P1 holdout không được mở.

### 10.4. Independent Mini-medium confirmation

360 responses tạo 2.142 pair records; 2.004 valid (`93,56%`). Six-vote aggregation tạo 357 groups, trong đó 153 automatic candidates (`42,86%`). Full đạt 99/99, Partial 54/54, Ambiguous công bố 0 directions. Kết quả này là semantic-contract confirmation, không phải Bootstrap-BOSS comparison.

## 11. Tính mới và giá trị dự kiến

Novelty chính không phải chỉ là “thêm LLM vào SCD”. Đóng góp là kiểm soát khi nào semantic orientation tạo giá trị downstream và khi nào giữ CPDAG uncertainty tốt hơn ép DAG. Framework biến causal edge thành một record evidence có nguồn, confidence, stability và trạng thái abstention.

Ứng dụng tiềm năng:

- kinh tế học và chính sách;
- khoa học xã hội và hành vi;
- sinh học và y sinh;
- khoa học môi trường;
- ưu tiên giả thuyết trước khi chạy thí nghiệm tốn kém.

Hệ thống không thay thế domain expert hay randomized experiment. Nó giúp thu hẹp không gian giả thuyết và chỉ ra cạnh nào cần kiểm tra thêm.

## 12. Giới hạn và rủi ro

1. CausalDS P0 chỉ là released benchmark substrate; không phải nguồn resampleable SCM hoàn chỉnh.
2. P0 nhỏ và story khá rõ, có nguy cơ ceiling effect.
3. P1 hiện synthetic, linear non-Gaussian; chưa chứng minh multi-domain real-world generalization.
4. LLM self-reported probability không tự động là xác suất hiệu chuẩn.
5. Bootstrap stability chưa được chạy trên scientific successor cohort.
6. Các cạnh trong cùng scene không độc lập; scene là đơn vị suy luận.
7. Gate 95% là safety criterion đã đăng ký, không phải con số được chọn sau khi xem kết quả.

## 13. Kế hoạch tiếp theo

1. Freeze method-development 30-scene preflight.
2. Xin fresh spend attestation và execution authorization riêng.
3. Materialize chỉ 30 development scenes; chạy Bootstrap-BOSS và semantic pipeline.
4. Đánh giá graph validity, stability, precision, coverage và diagnostics.
5. Nếu đạt gate, mở calibration tuần tự; nếu fail, báo cáo negative result.
6. Freeze semantic certification, rồi mới mở validation tuần tự.
7. Chọn candidate theo precision/coverage/validity; chỉ sau đó mới xem xét final holdout.

## 14. Tái lập và provenance

Artifact quan trọng nằm trong:

- `reports/t11_graph_metrics.md`;
- `reports/t15_p0_holdout_analysis.md`;
- `reports/t18_p1_generation.md`, `t19_p1_semantic_stories.md`, `t20_h2_conformance.md`;
- `reports/t21_v3d_validation.md`, `t21_v3e_terminal_decision.md`;
- `data/manifests/p1_v3_mini_medium_independent_confirmation_oracle_scoring_audit.json`;
- `reports/p1_v3_successor_runtime_cost_budget_preflight.md`.

Các manifest/config/script đều có SHA-256 hoặc replay check tương ứng. Raw API logs chứa secret/chi phí chi tiết được giữ ngoài Git; API key không được ghi vào report.

## Tài liệu tham khảo nội bộ

1. `CausalDS.md` — context, protocol và decision log.
2. `experiment.md` — lịch sử các semantic contracts và schema.
3. `timeline.md` — tiến trình T00 đến successor protocol.
4. `codinglog.md` — audit trail thực thi.
5. `reports/t15_p0_holdout_analysis.md` — P0 holdout analysis.
6. `reports/t21_v3e_terminal_decision.md` — negative gate của H2 Edge-Selective.
