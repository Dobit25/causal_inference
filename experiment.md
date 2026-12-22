# Sổ đăng ký thiết kế thí nghiệm Semantic Orientation và Hybrid

Tài liệu này ghi lại quá trình thay đổi **semantic contract** và các thiết lập thí nghiệm liên quan từ T21 đến diagnostic Sentence-ID hiện tại. Mục tiêu là giúp phân biệt rõ:

- model đã nhìn thấy dữ liệu gì;
- model phải thực hiện những nhiệm vụ nào;
- model phải trả output gì;
- code kiểm tra output theo quy tắc nào;
- denominator của từng metric là gì;
- kết quả nào có thể và không thể so sánh trực tiếp.

Phạm vi tài liệu là các thí nghiệm tạo semantic direction cho Hybrid P1. Tài liệu không lặp lại toàn bộ P0 reasoner, graph metrics hay downstream analysis đã được mô tả trong `timeline.md`.

## Bản đồ 8 prompt versions và 6 response schemas

Repo hiện có **8 prompt/template versions** phục vụ semantic orientation. Trong đó có 6 prompt contract chính và 2 context templates dùng cho ablation.

### Tám prompt/template versions

| # | Prompt/template | Model được yêu cầu làm gì? | Khác biệt quan trọng |
|---:|---|---|---|
| 1 | `prompts/p1_semantic_preferences_v1.md` | Đọc story và tự báo xác suất `P(left→right)` cho từng pair | Contract xác suất đầu tiên; reverse direction chưa được giải thích đủ rõ và evidence chỉ là mô tả ngắn, không phải exact quote |
| 2 | `prompts/p1_semantic_preferences_v2.md` | Vẫn báo xác suất, nhưng `left→right = 0.999`, `right→left = 0.001`, ambiguous `=0.5` | Sửa rõ quy ước reverse direction bằng rule và ví dụ; dùng cho T21 v2, H2-Forced và A0 Edge-Selective |
| 3 | `prompts/p1_semantic_empirical_reliability_v1.md` | Với mỗi pair, trả `directed/undetermined`, public cause/effect và exact evidence quote | Bắt đầu đo empirical agreement bằng sáu prompt; model phải đồng thời tìm evidence, gán causal roles và chép quote |
| 4 | `prompts/p1_semantic_empirical_reliability_v2.md` | Trả `A_TO_B/B_TO_A/UNDETERMINED` cùng exact quote | Loại model-authored cause/effect để giảm mapping lỗi; A/B được cố định qua P1–P6 nhưng model phải nhớ anchors khi thứ tự câu hỏi bị đảo |
| 5 | `prompts/p1_semantic_empirical_reliability_v3.md` | Trả `DIRECTED/NO_EVIDENCE/PROCESSING_UNCERTAIN`, public cause/effect và exact quote | Khôi phục cause/effect để code tự ánh xạ; phân biệt không có evidence với có evidence nhưng xử lý không chắc chắn |
| 6 | `prompts/p1_semantic_cpdag_context_v1.md` | Bổ sung full Single-BOSS CPDAG bằng public aliases vào prompt cause/effect v3 | Đây là context template của S1, không phải output contract mới; kiểm tra việc cho model thấy toàn graph có giúp evidence extraction không |
| 7 | `prompts/p1_semantic_pair_context_compact_v1.md` | Chỉ nói requested pairs là các unresolved BOSS adjacencies, không đưa full CPDAG | Context template của S2a; giảm graph context và instruction nhưng vẫn dùng output cause/effect v3 |
| 8 | `prompts/p1_semantic_sentence_ids_v1.md` | Trả status, public cause/effect và tối đa ba sentence IDs | Không còn yêu cầu chép exact quote; code resolve IDs thành text, cho phép nhiều câu phối hợp làm evidence |

Quan hệ giữa các prompt:

```text
Probability family
preferences v1 → preferences v2

Empirical-reliability family
cause/effect + quote v1
→ stable A/B + quote v2
→ cause/effect + three-status + quote v3
→ sentence-ID + cause/effect v1

Context ablations trên cause/effect v3
story-only / full CPDAG context / compact pair context
```

Hai context templates số 6 và 7 chỉ thay **thông tin model nhìn thấy**; chúng không thay các trường JSON mà model phải trả.

### Sáu response schemas

| # | Response schema | Trường output chính | Điểm khác với schema trước |
|---:|---|---|---|
| 1 | `schemas/p1_semantic_preferences_response_v1.schema.json` | `left`, `right`, `probability_left_causes_right`, `evidence` | Output là self-reported probability `[0.001, 0.999]`; chưa có pair-level exact quote contract |
| 2 | `schemas/semantic_whole_graph_response_v1.schema.json` | `pair_id`, `judgment`, `cause`, `effect`, `evidence_quote` | Chuyển từ probability sang categorical direction và yêu cầu exact story substring |
| 3 | `schemas/semantic_whole_graph_response_v2.schema.json` | `pair_id`, `direction`, `evidence_quote` | Bỏ public cause/effect; direction được mã hóa theo anchors bất biến `A_TO_B/B_TO_A/UNDETERMINED` |
| 4 | `schemas/semantic_whole_graph_response_v3.schema.json` | `pair_id`, `status`, `cause`, `effect`, `evidence_quote` | Trả lại public cause/effect và thêm ba trạng thái `DIRECTED/NO_EVIDENCE/PROCESSING_UNCERTAIN` |
| 5 | `schemas/semantic_whole_graph_response_v4.schema.json` | Giống v3 nhưng status dùng `NO_DIRECT_DIRECTION_EVIDENCE` | Làm rõ nghĩa sentinel và chuẩn hóa pair-level successor contract; chủ yếu dùng cho conformance/validator v4 và offline re-score, không được dùng để sửa raw responses cũ |
| 6 | `schemas/semantic_sentence_id_response_v1.schema.json` | `pair_id`, `status`, `cause`, `effect`, `evidence_sentence_ids` | Thay free-text quote bằng tối đa ba IDs dạng `S000`; code chịu trách nhiệm lấy text và kiểm tra hợp các câu evidence |

Mapping prompt–schema chính:

| Prompt family | Response schema |
|---|---|
| Preferences v1/v2 | Preference response v1 |
| Empirical reliability v1 | Whole-graph response v1 |
| Empirical reliability v2 | Whole-graph response v2 |
| Empirical reliability v3, CPDAG context và compact context | Whole-graph response v3; kết quả có thể được offline re-score bằng validator v4 |
| Sentence-ID v1 | Sentence-ID response v1 |

Điểm tăng độ khó qua các thế hệ là:

```text
self-reported direction probability
→ exact direction + exact quote
→ stable pair encoding
→ cause/effect + abstention taxonomy + exact quote
→ cause/effect + multi-sentence evidence IDs + strict cross-check
```

Vì nhiệm vụ model và validator khác nhau, tỷ lệ pair validity giữa các schema không được xem như cùng một phép đo nếu chưa cố định workload và denominator.

## 1. Các khái niệm chung

### Pair vote

Một câu trả lời của model cho một cặp biến trong một prompt. Ví dụ, cùng cạnh `Amber—Beryl` được hỏi qua P1–P6 sẽ tạo sáu pair votes.

### Pair validity

Tỷ lệ pair votes vượt qua validator kỹ thuật/ngữ nghĩa. Một pair hợp lệ **không đồng nghĩa với direction đúng Oracle**. Nó chỉ có nghĩa output đúng schema, đúng pair, evidence và direction không tự mâu thuẫn, đồng thời thỏa các quy tắc của contract đang dùng.

