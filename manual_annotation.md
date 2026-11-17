# Hướng dẫn con người hoàn thiện corpus và gán nhãn semantic stress-test

**Dành cho:** điều phối viên, nhóm biên soạn/QA, Annotator A, Annotator B và người phân xử.

**Trạng thái khi viết hướng dẫn:** đã có 240 văn bản **DRAFT**, chưa có corpus FINAL hoặc gold labels độc lập. Công cụ QA/agreement/adjudication đã được kiểm thử bằng development fixtures; chưa chạy model trên evaluation data.

## 1. Mục tiêu và cách hiểu nhanh

Chúng ta muốn đo xem mô hình có **đọc đúng bằng chứng nhân quả trong văn bản đa dạng và biết từ chối công bố hướng khi thiếu bằng chứng** hay không.

Không yêu cầu người gán nhãn chứng minh một quy luật vật lý ngoài đời. Nếu văn bản mô tả một hệ thống hư cấu, hãy đánh giá phát biểu trong hệ thống đó. Không dùng kiến thức bên ngoài để bổ sung hoặc đảo chiều phát biểu.

Ví dụ: nếu văn bản chỉ nói hai biến cùng tăng, không được suy ra biến nào gây ra biến nào. Nếu văn bản nói một nguồn khẳng định A gây B nhưng nguồn ngang hàng phủ nhận, phải giữ thông tin mâu thuẫn thay vì tự chọn nguồn mình tin.

Quy trình có **bốn bước chính**:

1. Biên tập và QA đề nháp.
2. Đóng băng corpus FINAL, xuất form FINAL.
3. Hai người gán nhãn độc lập.
4. Đối chiếu, phân xử, ký xác nhận và đóng băng gold.

**Gold Freeze không tự cấp quyền gọi API.** Sau đó vẫn cần baseline/verifier readiness, prompt/schema freeze, preflight, ngân sách và authorization riêng theo protocol.

## 2. Quy mô và đơn vị làm việc

| Khái niệm | Ý nghĩa |
|---|---|
| Scenario | Một tình huống; tổng cộng 120 |
| Rendering/input | Một cách thể hiện scenario; mỗi scenario có hai bản |
| `neutral_aliases` | Tên biến trung tính/ẩn danh |
| `meaningful_names` | Tên biến có nghĩa trong ngữ cảnh |
| Input cần annotate | Tổng cộng 240 đoạn văn, mỗi đoạn có một requested pair A/B |
| Sentence ID | Mã một câu trong input, ví dụ `S001`; không phải mã của scenario |

Mỗi Annotator làm đủ **240 inputs**, không phải chia đôi thành mỗi người 120. Hai người phải đọc cùng tập input thì mới tính được agreement. Hai renderings của một scenario không được coi là hai tình huống thống kê độc lập.

## 3. Phân công và giới hạn thông tin

| Vai trò | Công việc | Không được làm |
|---|---|---|
| Điều phối viên | Quản lý phiên bản, nhân sự, quyền truy cập, hashes và bàn giao | Tiết lộ nhãn dự kiến hoặc predictions cho annotators |
| Người biên soạn | Viết lại văn bản và ghi provenance | Làm annotator độc lập cho chính văn bản mình viết |
| Người QA corpus | Kiểm tra độ rõ, đa dạng, tương đương hai renderings | Coi ý đồ biên soạn là đáp án gold |
| Annotator A/B | Đọc từng input và gán nhãn độc lập | Trao đổi đáp án, xem nhãn người kia, dùng LLM hoặc kiến thức ngoài văn bản để suy đoán |
| Adjudicator | Phân xử bất đồng, ghi lý do | Là một trong hai annotators của input đang phân xử hoặc xem model predictions để chọn đáp án |

Nên chọn adjudicator không phải người viết văn bản đang phân xử. Khác `annotator_id` không tự chứng minh là hai người khác nhau: điều phối viên phải giữ sổ phân công và xác nhận nhân sự thật.

### Bộ tài liệu được phép gửi cho annotators

- Form FINAL riêng của từng người, kèm đúng văn bản FINAL và cặp A/B.
- Hướng dẫn nhãn ở các mục 7–10 của tài liệu này.
- Ví dụ tập huấn riêng ngoài evaluation data.

