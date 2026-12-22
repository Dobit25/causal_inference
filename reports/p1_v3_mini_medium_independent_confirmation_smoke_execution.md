# Mini-medium independent-confirmation smoke execution

Engineering smoke: **PASS_ENGINEERING_SMOKE**.

- Calls/attempts: 12/12; retry 0; provider error 0.
- Structured parse: 12/12; fully valid responses: 11/12.
- Pair validity: 62/63 = 98.41%; production/reference agreement 63/63.
- Invalid detail: {'INVALID_EVIDENCE_ID': 1, 'VALID': 62}.
- Tokens: input 7,740; output including reasoning 7,078; reasoning 4,649; visible estimate 2,429.
- Latency median/p95: 4.428s / 6.684s.
- Accounted cost: `$0.037656` below internal stop `$0.10`.

Một response có một pair `INVALID_EVIDENCE_ID`; pair đó phải abstain, không được sửa hoặc retry. Đây không phải Oracle accuracy test.

Không có automatic continuation. Bước kế tiếp là review/GO-NO-GO riêng cho 348 calls còn lại.