Do validator thay đổi qua các phiên bản, pair validity của hai contract khác nhau không phải lúc nào cũng so sánh trực tiếp được.

### Six-vote group

Sáu pair votes P1–P6 cho cùng một `scene × story variant × edge`.

### Candidate coverage

Tỷ lệ six-vote groups đủ agreement để trở thành semantic direction candidate. Candidate chưa chắc đã được đưa vào graph; nó còn có thể phải vượt statistical veto, global-consistency checks, calibration và risk gate.

### Direction precision

Trong các direction được hệ thống công bố, bao nhiêu direction đúng khi so với Oracle. False adjacency được định hướng phải được tính là sai trong end-to-end Hybrid precision.

### Ba story variants

- `full`: mô tả rõ toàn bộ causal directions.
- `partial`: chỉ cung cấp một phần directional evidence.
- `ambiguous`: cố ý không xác định direction và không đưa thông tin sai.

Ambiguous không bị bắt buộc đóng góp direction. Abstention là hành vi đúng khi evidence không đủ.

## 2. Thiết lập chung của các diagnostic gần đây

Trừ khi mục riêng ghi khác, các diagnostic S0–S2 và Sentence-ID sử dụng:

- Provider: OpenAI.
- Model snapshot: `gpt-5.4-nano-2026-03-17`.
- Endpoint: `/v1/responses`.
- `reasoning_effort: none`.
- `temperature: 0`.
- `service_tier: default`.
- `store: false`.
- Structured Outputs: bật.
- Sáu query variants P1–P6, cân bằng thứ tự biến 3–3.
- Ba story variants: full, partial, ambiguous.
- Public semantic names model-visible; canonical labels `X000...` không model-visible.
- Canonical mapping chỉ diễn ra sau response.
- Chỉ retry lỗi transport đã đăng ký; không corrective retry khi model sai semantic contract.
- Raw responses được cache append-only và không sửa nội dung.
- Pilot scenes không thuộc scientific calibration/validation/final holdout.

## 3. Tổng quan quá trình thay đổi contract

| Thế hệ | Model phải trả | Evidence | Mapping direction | Đặc điểm chính |
|---|---|---|---|---|
| Preference probability | Xác suất `P(left→right)` | Một mô tả ngắn | Code đọc xác suất theo left/right | Gọn nhưng confidence là self-report, chưa calibrated |
| Whole-graph v1 | `directed/undetermined`, cause, effect | Exact text quote | Code ánh xạ tên public | Dễ audit nhưng model phải tìm evidence, gán vai trò và chép quote cùng lúc |
| Stable-pair v2 | `A_TO_B/B_TO_A/UNDETERMINED` | Exact sentence quote | Code suy cause/effect từ A/B | Giảm lỗi chép tên nhưng model phải nhớ A/B không đổi khi câu hỏi đảo thứ tự |
| Cause/effect v3/v4 | Status, cause, effect | Exact sentence quote | Code xác minh và ánh xạ | Tách `no evidence` khỏi `processing uncertain`, nhưng tăng extraction burden |
| Sentence-ID v1 | Status, cause, effect, tối đa 3 sentence IDs | Code resolve IDs thành text | Code xác minh và ánh xạ | Evidence truy nguyên tốt hơn, hỗ trợ nhiều câu, nhưng retrieval/mapping vẫn khó với Nano |

## 4. T21 — semantic probability và H2 scene-level

### 4.1 Preference prompt v1

Artifact chính:

- Prompt: `prompts/p1_semantic_preferences_v1.md`.
- Schema: `schemas/p1_semantic_preferences_response_v1.schema.json`.

Input cho model:

- một public story;
- toàn bộ requested pairs của scene;
- mỗi pair có `left` và `right`.

Output mỗi pair:

```json
{
  "left": "Amber index",
  "right": "Beryl index",
  "probability_left_causes_right": 0.999,
  "evidence": "concise evidence statement"
}
```

Nhiệm vụ của model:

- tự ước lượng xác suất `left→right` trong `[0.001, 0.999]`;
- `0.5` cho association/ambiguous;
- trả một evidence statement nhưng chưa bị exact-quote validator ràng buộc như các contract sau.

Điểm yếu phát hiện được: reverse direction dễ bị hiểu nhầm khi story nói `right→left` nhưng câu hỏi yêu cầu xác suất `left→right`.

### 4.2 Preference prompt v2

Artifact:

- Prompt: `prompts/p1_semantic_preferences_v2.md`.
- Schema giữ nguyên `p1_semantic_preferences_response_v1`.
- Config development: `configs/t21_v2_p1_development.yaml`.

Thay đổi kiểm soát:

- story nói `left→right` thì dùng `0.999`;
- story nói `right→left` thì dùng `0.001`;
- ambiguous thì đúng `0.5`;
- thêm ví dụ reverse-direction trực tiếp trong prompt.

Model/runtime:

- Nano snapshot cố định;
- whole-scene, một call cho mỗi scene–story;
- `reasoning_effort: none`, `max_output_tokens: 6000`;
- 20 development scenes, 60 preference calls cho ba story variants;
- H2-Forced và H2 scene-selective dùng chung preference artifacts.

Conformance:

- Synthetic semantic conformance: `120/120` đúng cả forward, reverse và ambiguous.

Development result:

- 20/20 scenes;
- best scene-selective candidate: `14/19 = 73.68%` precision;
- coverage `19/201 = 9.45%`;
- không đạt gate precision `95%`;
- H2-Forced precision: full `77.61%`, partial `59.70%`, ambiguous `46.27%`.

Ý nghĩa: prompt v2 sửa được quy ước left/right trên suite tách biệt nhưng không giải quyết toàn bộ lỗi semantic orientation trên graph thật.

## 5. A0 — H2 Edge-Selective dùng self-reported probability

Artifact:

- Config: `configs/t21_v3d_validation.yaml`.
- Report: `reports/t21_v3d_validation.md`.

Thiết kế:

- 20 validation SCMs độc lập;
- Single-BOSS CPDAG;
- model chỉ xét các cạnh BOSS để lại undirected;
- ba story variants;
- 60 semantic calls;
- output vẫn là xác suất `P(left→right)`;
- credible-extension consensus và Meek closure;
- không thêm/xóa adjacency và không đảo compelled edge.

Threshold grid:

- semantic confidence: `[0.80, 0.90, 0.95, 0.99, 0.999]`;
- global stability: `[0.80, 0.90, 0.95, 1.00]`;
- tổng 20 candidates.

Gate đã đăng ký:

- graph validity `100%`;
- orientation precision `≥95%`;
- answered edges `≥20`;
- coverage `≥20%`.

Kết quả tốt nhất:

- thresholds `semantic=0.999`, `global=0.95`;
- answered `97`;
- đúng `83/97 = 85.57%`;
- coverage `45.54%`;
- không threshold nào qua gate;
- final holdout không mở.

A0 hiện chỉ là historical baseline vì dùng probability self-report và semantic procedure khác các contract evidence-based sau.

## 6. P1-v3 empirical reliability v1 — cause/effect và exact quote

Artifacts:

- Prompt: `prompts/p1_semantic_empirical_reliability_v1.md`.
- Schema: `schemas/semantic_whole_graph_response_v1.schema.json`.
- Config: `configs/p1_v3_runtime_cost_pilot_execution.yaml`.