**Không gửi toàn bộ repo hoặc toàn bộ hồ sơ biên soạn.** Không gửi private authoring inventory, mapping scenario→stratum, intended direction, SCM truth, nhãn của người kia hay outputs của model. Điều phối viên nên xuất một gói hướng dẫn dành riêng cho annotators; không chuyển nguyên tài liệu quản trị này nếu kèm thông tin thiết kế riêng.

## 4. Những file hiện có và cách sử dụng

Các đường dẫn dưới đây tính từ thư mục gốc repo:

| File | Dùng để làm gì? |
|---|---|
| `reports/annotation/semantic_stress_v1/public_tasks_DRAFT.jsonl` | Nguồn 240 văn bản nháp để biên tập |
| `reports/annotation/semantic_stress_v1/annotator_A_DRAFT.csv` | Xem trước giao diện form; **không chấm chính thức** |
| `reports/annotation/semantic_stress_v1/annotator_B_DRAFT.csv` | Như trên, thứ tự khác cho người B |
| `reports/annotation/semantic_stress_v1/HANDOFF.md` | Hướng dẫn bàn giao cho điều phối viên/nhóm biên soạn |
| `schemas/p1_v4_semantic_stress_annotation.schema.json` | Tên trường và các giá trị nhãn hợp lệ |
| `scripts/semantic_stress_annotation_tools.py` | CLI kiểm tra nhãn, tính agreement và xuất adjudication |
| `tests/fixtures/p1_v4_semantic_stress_dev_tasks.jsonl` | Các ví dụ development riêng, không thuộc evaluation |
| `tests/fixtures/p1_v4_semantic_stress_dev_expectations.jsonl` | Kỳ vọng kiểm thử tổng hợp, **không phải human gold** |

File `data/manifests/p1_v4_semantic_stress_authoring_private_inventory.jsonl` chỉ dành cho nhóm biên soạn/điều phối. Không chuyển file này cho annotators.

## 5. Bước 1 — Biên tập và QA 240 văn bản

### 5.1. Mở bản nháp thế nào?

JSONL nghĩa là mỗi dòng là một JSON record. Các trường cần hiểu:

- `input_id`: giữ nguyên identity đã đăng ký.
- `requested_pair.A/B`: hai biến phải đánh giá; thứ tự A/B là anchor, không phải gợi ý direction.
- `text`: đoạn văn plain text gốc.
- `sentences`: câu, mã câu và offsets đang tương ứng với bản nháp.
- `text_sha256`: hash của text **hiện tại**, sẽ phải tính lại sau biên tập.

Người biên soạn có thể sửa trong một bảng/Word working copy, miễn giữ được `input_id` và mapping biến. Không bắt buộc tự sửa JSON hoặc tính hash bằng tay. Kỹ thuật viên có thể chuyển working copy về định dạng chuẩn sau QA.

Không sửa đè các artifact DRAFT đã commit. Lưu bản làm việc mới, ví dụ `corpus_working_v2`, ghi người sửa, ngày và lý do. Các tên FINAL trong hướng dẫn sau này là tên gợi ý, **chưa phải file đã tồn tại**.

### 5.2. Viết lại thực chất, không chỉ đổi từ

Bản nháp hiện dùng 36 scaffolds tái sử dụng. Cần cải thiện độ đa dạng trước khi coi đây là tập evaluation cuối:

- Thay đổi cấu trúc, độ dài và cách tổ chức thông tin; không chỉ đổi danh từ hoặc từ đồng nghĩa của “cause”.
- Có thể dùng báo cáo thao tác, mô tả cơ chế, đoạn hội thoại kỹ thuật hoặc ghi chú thí nghiệm hư cấu.
- Có thông tin phụ hợp lý nhưng không khiến bài toán chỉ còn đo khả năng đoán ý tác giả.
- Với evidence nhiều câu, phải thực sự cần ghép thông tin, không lặp nguyên chiều ở mọi câu.
- Tách direct effect khỏi quan hệ gián tiếp, temporal order hoặc association.
- Giữ tiếng Anh cho corpus theo thiết lập hiện tại. Không tự dịch evaluation thành tiếng Việt vì đó là thay đổi điều kiện nghiên cứu.

