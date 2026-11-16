# Bàn giao semantic stress-test — bản nháp, chưa bắt đầu annotation chính thức

## Trạng thái

Có 120 scenarios × hai renderings = 240 văn bản nháp tiếng Anh. Đây là các tình
huống hư cấu có kiểm soát, không phải tài liệu khoa học thật. Có 36 scaffolds được
tái sử dụng; **chưa đủ đa dạng để coi là corpus evaluation cuối cùng**. Không được
dùng kết quả trên bản này để tuyên bố vượt template, và chưa gọi model.

## Phân công, theo thứ tự

1. Chỉ định người biên soạn/rewrite corpus và người QA. Họ không làm hai annotators
   độc lập cho chính văn bản mình viết. Người quản lý giữ manifest thiết kế riêng.
2. Dùng nháp làm yêu cầu tình huống, không làm câu mẫu bắt buộc. Viết lại đa dạng
   thực sự về cấu trúc, ngữ cảnh, độ dài, đại từ, distractors và evidence nhiều câu.
   Không chỉ thay tên hoặc động từ; không giả vờ là trích dẫn từ nguồn thật.
3. QA ý nghĩa từng rendering, cặp A/B và offset; không tự sửa label cho hợp ý đồ.
   Các tên có nghĩa có thể gợi chiều; chính ảnh hưởng đó được đo, không dùng làm gold.
4. Freeze corpus v2 bằng artifact mới: text, nguồn/author, alias mapping, sentence
   segmentation, character spans, version và SHA-256. Không sửa đè bản v1 này.
5. Chỉ sau đó xuất form annotation FINAL. Hai file DRAFT hiện tại chỉ để review
   công cụ và workflow, **không phải form final để bắt đầu gán nhãn**.
6. Hai annotators độc lập đọc từng rendering, không xem thiết kế, source code,
   authoring inventory, intended direction, câu trả lời người kia hay model outputs.
   Không gửi cả repo cho annotator; chỉ gửi public tasks và hướng dẫn gán nhãn.
7. Đo agreement trước adjudication; người thứ ba xử lý bất đồng khi cần. Giữ cả hai
   exports ban đầu và resolution rationale. Không dùng LLM quyết định gold.

## Cách ghi nhãn

Xem schema và protocol ở `schemas/p1_v4_semantic_stress_annotation.schema.json`
và `reports/paper/p1_v4_semantic_stress_annotation_protocol.md`.
Điền direction, directness, epistemic status, evidence sentence IDs, spans và lý do.
Không gán chiều từ kiến thức ngoài văn bản. Evidence spans dùng offset 0-based,
end-exclusive trên trường `text`, KHÔNG trên chuỗi thêm `[S001]` của CSV.
Giữ `input_id`, `text_sha256` nguyên vẹn. Trường `blind_attestation` chỉ điền true
khi đã thực sự tuân thủ blinding. Không coi design stratum là đáp án.

## Ví dụ tập huấn riêng — không thuộc 120 evaluation scenarios

- TRAIN01: “The switch sends a control signal straight to the indicator.”
  Pair switch/indicator: A_TO_B, DIRECT, ASSERTED; trích đúng câu.
- TRAIN02: “The switch and indicator readings move together; the report gives
  no causal conclusion.” Pair switch/indicator: NO_SUPPORTED_DIRECT_DIRECTION,
  ASSOCIATION_ONLY. Không tự suy ra causal edge.
- TRAIN03: “One account says the switch directly drives the indicator; an equally
  credible account says the indicator directly drives the switch.”
  CONFLICT, MIXED_OR_CONFLICTING, CONFLICTING.
- TRAIN04: “The switch might drive the indicator, but this has not been tested.”
  NO_SUPPORTED_DIRECT_DIRECTION, NOT_ESTABLISHED, HYPOTHETICAL.

Nhóm nên tập huấn và làm rõ hướng dẫn bằng ví dụ development riêng trước khi
freeze corpus final; không tune extractor trên nhãn của 120 cases evaluation.

## Còn thiếu trước API

Corpus final, hai bộ human annotations và adjudication, exact general-rule/small
extractor và Tier-2 verifier, prompt/schema cho văn bản đa dạng, conformance,
budget/preflight và authorization mới. Các implementation baseline này chưa được
chọn hoặc huấn luyện trong bước bàn giao. Statistical-only/end-to-end cần dữ liệu
quan sát và parent graphs phù hợp riêng; kit văn bản không tự cung cấp chúng.