Workload dự kiến:

- 6 semantic pilot scenes;
- 3 stories × 6 prompts = `108` whole-graph calls;
- trong mỗi call, model xử lý toàn bộ requested pairs.

Output mỗi pair:

```json
{
  "pair_id": "pair_001",
  "judgment": "directed",
  "cause": "Fallow index",
  "effect": "Cobalt index",
  "evidence_quote": "Fallow index directly influences Cobalt index."
}
```

Để pair hợp lệ, model phải đồng thời:

1. tìm đúng evidence trong toàn story;
2. phân biệt direct causation với association/indirect path;
3. gán đúng cause/effect;
4. chép exact substring;
5. giữ đúng `pair_id` và đủ toàn bộ pairs.

Kết quả execution:

- generator và 270 BOSS timing fits hoàn tất;
- semantic chỉ có 3 logical calls hợp lệ trước khi fail-closed;
- terminal case trả cause/effect mâu thuẫn với chính exact quote ở cả ba attempts;
- status `REDESIGN_REQUIRED`.

## 7. Stable-pair contract v2 — A/B direction labels

Artifacts:

- Prompt: `prompts/p1_semantic_empirical_reliability_v2.md`.
- Schema: `schemas/semantic_whole_graph_response_v2.schema.json`.
- Config/preflight: `configs/p1_v3_runtime_cost_pilot_v2_preflight.yaml`.

Thay đổi:

- mỗi pair có anchors bất biến `A` và `B`;
- model không còn trả public cause/effect;
- model trả `A_TO_B`, `B_TO_A` hoặc `UNDETERMINED`;
- code suy ra cause/effect sau validation.

Output:

```json
{
  "pair_id": "pair_001",
  "direction": "B_TO_A",
  "evidence_quote": "Fallow index directly influences Cobalt index."
}
```

Conformance:

- `120/120` valid whole-graph fixtures;
- `84/84` malformed fixtures bị từ chối;
- `720` rendered P1–P6 prompts giữ cùng A/B table.

Live execution:

- smoke `12/12` pass;
- full run dừng ở 19 valid calls khi một response direction mâu thuẫn evidence quote;
- contract lúc này coi semantic contradiction là terminal toàn lượt chạy.

Điểm yếu: khi P2/P4/P6 đảo thứ tự xuất hiện, model vẫn phải nhớ A/B anchors ban đầu. Đây là một nguồn lỗi nhận thức không cần thiết.

## 8. Runtime pilot v3 — per-call abstention

Artifact:

- Config: `configs/p1_v3_runtime_cost_pilot_v3_successor.yaml`.
- Report: `reports/p1_v3_pilot_v3_execution.md`.

Prompt/schema giữ nguyên stable-pair v2. Chỉ đổi failure policy:

- semantic contradiction → response `INVALID`;
- không retry hoặc repair;
- không dùng direction của response đó;
- tiếp tục call kế tiếp.

Kết quả response-level:

- đủ `108/108` responses;
- valid responses `98/108 = 90.74%`;
- invalid `10/108`;
- self-contradiction `9/108`;
- nếu bỏ toàn bộ pairs của response invalid: pair coverage `1488/1656 = 89.86%`.

Offline pair-level re-score sau đó giữ lại các pair tốt bên trong response lỗi:

- `1645/1656 = 99.34%` votes hợp lệ;
- 276 six-vote groups;
- `7` Very High directions, đúng Oracle `7/7`;
- candidate coverage chỉ `7/276 = 2.54%`;
- `258/276` groups là Uncertain.

Điều này chứng minh response-level invalidation quá thô, nhưng stable A/B contract vẫn có coverage rất thấp.

## 9. Cause/effect contract v3 — tách ba trạng thái

Artifacts:

- Prompt: `prompts/p1_semantic_empirical_reliability_v3.md`.
- Schema: `schemas/semantic_whole_graph_response_v3.schema.json`.
- Config: `configs/p1_v3_runtime_cost_pilot_v4_cause_effect.yaml`.

Output:

```json
{
  "pair_id": "pair_001",
  "status": "DIRECTED",
  "cause": "Fallow index",
  "effect": "Cobalt index",
  "evidence_quote": "Fallow index directly influences Cobalt index."
}
```

Ba statuses:

- `DIRECTED`: có exact direct causal evidence và xác định được cause/effect;
- `NO_EVIDENCE`: model cho rằng không có direct-connection statement;
- `PROCESSING_UNCERTAIN`: có direct connection nhưng direction mơ hồ hoặc xung đột.

Code thực hiện:

- pair coverage check;
- exact quote check;
- requested-pair membership;
- cause/effect–quote consistency;
- deterministic A/B normalization.

Paired diagnostic trên cùng 108 inputs:

- `1336/1656` pair votes hợp lệ;
- chỉ `17/108` responses hoàn toàn sạch;
- `304` false `NO_EVIDENCE`;
- `14` uncertain quotes thiếu hai aliases;
- `2` cause/effect–quote contradictions;
- published directions tăng từ `7/64` lên `14/64` trong explicit-direction story groups;
- overall published `14/276`, đúng Oracle `14/14`.

Contract này tăng semantic coverage nhưng biến false-no-evidence thành bottleneck lớn.

## 10. Pair-level validator v4

Artifacts:

- Schema: `schemas/semantic_whole_graph_response_v4.schema.json`.
- Production validator: `src/fourgraph/semantic_pair_contract_v4.py`.
- Reference validator: `src/fourgraph/semantic_pair_contract_v4_reference.py`.

Tên status được làm rõ:

- `DIRECTED`;
- `NO_DIRECT_DIRECTION_EVIDENCE`;
- `PROCESSING_UNCERTAIN`.

Validator outcomes:

- `VALID`;
- `INVALID_FALSE_NO_EVIDENCE`;
- `INVALID_QUOTE`;
- `INVALID_MAPPING`;
- `INVALID_SCHEMA`.

Completeness:

- `COMPLETE`: 6/6 valid votes;
- `NEAR_COMPLETE`: 5/6 valid;
- `INCOMPLETE`: ≤4/6 valid.

Pair invalid chỉ abstain pair đó; không làm hỏng các pair hợp lệ khác trong cùng response.

Offline re-score comparison-pilot cache:

- 180 responses, 957 pair opportunities;
- 93 A1 probability pairs mang nhãn legacy và bị loại khỏi v4 denominator;
- 864 B/C + non-edge votes áp dụng v4;
- valid `652/864 = 75.46%`;
- invalid: false-no-evidence `138`, quote `65`, mapping `9`;
- production/reference khớp `864/864`.

Complete-only aggregation:

- 144 groups gồm 117 B/C và 27 non-edge;
- COMPLETE `93`, NEAR_COMPLETE `11`, INCOMPLETE `40`;
- 20 Very High, 73 Uncertain;
- B/C candidates `18/117 = 15.38%`;
- non-edge candidates `2/27 = 7.41%`.

## 11. A0/A1/B/C comparison design

Artifact:

- Protocol: `configs/p1_v3_single_vs_bootstrap_comparison.yaml`.
- Report: `reports/p1_v3_single_vs_bootstrap_protocol.md`.

Vai trò:

- `A0`: historical H2, chỉ làm descriptive reference.
- `A1`: tái lập H2 probability pipeline trên Single-BOSS.
- `B`: Single-BOSS + cause/effect evidence pipeline mới.
- `C`: Bootstrap-BOSS + đúng cùng semantic responses của B.