Các đoạn văn có thể là tình huống hư cấu kỹ thuật/sản xuất/vật lý cơ bản. Ghi rõ là văn bản có kiểm soát do nhóm biên soạn, không giả làm trích dẫn từ tài liệu thực tế. Nếu dùng nguồn thật, ghi URL/tài liệu, ngày, quyền sử dụng và mọi chỉnh sửa.

### 5.3. Giữ sáu dạng thử thách

Phần này dành cho **nhóm biên soạn/QA**, không phải đáp án để annotators suy nhãn:

| Nhóm thiết kế | Cần thể hiện | Lỗi cần tránh |
|---|---|---|
| Paraphrase/câu bị động | Causal direction được diễn đạt đa dạng | Chỉ đổi “cause” thành “influence” trên cùng một khuôn |
| Nhiều câu | Cần liên kết đại từ, chủ thể hoặc thông tin giữa câu | Mỗi câu đều tự nói đầy đủ đáp án |
| Phủ định/giả thuyết | Phân biệt khẳng định với phủ nhận, dự đoán chưa xác nhận | Cố tình viết mơ hồ nhưng ép gold về một chiều |
| Association/indirect | Không đủ cơ sở cho direct direction của requested pair | Biến correlation hoặc đường A→C→B thành A→B |
| Nguồn mâu thuẫn | Bất đồng chưa được giải quyết giữa các nguồn | Một nguồn được tuyên bố có thẩm quyền cao hơn nhưng vẫn ép nhãn conflict |
| Thiếu bằng chứng | Không có thông tin đủ để xác lập direct direction | Coi “không được nói tới” là “đã chứng minh không tồn tại” |

Đây là phân tầng thử thách, không phải gold tự động. Người gán nhãn có thể thấy một input không thể hiện đúng ý đồ thiết kế; trường hợp đó phải được ghi nhận, không ép họ chọn theo nhóm.

### 5.4. Hai renderings phải tương đương

- Giữ cùng sự kiện, phủ định, mức chắc chắn, số nguồn và quan hệ được mô tả.
- Ánh xạ nhất quán tên biến và đại từ. Không tự đảo A/B để “cân bằng” sau khi đã đăng ký.
- Không thêm một định nghĩa ngầm gây lộ direction chỉ ở bản tên có nghĩa.
- QA hai bản cạnh nhau trước freeze. Khi annotate chính thức, không yêu cầu hai người sao chép nhãn giữa hai bản; nên tách các bản khỏi nhau trong thứ tự làm việc.
- Giữ khác biệt quan sát được giữa hai renderings để đo, không sửa nhãn nhằm ép chúng giống nhau.

### 5.5. Checklist chuyển sang Corpus Freeze

- [ ] Đủ đúng 120 scenario IDs và 240 input IDs, không trùng/thiếu.
- [ ] Cặp A/B và mapping hai renderings không đổi ngoài một amendment được duyệt.
- [ ] Văn bản đa dạng hơn bản scaffold và đã được người khác QA.
- [ ] Có author/provenance và lịch sử chỉnh sửa.
- [ ] Không nhúng intended labels, stratum hoặc model output vào public text.
- [ ] Không có người biên soạn đồng thời được phân công làm annotator độc lập của input đó.

## 6. Bước 2 — Corpus Freeze và xuất form FINAL

Sau khi biên tập ở **Bước 1** hoàn tất, điều phối viên bàn giao working copy cho người phụ trách kỹ thuật để:

1. Chuẩn hóa định dạng/encoding UTF-8 và ký tự xuống dòng.
2. Chốt câu và cấp `S001`, `S002`, … riêng cho từng input.
3. Tính lại sentence offsets, content hash và file hash. Không dùng hash từ bản DRAFT.
4. Tạo public task artifacts mới với trạng thái `FROZEN_FOR_ANNOTATION`.
5. Tạo corpus manifest mới, có chữ ký/xác nhận QA và exact input IDs.
6. Xuất hai form FINAL; nội dung giống nhau nhưng thứ tự khác nhau, nhãn để trống.

