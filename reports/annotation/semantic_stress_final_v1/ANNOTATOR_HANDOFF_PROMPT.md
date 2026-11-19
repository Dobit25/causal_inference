# Prompt bàn giao — gửi riêng cho từng annotator

Điều phối viên thay [VAI_TRÒ], [MÃ_CỦA_BẠN], [TÊN_FILE] và [HẠN_NỘP] trước khi gửi.
Không gửi file của người còn lại hoặc tài liệu thiết kế/biên soạn kèm prompt này.

---

Chào bạn, bạn được phân công làm **[VAI_TRÒ]**, mã người gán nhãn **[MÃ_CỦA_BẠN]**.

Bạn nhận file **[TÊN_FILE]** gồm 240 đoạn văn tiếng Anh. Mỗi dòng có một cặp A/B
cần đánh giá. Hãy hoàn thành độc lập cả 240 dòng, không chia bài với người khác.
Hạn bàn giao: **[HẠN_NỘP]**. Nếu chưa thống nhất thời hạn, báo lại điều phối viên.

## Việc bạn cần làm

Chỉ dựa vào những gì đoạn văn thực sự nói để xác định có bằng chứng cho một
**chiều tác động nhân quả trực tiếp** giữa A và B hay không. Không dùng kiến thức
ngoài văn bản để đoán, không suy hướng từ tên biến hoặc thứ tự A/B. Đây là các
đoạn mô tả tình huống có kiểm soát, không yêu cầu xác minh quy luật ngoài đời.

Không trao đổi đáp án với người gán nhãn còn lại, không xem nhãn của họ hoặc
model predictions. **Không dùng ChatGPT/LLM/AI để đọc hiểu hay chọn đáp án.**
Có thể dùng công cụ cơ học để lưu CSV, kiểm tra JSON và lấy offsets của trích dẫn.

Trước khi làm bài chính thức, đề nghị điều phối viên tập huấn bằng ví dụ riêng,
không phải các dòng trong file này. Khi bắt đầu annotation chính thức, không
thay đổi quy tắc chấm hoặc thảo luận đáp án các dòng đang chấm với người kia.

## Những cột không sửa

Giữ nguyên `input_id`, `text_sha256`, `pair_A`, `pair_B` và `numbered_text`.
Không sửa nội dung câu, dấu câu hay tên biến trong đề. Mỗi input phải giữ đúng
một dòng dữ liệu; phần mềm có thể hiển thị một cell thành nhiều dòng.

## Những cột phải điền

- `annotator_id`: dùng đúng [MÃ_CỦA_BẠN] ở mọi dòng.
- `direction`: chọn đúng một nhãn:
  - `A_TO_B`: văn bản xác lập A trực tiếp tác động B.
  - `B_TO_A`: văn bản xác lập B trực tiếp tác động A.
  - `NO_SUPPORTED_DIRECT_DIRECTION`: văn bản chưa đủ hỗ trợ direct direction;
    có thể chỉ nói association, indirect, giả thuyết, phủ định hoặc thiếu evidence.
    Nhãn này KHÔNG khẳng định chắc chắn rằng quan hệ ngoài đời không tồn tại.
  - `CONFLICT`: evidence trong chính văn bản xung đột và không được giải quyết.
  - `UNRESOLVED_ANNOTATION`: bạn chưa thể quyết định cách hiểu hợp lệ và cần phân xử.
- `directness`: một trong `DIRECT`, `INDIRECT`, `ASSOCIATION_ONLY`,
  `NOT_ESTABLISHED`, `MIXED_OR_CONFLICTING`.
- `epistemic_status`: một trong `ASSERTED`, `NEGATED`, `HYPOTHETICAL`,
  `UNCERTAIN`, `CONFLICTING`, `ABSENT`.
- `evidence_sentence_ids`: JSON array mã câu, ví dụ `["S001", "S003"]`.
- `evidence_spans`: JSON array gồm vị trí và nguyên văn evidence; xem dưới đây.
- `rationale`: giải thích ngắn quyết định, không để trống.
- `blind_attestation`: điền `true` khi bạn thực sự tuân thủ các quy tắc độc lập.
  Nếu có vi phạm blinding, báo điều phối viên; không xác nhận sai sự thật.

Với `A_TO_B`/`B_TO_A`, cần `DIRECT`, `ASSERTED` và evidence cụ thể. Không biến
correlation, thứ tự thời gian hoặc đường A→C→B thành direct edge A→B. Một câu
phủ nhận A→B không tự khẳng định B→A. Hai chiều chỉ là conflict nếu văn bản thực
sự trình bày các claims không tương thích, chứ không chỉ vì có thể có feedback.
Đọc cả độ tin cậy/ưu tiên nguồn nếu văn bản cung cấp; không tự chọn nguồn ưu tiên.

## Cách ghi evidence

Chọn sentence IDs có trong đúng đoạn văn. Dùng ít câu nhất nhưng phải đủ hỗ trợ,
không bỏ câu cần thiết để giải đại từ hoặc nối evidence. Không có giới hạn ba IDs
đối với human annotation.

Mỗi span phải là một đoạn nguyên văn nằm trong một câu đã cite. Ví dụ tập huấn
riêng, nếu plain text chỉ có câu `The switch directly activates the lamp.`:

```json
[{"start":0,"end":39,"quote":"The switch directly activates the lamp."}]
```

`start` tính từ 0, `end` không bao gồm ký tự tại vị trí kết thúc. Tính trên
`text` gốc trong `public_tasks_FINAL.jsonl`, KHÔNG trên chuỗi có thêm `[S001]`.
Dùng Unicode code points, không dùng UTF-8 bytes hay UTF-16 indices. Nhờ điều
phối viên hỗ trợ công cụ chọn span nếu cần, không tự đoán offsets.

Nếu cite nhiều câu, có thể ghi nhiều span. Với phủ định/gián tiếp, hãy cite các
câu giúp nhận biết điều đó. Nếu evidence thực sự vắng mặt, điền `[]` cho cả hai
cột evidence và giải thích trong rationale. Ô trống không tương đương `[]`.

## Khi gặp vấn đề và cách nộp

Nếu nghi văn bản lỗi, cặp A/B sai hoặc có nhiều cách hiểu, ghi rõ vào rationale
và báo điều phối viên. Không tự sửa đề hoặc sao nhãn giữa hai đoạn giống nhau.
Đọc và đánh giá từng input riêng theo thứ tự đã giao.

Lưu CSV UTF-8, giữ nguyên header. Kiểm tra dấu nháy JSON không bị phần mềm đổi
thành dấu nháy cong, không sort/copy-paste một cột riêng khiến dữ liệu lệch hàng.
Gửi lại file đã hoàn thành **chỉ cho điều phối viên**, kèm mã của bạn và xác nhận
đã dùng đúng bản corpus FINAL. Không gửi đáp án cho annotator còn lại.

Nếu cần sửa sau khi nộp, gửi một bản mới kèm lý do; điều phối viên giữ nguyên bản
đầu tiên. Các bất đồng sẽ được người thứ ba phân xử sau khi cả hai đã nộp bài.

Cảm ơn bạn.