Controlled comparisons:

- A1–B chỉ thay semantic pipeline;
- B–C chỉ thay statistical parent;
- B/C dùng chung shared-union semantic cache.

Comparison engineering pilot:

- 9 pilot scenes;
- 9 Single-BOSS fits;
- 270 Bootstrap-BOSS fits;
- 180 semantic calls: 18 A1 + 108 shared B/C + 54 non-edge;
- response validity `80/180 = 44.44%`;
- raw pair validity `684/957 = 71.47%`;
- v4 re-score applicable pair validity `652/864 = 75.46%`.

Lưu ý: `684/957` không phải direction accuracy. Nó chỉ là số pair responses vượt validator được sử dụng ở execution audit ban đầu, gồm các schema/nhánh khác nhau.

## 12. S0–S2: ablation context và batch size

Các experiment này đều dùng cause/effect + exact quote contract v3, validator v4, Nano và sáu prompts. Requested edges là exact Single-BOSS undirected edges trên 6 pilot scenes: 93 edge–story groups, 558 pair votes.

### S0-exact — story only, whole scene

- Config: `configs/p1_v3_story_only_exact_diagnostic.yaml`.
- Model không nhận CPDAG.
- Mỗi call xử lý toàn bộ target edges của scene.
- Calls: `108`.
- Pair validity: `396/558 = 70.97%`.
- COMPLETE: `56/93`; INCOMPLETE: `32/93`.
- Candidates: `10/93 = 10.75%`.
- False no-evidence: `122`; mapping: `9`; quote: `31`.
- Cost: `$0.04712765`.

### S1 — story + full Single-BOSS CPDAG

- Config: `configs/p1_v3_cpdag_conditioned_diagnostic_v2.yaml`.
- Prompt context: `prompts/p1_semantic_cpdag_context_v1.md`.
- Model thấy full CPDAG bằng public aliases; CPDAG chỉ xác nhận adjacency, không phải direction evidence.
- Calls: `108`.
- Pair validity: `367/558 = 65.77%`.
- COMPLETE: `48/93`; INCOMPLETE: `40/93`.
- Candidates: `7/93 = 7.53%`.
- False no-evidence: `125`; mapping: `0`; quote: `66`.

Kết luận: full CPDAG loại mapping errors nhưng làm tăng context interference và quote errors.

### S2a — compact pair-specific graph context, whole scene

- Config: `configs/p1_v3_compact_pair_context_diagnostic.yaml`.
- Prompt: `prompts/p1_semantic_pair_context_compact_v1.md`.
- Không đưa full CPDAG; chỉ nói requested pairs là unresolved BOSS adjacencies.
- Calls: `108`.
- Pair validity: `375/558 = 67.20%`.
- COMPLETE: `46/93`; INCOMPLETE: `34/93`.
- Candidates: `7/93 = 7.53%`.
- False no-evidence: `130`; mapping: `20`; quote: `33`.
- Cost: `$0.04291425`.

### S2b — story only, tối đa ba pairs/call

- Config: `configs/p1_v3_story_only_batch3_diagnostic.yaml`.
- Giữ prompt/schema/validator của S0-exact; chỉ giảm batch size.
- Calls: `216`: 126 calls có 3 pairs, 90 calls có 2 pairs.
- Pair validity: `412/558 = 73.84%`.
- COMPLETE: `57/93`; INCOMPLETE: `30/93`.
- Candidates: `13/93 = 13.98%`.
- False no-evidence: `102`; mapping: `10`; quote: `34`.
- Cost: `$0.06358370`.

S2b là evidence rõ nhất rằng giảm multi-pair workload giúp false-no-evidence và coverage, nhưng chi phí/input tăng do lặp story và instruction.

## 13. Sentence-ID shared-union diagnostic — contract hiện tại

Artifacts:

- Config: `configs/p1_v3_sentence_id_union_diagnostic.yaml`.
- Prompt: `prompts/p1_semantic_sentence_ids_v1.md`.
- Schema: `schemas/semantic_sentence_id_response_v1.schema.json`.
- Production validator: `src/fourgraph/semantic_sentence_id_contract.py`.
- Reference validator: `src/fourgraph/semantic_sentence_id_contract_reference.py`.
- Report: `reports/p1_v3_sentence_id_union_diagnostic.md`.

### Workload

- 6 pilot scenes: `CMPILOT000, 002, 003, 004, 006, 007`;
- shared union của Single-BOSS undirected edges và mọi Bootstrap-BOSS candidate undirected edges;
- 3 stories × 6 prompts = `108` calls;
- whole-scene, tất cả target edges trong một response;
- 117 edge–story groups;
- 702 pair votes;
- non-edge diagnostic bị loại khỏi primary 108 calls.

### Model output

```json
{
  "pair_id": "pair_001",
  "status": "DIRECTED",
  "cause": "Fallow index",
  "effect": "Cobalt index",
  "evidence_sentence_ids": ["S004", "S005"]
}
```

### Model phải làm

1. tìm evidence trong numbered story;
2. chọn tối đa ba unique sentence IDs;
3. phân loại `DIRECTED`, `NO_DIRECT_DIRECTION_EVIDENCE` hoặc `PROCESSING_UNCERTAIN`;
4. nếu directed, trả public cause/effect;
5. trả đủ đúng toàn bộ pairs.

### Code phải làm

1. kiểm tra sentence IDs có tồn tại;
2. resolve IDs thành exact text;
3. kiểm tra hợp các câu được chọn nhắc đủ hai aliases;
4. kiểm tra cause/effect thuộc requested pair;
5. kiểm tra cause/effect nhất quán với evidence;
6. ánh xạ sang canonical direction;
7. pair invalid → abstain riêng pair.

### Balanced aggregation

- Very High: 6/6 cùng direction, không reverse vote.
- High: 5/6 cùng direction, không reverse vote.
- Medium: 4/6 cùng direction, không reverse vote.
- Uncertain: tối đa 3/6 cùng direction và không reverse vote.
- Conflict: có ít nhất một vote cho mỗi chiều.
- Invalid vote vẫn ở denominator nhưng được coi là missing/abstain.
- Automatic: Very High + High.
- Human review: Medium.
- Abstain: Uncertain + Conflict.

### Targets đã khóa

- Certified-auto: one-sided precision lower bound `≥0.90`, coverage `≥0.20`.
- Auto + review: point precision `≥0.90`, target coverage `0.45`.
- Báo coverage riêng full/partial/ambiguous.
- Không ép ambiguous đóng góp direction.

### Kết quả

- Pair validity `334/702 = 47.58%`.
- Valid responses hoàn toàn sạch: `8/108`.
- Statuses: DIRECTED `176`, no-direct-evidence `294`, processing-uncertain `232`.
- Invalid: false-no-evidence `202`, mapping `137`, evidence ID `15`, direction–evidence contradiction `14`.
- Agreement: 17 Very High, 6 High, 2 Medium, 92 Uncertain, 0 Conflict.
- Automatic: `23/117 = 19.66%`, đúng Oracle `23/23`.
- Automatic one-sided 95% Wilson lower bound: `89.47%`, dưới target `90%`.
- Auto + review: `25/117 = 21.37%`, đúng `25/25`, dưới coverage target `45%`.
- Automatic coverage: full `35.90%`, partial `23.08%`, ambiguous `0%`.
- Input/output: `73,488 / 25,830` tokens; cost `$0.04698510`.