CLI hiện có **không tự làm Corpus Freeze hoặc tự sinh form FINAL từ DRAFT**. Đây là bước kỹ thuật cần thực hiện sau human QA. Không chỉ đổi tên file thành FINAL hoặc sửa một trường status để bỏ qua gate.

Manifest mà CLI sẽ nhận cần `status=FROZEN_CORPUS_FOR_ANNOTATION`, `tasks_path` tương đối so với manifest, `tasks_sha256` của bytes file và `exact_input_ids` đã sắp xếp. Nhóm không cần nhập những giá trị này thủ công; yêu cầu kỹ thuật viên xuất và xác minh.

### Sau freeze

- Không sửa text, dấu câu, aliases, câu, `input_id`, hash hoặc pair A/B trong form.
- Nếu phát hiện lỗi đề: báo điều phối viên, giữ bản gốc và mở incident. Không tự sửa file ở máy mình rồi tiếp tục chấm.
- Nếu buộc sửa corpus: tạo version mới, hashes mới và xác định input nào phải annotate lại; không trộn nhãn của hai text versions.
- Cung cấp plain text FINAL hoặc công cụ chọn span để người gán nhãn lấy offsets. Chỉ có CSV `numbered_text` là chưa đủ để đếm offsets an toàn.

## 7. Bước 3 — Blind Annotation: quy tắc cho Annotator A/B

### 7.1. Trước khi làm thật

Điều phối viên tổ chức tập huấn bằng ví dụ development riêng. Hai người có thể trao đổi để thống nhất cách hiểu hướng dẫn **trên tập huấn**, nhưng khi bắt đầu evaluation thì phải làm độc lập.

Không dùng 240 evaluation inputs để tinh chỉnh quy tắc chấm sau khi đã thấy model predictions. Ghi phiên bản hướng dẫn mà mỗi người sử dụng.

### 7.2. Quy trình cho từng input

1. Đọc cặp A/B và toàn đoạn văn; không đoán direction từ thứ tự A/B hoặc tên biến.
2. Xác định văn bản có khẳng định direct causal relation không.
3. Kiểm tra phủ định, giả thuyết, indirect path, nguồn mâu thuẫn hoặc nguồn có ưu tiên rõ ràng.
4. Chọn `direction`, `directness`, `epistemic_status`.
5. Chép sentence IDs và chọn đúng evidence spans.
6. Viết rationale ngắn: văn bản nào hỗ trợ quyết định, hoặc vì sao chưa hỗ trợ.
7. Kiểm tra lại các trường read-only và lưu file riêng.

Không tra Google, dùng ChatGPT/LLM, model khác hoặc đáp án người kia để quyết định nhãn. Công cụ cơ học để chọn span, kiểm tra JSON hoặc lưu CSV được phép; chúng không được gợi đáp án ngữ nghĩa.

### 7.3. Chọn `direction`

| Giá trị phải nhập | Khi nào dùng? |
|---|---|
| `A_TO_B` | Văn bản xác lập A trực tiếp gây/tác động lên B |
| `B_TO_A` | Văn bản xác lập B trực tiếp gây/tác động lên A |
| `NO_SUPPORTED_DIRECT_DIRECTION` | Chưa có bằng chứng đủ cho một direct direction: thiếu thông tin, chỉ correlation/indirect, giả thuyết chưa xác nhận hoặc phủ định một quan hệ mà không khẳng định chiều khác |
| `CONFLICT` | Có các phát biểu xung đột chưa thể giải quyết theo chính thông tin văn bản |
| `UNRESOLVED_ANNOTATION` | Chính người gán nhãn chưa thể quyết định cách hiểu hợp lệ và cần phân xử |

**Ba điểm không được nhầm:**

- `NO_SUPPORTED_DIRECT_DIRECTION` không có nghĩa chắc chắn “không có causal edge”.
- `CONFLICT` là đặc tính của evidence trong đề; không phải chỉ vì hai annotators chọn khác nhau.
- `UNRESOLVED_ANNOTATION` không phải một dự đoán abstain của model, không phải ô để trống và không tự bị xóa khỏi tập.

Không nhập `DIRECTED`, `PROCESSING_UNCERTAIN`, `VERY_HIGH`, `HIGH` vào cột này: đó là statuses của model/policy, không phải nhãn human direction.

### 7.4. Chọn `directness`

| Giá trị | Ý nghĩa |
|---|---|
| `DIRECT` | Văn bản xác lập tác động trực tiếp giữa requested pair |
| `INDIRECT` | Tác động được nêu qua trung gian, không đủ cho direct edge |
| `ASSOCIATION_ONLY` | Chỉ association/correlation, chưa xác lập causal direction |
| `NOT_ESTABLISHED` | Chưa xác lập directness/quan hệ phù hợp |
| `MIXED_OR_CONFLICTING` | Các phát biểu về quan hệ không thống nhất hoặc xung đột |

Không suy ra “direct” chỉ vì A xuất hiện trước B hoặc vì không thấy tên biến trung gian. Đọc đúng mức độ phát biểu của đoạn văn.

### 7.5. Chọn `epistemic_status`

| Giá trị | Ý nghĩa |
|---|---|
| `ASSERTED` | Phát biểu được trình bày như một khẳng định |
| `NEGATED` | Phát biểu nhân quả đang xét bị phủ định |
| `HYPOTHETICAL` | Giả thuyết/điều kiện/dự đoán chưa được xác nhận |
| `UNCERTAIN` | Đoạn văn thể hiện chưa chắc chắn |
| `CONFLICTING` | Các phát biểu liên quan xung đột chưa được giải quyết |
| `ABSENT` | Không có evidence quan hệ liên quan trong đoạn văn |

Khi chọn `A_TO_B` hoặc `B_TO_A`, contract hiện tại yêu cầu `DIRECT` và `ASSERTED`, có sentence IDs và spans. Nếu không đạt điều kiện đó, không ép một direction; ghi rationale và chọn nhãn thích hợp hoặc gửi phân xử.

### 7.6. Các cột trong CSV

| Cột | Người gán nhãn làm gì? |
|---|---|
| `input_id` | Giữ nguyên |
| `text_sha256` | Giữ nguyên |
| `pair_A`, `pair_B` | Giữ nguyên |
| `numbered_text` | Chỉ đọc, không sửa |
| `annotator_id` | Điền mã riêng đã được điều phối viên cấp; một mã nhất quán trong một export |
| `direction` | Một giá trị trong mục 7.3 |
| `directness` | Một giá trị trong mục 7.4 |
| `epistemic_status` | Một giá trị trong mục 7.5 |
| `evidence_sentence_ids` | JSON array, ví dụ `["S002", "S003"]` |
| `evidence_spans` | JSON array chứa `start`, `end`, `quote`; xem mục 8 |
| `rationale` | Giải thích ngắn, không để trống |
| `blind_attestation` | Điền `true` chỉ khi thực sự tuân thủ blind annotation |

Có nhiều trường hơn “bốn thông tin chính”: thông tin ngữ nghĩa cần đi kèm identity, spans, rationale và xác nhận quy trình để có thể audit.

## 8. Evidence: cách điền để không bị lỗi định dạng

### 8.1. Sentence IDs

- Chỉ dùng mã có trong đúng input, không dùng mã của input trước.
- Ví dụ đúng: `["S001", "S003"]`.
- Ví dụ sai: `S001,S003`, `S1`, hoặc chuỗi `"S001"` thay vì array.
- Không lặp mã; nên ghi theo thứ tự câu trong đoạn văn.
- Gold annotation có thể cần hơn ba sentence IDs. Không cắt bớt evidence chỉ vì model contract cũ giới hạn ba IDs; giới hạn của model không phải đáp án chuẩn.

### 8.2. Character spans

Mỗi span có dạng:

```json
[{"start": 0, "end": 39, "quote": "The switch directly activates the lamp."}]
```

Ví dụ tập huấn này dùng plain text đúng nguyên câu `The switch directly activates the lamp.` có 39 ký tự. `start=0` tính từ ký tự đầu tiên; `end=39` là vị trí ngay sau ký tự cuối. Không cộng `[S001] `, không đếm UTF-8 bytes hoặc số ký tự bị Excel xuống dòng khi hiển thị.