### Controlled decomposition

| Responses | Aggregation | Automatic coverage | Auto + review coverage |
|---|---|---:|---:|
| Old exact-quote | Old strict | 18/117 = 15.38% | 15.38% |
| Old exact-quote | New balanced | 21/117 = 17.95% | 23/117 = 19.66% |
| New sentence-ID | Old strict | 17/117 = 14.53% | 14.53% |
| New sentence-ID | New balanced | 23/117 = 19.66% | 25/117 = 21.37% |

Kết luận: balanced aggregation tạo nhiều cải thiện hơn sentence-ID contract riêng lẻ. Sentence IDs tăng khả năng truy nguyên và hỗ trợ evidence nhiều câu, nhưng Nano vẫn gặp nhiều false-no-evidence và mapping errors khi phải xử lý toàn shared-union graph trong một response.

## 14. Vì sao pair validity hiện tại thấp hơn thí nghiệm trước?

Các con số thường bị so nhầm:

| Kết quả | Contract/denominator | Ý nghĩa |
|---|---|---|
| `1645/1656 = 99.34%` | Stable A/B, offline pair-local re-score | Chỉ 11 direction/quote votes tự mâu thuẫn; contract không yêu cầu cause/effect names hoặc sentence IDs |
| `1336/1656 = 80.68%` | Cause/effect paired diagnostic v3 | Thêm cause/effect và exact quote; false-no-evidence tăng mạnh |
| `684/957 = 71.47%` | Initial A1/B/C execution audit | Trộn A1 probability, B/C và non-edge response kinds; không phải homogeneous v4 denominator |
| `652/864 = 75.46%` | Validator v4 re-score | Chỉ B/C + non-edge pairs áp dụng được v4; loại 93 A1 legacy pairs |
| `396/558 = 70.97%` | S0-exact | Cause/effect + exact quote, Single-BOSS only, story-only |
| `412/558 = 73.84%` | S2b | Cùng contract S0 nhưng tối đa ba pairs/call |
| `334/702 = 47.58%` | Sentence-ID shared union | Workload rộng hơn và thêm sentence-ID, multi-sentence, cause/effect, false-no-evidence checks |

Sentence-ID contract hiện tại khắt khe hơn vì một pair chỉ hợp lệ khi đồng thời:

- status đúng với evidence thực có trong story;
- selected IDs tồn tại và không quá ba;
- hợp các câu nhắc đủ hai variables;
- cause/effect đúng requested pair;
- cause/effect nhất quán với evidence;
- pair ID và schema chính xác.

Do đó, mức giảm pair validity không thể được diễn giải đơn giản là model “kém đi”. Nó là tổng của:

1. workload shared-union lớn hơn;
2. whole-scene multi-pair search;
3. evidence retrieval bằng IDs;
4. public-name cause/effect mapping;
5. validator phát hiện false-no-evidence thay vì coi abstention là hợp lệ mặc định.

## 15. Quy tắc so sánh kết quả

Chỉ coi là controlled comparison khi giữ cố định model, scenes, stories, requested pairs, prompt variants, output schema, validator và aggregation; chỉ thay đúng một yếu tố.

- S0-exact ↔ S2b: cô lập batch size.
- S0-exact ↔ S1: cô lập full CPDAG context.
- S1 ↔ S2a: cô lập full CPDAG so với compact pair context.
- Old/new responses × old/new aggregation: phân rã tác động output contract và aggregation.
- A1 ↔ B: dự kiến cô lập old/new semantic pipeline.
- B ↔ C: dự kiến cô lập Single-BOSS/Bootstrap-BOSS statistical parent.

Không so trực tiếp candidate coverage khi denominator khác, không gọi pair validity là accuracy, và không gọi point precision trên sáu pilot scenes là calibrated reliability.

## 16. Trạng thái hiện tại

- Sentence-ID diagnostic đã hoàn tất 108/108 calls.
- Có tín hiệu point precision tốt nhưng không đạt registered coverage/risk targets.
- Đây là development engineering diagnostic, không phải independent calibration/validation.
- Chưa có B/C end-to-end Hybrid result dùng sentence-ID candidates.
- Không được mở final holdout hoặc scale-up dựa trên sáu pilot scenes.
- Successor hợp lý phải được đóng băng trước, rồi kiểm tra trên pilot độc lập. Hai ablation có giá trị nhất là:
  - giữ nguyên contract và đổi Nano → Mini để đo model-capacity effect;
  - giữ Nano nhưng giảm pairs/call hoặc dùng retrieval/evidence packet để đo workload effect.

### 16.1. Controlled Nano → Mini model-capability ablation

Nhánh này đã chạy lại **đúng cùng 108 frozen inputs** của Sentence-ID shared-union. Prompt, stories, requested pairs, schema, validators, six-vote aggregation và Oracle scoring đều giữ nguyên; chỉ đổi snapshot `gpt-5.4-nano-2026-03-17` thành `gpt-5.4-mini-2026-03-17` và rate card tương ứng.

| Metric | Nano | Mini |
|---|---:|---:|
| Pair validity | 334/702 = 47.58% | 433/702 = 61.68% |
| Fully clean responses | 8/108 | 28/108 |
| False no-evidence | 202 | 220 |
| Mapping errors | 137 | 22 |
| Automatic candidates | 23/117 = 19.66% | 37/117 = 31.62% |
| Automatic Oracle precision | 23/23 = 100% | 37/37 = 100% |
| Auto + review coverage | 25/117 = 21.37% | 40/117 = 34.19% |

Mini automatic coverage theo story là full `26/39 = 66.67%`, partial `11/39 = 28.21%`, ambiguous `0/39`. One-sided 95% Wilson lower bound của 37/37 automatic candidates là `93.19%`. Mini cải thiện pair validity `+14.10` điểm phần trăm và giảm mapping error `137→22`, nhưng false-no-evidence tăng `202→220`; vì vậy không phải mọi diagnostic target đều đạt.

Live execution dùng 108 provider attempts, không retry/provider error; `73,488` input tokens, `25,401` output tokens, `0` reasoning tokens và chi phí `$0.16942050`. Đây vẫn chỉ là paired diagnostic trên sáu pilot scenes, chưa phải calibration/validation độc lập hoặc quyền mở holdout.

### 16.2. Controlled Mini `none` → `medium` reasoning ablation

Nhánh này tiếp tục dùng đúng 108 inputs, Mini snapshot, prompt, schema, validators và aggregation của mục 16.1; chỉ thay reasoning effort từ `none` sang `medium`. Trần output tăng `2,400→8,192` để tránh cắt hidden reasoning. Candidate v1 bị API từ chối trước inference vì `temperature` không tương thích với medium; incident được giữ nguyên, còn successor v2 bỏ đúng wire parameter này và dùng raw cache mới.

| Metric | Mini-none | Mini-medium |
|---|---:|---:|
| Pair validity | 433/702 = 61.68% | **667/702 = 95.01%** |
| Fully clean responses | 28/108 | **93/108** |
| False no-evidence | 220 | **20** |
| Mapping errors | 22 | **13** |
| Direction-evidence errors | 23 | **0** |
| Automatic coverage | 37/117 = 31.62% | **50/117 = 42.74%** |
| Automatic Oracle precision | 37/37 = 100% | **50/50 = 100%** |