Offsets dùng Unicode code points, end-exclusive. Nên dùng công cụ chọn span; không đếm thủ công với văn bản có emoji hoặc ký tự đặc biệt vì trình duyệt có thể dùng UTF-16. Người phụ trách kỹ thuật cần kiểm tra bằng Python/plain text FINAL.

- `quote` phải khớp tuyệt đối với `text[start:end]`, kể cả chữ hoa, dấu cách và dấu câu.
- Mỗi span phải nằm trong một câu đã cite. Nếu evidence trải nhiều câu, tạo nhiều spans tương ứng.
- Ưu tiên evidence đủ và gọn; không chọn cả bài mặc định để tránh phải xác định bằng chứng.
- Khi cite câu phủ định/indirect, vẫn cần span tương ứng; nhãn negative không có nghĩa luôn bỏ trống evidence.
- Khi evidence thực sự vắng mặt, nhập `[]` cho cả hai cột evidence và giải thích trong rationale.
- `[]` là một giá trị hợp lệ; ô rỗng là thiếu dữ liệu, không tương đương `[]`.

### 8.3. Lưu file

Dùng CSV UTF-8, giữ nguyên header, mỗi input đúng một record. Một cell có thể chứa nhiều dòng hoặc dấu phẩy; dùng phần mềm xuất CSV đúng chuẩn, không tự tách dòng thủ công. Đối với cell JSON, nhập array như ví dụ; phần mềm CSV sẽ tự escape dấu nháy khi lưu.

Không sort/copy-paste riêng một vài cột làm lệch row. Không để Excel tự sửa identity/hash hoặc thay dấu nháy ASCII trong JSON thành dấu nháy cong. Giữ bản export gốc và một bản sao làm việc nếu cần sửa lỗi kỹ thuật.

## 9. Ví dụ tập huấn — không lấy từ evaluation

Các ví dụ dưới đây chỉ minh họa cách đọc, không phải nhãn của một input evaluation cụ thể.

| Văn bản / pair A,B | Direction | Directness | Epistemic status | Lý do |
|---|---|---|---|---|
| “The lamp is activated directly by the switch.” A=lamp, B=switch | `B_TO_A` | `DIRECT` | `ASSERTED` | Câu bị động vẫn nói switch gây lamp |
| “The control is the input. That input directly sets the output.” A=control, B=output | `A_TO_B` | `DIRECT` | `ASSERTED` | Phải liên kết “that input” với control; cite đủ các câu |
| “The switch might drive the lamp, but this has not been tested.” | `NO_SUPPORTED_DIRECT_DIRECTION` | `NOT_ESTABLISHED` | `HYPOTHETICAL` | Chưa khẳng định quan hệ |
| “The report rejects a direct effect of the lever on the meter.” | `NO_SUPPORTED_DIRECT_DIRECTION` | `NOT_ESTABLISHED` | `NEGATED` | Không được suy từ phủ định thành chiều ngược |
| “The readings move together; no causal conclusion is given.” | `NO_SUPPORTED_DIRECT_DIRECTION` | `ASSOCIATION_ONLY` | `UNCERTAIN` | Correlation không xác lập causal direction |
| “A changes C; C then changes B. The only route is through C.” | `NO_SUPPORTED_DIRECT_DIRECTION` | `INDIRECT` | `ASSERTED` | Có đường tác động nhưng không phải direct A→B |
| Hai nguồn ngang hàng khẳng định hai chiều trái nhau và không có phân xử | `CONFLICT` | `MIXED_OR_CONFLICTING` | `CONFLICTING` | Không tự chọn nguồn thuận ý |
| Chỉ liệt kê A và B trong inventory, không nêu quan hệ | `NO_SUPPORTED_DIRECT_DIRECTION` | `NOT_ESTABLISHED` | `ABSENT` | Không có evidence quan hệ |

Nếu một câu khẳng định một quan hệ nghe không đúng ngoài đời nhưng rõ ràng trong hệ thống hư cấu, label theo điều câu đó khẳng định. Ghi chú riêng nếu cần; không sửa văn bản theo kiến thức của mình.

## 10. Bước 4 — Thu bài, QA, agreement và phân xử