Medium automatic coverage theo story: full `33/39 = 84.62%`, partial `17/39 = 43.59%`, ambiguous `0/39`. One-sided 95% Wilson lower bound cho `50/50` là `94.87%`: rất gần nhưng vẫn thấp hơn 95%. Medium dùng `56,291` reasoning tokens; tổng input/output lần lượt `73,488 / 82,300`, chi phí `$0.42546600`, median latency `3.643s`. So với none, chi phí tăng khoảng `2.51×` và median latency khoảng `2.22×`.

Kết quả ủng hộ mạnh giả thuyết rằng effort `none` là một bottleneck quan trọng của contract này. Tuy vậy, coverage tổng `42.74%` vẫn chưa đạt mốc tham khảo `45%`, và kết quả mới dựa trên sáu pilot scenes nên cần cohort xác nhận độc lập trước khi dùng làm cấu hình khoa học chính.

### 16.3. Controlled Nano-medium → Mini-medium model ablation

Cell thứ tư hoàn thiện ma trận Nano/Mini × none/medium trên cùng 108 inputs. Nano-medium dùng cùng prompt/schema/validators, effort `medium`, cap 8.192 và không gửi `temperature`; do đó phép so sánh chính chỉ thay model snapshot.

| Model/effort | Pair validity | False no-evidence | Automatic coverage | Auto correct | Cost |
|---|---:|---:|---:|---:|---:|
| Nano none | 47.58% | 202 | 19.66% | 23/23 | $0.046985 |
| Mini none | 61.68% | 220 | 31.62% | 37/37 | $0.169420 |
| Nano medium | **91.17%** | **35** | **28.21%** | **33/33** | **$0.118280** |
| Mini medium | **95.01%** | **20** | **42.74%** | **50/50** | **$0.425466** |

Nano-medium automatic coverage theo story: full `17/39 = 43.59%`, partial `16/39 = 41.03%`, ambiguous `0%`. Nếu cộng nhóm review-required Medium agreement, Nano đạt `45/117 = 38.46%`, đúng `45/45`; chênh lệch với Mini auto+review (`50/117 = 42.74%`) nhỏ hơn nhiều so với chênh lệch automatic-only.

Nano-medium dùng `56,530` reasoning tokens, gần Mini-medium `56,291`, nhưng chỉ tốn `$0.11828010` so với `$0.42546600`—khoảng `27.8%` chi phí. Ngược lại, median latency của Nano cao hơn (`5.212s` so với `3.643s`). Pair validity Nano thấp hơn Mini `3.85` điểm phần trăm và nằm trong margin noninferiority 5 điểm; automatic coverage thấp hơn `14.53` điểm nên không đạt coverage noninferiority.

Kết luận diagnostic: medium reasoning giúp cả hai model rất mạnh; Nano-medium là lựa chọn tiết kiệm nếu chấp nhận human review, còn Mini-medium rõ ràng tốt hơn cho automatic publication coverage. Đây vẫn chưa phải independent validation.

## 17. Artifact index

| Nội dung | Artifact chính |
|---|---|
| Probability prompt v1/v2 | `prompts/p1_semantic_preferences_v1.md`, `prompts/p1_semantic_preferences_v2.md` |
| T21 development | `configs/t21_v2_p1_development.yaml`, `reports/t21_v2_p1_development.md` |
| A0 Edge-Selective | `configs/t21_v3d_validation.yaml`, `reports/t21_v3d_validation.md` |
| Empirical reliability v1 | `prompts/p1_semantic_empirical_reliability_v1.md`, `schemas/semantic_whole_graph_response_v1.schema.json` |
| Stable A/B v2 | `prompts/p1_semantic_empirical_reliability_v2.md`, `schemas/semantic_whole_graph_response_v2.schema.json` |
| Cause/effect v3 | `prompts/p1_semantic_empirical_reliability_v3.md`, `schemas/semantic_whole_graph_response_v3.schema.json` |
| Pair-level v4 | `schemas/semantic_whole_graph_response_v4.schema.json`, `reports/p1_v3_pair_level_v4_rescore_957.md` |
| A1/B/C protocol | `configs/p1_v3_single_vs_bootstrap_comparison.yaml`, `reports/p1_v3_single_vs_bootstrap_protocol.md` |
| S0-exact | `reports/p1_v3_story_only_exact_review.md` |
| S1 CPDAG | `reports/p1_v3_story_only_vs_cpdag_v2_review.md` |
| S2a compact context | `reports/p1_v3_compact_pair_context_review.md` |
| S2b batch-3 | `reports/p1_v3_story_only_batch3_review.md` |
| Sentence-ID hiện tại | `configs/p1_v3_sentence_id_union_diagnostic.yaml`, `reports/p1_v3_sentence_id_union_diagnostic.md` |
| Sentence-ID Nano→Mini ablation | `configs/p1_v3_sentence_id_union_mini_diagnostic.yaml`, `reports/p1_v3_sentence_id_union_mini_diagnostic.md` |
| Sentence-ID Mini none→medium | `configs/p1_v3_sentence_id_union_mini_medium_v2_diagnostic.yaml`, `reports/p1_v3_sentence_id_union_mini_medium_v2_diagnostic.md` |
| Sentence-ID Nano/Mini × none/medium | `configs/p1_v3_sentence_id_union_nano_medium_diagnostic.yaml`, `reports/p1_v3_sentence_id_union_nano_medium_diagnostic.md` |

### 17.1. Checkpoint ma trận pilot

Toàn bộ ma trận `Nano/Mini × none/medium` đã được đóng băng thành một checkpoint duy nhất. Bốn cells dùng cùng 108 inputs, 702 pair records và 117 six-vote groups. Checkpoint pin prompt, sentence-ID schema, hai validator, aggregation rules, raw caches, mọi token/latency/cost và hai incident đã xảy ra.

- `mini_medium` được khóa là `primary_semantic_candidate`.
- `nano_medium` được khóa là `cost_sensitive_comparator`.
- Tổng bốn cells: 432 logical calls, 293.952 input tokens, 216.397 output tokens, 112.821 reasoning tokens và `$0.7601517` accounted cost.
- Sáu pilot scenes từ đây chỉ là development diagnostic; không được chỉnh prompt/schema/validator dựa trên chúng nữa.

Artifact chính: `data/manifests/p1_v3_semantic_matrix_pilot_checkpoint.json`.

### 17.2. Independent-confirmation protocol

Một cohort hoàn toàn mới gồm 20 synthetic SCM identities đã được khóa: `P1IC000–P1IC019` / `scene_130000–scene_130019`, master seed `53001`. Protocol lưu exact component seeds và 60 public story texts (`full`, `partial`, `ambiguous`), nhưng chỉ lưu hash commitment của SCM/Oracle truth; Oracle edges không xuất hiện trong versioned artifacts.

Mini-medium là phương pháp chính; Nano-medium chỉ là comparator chi phí nếu quyết định sử dụng comparator được khóa trước live call đầu tiên. Prompt, schema, validators và six-vote rules giữ nguyên. Primary gates gồm pair validity ≥90%, automatic point precision ≥90%, one-sided 95% Wilson lower bound ≥90%, ít nhất 20 answered groups, automatic coverage ≥20%, không automatic direction ở ambiguous và không truncation. Scene là đơn vị độc lập; edge/story trong cùng scene được coi là clustered.

Protocol hiện chưa materialize observations, chưa chạy Single-BOSS/Bootstrap-BOSS, chưa gọi API và chưa mở Oracle scoring. Bước hợp lệ tiếp theo chỉ là statistical-parent preflight freeze cho chính cohort này.