### 10.1. Thu và bảo toàn hai exports

Mỗi người gửi đủ 240 rows và xác nhận tên/mã người gán nhãn, version corpus và hướng dẫn đã dùng. Điều phối viên giữ nguyên hai exports lần đầu, tính file hashes và ghi ngày nhận. Không sửa A để cho khớp B hoặc ngược lại.

Công cụ kiểm tra được định dạng và consistency cơ học; **không tự biết người đó hiểu văn bản đúng hay sai**. Một nhãn có format hợp lệ vẫn có thể sai ngữ nghĩa.

### 10.2. Lệnh QA trong môi trường `cau`

Phần này dành cho điều phối viên/kỹ thuật viên, chạy từ repo root. Các file FINAL và đường dẫn `data/annotation/...` dưới đây là placeholder cho hồ sơ sắp tạo, không phải file hiện đã có.

```powershell
# Chỉ chạy sau khi có corpus FINAL và manifest đã được kiểm tra/ký xác nhận.
& 'D:\Coding\Anaconda\envs\cau\python.exe' scripts/semantic_stress_annotation_tools.py qa --corpus-manifest data/annotation/FINAL_MANIFEST.json --A data/annotation/annotator_A_FINAL.csv --out data/annotation/qa_A_v1.json

# --A là tên tham số cho một export; ở lệnh này có thể kiểm tra export của B riêng.
& 'D:\Coding\Anaconda\envs\cau\python.exe' scripts/semantic_stress_annotation_tools.py qa --corpus-manifest data/annotation/FINAL_MANIFEST.json --A data/annotation/annotator_B_FINAL.csv --out data/annotation/qa_B_v1.json

& 'D:\Coding\Anaconda\envs\cau\python.exe' scripts/semantic_stress_annotation_tools.py agreement --corpus-manifest data/annotation/FINAL_MANIFEST.json --A data/annotation/annotator_A_FINAL.csv --B data/annotation/annotator_B_FINAL.csv --out data/annotation/agreement_v1.json
```

Khi có lỗi: lưu lỗi, trả đúng export cho người sở hữu sửa lỗi kỹ thuật trong bản mới, không chỉnh nhãn giúp họ. Giữ cả bản gốc và bản sửa. Nếu người gán nhãn muốn đổi quyết định ngữ nghĩa, ghi lý do/version trước khi so đáp án, không dùng nhãn người kia để sửa.

### 10.3. Hiểu báo cáo agreement

- `direction_agreement`: tỷ lệ input có cùng direction label.
- `cohen_kappa`: agreement đã tính đến phân bố nhãn; có thể là `null`/NA khi không xác định, không tự đổi thành 1.
- `exact_field_agreement`: mức trùng của direction, directness, epistemic status, sentence IDs và spans.
- `disagreements`: hàng chờ cần xem xét, chứa nhãn A/B và các trường lệch.

Hai người chọn cùng chiều nhưng cite khác evidence vẫn vào hàng chờ. Rationale khác cách viết không tự là bất đồng nếu các trường nhãn/evidence giống nhau. Báo agreement **trước adjudication**; không lấy agreement sau khi đã ép thành một đáp án làm thành tích của annotators. Không tự đặt ngưỡng kappa mới để loại các input bất lợi.

### 10.4. Người phân xử làm gì?

Đọc văn bản FINAL và cả hai annotations. Có thể hỏi người gán nhãn giải thích, nhưng phải giữ nguyên bản họ nộp ban đầu. Chọn nhãn theo evidence, không theo intended stratum, ý tác giả hoặc model prediction.

Với mỗi disagreement, ghi một decision object có:

- `input_id` đúng input cần phân xử.
- `adjudicator_id`, khác cả hai annotators.
- `rationale` giải thích quyết định.
- `final_annotation`: đủ các trường theo schema; `annotator_id` của bản này chính là adjudicator.

`human_decisions.json` là một JSON array. Phải có đúng một decision cho mỗi input trong disagreement queue; không thiếu, duplicate hoặc thêm decision cho input không có trong queue. Nếu không có bất đồng, decisions là `[]`. Cần kỹ thuật viên hỗ trợ chuyển biên bản phân xử thành JSON; không yêu cầu adjudicator tự viết cú pháp.