### 17.3. Independent-confirmation statistical-parent preflight

Preflight đã materialize đúng 20 bảng N=2.000 và chạy đúng `20` Single-BOSS + `4.000` Bootstrap-BOSS fits. Từ 15 threshold combinations/scene, `200/300` stability-filtered parents là completed PDAG hợp lệ; `100/300` fail-closed và không được sửa tự động.

Pair pool được tạo mà không dùng Oracle: union của Single-BOSS undirected edges và undirected edges từ mọi Bootstrap candidate hợp lệ. Kết quả có `119` scene-edge groups, tạo đúng `360` frozen whole-scene inputs cho mỗi model (`20 × 3 story variants × 6 prompts`) và 12 smoke inputs. Mini-medium vẫn là primary; Nano-medium chưa được bật.

Checkpoint chưa đo accuracy/precision, chưa chọn statistical threshold và chưa gọi API. Dự báo planning-only cho Mini-medium là khoảng `$1.4182`; mọi live call cần authorization riêng.

### 17.4. Semantic live-authorization checkpoint

Runner, exact 12-call smoke panel, model snapshot, reasoning effort, prompt/schema/validators, cache/retry policy và rate card đã được hash-pin. Smoke được đăng ký tối đa 12 logical calls/16 attempts, dự báo `$0.047274` và có internal stop `$0.10`; full 360-call run không được phép tự động nối tiếp.

Checkpoint hiện `DENY_PENDING_FRESH_SPEND_AND_LIMIT_ATTESTATION`: thông tin project spend/limit gần nhất đã quá 24 giờ. Đây là fail-closed budget guard, không phải failure của scientific inputs. Chưa có API call, token hoặc chi phí mới.

## 18. Thiết kế successor gọn — quyết định đã thống nhất, chờ prospective power amendment

Phần này ghi lại quyết định kế nhiệm sau khi Mini-medium independent confirmation đạt `153/153` direction đúng với coverage `153/357 = 42,86%`. Đây là **design note cho protocol amendment kế tiếp**, không sửa hoặc diễn giải lại các artifact `40/400/400` đã hash-pin và chưa cấp quyền sinh scene, chạy BOSS/Bootstrap-BOSS hay gọi API.

### 18.1. Statistical threshold family

Giảm Bootstrap-BOSS grid từ 15 xuống 6 candidates:

```yaml
adjacency_stability: [0.60, 0.80, 0.95]
direction_stability: [0.80, 0.90]
candidate_count: 6
```

`direction_stability=0.95` được loại vì trên independent-confirmation preflight nó tạo graph giống `0.90` ở mọi scene mà cả hai candidate cùng hợp lệ. Ba mức adjacency còn lại đại diện cho permissive, balanced và conservative statistical parents.

### 18.2. Hai certification policies chính

Primary certification chỉ gồm:

```yaml
full_automatic: VERY_HIGH + HIGH
partial_automatic: VERY_HIGH + HIGH
```

Lý do: hệ thống thực tế tự động công bố cả `VERY_HIGH` và `HIGH`, nên risk estimand phải đánh giá toàn bộ automatic policy. Bốn subgroup `Full/Partial × Very High/High` vẫn bắt buộc báo riêng `correct`, `error`, `precision`, `coverage` và confidence interval. Nhóm `HIGH` phải có guardrail chống systematic failure; ngưỡng số cụ thể sẽ được đăng ký trong prospective power amendment, không được chọn sau khi xem cohort mới.

### 18.3. Sequential scene design

Thiết kế dự kiến để power simulation đánh giá:

```yaml
method_development:
  scenes: 30

semantic_calibration:
  looks: [120, 160, 200, 240]
  maximum: 240

threshold_validation:
  looks: [160, 200, 240, 280]
  maximum: 280
```

Mỗi lần nhìn kết quả phải dùng `anytime-valid bounded-loss confidence sequence`, với scene là independent unit; edge trong cùng scene không được coi là độc lập. Tổng failure probability vẫn là `0.05`, dự kiến chia `0.025` cho calibration và `0.025` cho validation. Calibration kiểm định đồng thời hai policy; validation kiểm định đồng thời sáu threshold candidates.

Quy tắc dừng:

- `success`: mọi precision/coverage/validity gate liên quan đã đạt bằng confidence sequence;
- `futility`: ngay cả khi toàn bộ scene còn lại đến maximum đều hoàn hảo, gate cuối cùng vẫn không thể đạt;
- `continue`: chưa đủ bằng chứng cho success hoặc futility.

Không dùng CI 95% thông thường lặp lại tại từng look. Không thêm look sau khi đã xem dữ liệu. Không dùng conditional-power futility cần giả định bổ sung; primary futility là deterministic best-case impossibility.

### 18.4. Ambiguous abstention diagnostic

Ambiguous không còn là certification group cho direction. Nó là diagnostic kiểm tra hệ thống có biết giới hạn bằng chứng hay không:

```yaml
ambiguous:
  role: abstention_diagnostic
  calibration_scenes: 80
  validation_scenes: 80
  subset: deterministic_stratified
  primary_failure_unit: scene
  scene_failure: any_new_semantic_selected_or_closure_propagated_direction
  gate: one_sided_95_upper_scene_failure_bound <= 0.05
```

Compelled direction đã tồn tại trong statistical parent không tính là semantic failure. Pair-level publication rate vẫn được báo phụ. Các subset này nằm trong calibration/validation cohorts tương ứng, không phải 160 SCM bổ sung.

### 18.5. A1 và non-edge diagnostics

- B và C chạy trên toàn cohort vì B–C là primary comparison.
- A1 là secondary semantic-contract ablation: chạy 30 development scenes và một deterministic validation subset dự kiến 120 scenes; không tham gia threshold selection.
- Non-edge hallucination diagnostic dùng deterministic stratified subset dự kiến 80 calibration và 80 validation scenes.
- Có thể dùng chung scene IDs giữa ambiguous và non-edge diagnostic trong cùng phase để đơn giản hóa sampling; calibration và validation tuyệt đối không giao nhau.

### 18.6. Trạng thái và bước bắt buộc kế tiếp

Các số `30/240/280`, diagnostic subsets và six-candidate family hiện là thiết kế đã đồng thuận nhưng **chưa phải sample-size proof**. Bước kế tiếp phải chạy lại prospective power simulation hoàn toàn offline để:

1. cài đặt simultaneous anytime-valid confidence sequences cho 2 calibration policies và 6 validation candidates;
2. đăng ký numeric `HIGH` subgroup guardrail;
3. kiểm tra các looks/maxima dự kiến có đủ power và đủ contributing scenes hay không;
4. ước tính expected-stop và worst-case scene/call counts;
5. chỉ khi audit đạt mới tạo protocol amendment mới và exact successor identity plan.

Cho tới lúc đó, protocol `40/400/400` cũ vẫn là artifact frozen gần nhất và mọi live execution tiếp tục bị khóa.

### 18.7. Kết quả prospective sequential-power amendment

Checkpoint `P1_V3_SUCCESSOR_SEQUENTIAL_POWER_AND_COHORT_AMENDMENT` đã triển khai mixture e-process confidence sequences ở cấp scene và chạy `20.000` Monte Carlo repetitions cho power/stopping cùng `50.000` repetitions cho familywise-null checks.

Thiết kế compact ban đầu không đủ power dưới các design alternatives đã đăng ký:

- calibration maximum `240`: joint power `16,39%`;
- validation maximum `280`: good-candidate power `32,90%`.

Gate precision/coverage không bị hạ. Mức nhỏ nhất trong extension grid đạt target power `80%` là:

```yaml
method_development: 30
semantic_calibration:
  looks: [120, 160, 200, 240, 280, 320, 360, 400, 440]
  maximum: 440
threshold_validation:
  looks: [160, 200, 240, 280, 320, 360, 400, 440, 480]
  maximum: 480
```

Tại maxima mới, calibration joint power là `82,78%` và validation good-candidate power là `86,55%`. Monte Carlo familywise false-certification estimates là `0,854%` cho hai calibration policies và `0,760%` cho sáu validation candidates, đều thấp hơn ngân sách lý thuyết `2,5%` mỗi phase.

High guardrail được khóa ở error ceiling `10%`, ít nhất `60` contributing scenes; e-process cần tối thiểu `46` zero-error scenes để có thể vượt gate. Nếu không đủ evidence, `HIGH` trở thành review-only; nếu có systematic failure, pipeline dừng trước validation. Ambiguous gate cần tối thiểu `101` zero-failure scenes, nên subset được tăng từ 80 lên mốc batch `120` scenes/phase thay vì hạ upper failure bound `5%`.

Sequential design vẫn giảm expected work nếu hiệu quả giống independent confirmation:

- expected calibration stop: `221,4` scenes;
- expected validation stop: `160,2` scenes;
- expected total envelope, gồm 30 development scenes: khoảng `411` scenes;
- expected planning resources: `82.200` Bootstrap-BOSS fits, `7.969` semantic calls, khoảng `$30,50` theo observed Mini-medium mean cost.

Worst case là `950` scenes, `190.000` Bootstrap-BOSS fits, `14.430` semantic calls và khoảng `$55,23`. Đây là upper envelope, không phải lệnh materialize. Kết quả là `PASS_WITH_REVISED_MAXIMA`; protocol re-freeze được phép, nhưng exact identity plan mới chưa được tạo và mọi live work vẫn khóa.

### 18.8. Sequential successor protocol re-freeze

Checkpoint `P1_V3_MINI_MEDIUM_SUCCESSOR_PROTOCOL_REFREEZE_WITH_SEQUENTIAL_MAXIMA` đã chuyển kết quả power amendment thành luật thực thi chính thức cho future successor work:

- development cố định tối đa `30` scenes;
- calibration looks `120/160/200/240/280/320/360/400/440`;
- validation looks `160/200/240/280/320/360/400/440/480`;
- Bootstrap-BOSS grid gồm 6 candidates: adjacency `0,60/0,80/0,95` × direction `0,80/0,90`;
- hai certification policies là `Full automatic` và `Partial automatic`;
- precision floor `95%`, coverage floor `20%`, graph validity `100%`, familywise failure budget `5%`;
- High cần ít nhất `60` contributing scenes và precision floor `90%`;
- Ambiguous dùng `120` scenes/phase, non-edge dùng `80` scenes/phase, A1 dùng 30 development + 120 validation-subset scenes.

Success chỉ được xét ở registered looks bằng mixture e-process. Futility chỉ được tuyên bố khi best-case của toàn bộ scene còn lại cũng không thể vượt gate ở maximum. Nếu High thiếu evidence, nó trở thành review-only nhưng successor study dừng trước validation để amend protocol; không âm thầm đổi policy. Nếu không có threshold candidate an toàn, nghiên cứu dừng trước existing final holdout.

Protocol có trạng thái `FROZEN_OFFLINE_SEQUENTIAL_PROTOCOL`. Nó chưa tạo replacement identity plan, chưa sinh scene/data, chưa chạy statistical method, chưa gọi API và chưa mở Oracle/holdout. Bước kế tiếp duy nhất được phép là `P1_V3_SUCCESSOR_SEQUENTIAL_EXACT_IDENTITY_PLAN_FREEZE` hoàn toàn offline.

### 18.9. Successor sequential exact identity plan

Checkpoint kế nhiệm đã khóa trước toàn bộ `950` identities: 30 development, 440 calibration và 480 validation. Calibration được chia thành initial 120 rồi tám increments 40; validation initial 160 rồi tám increments 40. Mỗi record chứa exact scene ID, deterministic component seeds, planned strata, batch, first look và later-look membership.

Diagnostic identities cũng không còn được chọn theo kết quả: Ambiguous dùng 120 scene/phase; non-edge dùng 80 scene/phase và nằm trong Ambiguous; A1 dùng cả 30 development scenes và 120 validation scenes đã khóa. Validation A1 và Ambiguous dùng cùng 120 IDs để tái sử dụng scene mà không làm lẫn vai trò metric. Identity plan chưa materialize bất kỳ SCM/data/story nào và không cấp quyền chạy BOSS/API hay xem Oracle/final holdout.

### 18.10. Successor generator và sequential-split conformance

Checkpoint dùng 24 identities giả, tách khỏi 950 study identities, để kiểm tra generator linear non-Gaussian, query/task solver và membership theo registered looks. Production/reference allocation khớp 12 dimension checks, batch allocator khớp 24 records, deterministic generation replay đạt 24/24 và task solvers khớp 120/120. Bộ 36 malformed fixtures kiểm tra namespace, marginals, registered looks, diagnostic containment và materialization flags đều fail closed.

950 study records chỉ được đọc để xác nhận role counts, 19 looks và diagnostic containment; không record nào được truyền vào generator. Do đó kết quả xác nhận code sẵn sàng về mặt hợp đồng, không phải kết quả khoa học hay quyền sinh cohort thật.

### 18.12. Successor method-development 30 preflight freeze

Checkpoint offline khóa đúng 30 development identities `P1V3SD000–P1V3SD029`, generator linear non-Gaussian, `N=2000`, 200 Bootstrap-BOSS repetitions/scene và 6 threshold candidates. GPT-5.4 Nano, prompt/schema/validators, cache/retry và output paths được hash-pin. A1 và Full/Partial là semantic inputs duy nhất; Ambiguous/non-edge development subset không có trong identity plan đã đóng băng. Envelope: 630 calls và 6.000 Bootstrap fits; không materialize SCM/data, không chạy BOSS/Bootstrap, không gọi API, không truy cập calibration/validation/holdout/Oracle.

### 18.11. Successor runtime/cost and budget preflight

Preflight dùng trực tiếp 360 Mini-medium calls đã đo: trung bình `660,78` input tokens, `740,43` output-including-reasoning tokens và `$0,0038275` mỗi call. Development 30 scenes cần 6.000 Bootstrap fits và 630 calls, point estimate `$2,41`; expected sequential stopping cần 411 scenes/82.200 fits/7.969 calls, khoảng `$30,50`; registered maxima cần 950 scenes/190.000 fits/14.430 calls, khoảng `$55,23`. Reserve 25% lần lượt đưa ba mốc lên `$3,01/$38,13/$69,04`.

Các số này là planning estimates, không phải hard cap hay authorization. Runtime API tối thiểu tại 15 RPM là `0,70/8,85/16,03` giờ và chưa gồm provider queue; pure-fit BOSS estimates chưa gồm JVM startup, scene generation, serialization và validation overhead. Vì vậy mỗi phase và registered look phải có fresh spend attestation, cost stop và execution checkpoint riêng.