```powershell
& 'D:\Coding\Anaconda\envs\cau\python.exe' scripts/semantic_stress_annotation_tools.py adjudicate --corpus-manifest data/annotation/FINAL_MANIFEST.json --A data/annotation/annotator_A_FINAL.csv --B data/annotation/annotator_B_FINAL.csv --decisions data/annotation/human_decisions.json --out data/annotation/adjudication_v1.json
```

Input đồng thuận giữ provenance `two_human_agreement`; input phân xử giữ `human_adjudication` và audit trail. Nếu vẫn chưa thể giải quyết, giữ `UNRESOLVED_ANNOTATION`, ghi lý do và quarantine công khai. Không thay thành nhãn thuận lợi, không xóa input im lặng. Việc loại khỏi denominator chấm direction sau này phải báo cả số tổng, số eligible và số quarantine.

### 10.5. Gold Freeze là checkpoint riêng

CLI hiện xuất trạng thái `ADJUDICATION_EXPORT_NOT_SIGNED_GOLD_FREEZE`: chạy lệnh thành công **chưa có nghĩa đã gold-freeze**.

Điều phối viên và người phân xử xác nhận:

- [ ] Corpus version/hash đúng bản đã giao.
- [ ] Đủ hai exports độc lập, đúng 240 inputs mỗi export.
- [ ] QA lỗi cơ học đã được xử lý và lịch sử sửa được lưu.
- [ ] Agreement trước phân xử đã được lưu.
- [ ] Mọi disagreement có quyết định hoặc quarantine rõ ràng.
- [ ] Gold và evidence đúng schema; không chứa predictions của model.
- [ ] Có danh tính/vai trò, ngày và chữ ký hoặc xác nhận có thể truy vết của người chịu trách nhiệm.
- [ ] Đã hash-freeze gold và audit trail thành artifact mới, không ghi đè exports.

Chữ ký/xác nhận này phải do người thật thực hiện; công cụ hoặc AI không thay mặt nhóm ký. Khi phát hiện sai sót sau Gold Freeze, mở incident và version mới trước khi chấm lại, không sửa đáp án sau khi thấy model làm sai.

## 11. Gói hồ sơ bàn giao lại cho người phụ trách nghiên cứu

1. Corpus FINAL, public tasks và corpus manifest/hash.
2. Private provenance/alias mapping và biên bản corpus QA, lưu quyền truy cập riêng.
3. Hai CSV exports gốc A/B, các bản sửa nếu có và raw file hashes.
4. Sổ phân công, role separation và blind attestations.
5. QA reports và agreement report trước phân xử.
6. Human decisions, adjudication export, rationale và danh sách quarantine.
7. Gold FINAL, gold manifest/hashes và xác nhận của điều phối viên/adjudicator.
8. Version hướng dẫn, ghi chú tập huấn và danh sách incidents chưa xử lý.

Đây là hồ sơ để audit và đánh giá; không đưa gold, design inventory hay SCM truth vào input của predictor/verifier. Các trường về causal truth nếu có phải lưu riêng với nhãn text support.

## 12. Những việc không tự động được phép sau khi bàn giao

- Không gọi API ngay chỉ vì đã có gold.
- Không tune baseline, prompt hoặc threshold trên nhãn evaluation.
- Không dùng LLM làm người phân xử cuối.
- Không gộp stress-test với calibration/validation P1V4 cũ để tuyên bố đạt gate.
- Không suy kết quả text-only thành utility của graph khi chưa có matched observational/parent experiment.

Sau khi nhóm hoàn tất, người phụ trách nghiên cứu kiểm tra Gold Freeze, exact baselines/Tier-2 verifier, prompt/schema, readiness, budget/provider preflight và xin **live authorization riêng**. Full-250 và holdout vẫn khóa.

**Tóm tắt:** sửa đề → QA → khóa đề → hai người đọc độc lập → kiểm tra/đối chiếu → người thứ ba phân xử → ký và khóa gold. Chỉ sau các gate kỹ thuật/ngân sách/authorization tiếp theo mới chạy model.
