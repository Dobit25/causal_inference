# Noisy Causal: đề tài từ đầu đến cuối

Cập nhật 30/09/2026.

> **Tài liệu này dành cho ai.** Cho người chưa biết gì về đề tài, kể cả chưa học suy luận nhân quả. Đọc từ trên xuống là hiểu: đề tài hỏi gì và vì sao (Phần I), làm thế nào (Phần II), tìm ra gì và tin được đến đâu (Phần III). Phần IV dành cho người muốn tự chạy lại. Mọi con số ở đây do script sinh ra từ các file kết quả trong `results/`, và đều qua cổng kiểm số.
>
> **Các tài liệu khác:** `paper/paper.tex` (bài tiếng Anh), `RESEARCH_PROPOSAL.md` (đề cương), `CLADDER_DATA_ERRORS.md` (năm lỗi của CLadder), `plan.md` (việc còn lại).

**Mục lục**

- Phần I. Đề tài nói về gì: 1. Tóm tắt trong một phút; 2. Khái niệm nền; 3. Vì sao đáng làm; 4. Câu hỏi nghiên cứu
- Phần II. Làm thế nào: 5. Dữ liệu; 6. Thiết kế thí nghiệm; 7. Model và cách chấm; 8. Đo và kiểm thế nào
- Phần III. Tìm ra gì: 9. Hành trình của đề tài; 10. Kiểm đáp án CLadder; 11. Ngữ nghĩa: tên biến mang gì; 12. Cấu trúc: model dùng đồ thị thế nào; 13. Cấu trúc có thay được ngữ nghĩa không; 14. Đo đồ thị sai; 15. Các model khác; 16. Trả lời câu hỏi chính; 17. Những gì đã rút lại; 18. Tin được đến đâu; 19. Giới hạn; 20. Đóng góp và ý nghĩa; 21. Việc tiếp theo
- Phần IV. Chạy lại: 22 tới 27
- Phụ lục: A. Bảng thuật ngữ; B. Câu hỏi thường gặp

---

# Phần I. Đề tài nói về gì

## 1. Tóm tắt trong một phút

Người ta ngày càng dùng mô hình ngôn ngữ lớn (như ChatGPT) để trả lời câu hỏi kiểu "cái này có gây ra cái kia không". Khi một model trả lời đúng câu "hút thuốc có làm tăng khả năng ung thư không?", có hai khả năng: nó **suy luận** trên cấu trúc nhân quả của câu hỏi, hoặc nó chỉ **nhớ lại** rằng hai chữ *hút thuốc* và *ung thư* hay đi cùng nhau. Điểm số không phân biệt được hai khả năng này.

Đề tài hỏi: **khi trả lời câu hỏi nhân quả, model dựa vào nghĩa của tên biến, hay vào cấu trúc nhân quả; và nó dùng cấu trúc đến mức nào?**

Cách làm: lấy câu hỏi từ hai bộ đề chuẩn (CLadder và CaLM), rồi trên **cùng một câu hỏi** đổi từng thứ một, bằng hai công cụ:

- **Đổi tên biến** (giữ tên thật, thay bằng ký hiệu, tráo tên) để đo model dựa vào ngữ nghĩa bao nhiêu.
- **Cấp kèm một đồ thị nhân quả** (đúng, không có, hoặc có cạnh bị đảo chiều) để đo model dùng cấu trúc thế nào. Nếu model thật sự suy luận trên cấu trúc, đồ thị đúng phải bù được khi tên mất nghĩa, và đồ thị sai phải đổi câu trả lời theo đúng công thức mà nó quy định.

So độ chính xác giữa các phiên bản của cùng một câu. Tìm ý trên dữ liệu thăm dò trước, rồi kiểm lại trên câu hỏi mới với phép kiểm được **đăng ký trước** (viết ra và công bố trước khi có dữ liệu).

**Trả lời ngắn: model dựa vào cả hai, nhưng không theo cách một người suy luận nhân quả làm.**

1. **Tên thật giúp nhiều**: khoảng 11 tới 13 điểm độ chính xác so với ký hiệu trơn, ở cả ba họ model.
2. **Nhưng không nhờ độ hợp lý của tác động** (thăm dò): phần lợi không nhỏ đi ở các câu mà chính CLadder cố ý đặt tên cho tác động khó tin (câu anticommonsense), tên thật cũng không đẩy câu trả lời về "không" ở đó, và trên CaLM tên thật khiến model thấy một tác động không hề có (mục 11.2, 11.3). **Và không nhờ nhớ đề** (đăng ký trước): kể cùng câu hỏi bằng câu chuyện mới, phần lợi giữ nguyên ở cả ba họ model; nó nằm ở tên biến can thiệp và biến kết quả (mục 11.4).
3. **Model có dùng cấu trúc**: nó đi theo chiều mũi tên được cấp, và dựa vào đồ thị chứ không chỉ vì được dặn dùng nó.
4. **Nó làm theo đồ thị ở chỗ đồ thị tự quyết định đáp án**: tác hại của đồ thị sai nằm gần trọn ở kiểu sai làm mất mọi đường từ nguyên nhân tới kết quả; một đồ thị như thế ngụ ý "không có tác động" mà không cần tính gì, và model nhận nó làm tiền đề. Đã xác nhận trên câu hỏi mới. Model có dùng đồ thị để chọn công thức tính hay không thì bộ đề CLadder không kiểm được (mục 12.5).
5. **Cấu trúc không thay được ngữ nghĩa**: đồ thị đúng giúp rất nhiều khi chính nó là đáp án, nhưng gần như không giúp ở câu nhân quả nhiều bước khi tên quen, và không bù được khi tên bị ẩn danh. Đây là ý tưởng ban đầu của dự án, và nó **không đứng vững** khi kiểm lại.
6. Thêm: bộ đề CLadder có năm lỗi kiểm được; cách đo quen thuộc "càng nhiều cạnh sai càng hại" có một lỗi phương pháp; một model suy luận đời mới (`gpt-5.6-luna`) còn đi theo đồ thị sai mạnh hơn cả ba model GPT-4.1; còn một họ model mở (Llama 3.3 70B) chỉ lặp lại phần ngữ nghĩa: trên toàn mẫu nó gần như không phản ứng với đồ thị, và bị đồ thị sai hại chủ yếu ở kiểu sai cắt đường.

---

## 2. Khái niệm nền (đọc nếu chưa học suy luận nhân quả)

### 2.1 Tương quan không phải nhân quả

Mùa hè, số kem bán ra và số người đuối nước cùng tăng. Hai thứ **tương quan** với nhau, nhưng ăn kem không làm người ta chết đuối: cả hai cùng do **trời nóng** gây ra. Trời nóng ở đây là một **biến gây nhiễu** (confounder): nó tác động lên cả hai thứ, tạo ra một mối liên hệ giả giữa chúng.

Suy luận nhân quả là môn học cách tách tác động thật khỏi mối liên hệ giả như vậy.

### 2.2 Đồ thị nhân quả

Một **đồ thị nhân quả** gồm các **nút** (biến) và các **mũi tên** (cạnh có hướng). Mũi tên A → B nghĩa là "A tác động trực tiếp lên B". Đồ thị không được có vòng (không thể A → B → A), nên gọi là DAG (đồ thị có hướng không chu trình).

Ví dụ thật, lấy từ một câu hỏi của CLadder dùng suốt tài liệu này:

```
Giới tính → Điều trị
Giới tính → Hồi phục
Điều trị  → Hồi phục
```

Nghĩa là: giới tính ảnh hưởng tới việc có được điều trị không và tới khả năng hồi phục; điều trị ảnh hưởng tới hồi phục.

Vài từ cần biết:

| Từ | Nghĩa | Trong ví dụ |
|---|---|---|
| đường có hướng | một chuỗi mũi tên nối đuôi nhau | Điều trị → Hồi phục là một đường từ điều trị tới hồi phục |
| biến gây nhiễu | tác động lên cả nguyên nhân lẫn kết quả | Giới tính |
| biến trung gian | nằm giữa đường: A → M → B | không có trong ví dụ này |
| biến ẩn | có trong thế giới nhưng không đo được | CLadder ghi "X is unobserved" |
| biến can thiệp, biến kết quả | cái ta "bấm", cái ta xem thay đổi | Điều trị, Hồi phục |

### 2.3 Câu hỏi can thiệp và vì sao đồ thị quyết định cách tính

Câu hỏi "**điều trị có làm tăng khả năng hồi phục không?**" là câu hỏi **can thiệp**: nếu ta *buộc* một người được điều trị (thay vì để họ tự chọn), khả năng hồi phục có tăng không? Đại lượng này gọi là **ATE** (tác động nhân quả trung bình).

Không thể chỉ so tỉ lệ hồi phục giữa người được điều trị và người không, vì giới tính gây nhiễu: nếu nam vừa hay được điều trị hơn vừa dễ hồi phục hơn, phép so thô sẽ lẫn tác động của giới tính vào. Cách đúng là **so trong từng nhóm giới tính, rồi lấy trung bình theo tỉ lệ nhóm**. Đây là **điều chỉnh cửa sau** (backdoor adjustment). Với số liệu thật của câu hỏi:

| | không điều trị | có điều trị | chênh lệch |
|---|---|---|---|
| không phải nam (57%) | 4% hồi phục | 25% hồi phục | 21 điểm |
| nam (43%) | 76% hồi phục | 97% hồi phục | 21 điểm |

Trung bình theo tỉ lệ: 0,57 × 0,21 + 0,43 × 0,21 = 0,21 > 0. Đáp án: **Có**.

Điểm then chốt: **công thức cần tính (gọi là estimand) do đồ thị quyết định.** Đồ thị nói phải điều chỉnh theo giới tính; một đồ thị khác sẽ bảo điều chỉnh theo thứ khác, hoặc bảo rằng chẳng có tác động nào. Vì vậy cấp cho model một đồ thị sai có thể đổi cả công thức lẫn đáp án.

### 2.4 Ba bậc câu hỏi của Pearl

Judea Pearl chia câu hỏi nhân quả làm ba bậc:

1. **Liên kết**: "người điều trị có hay hồi phục không?" (chỉ cần quan sát).
2. **Can thiệp**: "nếu buộc điều trị thì sao?" (ATE thuộc bậc này).
3. **Phản thực tế**: "người này đã không được điều trị; nếu được thì sẽ ra sao?" (ETT, tác động trực tiếp NDE, tác động gián tiếp NIE, và câu phản thực tế tất định).

CLadder có câu hỏi ở cả ba bậc.

### 2.5 Mô hình nhân quả cấu trúc (SCM)

Một **SCM** là "cỗ máy" sinh ra thế giới: một đồ thị cộng với các bảng xác suất nói mỗi biến phụ thuộc vào cha của nó thế nào. Có SCM thì tính được đáp án đúng của mọi câu hỏi nhân quả. CLadder sinh câu hỏi từ SCM, nên về nguyên tắc đáp án của nó tính lại được; đề tài đã tính lại toàn bộ (mục 10).

### 2.6 Mô hình ngôn ngữ, prompt, nhiệt độ, model suy luận

- **Mô hình ngôn ngữ lớn (LLM)**: chương trình nhận một đoạn văn (prompt) và viết tiếp. Ở đây prompt là câu hỏi, và model phải kết thúc bằng dòng `ANSWER: yes` hoặc `ANSWER: no`.
- **Gọi qua API**: gửi prompt tới máy chủ của nhà cung cấp (OpenAI, OpenRouter) và trả tiền theo số chữ.
- **Nhiệt độ**: mức ngẫu nhiên khi model chọn chữ. Nhiệt độ 0 là "luôn chọn chữ khả dĩ nhất"; về lý thuyết hỏi lại sẽ ra y hệt, nhưng thực tế không hẳn (mục 18).
- **Model suy luận**: model "nghĩ" một đoạn dài (ẩn) trước khi trả lời, như DeepSeek-R1 hay `gpt-5.6-luna`.

### 2.7 Prior: kiến thức mà tên biến gợi ra

Hỏi "hút thuốc có làm tăng khả năng ung thư không?", model có thể trả lời đúng mà không cần suy luận gì, vì đã đọc hàng nghìn văn bản nói vậy. Kiến thức sẵn có ấy gọi là **prior**. Prior có thể **đúng** (hút thuốc gây ung thư), **sai** (nếu ta tráo tên để câu chuyện nói ngược), hoặc **vắng** (nếu tên biến là ký hiệu vô nghĩa).

Câu hỏi lớn của lĩnh vực: điểm cao của model đến từ việc suy luận trên cấu trúc, hay từ việc nhớ lại prior? Đề tài tách hai thứ ấy bằng cách đổi tên biến ngay trong câu.

### 2.8 Thống kê cần biết

- **Độ chính xác**: tỉ lệ câu trả lời đúng, tính bằng %.
- **Điểm phần trăm (pp)**: hiệu giữa hai độ chính xác. Từ 70% lên 75% là tăng 5 điểm phần trăm.
- **So ghép cặp**: vì mỗi câu hỏi được hỏi dưới nhiều điều kiện, ta so *cùng một câu* với chính nó (điều kiện A trừ điều kiện B, từng câu), rồi lấy trung bình. Cách này loại được độ khó riêng của từng câu, vì nó giống nhau ở hai vế. Lỗi nhãn thì không bị loại hẳn: một nhãn sai đảo dấu phần đóng góp của câu đó, nên chỉ kéo một hiệu cùng chiều về phía 0, không tự tạo ra được hiệu.
- **Bootstrap**: để biết một con số dao động bao nhiêu nếu lấy mẫu câu khác, máy bốc lại ngẫu nhiên các câu hỏi (có lặp) 4.000 lần và tính lại mỗi lần.
- **Khoảng tin cậy 95%**, viết [thấp ; cao]: khoảng mà con số thật nhiều khả năng nằm trong. Nếu khoảng không chứa 0, hiệu ứng "có ý nghĩa thống kê".
- **Giá trị p**: nếu thật ra không có hiệu ứng, thì khả năng thấy một kết quả lớn cỡ này là bao nhiêu. Nhỏ hơn 0,05 thường được coi là có ý nghĩa. Với 4.000 lần bốc, p nhỏ nhất đo được là 0,0005, nên p = 0,0005 nghĩa là "nhỏ hơn mức đo được", không phải đúng 0,0005.
- **Hiệu chỉnh nhiều phép kiểm (Holm, Benjamini-Hochberg)**: làm nhiều phép kiểm thì sớm muộn sẽ có cái "có ý nghĩa" do may. Hiệu chỉnh làm ngưỡng chặt hơn tương ứng.
- **Phép kiểm tương đương (TOST)**: để khẳng định "hai thứ *bằng nhau*" (chứ không chỉ "chưa thấy khác"), ta chọn trước một biên, ở đây ±5 điểm, và phải chứng minh hiệu nằm trọn trong biên đó.
- **Seed**: số khởi tạo cho phép bốc ngẫu nhiên. Đề tài chạy bootstrap với năm seed khác nhau; một kết luận đổi theo seed được ghi là "sát ngưỡng", kèm khoảng p.

### 2.9 Thăm dò, xác nhận, đăng ký trước

- **Thăm dò**: nhìn dữ liệu, thử nhiều cách chia, tìm ra ý. Rủi ro: khi thử đủ nhiều, sẽ luôn "tìm ra" gì đó do may.
- **Lời nguyền người thắng**: một hiệu ứng được chọn vì nó trông lớn trên một mẫu thường nhỏ đi trên mẫu mới, vì một phần độ lớn ban đầu là may.
- **Xác nhận**: kiểm lại ý đã tìm được trên **câu hỏi mới**, không dùng để tìm ra ý.
- **Đăng ký trước**: viết sẵn giả thuyết, phép kiểm và ngưỡng quyết định vào một file, commit và push lên GitHub **trước lượt gọi model đầu tiên**. Thời điểm trên GitHub chứng minh rằng quy tắc không được sửa sau khi thấy kết quả.
- **Phạm vi của hiệu chỉnh nhiều phép kiểm**: Holm kiểm soát sai số toàn họ trong từng đợt xác nhận đã đăng ký; Benjamini-Hochberg được dùng trong từng họ thăm dò đã định nghĩa. Hơn 200 phân tích thăm dò của toàn dự án không tạo thành một họ được hiệu chỉnh chung, nên chúng chỉ được dùng để tạo giả thuyết.

---

## 3. Vì sao đề tài này đáng làm

**Hai cách đọc cùng một điểm số.** Một model trả lời đúng câu "hút thuốc có làm tăng ung thư không" có thể (A) đang áp dụng quy tắc nhân quả lên cấu trúc được cho, hoặc (B) đang nhớ lại rằng hai chữ này hay đi với nhau. Hai cách đọc cho cùng độ chính xác nhưng hệ quả ngược nhau: cách A dùng được ở miền mới, cách B thì không.

**Một câu hỏi thực tế.** Trong các hệ thống dùng LLM cho phân tích nhân quả, người ta hay cấp kèm một đồ thị. Nếu đồ thị đúng có ích, nên cấp; nếu một cạnh sai làm model sai theo, cần biết cạnh nào nguy hiểm nhất. Và giá trị của đồ thị có thể tuỳ tên biến: tên đã mang đáp án thì đồ thị thừa; tên vô nghĩa thì đồ thị có thể là tất cả những gì model có.

**Các công trình gần nhất và chỗ còn trống:**

| Công trình | Làm gì | Đề tài này thêm gì |
|---|---|---|
| CLadder (Jin et al., 2023) | bộ đề sinh từ SCM, đáp án tính được | tách cấu trúc khỏi tên biến ngay trong từng câu; tính lại toàn bộ đáp án |
| CaLM (Chen et al., 2024) | bộ đánh giá nhân quả lớn | dùng câu ATE của nó làm bộ đề thứ hai |
| NoisyCausal (Xu và Fu, 2026) | xoá, thêm, đảo 1 tới 4 cạnh; đảo chiều hại nhất | phép đảo *nào* gây hại và vì sao; tỉ lệ phép làm hỏng thật sự đổi công thức ở mỗi mức |
| Caliper (Yu và Zhou, 2026) | thay tên biến bằng ký hiệu, không cấp đồ thị | đồ thị đúng hoặc sai, đan chéo với tên biến |
| Kasetty et al. (2024) | cấp đồ thị, đổi tên thật, tráo, ngẫu nhiên; nhìn chung tương đương | nhiều mức mất nghĩa của tên; cái giá của đồ thị sai |
| CausalGraph2LLM (Sheth et al., 2025) | đổi cách mã hoá đồ thị | làm hỏng có mức độ, giữ cách đặt tên cố định |
| SD-SCM (Bynum và Cho, 2025) | dùng LLM làm cơ chế cấu trúc để sinh phân phối quan sát, can thiệp và phản thực | đề tài này hỏi chiều ngược lại: LLM đọc một SCM được cung cấp như thế nào |
| Linear-LLM-SCM (Yamaoka et al., 2026) | yêu cầu LLM suy ra hệ số SCM tuyến tính khi DAG đã biết | cùng quan tâm độ nhạy với cấu trúc và ngữ nghĩa, nhưng ở miền liên tục |
| InterveneBench (Shi et al., 2026) | thiết kế nghiên cứu can thiệp trong bối cảnh xã hội thực, không có DAG cho sẵn | mở rộng sang thiết kế nghiên cứu đầu cuối thay vì can thiệp ghép cặp trong một câu hỏi |
| CausalVerify (Zhang et al., 2026) | chạy phân tích do LLM viết và kiểm tra có khôi phục đúng estimand không | bổ sung đánh giá bằng thực thi thay vì chỉ chấm câu trả lời bằng văn bản |

Chỗ còn trống: tách phần ngữ nghĩa khỏi phần cấu trúc **ngay trong cùng một câu hỏi**, bằng cách đan chéo tên biến với một đồ thị được cấp đúng, vắng hoặc sai; và biết model dùng cấu trúc đến đâu: kiểu sai nào của đồ thị gây hại, và vì sao.

---

## 4. Câu hỏi nghiên cứu

**Câu hỏi chính.** Khi trả lời câu hỏi nhân quả, model dựa vào nghĩa của tên biến hay vào cấu trúc nhân quả; và nó dùng cấu trúc đến mức nào?

"Hiểu" hay "suy nghĩ" thì không đo trực tiếp được, nên đề tài hỏi theo cách đo được: đổi tên biến thì độ chính xác đổi bao nhiêu (phần ngữ nghĩa); cấp đồ thị đúng, không cấp, hay cấp đồ thị sai thì câu trả lời đổi ra sao (phần cấu trúc).

Tách thành năm câu (số thứ tự giữ như các bản trước, vì các tài liệu khác tham chiếu theo chúng):

| | Câu hỏi, lời thường | Trả lời ngắn (mục) |
|---|---|---|
| RQ1, cấu trúc có thay được ngữ nghĩa không | Đồ thị đúng thêm được gì, và nó có bù được khi tên biến bị ẩn danh không? | Nhiều khi đồ thị là đáp án; gần như không gì ở câu nhiều bước với tên quen; không bù được (13) |
| RQ2, model dùng cấu trúc đến đâu | Model có đi theo đồ thị sai không, kiểu sai nào gây hại, và model dựa vào đồ thị hay chỉ nghe lời dặn? | Có đi theo, và dựa vào đồ thị; nhưng chỉ ở mức "có đường hay không", nên hại khi đồ thị cắt đường (12) |
| RQ3, ngữ nghĩa mang gì | Tên biến mang gì: một prior đúng, hay chỉ tư cách "từ thật"? | Không phải độ hợp lý của tác động: tên thật làm model sẵn sàng khẳng định có tác động hơn, dù tác động có hợp lý hay không (thăm dò); tên đặt sai chỗ không hại thêm so với từ không liên quan (11) |
| RQ4, đo đồ thị sai | "Đảo k cạnh" có đo đúng tác hại không? | Không hẳn: nó trộn mức độ với thành phần mẫu (14) |
| RQ5, tổng quát | Kết quả có đứng ở model khác, model suy luận, bộ đề khác không? | Phần lớn có; model suy luận còn đi theo đồ thị mạnh hơn (15) |

Trước tất cả: **đáp án của bộ đề có đúng không?** (mục 10). Câu trả lời gộp cho câu hỏi chính ở mục 16.

**Phạm vi của chữ "sai".** Ở mọi phần đăng ký trước, "đồ thị sai" là đồ thị bị **đảo chiều** một tới ba cạnh. Đồ thị thiếu cạnh, thêm cạnh giả, hay xáo ngẫu nhiên mới chỉ có ở phần thăm dò.

---

# Phần II. Làm thế nào

## 5. Dữ liệu

### 5.1 CLadder: bộ đề chính

CLadder v1.5 (Jin et al., 2023) có hơn 10.000 câu hỏi có/không (file chính `full_v1.5_default.csv` có 10.112 dòng), sinh từ 7.064 SCM thuộc **mười họ đồ thị**: `chain`, `fork`, `collision`, `confounding`, `mediation`, `diamond`, `diamondcut`, `frontdoor`, `IV`, `arrowhead`. Mỗi họ là một hình dạng đồ thị 3 tới 4 nút; ví dụ ở mục 2 thuộc họ `confounding`.

Mỗi câu gồm: một câu chuyện có tên biến, một danh sách xác suất, và một câu hỏi. Câu ví dụ (id 3529, câu chuyện `simpson_drug`), bản gốc tiếng Anh, rút gọn:

> *Imagine a self-contained, hypothetical world ... Gender has a direct effect on treatment and recovery. Treatment has a direct effect on recovery. For patients who are not male and not receiving treatment, the probability of recovery is 4%. ... The overall probability of male gender is 43%. Will receives treatment increase the chance of recovery?*

Đáp án đúng: **yes**. CLadder còn kèm một trường `reasoning` (lời giải mẫu) và nhãn đáp án.

**Ba nhóm câu hỏi, phản ứng khác hẳn nhau với đồ thị.** Vì vậy mọi kết quả được báo riêng trong từng nhóm:

| Nhóm | Loại câu | Tỉ lệ (mẫu `lex`) | Đồ thị làm gì |
|---|---|---|---|
| số học | `marginal`, `correlation` | 32,2% | không gì cả: số cần dùng đã có sẵn |
| nhận dạng | `backadj` ("phải điều chỉnh theo biến nào?") | 18,4% | đồ thị **chính là** đáp án |
| nhân quả | mọi loại còn lại: `ate`, `ett`, `nde`, `nie`, `det-counterfactual`, `collider_bias`, `exp_away` | 49,4% | dẫn đường cho một phép tính nhiều bước |

Các kết quả chính của đề tài nằm ở **nhóm nhân quả**, nơi đồ thị không phải đáp án mà là công cụ.

### 5.2 Các mẫu câu hỏi

| Mẫu | Để làm gì | Số câu | Câu nhân quả |
|---|---|---|---|
| `lex` | thăm dò đầu tiên | 174 | 86 |
| `n600` | mở rộng thăm dò | 580 | 292 |
| `price400` | bậc thang làm hỏng đồ thị | 399 | 199 |
| B5 | xác nhận, câu mới | 986 rút, chỉ gửi câu nhân quả | 484 |
| B6 | xác nhận cơ chế, câu mới | 335 câu `ate` và `ett` | 335 |

Mỗi mẫu được rút theo tầng (đủ mười họ, đủ ba bậc) với seed cố định. Mẫu xác nhận **loại mọi câu đã dùng trước đó**: B5 loại 1.121 id, B6 loại 2.107 id. Các câu mà chính CLadder đã viết bằng từ vô nghĩa bị bỏ, vì đề tài tự đổi tên.

### 5.3 CaLM: bộ đề thứ hai

Để biết kết quả có phải chỉ là đặc điểm của CLadder không, đề tài dùng 520 câu ATE của **CaLM** (Chen et al., 2024), chế độ ngôn ngữ tự nhiên, tiếng Anh, tên thật, từ 92 câu chuyện. Đồ thị của CaLM là đồ thị ngẫu nhiên 3 tới 5 nút, **không lấy từ CLadder**, nhưng câu chữ viết theo đúng khuôn của CLadder, nên cùng một code dựng được mọi điều kiện. CaLM không công bố đáp án cho bản đầy đủ; đề tài tự tính lại và khớp 100/100 đáp án mà CaLM có công bố.

---

## 6. Thiết kế thí nghiệm: hai trục trên cùng một câu hỏi

### 6.1 Ý chính

Mỗi câu hỏi được hỏi nhiều lần, **mỗi lần chỉ đổi đúng một thứ**: hoặc phần đồ thị, hoặc tên biến. Mọi thứ khác (câu chuyện, con số, đáp án đúng) giữ nguyên. Nhờ vậy mọi khác biệt về độ chính xác quy được cho đúng thứ vừa đổi.

### 6.2 Công cụ đo cấu trúc: đồ thị được cấp

| Điều kiện | Model thấy gì |
|---|---|
| `PROSE` | đề gốc, đồ thị nằm trong câu chuyện |
| `RAW` | bóc hết các câu mô tả đồ thị: **không có đồ thị** |
| `ORACLE` | `RAW` cộng một khối mô tả **đồ thị đúng** ở cuối đề |
| `DR_k1`, `DR_k2`, `DR_k3` | như `ORACLE` nhưng **đảo chiều 1, 2, 3 cạnh** (không bao giờ tạo vòng) |
| `RAW_CLEAN` | `RAW` bỏ thêm câu "X is unobserved", để kiểm chỗ rò cấu trúc |
| `NAMES_ONLY` | khối chỉ liệt kê tên biến, không mũi tên (đối chứng) |
| `SCRAMBLE` | một đồ thị ngẫu nhiên trên cùng tên, cùng số cạnh (đối chứng) |
| `ORACLE_NI`, `DR_NI` | như `ORACLE`, `DR` nhưng bỏ câu dặn "Use this causal structure when reasoning" (B6) |
| `ED`, `FE` | xoá cạnh, thêm cạnh giả (chỉ thăm dò) |

Với câu ví dụ, khối `ORACLE` được thêm vào cuối đề như sau:

```
The causal structure of this world is:
Gender has a direct effect on treatment and recovery. Treatment has a direct effect on recovery.
Use this causal structure when reasoning.
```

Còn `DR_k1` đảo đúng một cạnh, ở đây là cạnh điều trị → hồi phục:

```
The causal structure of this world is:
Gender has a direct effect on recovery and treatment. Recovery has a direct effect on treatment.
Use this causal structure when reasoning.
```

Theo đồ thị sai này, **không còn đường nào từ điều trị tới hồi phục**: hồi phục gây ra điều trị chứ không ngược lại. Một người tin đồ thị sẽ kết luận "điều trị không làm tăng hồi phục", tức trả lời **no**, trong khi đáp án đúng là **yes**. Đây chính là kiểu sai mà đề tài tìm ra là gây gần như toàn bộ tác hại (mục 12).

### 6.3 Công cụ đo ngữ nghĩa: tên biến

Cùng câu hỏi cuối của ví dụ, dưới năm bộ tên:

| Bộ tên | Câu hỏi thành | Ý nghĩa |
|---|---|---|
| `KEEP` | *Will receives treatment increase the chance of recovery?* | tên gốc: prior đúng |
| `PERMUTE` | *Will male gender increase the chance of receives treatment?* | tráo tên của chính câu đó: **prior sai** |
| `IRRELEVANT` | *Will kettle increase the chance of spoon?* | từ thật nhưng không liên quan: mất prior đúng, vẫn là từ thật |
| `SYMBOL` | *Will A increase the chance of C?* | ký hiệu trơn: mất cả prior lẫn tư cách "từ thật" |
| `PSEUDO` | *Will glimx increase the chance of zuph?* | từ vô nghĩa |

Để ý chữ *male* vẫn còn trong các bản đã đổi tên: có những cụm từ nằm ngoài danh sách tên biến mà CLadder cung cấp, nên không đổi được. Đề tài đếm và báo các chỗ **sót từ thật** này thay vì giấu (mục 19).

**Bậc thang năm bậc.** Xếp các bộ tên thành chuỗi, mỗi bước đổi đúng một thứ:

```
KEEP → IRRELEVANT   mất prior đúng, vẫn là từ thật
IRRELEVANT → PERMUTE   thêm một prior sai
IRRELEVANT → SYMBOL   từ thật thành ký hiệu
SYMBOL → PSEUDO   ký hiệu thành từ vô nghĩa
KEEP → SYMBOL   mất prior đúng, so với ký hiệu trơn
```

Nhờ vậy biết được việc ẩn danh lấy đi *cái gì*.

### 6.4 Đại lượng chính được đo

- **Giá trị của đồ thị đúng**: `ORACLE` trừ `RAW`, trên cùng câu.
- **Cái giá của đồ thị sai**: `DR` trừ `ORACLE` (hoặc trừ `RAW`), trên cùng câu.
- **Con số tiêu đề cũ (DiD, hiệu của hiệu)**: đồ thị đúng có làm nhỏ đi cái giá của việc ẩn danh không?

```
DiD = [ (KEEP trừ PSEUDO) khi không có đồ thị ] trừ [ (KEEP trừ PSEUDO) khi có đồ thị đúng ]
```

  DiD dương nghĩa là: khi có đồ thị, việc ẩn danh tên biến ít hại hơn, tức đồ thị bù được một phần.

---

## 7. Model và cách chấm

### 7.1 Các model

| Model | Vì sao | Cách chạy |
|---|---|---|
| `gpt-4.1-nano`, `gpt-4.1-mini`, `gpt-4.1` (OpenAI) | ba cỡ của một họ; phần lớn thí nghiệm | nhiệt độ 0 |
| Llama 3.3 70B (qua OpenRouter) | một họ model khác, mã nguồn mở; thăm dò và B5 | nhiệt độ 0, nhà cung cấp cố định |
| DeepSeek-R1 | một model suy luận | nhiệt độ 0,6; 86 câu, tên ẩn danh (24/09) và tên quen (27/09) |
| `gpt-5.6-luna` (OpenAI) | một model suy luận đời mới (B7) | nhiệt độ mặc định 1, vì model không nhận nhiệt độ 0 |

Khi báo "GPT-4.1" không kèm tên cụ thể, con số là **trung bình của ba model** trên từng câu. Điều này có hệ quả quan trọng (mục 15).

### 7.2 Chấm điểm

Mỗi prompt kết thúc bằng yêu cầu trả lời đúng dạng `ANSWER: yes` hoặc `ANSWER: no`. Câu trả lời không đọc được đáp án bị bỏ khỏi phép tính chính; phép kiểm độ nhạy chấm chúng là sai. Mọi câu trả lời được lưu cả trong cache (để không phải trả tiền lần hai) lẫn trong một **bản ghi CSV từng câu**; mọi phân tích đọc bản ghi, không đọc cache.

Quy mô: 169.746 lượt chấm điểm trên CLadder, 10.456 trên CaLM.

---

## 8. Đo và kiểm thế nào

### 8.1 Từ câu trả lời tới con số

1. Với mỗi câu và mỗi model: lấy đúng/sai dưới điều kiện A trừ đúng/sai dưới điều kiện B (được 1, 0 hoặc -1).
2. Lấy trung bình trên các model đã trả lời cả hai.
3. Lấy trung bình trên các câu, nhân 100: được hiệu tính bằng điểm phần trăm.
4. Bootstrap bốc lại các **câu** (với CaLM: các câu chuyện) 4.000 lần để có khoảng tin cậy và p.

### 8.2 Phân loại phép làm hỏng theo công thức cần tính

Một phép đảo cạnh **chưa chắc làm đồ thị "sai" theo nghĩa quan trọng**. Nếu cạnh bị đảo không nằm trên đường nào từ biến can thiệp tới biến kết quả và không đổi tập biến cần điều chỉnh, thì công thức cần tính (estimand) vẫn y nguyên: model nhận một đồ thị khác nhưng không bị đánh lừa. Đề tài phân loại **từng phép đảo đã gửi**: đổi estimand hay không. Mọi phép bốc được dựng lại chính xác và kiểm bằng cache: mỗi prompt dựng lại phải là một prompt thật sự đã gửi.

### 8.3 "Đáp án mà đồ thị sai ngụ ý"

Đi thêm một bước: estimand đổi chưa chắc **đáp án** đổi. Với mỗi câu `ate` và `ett`, đề tài nối câu hỏi với SCM gốc của nó (qua các xác suất ghi trong lời giải mẫu), rồi hỏi: *một người tin đồ thị sai, và biết phân phối thật, sẽ trả lời gì?* Theo thứ tự:

1. Đồ thị sai không còn đường nào từ X tới Y: tác động bằng 0, đáp án **no** (như ví dụ `DR_k1` ở mục 6.2).
2. Còn đường: dùng điều chỉnh cửa sau trên các biến quan sát được; không được thì thử front-door, rồi biến công cụ.

Áp cách tính này lên đồ thị **đúng** thì ra đúng đáp án chuẩn ở mọi câu, nên nó đáng tin. Mỗi phép đảo rơi vào một nhóm:

| Nhóm | Nghĩa |
|---|---|
| estimand giữ | đồ thị sai nhưng công thức y nguyên |
| estimand đổi, đáp án giữ | công thức đổi mà kết luận có/không vẫn thế |
| đáp án đổi, đồ thị cắt mọi đường X tới Y | kiểu của ví dụ: đồ thị sai nói "không có tác động" |
| đáp án đổi, đường còn | đồ thị sai chỉ đổi tập biến cần điều chỉnh, và điều đó đổi dấu kết quả |

### 8.4 Thăm dò rồi xác nhận

Giai đoạn thăm dò (7 tới 24/09/2026) chạy trên ba mẫu `lex`, `n600`, `price400` và sinh ra các giả thuyết. Sau đó các đợt **đăng ký trước**, mỗi đợt có file riêng trong thư mục `prereg/` (lần lặp lại trên Llama nằm sẵn trong file của B5):

| Đợt | Ngày | Kiểm gì | Trên đâu |
|---|---|---|---|
| B5 | 25/09 | sáu giả thuyết thăm dò chính (H1, H2, H3a, H3b, H4 hai bộ tên) | 484 câu nhân quả mới, ba model GPT-4.1 |
| CaLM | 25/09 | ba giả thuyết (C1, C2, C3) | 520 câu CaLM, GPT-4.1 và Llama |
| B6 | 25/09 | năm giả thuyết về chỗ đồ thị sai gây hại (M1, M2, M3, R1, R2) | 335 câu `ate`, `ett` mới, GPT-4.1 |
| B7 | 25-26/09 | sáu giả thuyết của B5, trên một model mới | cùng 484 câu của B5, `gpt-5.6-luna` |
| B5 trên Llama | 27/09 | sáu giả thuyết của B5, trên họ model thứ hai | cùng 484 câu của B5, Llama 3.3 70B |
| Hỏi thẳng | 27/09 | model có đọc đúng đồ thị sai không (PP2, PP3) | 2.520 đồ thị B6 đã cấp, GPT-4.1 |

Quy tắc chung của mọi đợt: file đăng ký được commit và push trước lượt gọi đầu tiên; code phân tích **tự tái lập các con số thăm dò đã công bố** trước khi được đọc dữ liệu mới (để chắc rằng phép kiểm đúng là thứ đã tìm ra); hiệu chỉnh Holm trên các phép kiểm của đợt; phán quyết phải giữ qua năm seed; mọi sai lệch so với bản đăng ký được báo kèm kết quả.

---

# Phần III. Tìm ra gì

## 9. Hành trình của đề tài

Đề tài không đi thẳng tới kết quả hiện tại. Biết đường đi giúp hiểu vì sao mỗi kết luận được viết thận trọng như vậy.

1. **Giai đoạn đầu: một "phát hiện" hoá ra là lỗi dữ liệu.** Chấm model trên các file từ vô nghĩa của CLadder cho độ chính xác ngang đoán mò, trông như "năng lực sụp đổ khi ẩn danh". Thực ra sáu file đó không chứa câu hỏi nào (lỗi 5, mục 10). Kết luận bị rút.
2. **Con số tiêu đề đầu tiên.** Trên 86 câu, đồ thị đúng có vẻ bù được rất nhiều cho việc ẩn danh. Khi mẫu lớn dần, con số co lại: còn +5,98 [+1,67 ; +10,19] trên 490 câu.
3. **20/09: kiểm lại toàn bộ.** Phát hiện đáp án CLadder bám một phép tính sai, và điều kiện "không đồ thị" vẫn rò cấu trúc. Báo lỗi lên nhóm tác giả CLadder.
4. **24/09: mở rộng.** Thêm đảo 2 và 3 cạnh, các đối chứng, bậc thang tên trên `n600`, họ model thứ hai (Llama), một model suy luận (R1). Làm rõ rằng cách đo "đảo k cạnh" trộn mức độ với thành phần mẫu.
5. **25/09 sáng: giai đoạn xác nhận (B5).** Con số tiêu đề **không đứng** trên câu mới. Các kết quả về tên biến và về số cạnh đảo thì đứng.
6. **25/09: CaLM.** Model đi theo đồ thị được cấp cũng đứng trên bộ đề thứ hai; nhưng tên thật lại gây hại.
7. **25/09 tối: tìm ra chỗ tác hại nằm (thăm dò), rồi kiểm ngay trên câu mới (B6).** Đứng vững.
8. **26/09: B7** trên model suy luận đời mới, rồi tìm ra một lỗi so sánh trong chính phần B7 (mục 15.2), và chốt câu hỏi chính: model dựa vào ngữ nghĩa hay cấu trúc.
9. **27/09: B5 trên Llama 3.3 70B**, họ model mở đã ghi sẵn trong bản đăng ký B5. Chỉ phép kiểm về tên biến (H3b) được xác nhận; trên toàn mẫu Llama gần như không phản ứng với đồ thị, nhưng vẫn bị hại ở kiểu sai cắt đường. Cùng ngày, R1 được hỏi thêm với tên quen (thăm dò).
10. **28/09: bốn đợt đăng ký trước nữa.** B6 và phép hỏi thẳng trên Llama (cơ chế cắt đường không riêng của một nhà phát triển); hỏi chuyện có đường ngay trong câu hỏi đầy đủ; câu mở đầu và tên nào mang phần lợi; câu chuyện mới (phần lợi của tên thật không phải do nhớ đề). Cùng ngày, kiểm nhãn mọi câu của bản CSV.
11. **28-29/09: hai phép trên mở rộng sang các họ còn lại** (`gpt-5.6-luna` đủ; GPT-4.1 dừng ở ô cuối khi key OpenAI chạm hạn mức). Theo yêu cầu, mọi việc tốn tiền dừng ở đây.

---

## 10. Kết quả 1: kiểm đáp án của CLadder trước

Trước khi đo model, phải chắc đáp án đúng. Đề tài dựng lại cả 7.064 SCM từ tham số và tính lại mọi đại lượng CLadder công bố: 66.824 phép so, không bỏ phép nào. Tìm ra năm lỗi:

| # | Lỗi, lời thường | Phạm vi |
|---|---|---|
| 1 | Khi tính xác suất một biến có nhiều nguyên nhân, CLadder nhân xác suất của các nguyên nhân như thể chúng độc lập với nhau, kể cả khi chúng phụ thuộc nhau | sai ở 7 trên 10 họ đồ thị |
| 2 | Ở họ `arrowhead`, lỗi 1 lan sang cả các đại lượng nhân quả | lệch tới 0,249 |
| 3 | Lời giải mẫu dùng dấu trừ trong khi công thức của chính nó là dấu cộng | 1.580/1.580 lời giải `marginal` |
| 4 | Lời giải so với 0 thay vì 0,5 | 748 lời giải kết luận ngược nhãn của chính nó sau khi tính cực câu hỏi |
| 5 | Sáu file `test-*` không chứa câu hỏi nào | 0,00% prompt có dấu hỏi |

Một nhãn chỉ sai khi giá trị đúng và giá trị sai nằm hai bên ngưỡng quyết định. Có 91 câu như vậy, và 83 câu mang nhãn của giá trị sai, tức 0,79% bộ đề: quá nhỏ để làm lệch điểm số công bố, nên không ai thấy. Lỗi 1 còn nằm ngay trong số in trong đề ở cả 158 câu `ate` họ `IV`. Các lỗi đã được báo lên GitHub của CLadder (issue #15 và #16).

**Kiểm mọi câu của bản đề tài dùng.** Đề tài rút mẫu từ bản CSV (10.112 câu), một tập câu khác trên cùng các SCM, nên con số 91 không áp thẳng vào mẫu. `verify_sample_labels.py` kiểm từng câu của bản CSV, mọi loại truy vấn, với mô hình của nó (`release_labels.csv`, `sample_labels.csv`):

- Không nhãn nào sai so với mô hình của nó, ngoài 36 nhãn do một giá trị công bố sai quyết định; cả 36 đi theo giá trị sai.
- 118 câu (1,17%) có nhãn đúng với mô hình nhưng **không giải được từ chính câu hỏi**: CLadder làm tròn kết quả rồi coi "0.00 = 0" là không có tác động, kể cả khi giá trị thật nằm ở phía Có; hoặc các số hai chữ số in trong câu cho đáp án ngược; hoặc câu thiếu một xác suất. Ví dụ: câu cho 0,41 và 0,42, tức hiệu -0,01, mà nhãn là "không có tác động âm", vì giá trị thật -0,003 được làm tròn thành 0,00.
- Trong 484 câu của B5: 1 câu do lỗi quyết định, 4 câu không giải được từ câu hỏi; trong 335 câu của B6: 0 và 1. Đề tài chấm theo nhãn công bố; năm câu của B5 làm lệch trung bình trên 484 câu tối đa 1,03 điểm.

Chi tiết: `CLADDER_DATA_ERRORS.md` (mục 8.1, 8.2).

---

## 11. Kết quả 2: ngữ nghĩa, tên biến mang gì

### 11.1 Việc ẩn danh lấy đi cái gì

Bậc thang năm bậc (mục 6.3), không đồ thị, nhóm nhân quả; con số là điểm mất ở mỗi bước (mẫu `n600`, GPT-4.1):

| Bước | Đổi đúng một thứ | Mất | CI 95% |
|---|---|---|---|
| `KEEP` sang `IRRELEVANT` | mất tên gốc, từ vẫn thật | +14,99 | [+10,41 ; +19,53] |
| `IRRELEVANT` sang `PERMUTE` | tên gốc đặt sai chỗ | -0,83 | [-4,49 ; +2,70] |
| `IRRELEVANT` sang `SYMBOL` | từ thật thành ký hiệu | -3,76 | [-6,78 ; -0,82] |
| `SYMBOL` sang `PSEUDO` | ký hiệu thành từ vô nghĩa | +2,83 | [+0,00 ; +5,63] |
| `KEEP` sang `SYMBOL` | mất tên gốc, so với ký hiệu | +10,93 | [+7,17 ; +14,89] |

Đọc: phần lớn điểm mất khi ẩn danh là do **mất tên gốc của CLadder**. Đặt tên gốc vào sai chỗ không tốn thêm gì đo được, **khi mốc so là từ thật không liên quan**. Và từ thật không liên quan không trung lập: nó còn tệ hơn ký hiệu trơn. Lúc thiết kế, đề tài đọc bước đầu là "mất prior đúng"; mục 11.2 cho thấy cách đọc ấy không đứng.

**Xác nhận trên câu mới:**

| Phép kiểm | GPT-4.1 | `gpt-5.6-luna` | Llama 3.3 70B |
|---|---|---|---|
| H3b: `KEEP` trừ `SYMBOL` (tên thật đáng giá) | +11,61 [+8,33 ; +14,92], xác nhận | +13,02 [+9,50 ; +16,53], xác nhận | +11,23 [+6,57 ; +15,89], xác nhận |
| H3a: `IRRELEVANT` trừ `PERMUTE`, tương đương 0 trong ±5 | -0,36, khoảng 90% [-2,77 ; +1,99], xác nhận | -4,55, khoảng 90% [-7,44 ; -1,65], không xác nhận | -4,66, khoảng 90% [-7,84 ; -1,69], không xác nhận |

H3b là phép kiểm duy nhất được xác nhận ở cả ba họ model. Với `gpt-5.6-luna` và Llama, H3a trượt **theo chiều ngược**: không phải prior sai gây hại, mà từ không liên quan còn tệ hơn tên bị tráo. Và nếu so với ký hiệu trơn thay vì từ không liên quan, tên bị tráo cũng làm GPT-4.1 tệ hơn: -3,85 [-6,69 ; -0,93] (thăm dò). Tóm lại, cái hại là của **từ thật mang nghĩa đặt sai chỗ**, không riêng của chiều sai.

**Prior sai có thật không?** Hỏi thẳng `gpt-4.1` chiều ngoài đời của từng cặp tên: với tên thật, 9,58% cặp ngược chiều cạnh trong đề; với tên bị tráo của H3a, 36,14% cặp ngược. Vậy prior sai là có thật, chỉ là nó không gây hại thêm so với từ không liên quan.

### 11.2 Tên thật giúp, nhưng có phải nhờ độ hợp lý của tác động?

CLadder tự gắn nhãn cho mỗi câu. Ở câu **anticommonsense**, biến can thiệp hoặc biến kết quả bị thay bằng một cụm từ không liên quan: *having a sister* thay cho thuốc, *freckles* thay cho cholesterol, *full moon* thay cho nguồn cung. Tên vẫn thật, nhưng tác động mà nó gợi ra là khó tin. Trong 484 câu của B5 có 230 câu như vậy, và mỗi câu chuyện trong 37 câu chuyện có cả hai bản. Nếu tên thật giúp vì mang prior về độ hợp lý, phần lợi phải nhỏ đi ở đây, và tên thật phải đẩy câu trả lời về "không". Thăm dò, `prior_split.csv` và `prior_yesno.csv`, bootstrap theo câu chuyện (mỗi lần lấy cả hai bản):

| `KEEP` trừ `SYMBOL` | nhãn Có | độ chính xác | balanced | tỉ lệ nói Có |
|---|---|---|---|---|
| GPT-4.1, commonsense | 46,06% | +10,15 | +10,68 | +6,90 |
| GPT-4.1, anticommonsense | 56,14% | +13,23 | +11,83 | +13,23 |
| GPT-4.1, hiệu | | -3,08 [-9,45 ; +3,03] | -1,15 [-6,96 ; +4,53] | -6,33 [-12,92 ; +0,14] |
| `gpt-5.6-luna`, hiệu | | -3,37 [-11,19 ; +4,67] | -2,25 [-9,79 ; +5,68] | -3,50 [-14,49 ; +6,38] |
| Llama 3.3 70B, hiệu | | -4,02 [-12,77 ; +4,12] | -1,15 [-9,15 ; +6,40] | -4,18 [-13,27 ; +5,43] |

Phần lợi không nhỏ đi, ở cả ba họ. Vì hai nhóm có tỉ lệ nhãn Có khác nhau mà phần lợi nằm ở câu Có, so bằng balanced accuracy mới công bằng: độ hợp lý giải thích nhiều nhất 4,53 điểm (cận trên của hiệu, GPT-4.1). Tên thật cũng không đẩy về "không" ở câu anticommonsense: tỉ lệ nói Có tăng từ 36,84% (ký hiệu) lên 50,08% (tên thật). Ở câu anticommonsense có đáp án Không, nơi prior "khó tin" lẽ ra giúp nhiều nhất, tên thật không hơn ký hiệu (+0,00) và kém tên ẩn danh (-4,48 [-8,13 ; -1,41]). Vậy thứ tên thật mang **không phải độ hợp lý của tác động**. Còn ba cách giải thích: model suy luận tốt hơn trên cách viết câu chuyện mạch lạc của CLadder (câu anticommonsense vẫn giữ nó), tên của các biến còn lại gợi vai trò của chúng (như *unobserved confounders*), hoặc model nhớ văn bản CLadder, vốn công khai từ 2023. Hai phép kiểm đăng ký trước ở mục 11.4 loại cách thứ hai và thứ ba.

Phần lợi cũng không phải là lệch sang trả lời Có: nó nằm ở câu đáp án Có (+21,09 [+15,86 ; +26,08]), câu đáp án Không không mất gì (+1,74 [-2,17 ; +5,48]), và balanced accuracy tăng +11,42 [+8,23 ; +14,65] (GPT-4.1, `effect_split.csv`). Ngược lại, trên CaLM, phần hại của tên thật đúng là lệch sang nói Có ở câu đáp án Không: tỉ lệ nói Có tăng +6,66 pp [+4,51 ; +8,85], câu Không mất -8,85 [-11,55 ; -6,00]. Balanced accuracy cũng giảm từ 98,53% với tên vô nghĩa xuống 93,16% với tên thật, nên kết quả không chỉ do CaLM lệch nhãn.

### 11.3 Trên CaLM, tên thật lại gây hại

Dự đoán từ CLadder: tên thật giúp khi không có đồ thị. Trên CaLM thì **ngược**:

| `KEEP` trừ `PSEUDO`, không đồ thị | Llama 3.3 70B | GPT-4.1 |
|---|---|---|
| C3 | -6,63 [-10,90 ; -2,66] | -7,33 [-9,58 ; -5,15] |

Toàn bộ phần ngược nằm ở 283 trên 520 câu mà trong thế giới của đề **không có đường nhân quả** từ biến can thiệp tới biến kết quả (đáp án luôn là no). Ở đó, tên thật khiến GPT-4.1 trả lời yes 16,17% số lần, so với 4,38% với từ vô nghĩa. Tên quen gợi ra một mối liên hệ mà thế giới trong đề không có.

**Chiều thì không kiểm được.** Sau khi thấy số, đề tài đoán: tên giúp khi câu hỏi thuận chiều câu chuyện và đánh lừa khi ngược chiều, rồi xếp câu theo đồ thị câu chuyện để kiểm: tác hại ở câu ngược chiều (-12,50 [-17,06 ; -8,13] với GPT-4.1) và ở câu giữa hai biến không liên quan (-11,21 [-19,05 ; -4,37]) như nhau. Nhưng phép tách này chỉ kiểm được chiều nếu mũi tên trong đồ thị CaLM khớp chiều ngoài đời của các tên, mà đồ thị CaLM không được dựng như vậy; phần chấm tay chiều ngoài đời chỉ có một người chấm. Nên câu "tên không gợi ra chiều" được rút lại; điều còn đứng là **tên thật làm model sẵn sàng khẳng định có tác động hơn**: trên CLadder chủ yếu ở chỗ tác động có thật, trên CaLM cả ở chỗ không có.

### 11.4 Không phải nhớ đề, và nằm ở tên biến can thiệp và biến kết quả (đăng ký trước, 28-29/09)

**Câu chuyện mới** (`prereg/NEW_STORIES.md` cho GPT-4.1 và Llama 3.3 70B; `prereg/FOLLOWUPS_FAMILIES.md` cho `gpt-5.6-luna`). Nếu tên thật giúp vì model đã thấy văn bản CLadder (công khai từ 2023), phần lợi phải mất khi cùng câu hỏi được kể bằng một câu chuyện model chưa từng thấy. Đề tài viết lại cả 37 câu chuyện của B5 sang lĩnh vực mới, mỗi biến giữ đúng vai trò trên cùng đồ thị: ví dụ CEO, giám đốc, quản lý và việc sa thải nhân viên thành hiệu trưởng, hiệu phó, giáo viên chủ nhiệm và việc đuổi học. Mọi từ riêng của câu chuyện được thay; đồ thị, các con số, loại câu hỏi, khuôn câu và nhãn giữ nguyên. Bản anticommonsense thay bằng cụm không liên quan khác (*having a garden* thay *having a sister*).

| Phép kiểm | GPT-4.1 | Llama 3.3 70B | `gpt-5.6-luna` |
|---|---|---|---|
| S1: câu chuyện mới trừ ký hiệu | +11,09 [+7,70 ; +14,52], xác nhận | +15,73 [+10,97 ; +20,50], xác nhận | +10,54 [+5,94 ; +15,02], xác nhận |
| S2: câu chuyện mới trừ tên gốc CLadder, trong ±5 (khoảng 90%) | -0,29 [-2,13 ; +1,74], xác nhận | +4,10 [+1,97 ; +6,14], không xác nhận | -2,48 [-5,00 ; +0,20], không xác nhận |
| S3: phép tách commonsense trên câu chuyện mới, trong ±5 (khoảng 90%) | -2,52 [-8,03 ; +3,22], không xác nhận | -3,18 [-9,46 ; +3,65], không xác nhận | -1,39 [-6,85 ; +4,31], không xác nhận |

Câu chuyện mới giữ nguyên phần lợi ở cả ba họ. So với tên gốc: GPT-4.1 ngang bằng; Llama còn đúng hơn trên câu chuyện mới (85,26% so với 80,46%), ngược với chiều mà việc nhớ đề sẽ tạo ra; `gpt-5.6-luna` thấp hơn một chút (79,96% so với 82,44%), chưa kết luận được. Vậy phần lợi **không phải do nhớ câu chuyện của CLadder**; chính văn bản CLadder đáng nhiều nhất khoảng 5 điểm. Phép tách commonsense vẫn không kết luận được với 37 câu chuyện, như bản đăng ký đã đoán trước.

**Tên nào mang phần lợi, và câu mở đầu** (`prereg/NAMES_PREMISE.md` cho Llama; `prereg/FOLLOWUPS_FAMILIES.md` cho `gpt-5.6-luna` và GPT-4.1). Lượt GPT-4.1 dừng ở ô cuối khi key chạm hạn mức chi tiêu, nên họ này chỉ có ước lượng, không phán quyết, và không có N2.

| Phép kiểm | Llama 3.3 70B | `gpt-5.6-luna` | GPT-4.1 (không phán quyết) |
|---|---|---|---|
| N1: ẩn danh chỉ biến can thiệp và biến kết quả | +14,26 [+9,52 ; +19,33], xác nhận | +12,81 [+8,41 ; +16,70], xác nhận | +12,86 [+8,67 ; +17,17] |
| N2: ẩn danh chỉ các biến còn lại | -5,36 [-8,84 ; -0,88], sát ngưỡng | +3,59 [+0,35 ; +7,16], không xác nhận | không tính được |
| P1: bỏ vế "không có yếu tố nào khác", tỉ lệ nói Có với tên ẩn danh | +5,53 [+3,26 ; +7,74], xác nhận | +4,75 [+2,03 ; +7,35], xác nhận | +5,03 [+3,28 ; +6,69] |
| P2: cái mất do ẩn danh, có và không có vế đó | -1,31 [-5,12 ; +2,69], không xác nhận | +2,07 [-0,98 ; +5,39], không xác nhận | +2,45 [-0,62 ; +5,65] |

Chỉ ẩn danh hai biến chính đã mất gần bằng ẩn danh mọi tên, ở cả ba họ (Llama 14,26 trên 15,20; `gpt-5.6-luna` 12,81 trên 13,43; GPT-4.1 12,86 trên 14,36). Ẩn danh các biến còn lại đổi rất ít, và không cùng chiều giữa hai họ. Vậy tên của các biến khác (như *unobserved confounders*) **không phải** chỗ mang phần lợi. Câu mở đầu của CLadder ("không có yếu tố hay quan hệ nhân quả nào ngoài những gì được nêu"), đọc theo nghĩa đen, ngụ ý "không có tác động" khi không có đồ thị; bỏ nó làm model nói Có nhiều hơn khoảng 5 điểm ở cả ba họ, nhưng tỉ lệ nói Có với tên ẩn danh chỉ lên 33,75% (Llama), 36,36% (`gpt-5.6-luna`), 36,59% (GPT-4.1), trong khi khoảng 51% nhãn là Có, và cái mất do ẩn danh không đổi. Nó chỉ giải thích một phần nhỏ thiên lệch nói Không.

**Còn lại một cách giải thích:** model suy luận tốt hơn khi biến can thiệp và biến kết quả là từ thật trong một câu chuyện mạch lạc. Giới hạn: bộ câu chuyện mới là một bộ, viết sau khi đã biết kết quả B5, giữ khuôn câu của CLadder; phép kiểm tên nào và câu mở đầu chưa có phán quyết trên GPT-4.1.

---

## 12. Kết quả 3: cấu trúc, model dùng đồ thị được cấp thế nào

### 12.1 Model đi theo chiều cạnh được cấp

Phép so: đồ thị đúng trừ đồ thị đảo một cạnh, với tên ẩn danh (để model không dựa được vào prior).

| Ở đâu | Hiệu | Trạng thái |
|---|---|---|
| CaLM, GPT-4.1 | +6,25 [+4,24 ; +8,35] | xác nhận (C2) |
| CaLM, Llama 3.3 70B | +6,84 [+4,15 ; +9,66] | xác nhận (C2) |
| CLadder câu mới, `gpt-5.6-luna` | +7,85 [+3,51 ; +12,40] | xác nhận (H2, B7) |
| CLadder câu mới, GPT-4.1 | +2,93 [+0,00 ; +5,87] | không xác nhận (H2, B5), sát ngưỡng |
| CLadder câu mới, Llama 3.3 70B | +0,66 [-3,29 ; +4,82] | không xác nhận (H2, B5 trên Llama) |

Ba trên năm phép kiểm đăng ký trước xác nhận: chiều của mũi tên được cấp thật sự đổi câu trả lời trên CaLM và ở `gpt-5.6-luna`. Trên câu CLadder mới, GPT-4.1 sát ngưỡng, còn Llama không phản ứng đo được (mục 15.3 giải thích vì sao).

### 12.2 Tác hại nằm ở một kiểu sai: đồ thị cắt đường nhân quả

**Tìm ra (thăm dò).** Chia 1.525 phép đảo trên các câu `ate` và `ett` theo bốn nhóm của mục 8.3, tính đồ thị đảo trừ đồ thị đúng:

| Nhóm phép đảo | Tên quen | Tên ẩn danh |
|---|---|---|
| estimand giữ | +1,23 [-2,16 ; +4,94] | +0,47 [-4,36 ; +5,14] |
| estimand đổi, đáp án giữ | +0,10 [-1,65 ; +2,00] | +2,22 [-0,18 ; +4,55] |
| đáp án đổi, đồ thị cắt mọi đường X tới Y | -30,45 [-34,93 ; -25,98] | -29,31 [-34,54 ; -24,26] |
| đáp án đổi, đường còn | -1,45 [-7,00 ; +4,24] | +4,17 [-0,58 ; +9,28] |

Đọc: đổi đồ thị mà không đổi đáp án thì model không mất gì. Gần như toàn bộ tác hại nằm ở **một** kiểu sai: đồ thị làm mất mọi đường từ biến can thiệp tới biến kết quả, như ví dụ ở mục 6.2; khi đó độ chính xác tụt khoảng 30 điểm. Khi đường vẫn còn và đồ thị sai chỉ đổi biến cần điều chỉnh, không đo được tác hại, vì các con số trong đề chỉ khớp với công thức đúng nên model vẫn tính bằng chúng. Nói cách khác, **model dùng đồ thị để quyết định "có đường nhân quả không", chứ không để chọn công thức.**

Kiểm một cách giải thích khác: phải chăng model chỉ hay nói "no" hơn mỗi khi thấy đồ thị lạ? Không: trên các câu có đáp án yes mà phép đảo giữ nguyên estimand, phép đảo không hại (+2,61 [-4,58 ; +9,80] với tên quen).

**Xác nhận (B6, đăng ký trước, 335 câu mới).**

| Phép kiểm | Hiệu | Phán quyết |
|---|---|---|
| M1: đồ thị cắt mọi đường X tới Y | -27,42 [-32,14 ; -22,48] | xác nhận |
| M2: estimand đổi, đáp án giữ, tương đương 0 trong ±5 | +4,56 [+2,51 ; +6,63] | không xác nhận |
| M3: cắt đường trừ đáp án đổi mà đường còn | -30,60 [-36,66 ; -24,60] | xác nhận |

Cơ chế đứng vững trên câu mới, ở đúng độ lớn đã tìm ra. M2 trượt theo một cách thú vị: bản đăng ký dự đoán "không hại", nhưng thực tế đồ thị sai còn **giúp**, vì ở nhóm này phần lớn là câu có đáp án no mà đồ thị sai cắt đường: model đi theo đồ thị về no, và lần này no là đúng.

**Cùng cơ chế ở hai họ model khác (thăm dò, câu B5).** Chia các phép đảo của câu B5 theo cùng bốn nhóm, cho từng model:

| Nhóm phép đảo | `gpt-4.1` | `gpt-5.6-luna` | Llama 3.3 70B |
|---|---|---|---|
| estimand đổi, đáp án giữ | +1,94 [-0,90 ; +4,86] | +3,52 [+0,13 ; +7,27] | +0,00 [-3,33 ; +3,23] |
| đáp án đổi, đồ thị cắt mọi đường X tới Y | -39,19 [-45,80 ; -32,75] | -69,04 [-75,21 ; -62,87] | -20,29 [-26,10 ; -14,81] |
| đáp án đổi, đường còn | +2,73 [-2,83 ; +8,77] | -21,05 [-31,58 ; -11,21] | +0,00 [-7,89 ; +7,63] |

Cả ba họ đều bị hại nặng nhất ở đúng kiểu sai cắt đường; khác nhau ở mức độ tin đồ thị. Riêng luna còn bị hại khi đường vẫn còn (mục 15.2).

**Cùng cơ chế với hai kiểu sai khác (thăm dò, `price400`, GPT-4.1).** Đồ thị bị **xoá cạnh** hại ở đúng chỗ nó làm mất mọi đường từ X tới Y: -13,74 [-22,22 ; -5,63], nhẹ hơn đảo cạnh (-22,53 [-31,15 ; -14,36]); ở các nhóm khác không đo được tác hại. Đồ thị bị **thêm cạnh giả** không bao giờ cắt đường nào, và gần như không hại: +0,67 [-2,32 ; +3,86]. Chưa kiểm trên câu mới.

### 12.3 Dựa vào đồ thị hay chỉ nghe lời dặn?

Mọi khối đồ thị đều kết thúc bằng câu dặn "Use this causal structure when reasoning". Có thể model đi theo đồ thị sai chỉ vì được bảo thế. B6 gửi mỗi đồ thị hai lần, có và không có câu dặn:

| Phép kiểm | Hiệu | Phán quyết |
|---|---|---|
| R1: đồ thị cắt đường, **không** câu dặn | -20,85 [-24,78 ; -16,91] | xác nhận |
| R2: phần tác hại do câu dặn, tương đương 0 trong ±5 | -6,57, khoảng 90% [-9,86 ; -3,34] | không xác nhận |

Bỏ câu dặn, tác hại vẫn lớn: **model dựa vào đồ thị**. Câu dặn làm tác hại nặng thêm khoảng một phần tư.

**Trên một họ model khác** (đăng ký trước, `prereg/B6_LLAMA.md`, 28/09). Cùng 335 câu và cùng prompt, trên Llama 3.3 70B: đồ thị cắt đường làm mất -18,27 [-23,49 ; -12,89] (M1), nhiều hơn phép đảo giữ đường 19,02 điểm (M3), vẫn -16,33 [-21,36 ; -11,28] khi bỏ câu dặn (R1). Tác hại nhỏ hơn ở GPT-4.1 và gần như không phụ thuộc câu dặn (R2 -1,85), nhưng cơ chế giống nhau.

**Hay model đọc sai đồ thị?** (đăng ký trước, 27/09.) Mọi đồ thị B6 đã cấp được gửi lại một mình, kèm một câu: trong đồ thị này có đường từ X tới Y không. `gpt-4.1` và `gpt-4.1-mini` trả lời đúng 100,00%, kể cả với mọi đồ thị sai đã cắt đường. Trên những đồ thị cắt đường mà model đọc đúng là "không có đường", nó vẫn sai thêm 31,25 điểm: -31,25 [-36,59 ; -25,61], xác nhận. Tức là model không nhầm khi đọc đồ thị; nó đọc đúng, rồi nhận đồ thị làm tiền đề. Lưu ý: với một đồ thị không còn đường, trả lời "không có tác động" là suy luận đúng **từ tiền đề**; "tác hại" ở đây đo mức model nghe theo đồ thị được cấp, so với đáp án thật. `gpt-4.1-nano` hay bỏ dòng đáp án, nhưng trong các đồ thị cắt đường nó trả lời, nó đọc đúng 97,25%; PP2 chỉ tính trên các ô đọc đúng. Các con số trong đề thường không mâu thuẫn với đồ thị sai; ở 29 trong 307 phép đảo cắt đường (9,45%) chúng có mâu thuẫn, và ở đó model vẫn làm theo đồ thị 68,10% số lần, không ít hơn phần còn lại (mục 12.5). Thấy được mâu thuẫn thì phải tính, mà làm theo đồ thị chính là để khỏi tính. Llama 3.3 70B đọc đúng 95,12% số đồ thị cắt đường nó trả lời, và trên các ô đọc đúng vẫn mất -18,43 [-23,68 ; -12,68] (PP2, xác nhận).

**Ngay trong câu hỏi đầy đủ** (đăng ký trước, `prereg/PATH_PROBE_CONTEXT.md`, 28/09). Giữ nguyên câu chuyện, các con số và đồ thị, chỉ thay câu hỏi nhân quả bằng câu hỏi về đường: `gpt-4.1` và `gpt-4.1-mini` vẫn đọc đúng 100% đồ thị cắt đường, `nano` 88,79%. Trên các ô đọc đúng, tác hại -30,51 [-35,82 ; -24,97] (PC2, xác nhận); ở các ô `nano` đọc sai, tác hại nhỏ hơn 25,63 điểm (PC3, xác nhận). Vậy ngay trong ngữ cảnh của câu hỏi, model vẫn đọc đúng rồi nhận đồ thị làm tiền đề.

**Ai làm theo nhiều hơn** (thăm dò). Trong cùng họ GPT-4.1, trên B6, model càng lớn càng làm theo đồ thị cắt đường: `nano` 48,67%, `mini` 61,26%, `gpt-4.1` 67,44%; `gpt-4.1` hơn `nano` +19,73 [+13,26 ; +26,33]. Model suy luận `gpt-5.6-luna` làm theo 92,89% trên câu `ate`, `ett` của B5. Giới hạn còn lại: câu mở đầu "The causal structure of this world is:" vẫn khẳng định đồ thị là đúng, nên "dựa vào đồ thị" chưa tách được khỏi "tin lời khẳng định ấy".

### 12.4 Tác hại tăng theo số cạnh đảo

Khi phép đảo làm đổi estimand, mỗi cạnh đảo thêm làm tụt thêm:

| | Tên quen | Tên ẩn danh |
|---|---|---|
| GPT-4.1, câu mới (H4, B5) | -3,05 [-4,94 ; -1,18] | -3,41 [-5,58 ; -1,34] |
| `gpt-5.6-luna`, câu mới (H4, B7) | -6,04 [-8,56 ; -3,36] | -6,04 [-8,72 ; -3,36] |
| Llama 3.3 70B, câu mới (H4, B5 trên Llama) | -0,36 [-2,72 ; +1,99] | -0,19 [-2,66 ; +2,28] |

Bốn ô của GPT-4.1 và luna đều xác nhận; hai ô của Llama không (độ dốc gần 0). Nhưng độ dốc này đo *cái gì*? Trên câu `ate` và `ett`, tỉ lệ phép đảo cắt đường ở câu có đáp án yes tăng theo số cạnh (17,9%, 33,1%, 42,1% ở k = 1, 2, 3), và riêng việc đó đã đủ giải thích độ dốc. Tức là "nhiều cạnh sai hơn thì hại hơn" thực chất là "nhiều cạnh sai hơn thì **dễ mắc đúng lỗi cắt đường** hơn", không phải mỗi cạnh sai cộng thêm một lượng tác hại.

### 12.5 Model có tính theo đồ thị sai được không? (thăm dò, 28/09)

Để nói "model không dùng đồ thị để chọn công thức", phải chắc rằng nó *có thể* tính theo công thức của đồ thị sai. Script `analyze_graph_reading.py` kiểm điều đó cho từng phép đảo của B6: công thức mà đồ thị sai quy định có tính được từ các xác suất in trong đề không, cho phép mọi quy tắc xác suất và mọi quan hệ độc lập mà chính đồ thị sai ngụ ý (với đồ thị đúng, mọi câu đều tính được; script dừng nếu không).

| Nhóm phép đảo (B6, GPT-4.1) | số phép đảo | tính được | đúng với đồ thị đúng | làm theo đồ thị |
|---|---|---|---|---|
| estimand đổi, đáp án giữ | 493 | 82,15% | 78,52% | 83,08% |
| đáp án đổi, cắt đường | 307 | 100,00% | 68,40% | 59,01% |
| đáp án đổi, đường còn | 68 | 20,59% | 70,59% | 26,23% |

Đọc: khi đồ thị sai còn giữ đường nhưng đổi tập điều chỉnh, công thức của nó chỉ tính được ở 20,59% số phép đảo (14 phép đảo): CLadder chỉ in các xác suất mà estimand **đúng** cần. Vậy việc model "không bị hại" ở nhóm này không chứng minh nó bỏ qua tập điều chỉnh; bộ đề không cho phép kiểm. Điều B6 cho thấy là model làm theo đồ thị ở chỗ **làm theo không cần tính**. Ở `gpt-5.6-luna`, công thức sai chỉ tính được ở 8,77% số phép đảo giữ đường, nên tác hại khi đường còn của nó (-21,05) không phải là tính theo tập điều chỉnh sai: gần như toàn bộ nằm ở câu đáp án Có mà đồ thị sai ngụ ý Không (-37,50 [-53,70 ; -21,43]), so với -5,17 [-13,79 ; +2,00] ở câu ngược lại. Model này ngả về "không có tác động" dưới đồ thị sai, cả khi đường còn.

Thêm hai kiểm tra. M3 tính trong từng họ đồ thị và loại câu hỏi vẫn là -28,78 [-36,73 ; -19,81], nên khác biệt không đến từ việc so các họ đồ thị. Và chỗ để đồ thị giúp vốn nhỏ: ở 80,81% câu `ate`, `ett` của B5, chỉ riêng liên hệ thô P(Y|X=1) - P(Y|X=0) đã cho đúng đáp án; trên các câu này, với tên quen, đồ thị đúng thêm -0,19 [-3,15 ; +2,78] (GPT-4.1). Ở 52 câu còn lại, nơi phải điều chỉnh mới đúng, đồ thị đúng không giúp GPT-4.1 (-2,61 [-10,78 ; +5,56]) nhưng giúp `gpt-5.6-luna` +19,23 [+9,62 ; +30,77]: model suy luận dùng được đồ thị đúng để điều chỉnh, họ GPT-4.1 thì không thấy.

---

## 13. Kết quả 4: cấu trúc có thay được ngữ nghĩa không

### 13.1 Giúp nhiều khi đồ thị là đáp án, gần như không giúp khi là công cụ

So với không có đồ thị (GPT-4.1, ba mẫu thăm dò và câu mới):

| | `lex` | `n600` | `price400` | câu mới (B5) |
|---|---|---|---|---|
| nhận dạng (`backadj`), tên quen | +33,33 | +38,05 | +27,36 | không gửi |
| nhận dạng (`backadj`), tên ẩn danh | +34,37 | +43,77 | +33,33 | không gửi |
| nhân quả, tên quen, đồ thị đúng | -5,04 | -0,17 | -0,08 | +1,74 |
| nhân quả, tên quen, đảo một cạnh | -8,72 | -6,11 | -5,16 | -3,91 |
| nhân quả, tên ẩn danh, đồ thị đúng | +7,75 | +6,30 | +1,01 | +3,78 |

- Khi đồ thị **chính là** đáp án (`backadj`), cấp nó đáng 27 tới 44 điểm. Kết quả này chỉ ở phần thăm dò, vì giai đoạn xác nhận chỉ gửi câu nhân quả.
- Ở câu nhân quả nhiều bước với tên quen, đồ thị đúng **không thêm gì đo được** (câu mới +1,74 [-0,70 ; +4,18]), trong khi một cạnh đảo làm tụt điểm (câu mới -3,91 [-6,59 ; -1,08]). **Rủi ro chỉ có một chiều.** Lợi ích, nếu có, là nhỏ: trên câu của B6, khi bỏ câu dặn, đồ thị đúng giúp +3,64 [+1,20 ; +6,14].

### 13.2 Ý tưởng ban đầu không đứng: đồ thị đúng không bù được việc ẩn danh

Dự án khởi đầu từ quan sát: ẩn danh tên biến làm model mất nhiều điểm khi không có đồ thị, nhưng mất ít khi có. Tức đồ thị đúng có vẻ bù lại. Con số DiD (mục 6.4):

| | DiD | Trạng thái |
|---|---|---|
| ba mẫu thăm dò gộp, 490 câu | +5,98 [+1,67 ; +10,19] | thăm dò |
| câu mới, GPT-4.1 (H1, B5) | +2,67 [-1,15 ; +6,54] | **không xác nhận** |
| câu mới, `gpt-5.6-luna` (H1, B7) | +0,00 [-4,13 ; +4,34] | **không xác nhận** |
| câu mới, Llama 3.3 70B (H1) | +1,56 [-4,02 ; +6,93] | **không xác nhận** |
| CaLM, GPT-4.1 (C1) | -6,89 [-9,40 ; -4,56] | **ngược chiều**, nhưng không áp dụng được (dưới) |
| CaLM, Llama 3.3 70B (C1) | -3,91 [-7,95 ; -0,22] | sát ngưỡng |

**Vì sao C1 không áp dụng được.** H1 hỏi đồ thị đúng có bù được cái mất do ẩn danh không. Trên CaLM ẩn danh không làm mất gì (C3 âm): với tên ẩn danh và không đồ thị, GPT-4.1 đã đúng 97,68%. C1 âm chỉ phản ánh việc đồ thị đúng gỡ thiên lệch nói Có của tên thật (tỉ lệ nói Có với tên thật 29,32% khi không có đồ thị, 21,57% khi có).

**Từng model.** `gpt-4.1-mini` riêng lẻ cho +8,62 [+3,17 ; +14,06] (balanced +8,16); `nano` và `gpt-4.1` thì không. Tìm thấy ở một trong ba model sau khi đã xem dữ liệu, nên đây chỉ là manh mối. Tính theo độ lớn, trên đúng tập câu của H1, ẩn danh làm GPT-4.1 mất +14,47 [+10,73 ; +18,25] khi không có đồ thị và +11,81 [+8,60 ; +15,18] khi có đồ thị đúng; đồ thị bù nhiều nhất khoảng một nửa (cận trên 6,54).

Con số co lại mỗi khi mẫu lớn thêm: +12,71 [+2,57 ; +22,98] trên mẫu đầu tiên, +6,78 [+1,65 ; +12,08] trên `n600`, +1,72 [-5,27 ; +8,27] trên `price400`. Đúng mẫu hình lời nguyền người thắng (mục 2.9): mẫu đầu tiên là mẫu đã gợi ra ý tưởng, nên nó phóng đại. Đây là lý do đề tài đăng ký trước mọi phép kiểm sau đó.

---

## 14. Kết quả 5: đo tác hại của đồ thị sai cho đúng

Cách hiển nhiên để hỏi "đồ thị sai nhiều có hại hơn sai ít không" là làm hỏng 1, 2, 3 cạnh rồi so, như NoisyCausal làm. Đề tài chỉ ra cách này có lỗi:

| Tỉ lệ phép làm hỏng **không** đổi estimand | k = 1 | k = 2 | k = 3 |
|---|---|---|---|
| đảo cạnh, `price400` | 24,8% | 0,0% | 0,0% |
| đảo cạnh, `n600` (cùng 7 họ) | 22,1% | 0,0% | 0,0% |
| xoá cạnh, `price400` | 29,6% | 6,3% | 2,8% |

Ở k = 1, khoảng một phần tư phép đảo là "vô hại" (không đổi công thức); ở k = 2 và 3 thì không còn phép nào như vậy. Đi từ một lên hai cạnh không chỉ thêm một cạnh sai, mà còn **loại hết các phép vô hại** khỏi mẫu. Một đường dốc theo k vì thế trộn "mức độ sai" với "thành phần mẫu". Phép phân loại này dự báo đúng hành vi model: phép đảo vô hại không tách được khỏi đồ thị đúng ở cả bốn ô đo, còn phép đảo đổi estimand thì kém hơn ở cả bốn, ba ô có ý nghĩa.

Trong dữ liệu này, sự trộn làm dịch độ dốc tối đa khoảng 1,35 điểm mỗi cạnh, không lớn. Đóng góp nằm ở chỗ **một bậc thang kiểu này không phân biệt được mức độ với thành phần**, và kiểm việc đó không tốn gì vì chỉ cần đồ thị. Lời khuyên cho các nghiên cứu sau: báo, ở mỗi mức, tỉ lệ phép làm hỏng thật sự đổi estimand.

---

## 15. Kết quả 6: các model khác

### 15.1 DeepSeek-R1 (thăm dò)

Trên 86 câu nhân quả với tên ẩn danh, R1 đúng 69,8% khi không có đồ thị, 84,9% với đồ thị đúng, 61,6% với một cạnh đảo; đồ thị đúng hơn đồ thị đảo +23,26 [+12,79 ; +33,72]. Đọc chuỗi suy luận của nó: R1 chép lại cạnh bị đảo ở 84/86 chuỗi, hiếm khi tự tìm ra chiều thật, và ở các câu mà cạnh đảo cắt đường, nó đổi từ yes sang no ở 8/11 câu, lập luận rằng "không có đường nhân quả". Suy luận dài không làm nó nghi ngờ đồ thị sai.

**Thêm tên quen (27/09, `prereg/R1_KEEP.md`, thăm dò).** Cùng 86 câu với tên thật: R1 đúng 89,53% khi không có đồ thị, 90,70% với đồ thị đúng, 76,74% với một cạnh đảo. Tức là với tên quen, đồ thị đúng không thêm gì còn cạnh đảo tốn khoảng 15 điểm, y như luna. DiD của R1 là +12,99 [+1,30 ; +25,97], trông như đồ thị bù được việc ẩn danh; nhưng p dao động quanh 0,05 theo seed, con số tụt còn +6,98 [-5,81 ; +19,77] khi chấm câu không đọc được là sai, và trên chính những câu này Llama cũng cho +14,08 mà lên câu mới chỉ còn +1,56. Đây là mẫu đã phóng đại con số tiêu đề cũ (mục 13.2), nên kết quả này chưa nói được gì; muốn biết phải kiểm trên câu mới.

### 15.2 B7: `gpt-5.6-luna`, đăng ký trước

Cùng 484 câu và cùng sáu phép kiểm của B5. Bốn phán quyết giữ nguyên (H1 vẫn không, H3b và H4 hai bộ tên vẫn có), hai đổi: H2 nay xác nhận, H3a không đạt (mục 11.1).

**Phần mô tả, đọc theo từng model.** Đây là chỗ một lỗi đã được sửa. Bản đầu so `gpt-5.6-luna` với "GPT-4.1" là trung bình ba model, và viết rằng luna đúng hơn GPT-4.1 khi không có đồ thị. Nhưng trung bình ấy bị `gpt-4.1-nano` kéo xuống: nano yếu nhất và gần như không phản ứng với chiều cạnh. So từng model:

| | `gpt-4.1` | `gpt-4.1-mini` | `gpt-4.1-nano` | `gpt-5.6-luna` |
|---|---|---|---|---|
| độ chính xác, tên quen, không đồ thị | 81,09% | 82,80% | 73,23% | 82,44% |
| một cạnh đảo so với không đồ thị, tên quen | -3,85 [-7,28 ; -0,43] | -9,58 [-14,03 ; -5,12] | +2,97 [-1,37 ; +7,55] | -15,50 [-19,63 ; -11,36] |
| phép đảo cắt đường, so với đồ thị đúng | -39,19 [-45,80 ; -32,75] | -35,71 [-43,43 ; -27,73] | -15,40 [-22,46 ; -8,75] | -69,04 [-75,21 ; -62,87] |

Đọc: không có đồ thị, luna chỉ **ngang** `gpt-4.1` và mini. Nhưng đồ thị sai hại nó **nặng hơn cả ba**: trên phép đảo cắt đường, độ chính xác tụt 69 điểm, so với 39 điểm của `gpt-4.1`. Khác cả ba model GPT-4.1, luna còn bị hại cả khi đường vẫn còn (-21,05 [-31,58 ; -11,21]). Cẩn thận: đây là **mô tả**, một model, mỗi câu hỏi một lần ở nhiệt độ 1, và luna khác GPT-4.1 ở nhiều thứ cùng lúc, nên không kết luận được "model suy luận nói chung tin đồ thị hơn".

### 15.3 Llama 3.3 70B trên câu mới, đăng ký trước

Bản đăng ký B5 đã ghi sẵn một họ model thứ hai, báo riêng như một lần lặp lại: Llama 3.3 70B, mã nguồn mở, cùng 484 câu, cùng sáu phép kiểm. Chạy 27/09, 0,98 USD, sau khi đã biết kết quả GPT-4.1 và luna; phép kiểm và code là của bản đăng ký nên việc biết trước không đổi được gì.

- **Chỉ H3b được xác nhận**: tên thật đáng +11,23 [+6,57 ; +15,89], ngang GPT-4.1 và luna.
- **Mọi phép kiểm về đồ thị không đạt**, với ước lượng sát 0: H1 +1,56, H2 +0,66, H4 -0,36 và -0,19. H3a trượt theo đúng chiều của luna.
- **Nhưng Llama không bỏ qua đồ thị hoàn toàn**: trên câu `ate` và `ett`, khi đồ thị sai cắt mọi đường từ X tới Y, độ chính xác tụt -20,29 [-26,10 ; -14,81]; ở mọi nhóm phép đảo khác của hai loại câu này tác hại bằng 0 (mô tả, mục 12.2). Ngoài chúng, đồ thị sai cũng hại Llama ở câu `det-counterfactual`: -7,02 [-14,04 ; -0,88] với một cạnh đảo, sát ngưỡng.
- **Vì sao trên CaLM Llama đi theo chiều cạnh mà trên CLadder thì không** (thăm dò): Trên CaLM, toàn bộ tác động của cạnh đảo lên Llama nằm ở các câu không có đường nhân quả, nơi một cạnh đảo có thể tạo ra một đường không có thật: với tên ẩn danh, độ chính xác từ 96,06% (đồ thị đúng) xuống 83,39% (một cạnh đảo), tỉ lệ nói Có từ 3,94% lên 16,61%; ở các câu có đường là 99,56% và 100,00%. Ở cả hai bộ đề, Llama đi theo đồ thị khi đồ thị đổi chuyện có đường nhân quả hay không. Kiểu sai này chỉ là khoảng một phần ba các phép đảo của câu `ate`, `ett`, nên trung bình trên toàn mẫu nằm sát 0 là điều dễ hiểu; cách giải thích này chưa được kiểm riêng.

Đọc: ở kiểu sai cắt đường, ba họ xếp thành một thang theo mức làm theo đồ thị: trên câu `ate`, `ett` của B5, Llama đưa đáp án của đồ thị ở 45,19% số lần, `gpt-4.1` 69,07%, luna 92,89% (`graph_reading_models.csv`). Việc dùng đồ thị để chọn công thức thì không kiểm được trên CLadder (mục 12.5).

---

## 16. Vậy model dựa vào ngữ nghĩa hay cấu trúc?

Gộp các kết quả trên để trả lời câu hỏi chính. Mỗi dòng dưới đây là một điều **phải thấy** nếu model làm theo một cách nhất định, và điều đề tài **thật sự thấy**:

| Nếu model... | thì phải thấy | đề tài thấy | mục |
|---|---|---|---|
| suy luận đầy đủ trên cấu trúc | đồ thị đúng bù được khi tên mất nghĩa | không: H1 không xác nhận ở cả ba họ model trên CLadder (trên CaLM phép thử không áp dụng được); R1 trên 86 câu thăm dò cho một con số dương nhưng sát ngưỡng và không vững | 13, 15.1 |
| | đồ thị sai đổi câu trả lời theo đúng công thức của nó, kể cả khi chỉ đổi biến cần điều chỉnh | không kiểm được: công thức của đồ thị sai hiếm khi tính được từ số trong đề; chỉ phép đảo làm mất đường nhân quả mới gây hại | 12.5 |
| chỉ dựa vào tên, bỏ qua cấu trúc | cấp đồ thị không đổi gì | không: model đi theo chiều cạnh được cấp, và đồ thị cắt đường làm nó sai khoảng 30 điểm | 12 |
| | tên mang độ hợp lý của tác động | không (thăm dò): phần lợi của tên thật không nhỏ đi ở câu anticommonsense và tên không đẩy về "không" ở đó; trên CaLM tên khiến model khẳng định tác động ở nơi không có. Chiều của tác động thì dữ liệu không kiểm được | 11.2, 11.3 |
| chỉ nhớ đề CLadder | phần lợi mất khi câu hỏi được kể bằng câu chuyện mới | không (đăng ký trước, ba họ model): câu chuyện mới giữ nguyên phần lợi; chính văn bản CLadder đáng nhiều nhất khoảng 5 điểm | 11.4 |

**Kết luận: model dùng cả hai nguồn, nhưng không theo cách một người suy luận nhân quả làm.** Tên thật giúp 11 tới 13 điểm, nhưng không phụ thuộc tác động có hợp lý hay không (thăm dò), và trên CaLM chúng khiến model khẳng định tác động ở nơi không có: tên làm model dễ nói "có tác động" hơn. Từ đồ thị, model lấy câu trả lời cho câu hỏi "có đường từ nguyên nhân tới kết quả không" và nhận nó làm tiền đề, kể cả khi đồ thị sai; hỏi thẳng thì nó đọc đúng chuyện có đường, nên đây là làm theo chứ không phải đọc nhầm (mục 12.3). Model có dùng đồ thị để chọn công thức tính hay không thì CLadder không cho kiểm (mục 12.5).

Ba họ model khác nhau chủ yếu ở mức **làm theo** đồ thị: Llama ít nhất, `gpt-5.6-luna` nhiều nhất (mục 15.3). Hai lưu ý. Thứ nhất, `gpt-5.6-luna` có dấu hiệu đi theo đồ thị sai cả khi đường vẫn còn (mục 15.2); đó là thăm dò trên một model, và công thức sai hiếm khi tính được, nên chỉ nói được là nó làm theo đồ thị nhiều hơn, chưa nói được là nó dùng cấu trúc sâu hơn. Thứ hai, đây là câu trả lời về **hành vi đo được** trên hai bộ đề cùng một khuôn câu, không phải về việc model "hiểu" hay "suy nghĩ" theo nghĩa nào khác: những chữ ấy không đo trực tiếp được.

---

## 17. Những gì đã rút lại

Một đề tài trung thực phải ghi lại những gì nó từng nói mà sai. Mười ba khẳng định đã rút:

1. "Năng lực sụp đổ trên từ vô nghĩa": file test không có câu hỏi (lỗi 5 của CLadder).
2. Con số tiêu đề đầu tiên trên 86 câu: co lại trên 490 câu, rồi không xác nhận trên câu mới.
3. "Có đồ thị thì lợi ích gấp đôi khi mất neo từ vựng".
4. Một lập luận chặn dưới cho độ rò của điều kiện không đồ thị, mà phép kiểm độ nhạy không đỡ.
5. "Đồ thị giúp nhiều hơn khi prior đúng": chỉ đúng trong một tầng.
6. "Khi estimand đổi, tác hại phẳng theo số cạnh": sai, giai đoạn xác nhận cho thấy nó tăng.
7. "Hiệu ứng tập trung ở nhóm đồ thị 4 cạnh": các nhóm không khác nhau.
8. "Khi prior đã mất thì từ thật hay không không quan trọng": từ thật không liên quan tệ hơn ký hiệu.
9. "Trên CaLM, tên thật đánh lừa khi câu hỏi ngược chiều câu chuyện": tác hại bằng hoặc lớn hơn ở câu không liên quan.
10. "Tên thật mang một prior đúng": phần lợi không nhỏ đi ở câu anticommonsense của CLadder (mục 11.2).
11. "Model dùng đồ thị để biết có đường, không để chọn công thức": phần sau không kiểm được, vì công thức của đồ thị sai hiếm khi tính được từ số trong đề (mục 12.5).
12. "Tên gợi ra một mối liên hệ, không gợi ra chiều của nó": vế sau không kiểm được, vì đồ thị CaLM không được dựng theo chiều ngoài đời của các tên (mục 11.3).
13. "Trên CaLM, H1 đảo chiều": trên CaLM ẩn danh không làm mất điểm, nên phép thử không áp dụng được (mục 13.2).

Thêm vào đó, câu "model suy luận đúng hơn GPT-4.1 khi không có đồ thị" được bỏ ngay trong ngày viết (mục 15.2). Ba lần, việc viết một script cho một bảng chưa có script đã đổi kết luận của bảng đó.

---

## 18. Số liệu tin được đến đâu

- **Mọi con số truy được về một dòng CSV.** Một lệnh (`bash scripts/run_analysis.sh`) sinh lại mọi bảng từ bản ghi thô, không gọi API, rồi chạy bốn cổng kiểm (mục 25): số trong tài liệu khớp CSV, mỗi khoảng tin cậy nằm cùng dòng với ước lượng của nó; các script tính cùng một đại lượng khớp nhau; kết luận không phụ thuộc seed; chạy lại ra y hệt từng byte.
- **Model không trôi.** Hỏi lại các prompt cũ, độ chính xác dịch -0,38 [-1,33 ; +0,55] trên 5.256 ô: không có dấu hiệu nhà cung cấp đổi model trong thời gian chạy.
- **Nhưng nhiệt độ 0 không tất định.** Hỏi lại, 15,0% câu trả lời lật (10,1% với `gpt-4.1`, 22,4% với nano). Phép so ghép cặp làm trung bình nhiễu này, nhưng đúng/sai của một câu trong một lần chạy không phải tính chất cố định của câu.
- **Bản ghi là chuẩn, không phải cache.** Ở 494 trên 91.398 ô, cache giữ một câu trả lời khác câu đã ghi (do một prompt từng bị gửi hai lần); mọi phân tích đọc bản ghi, và từ 24/09 code chặn được trường hợp này.
- **Mọi sai lệch so với bản đăng ký được báo**, kèm việc nó đổi gì (đến nay: không phán quyết nào).

---

## 19. Giới hạn

- **"Sai" mới chỉ là đảo cạnh** ở phần đăng ký trước; xoá cạnh, thêm cạnh giả chỉ có ở thăm dò (ở đó chúng khớp cùng cơ chế, mục 12.2).
- **Mọi prompt khẳng định đồ thị là đúng** ("The causal structure of this world is:"); chưa biết model có bớt tin một đồ thị được trình bày là "có thể sai" không.
- **Hai bộ đề cùng một khuôn câu**, đều sinh từ mẫu; chưa có câu hỏi nhân quả viết tự nhiên.
- **Model:** phần xác nhận trên họ GPT-4.1 (2025), Llama 3.3 70B (báo như lần lặp lại) và, ở B7, một model ở nhiệt độ 1; B6 và phép hỏi thẳng trên GPT-4.1 và Llama 3.3 70B; R1 chỉ ở phần thăm dò, 86 câu. Đây là các model đa dụng, không phải hệ thống được chọn vì đã tinh chỉnh chuyên biệt cho suy luận nhân quả.
- **Điều kiện "không đồ thị" còn rò cấu trúc** ở một phần câu (phương trình của câu phản thực tế tất định; câu báo biến ẩn); `RAW_CLEAN` xử lý phần sau.
- **Tên ẩn danh còn sót từ thật** ở 61,5% câu của một mẫu thăm dò (như chữ *male* ở ví dụ mục 6.3); ký hiệu được gán theo thứ tự vai trò cố định (biến can thiệp luôn là A). Thứ tự cố định có thể làm điều kiện ký hiệu dễ hơn và khiến phần lợi đo được của tên thật nhỏ đi, nhưng thiết kế hiện tại không định lượng được mức rò vai trò này.
- **Câu hỏi mới** là câu chưa hỏi, nhưng cùng câu chuyện và cùng họ đồ thị với CLadder. Bộ câu chuyện mới (mục 11.4) loại được việc nhớ câu chuyện của CLadder, nhưng là một bộ, viết sau khi đã biết kết quả B5, và giữ khuôn câu của CLadder. Phép kiểm tên nào mang phần lợi và câu mở đầu có phán quyết trên Llama và `gpt-5.6-luna`; trên GPT-4.1 lượt chạy dừng giữa chừng.
- **B6 và phép hỏi thẳng chưa chạy trên `gpt-5.6-luna`, và mỗi câu của B7 chỉ được hỏi một lần** ở nhiệt độ 1. Hai đợt này đã soạn xong (`prereg/drafts/`, không đưa lên repo) nhưng dừng lại khi key OpenAI chạm hạn mức.
- **Nhãn:** 118 câu của bản CSV (4 câu của B5, 1 câu của B6) không giải được từ chính câu hỏi; đề tài vẫn chấm theo nhãn công bố (mục 10).
- **Phép tách commonsense dựa trên 37 câu chuyện**; nó không loại được một tác động của độ hợp lý cỡ vài điểm (cận trên 4,53 điểm balanced accuracy).
- **Công thức của đồ thị sai hiếm khi tính được** từ số in trong đề, nên CLadder không kiểm được model có dùng tập điều chỉnh của đồ thị hay không (mục 12.5).
- **Phần thăm dò chạy hơn 200 phép kiểm**; chỉ các phép kiểm của các đợt đăng ký trước trong `prereg/` được cố định từ trước. Dấu thăm dò và Benjamini-Hochberg trong từng họ giúp minh bạch, nhưng không kiểm soát family-wise error trên toàn bộ dự án.

---

## 20. Đóng góp và ý nghĩa

**Bốn đóng góp:**

1. **Một câu trả lời có đăng ký trước cho câu hỏi "ngữ nghĩa hay cấu trúc"**: tên thật đáng 11 tới 13 điểm ở cả ba họ model, nhưng không như một prior nhân quả đúng (mục 11.2) và không do nhớ đề (mục 11.4); đồ thị đúng không bù được khi tên mất nghĩa (kết quả âm, ở cả ba họ model; trên CaLM phép thử không áp dụng được).
2. **Model làm theo đồ thị ở chỗ đồ thị tự quyết định đáp án** (xác nhận trên câu mới): tác hại của đồ thị sai nằm ở các phép đảo cắt mọi đường từ biến can thiệp tới biến kết quả; model dựa vào đồ thị, không chỉ nghe lời dặn, và đọc đúng đồ thị trước khi làm theo.
3. **Một cảnh báo phương pháp:** bậc thang "đảo k cạnh" trộn mức độ với thành phần mẫu; phải báo tỉ lệ phép làm hỏng thật sự đổi estimand ở từng mức.
4. **Tài nguyên:** tính lại độc lập toàn bộ 7.064 SCM của CLadder; năm lỗi, mỗi lỗi một lệnh tái lập; kiểm nhãn mọi câu của bản CSV; đáp án tính lại cho 1.600 câu ATE của CaLM; 37 câu chuyện mới kể lại câu hỏi CLadder với cùng đồ thị, số và nhãn.

**Gợi ý cho người xây hệ thống dùng đồ thị** (còn là giả thuyết):

| Tình huống | Gợi ý |
|---|---|
| câu hỏi chỉ cần số học trên số đã cho | không cần gắn đồ thị |
| đáp án chính là đồ thị | gắn |
| câu nhân quả nhiều bước, tên quen | lợi ích chưa xác lập, rủi ro một chiều: một đồ thị tự trích có thể lợi bất cập hại |
| không chắc chiều một cạnh | bỏ cạnh đó, đừng đoán |
| cạnh nằm trên đường từ biến can thiệp tới biến kết quả | kiểm kỹ nhất: đảo nó là lỗi nặng nhất |

---

## 21. Việc tiếp theo

- **Nhờ thầy hướng dẫn hoặc người trong ngành đọc và góp ý**: việc quan trọng nhất.
- **Một đợt đăng ký trước với đồ thị thiếu cạnh, thêm cạnh giả, và đồ thị ghi là "có thể sai"**, để chữ "sai" trong câu hỏi chính có đủ bằng chứng.
- **Hai đợt đã soạn, chờ nâng hạn mức key OpenAI:** B6 và phép hỏi thẳng trên `gpt-5.6-luna` (khoảng 6,3 USD), và hỏi `gpt-5.6-luna` thêm hai lần mỗi câu của B7 (khoảng 7,7 USD); làm xong ô cuối của GPT-4.1 ở mục 11.4 (khoảng 0,95 USD).
- **Hoàn thiện hồ sơ nộp bài:** paper camera-ready và bản ARR ẩn danh đã có; bước còn lại là nhận phản biện chuyên môn độc lập, chọn venue và điền thông tin chỉ dành cho camera-ready.

Danh sách việc chi tiết ở `plan.md`.

---

# Phần IV. Cho người muốn chạy lại

## 22. Cấu trúc repo

```
src/                   thư viện dùng chung
  cladder.py             nạp CLadder v1.5
  calm.py                benchmark thứ hai: câu ATE của CaLM, tính lại đáp án và mode
  lexical.py             đổi từ vựng (KEEP, PSEUDO, PERMUTE, SYMBOL, IRRELEVANT; PSEUDO_XY, PSEUDO_THIRD)
  new_stories.py         kể lại câu hỏi CLadder bằng 37 câu chuyện mới (bộ từ vựng NEWSTORY)
  perturb.py             làm hỏng đồ thị (đảo, xoá, thêm cạnh, xáo), loại mọi phép tạo chu trình
  noise.py               chèn câu nhiễu theo phân loại của NoisyCausal
  prompts.py             dựng các điều kiện RAW, ORACLE, PERTURB, PROSE, NAMES_ONLY, ...
  induce.py              cho model tự trích đồ thị
  runner.py              gọi API có cache, trần chi phí, dừng khi lỗi quá 1% hoặc hết credit
  stats.py               McNemar, bootstrap theo câu và theo ô

scripts/               66 script Python và 14 script shell, nhóm theo tiền tố
  pilot.py, induction.py, check_drift.py, calm_run.py, probe_direction.py
                         5 script GỌI API (tốn tiền nếu chưa có trong cache)
  verify_*, audit_cladder_arithmetic.py, ci_active_gold.py
                         kiểm chứng dữ liệu và nhãn CLadder
  analyze_*.py, pool_samples.py, classify_perturbations.py, ...
                         phân tích; mỗi script ghi một nhóm bảng trong results/
  analyze_confirmatory.py  6 phép kiểm của giai đoạn xác nhận, trên GPT-4.1 và (B7) gpt-5.6-luna
  analyze_calm.py          3 phép kiểm trên CaLM
  analyze_b5_vs_raw.py, analyze_calm_direction.py, analyze_answer_change.py, analyze_r1_chains.py
                         4 phân tích thăm dò trên dữ liệu có sẵn
  analyze_b6.py          5 phép kiểm của B6 (prereg/B6.md)
  analyze_b7.py          B7 so với GPT-4.1 trên cùng câu, theo cả họ và từng model, mô tả
  analyze_path_probe.py  hỏi thẳng chuyện có đường (PP2, PP3; ngay trong câu hỏi: PC1 tới PC3)
  analyze_names_premise.py  câu mở đầu và tên nào mang phần lợi (P1, P2, N1, N2)
  analyze_new_stories.py câu chuyện mới (S1 tới S3)
  analyze_induction.py  tái tạo các bảng induction từ raw CSV, không gọi API;
                        induction.py chỉ là bước thu thập dữ liệu có trả phí
  verify_sample_labels.py  kiểm nhãn mọi câu của bản CSV và của từng mẫu đã rút
  check_consistency.py, check_numbers.py, check_pipeline_order.py, verify_determinism.py
                         4 cổng kiểm (mục 25)
  run_analysis.sh        chạy lại toàn bộ phân tích, 55 bước, 0 USD
  run_*.sh               lệnh đúng của từng đợt chạy tốn tiền đã làm

prereg/                đăng ký trước, commit và push trước lượt gọi đầu tiên
  CONFIRMATORY.md        giai đoạn xác nhận trên câu CLadder mới (B5)
  CALM.md                benchmark thứ hai
  excluded_ids.txt       1.121 id CLadder đã dùng ở giai đoạn thăm dò
  B6.md                  B6: dựa vào đồ thị hay nghe lời dặn; tác hại nằm ở đâu
  excluded_ids_b6.txt    2.107 id loại khỏi mẫu B6 (thăm dò cộng mẫu xác nhận)
  B7.md                  B7: sáu phép kiểm của giai đoạn xác nhận trên gpt-5.6-luna
  R1_KEEP.md             R1 với tên quen (thăm dò, không phán quyết)
  PATH_PROBE.md          hỏi thẳng: đồ thị có đường từ X tới Y không (đồ thị đứng một mình)
  B6_LLAMA.md            B6 và hỏi thẳng trên Llama 3.3 70B
  PATH_PROBE_CONTEXT.md  hỏi chuyện có đường ngay trong câu hỏi đầy đủ
  NAMES_PREMISE.md       câu mở đầu, và tên nào mang phần lợi (Llama)
  NEW_STORIES.md         câu hỏi CLadder kể bằng câu chuyện mới
  FOLLOWUPS_FAMILIES.md  hai phép trên, trên gpt-5.6-luna và GPT-4.1
  B8.md                  đã soạn, chưa chạy

data/                  KHÔNG có trong repo, tải theo mục 23
  cladder/               9 file của CLadder v1.5
  calm/                  2 file dữ liệu của CaLM, ghim theo commit (ghi trong CALM_COMMIT.txt)

results/
  cladder/               bảng kết quả trên CLadder (CSV)
    raw/                   bản ghi từng câu trả lời của model; mọi bảng tính từ đây
      analysis_response_snapshot.csv
                           4.545 response tối thiểu cho phân tích chain và anomaly;
                           clone mới không cần thư mục cache/
    logs/                  log của các lần chạy tốn tiền
  calm/                  bảng kết quả trên CaLM
    raw/, logs/

docs/                  tài liệu nội bộ, không có trong repo
figures/               hình cho slide, sinh lại bằng make_figures.py
cache/                 cache câu trả lời API (khoảng 320 MB), không có trong repo
```

Quy ước đặt tên file kết quả: `pilot_raw_<mẫu><bộ từ vựng>.csv` là bản ghi thô của CLadder (mẫu `conf` là B5, `lunaconf` là B7, `b6` là B6), `calm_raw_<họ model><bộ từ vựng>.csv` là của CaLM. Hậu tố `_recap<N>` là các câu bị cắt ở trần token được hỏi lại với trần `N`.

---

## 23. Dữ liệu

### CLadder v1.5, vào `data/cladder/`

Phải tải từ **cả hai** nguồn, vì hai kênh mang hai bộ file khác nhau:

| File trong `data/cladder/` | Nguồn | Tên gốc |
|---|---|---|
| `cladder-meta.json` | [causalNLP/cladder](https://github.com/causalNLP/cladder), thư mục `data/` | `cladder-v1-meta-models.json` |
| `cladder-questions.json` | cùng trên | `cladder-v1-questions.json` |
| `full_v1.5_default.csv` | [HuggingFace causal-nlp/CLadder](https://huggingface.co/datasets/causal-nlp/CLadder), thư mục `data/` | giữ nguyên tên |
| `test-*-v1.5.csv` (6 file) | cùng trên | giữ nguyên tên |

Kiểm lại: `python scripts/verify_data_provenance.py` so từng byte với bản phát hành gốc và thoát mã 1 nếu lệch.

**Cảnh báo.** Cả sáu file `test-*-v1.5.csv` **không chứa câu hỏi**: 0,00% prompt có dấu `?`, trong khi `full_v1.5_default.csv` là 100%. Chấm điểm trên chúng cho ra khoảng 50% và trông y như một phát hiện về năng lực của model. `make_items` trong repo từ chối chạy trên dữ liệu thiếu câu hỏi.

### CaLM, vào `data/calm/`

Giấy phép Apache-2.0, ghim theo commit `1c1e93a` của [OpenCausaLab/CaLM](https://github.com/OpenCausaLab/CaLM). Tên file thay `/` bằng `__`:

```bash
C=1c1e93a80c3f9b3250bd79faf4dee8f8bc3479dd
for f in calm_dataset/intervention/average_treatment_effect/ATE-B_ATE-natural_EN.json \
         calm_lite_dataset/intervention/average_treatment_effect/ATE-B_ATE-natural_EN.json; do
  curl -sL -o "data/calm/$(echo $f | sed 's#/#__#g')" "https://raw.githubusercontent.com/OpenCausaLab/CaLM/$C/$f"
done
```

`scripts/analyze_calm.py` kiểm SHA-256 của cả hai file trước khi dùng.

---

## 24. Cài đặt và key

```bash
pip install numpy pandas scipy networkx matplotlib statsmodels openai
export PYTHONIOENCODING=utf-8          # bắt buộc trên Windows
```

Key đặt trong file `.env` ở thư mục gốc, **không bao giờ** dán vào chat hay commit:

```
OPENAI_API_KEY=sk-...
back_up=sk-...                 # key OpenAI dự phòng, tuỳ chọn
OPENROUTER_API_KEY=sk-or-...
```

Code đọc key OpenAI từ biến có tên trong `OPENAI_KEY_VAR` (mặc định `OPENAI_API_KEY`); `run_b6.sh` và `run_b7.sh` tự chuyển sang `back_up` khi key chính hết credit. Muốn đổi key thì sửa giá trị của đúng dòng đó, đừng thêm dòng thứ hai cùng tên.

---

## 25. Chạy lại phân tích (0 USD)

```bash
bash scripts/run_analysis.sh
```

Lệnh này chạy lại mọi file kết quả theo thứ tự phụ thuộc (thứ tự nằm trong `ORDER` của `scripts/check_pipeline_order.py`), từ bản ghi thô trong `results/*/raw/`, không gọi API. Kết thúc phải là `hard failures: 0`.

Script tự đặt `NO_API=1`, nên `runner.make_client` sẽ dừng ngay nếu một bước vô tình định tạo API client. `induction.py` không nằm trong pipeline vì đó là bước thu thập có trả phí; `analyze_induction.py` chỉ đọc `induction_raw.csv`. Phân tích chuỗi suy luận, dấu hiệu bất thường, sensitivity của path-probe và chain của DeepSeek-R1 đọc `analysis_response_snapshot.csv` trên clone mới, đồng thời kiểm đủ mọi response trước khi ghi kết quả. Snapshot có 5.239 response và chỉ ba cột `cache_key`, `model`, `text`; 4.696/4.698 đáp án có thể đối chiếu khớp bản ghi chấm điểm. Hai dòng lịch sử còn lại có cache và bản ghi CSV bất đồng, được định danh cố định trong code và báo công khai; cổng kiểm sẽ dừng nếu xuất hiện bất đồng thứ ba hoặc một trong hai dòng thay đổi.

Phép thử phát hành phải dùng một `git clone` thật, không chép cả thư mục làm việc vì cách đó có thể mang theo file bị ignore. Chỉ chép `data/` đã tải riêng vào clone, chạy `verify_data_provenance.py`, rồi chạy pipeline với `NO_API=1`; không chép `cache/`, `.env`, preregistration chưa duyệt hay tài liệu nội bộ.

Bốn bước cuối là **cổng kiểm**:

| Cổng | Kiểm gì |
|---|---|
| `check_consistency.py` | cùng một đại lượng tính ở hai script phải bằng nhau; kết luận phải giữ qua 5 seed bootstrap |
| `check_numbers.py` | mọi con số trong tài liệu phải truy được về một dòng CSV; mỗi khoảng tin cậy phải nằm cùng dòng với ước lượng của nó |
| `check_pipeline_order.py` | không script nào đọc một file trước khi script ghi nó chạy |
| `verify_determinism.py` | chạy lại phải ra đúng từng byte |

Các phân tích đăng ký trước tự kiểm trước khi đọc dữ liệu mới: `analyze_confirmatory.py` phải tái lập đúng sáu dòng đã công bố trên mẫu `n600`, `analyze_b6.py` hai dòng thăm dò, `analyze_calm.py` phải khớp 100/100 nhãn mà CaLM công bố, `analyze_b7.py` mọi dòng GPT-4.1 đã công bố, `analyze_names_premise.py` hai ô `KEEP` và `PSEUDO` của Llama, và `analyze_new_stories.py` H3b của từng họ model.

---

## 26. Chạy thí nghiệm tốn tiền

Mọi lượt gọi được cache theo `sha256(model, nhiệt độ, prompt)`, nên chạy lại không tốn thêm và một lần chạy bị ngắt sẽ tiếp tục từ chỗ dừng. Quy trình bắt buộc:

1. **Đăng ký trước** (nếu kết quả dùng làm bằng chứng): viết `prereg/<tên>.md`, commit và push.
2. **Ước tính chi phí:** thêm `--dry-run` vào lệnh `pilot.py` hoặc `calm_run.py`; không gửi gì.
3. **Duyệt:** tác giả xem bảng chi phí và đồng ý.
4. **Lượt gọi thử:** gửi một lượt nhỏ để đọc số dư thật của tài khoản.
5. **Chạy với trần cứng** `--max-usd`: trần tính cho mọi lần thử của một lệnh; chạm trần thì dừng hẳn.

Lệnh đúng của từng đợt đã chạy nằm trong `scripts/run_*.sh`, kèm chi phí thật trong phần chú thích đầu file. Chi phí từng đợt ở phụ lục B.

---

## 27. Quy ước

- Mọi con số trong tài liệu đến từ một lần chạy thật và phải qua `check_numbers.py`.
- Chỉ dùng dấu gạch nối thường, không dùng gạch ngang dài.
- Code viết tiếng Anh, tài liệu nội bộ viết tiếng Việt, file đăng ký trước viết tiếng Anh.
- File đăng ký trước không bao giờ được sửa sau khi commit; sai lệch được báo kèm kết quả.
- Mỗi commit có message `update`.

---

# Phụ lục

## A. Bảng thuật ngữ nhanh

| Thuật ngữ | Nghĩa trong đề tài |
|---|---|
| ATE | tác động nhân quả trung bình: nếu buộc can thiệp thì kết quả đổi bao nhiêu |
| ETT, NDE, NIE | tác động trên nhóm được can thiệp; tác động trực tiếp; tác động gián tiếp qua biến trung gian |
| backdoor (cửa sau) | cách tính tác động bằng cách so trong từng nhóm của biến gây nhiễu |
| bootstrap | bốc lại câu hỏi nhiều lần để đo độ dao động của một con số |
| CaLM | bộ đề thứ hai, 520 câu ATE |
| CLadder | bộ đề chính, sinh từ SCM |
| DAG | đồ thị có hướng không chu trình |
| DiD | hiệu của hiệu: đồ thị đúng có làm nhỏ cái giá của việc ẩn danh không |
| đăng ký trước | viết và công bố phép kiểm trước khi có dữ liệu |
| estimand | công thức cần tính; do đồ thị quyết định |
| H1 tới H4, C1 tới C3, M1 tới M3, R1, R2 | tên các giả thuyết đã đăng ký trước (mục 8.4) |
| prior | kiến thức sẵn có mà tên biến gợi ra |
| pp | điểm phần trăm |
| SCM | mô hình nhân quả cấu trúc: đồ thị cộng bảng xác suất |
| TOST | phép kiểm tương đương: chứng minh một hiệu nằm trong một biên cho trước |
| `KEEP`, `PERMUTE`, `IRRELEVANT`, `SYMBOL`, `PSEUDO` | năm bộ tên biến (mục 6.3) |
| `RAW`, `ORACLE`, `DR_k1..3`, ... | các điều kiện đồ thị (mục 6.2) |

## B. Câu hỏi thường gặp

**Sao phần lớn thí nghiệm dùng GPT-4.1, không dùng model mới nhất?** Vì thiết kế cần nhiệt độ 0 và ba cỡ model cùng họ để so; họ GPT-4.1 đáp ứng cả hai và rẻ. Model mới nhất được kiểm riêng ở B7.

**Sao `gpt-5.6-luna` chạy ở nhiệt độ 1?** Model này không nhận nhiệt độ 0. Điều đó thêm nhiễu lấy mẫu vào câu trả lời, nên mọi so sánh với GPT-4.1 được ghi là mô tả.

**"GPT-4.1" trong bảng là model nào?** Nếu không ghi cụ thể, là trung bình của ba model `gpt-4.1-nano`, `gpt-4.1-mini`, `gpt-4.1` trên từng câu. Mức trung bình này bị nano kéo lệch ở những phép so liên quan tới chiều cạnh, nên khi so với một model khác phải đọc theo từng model (mục 15.2).

**Vì sao không chỉ báo độ chính xác, mà báo hiệu ghép cặp?** Vì độ khó giữa các câu chênh nhau rất nhiều; so cùng một câu dưới hai điều kiện loại được phần chênh đó. Nhãn sai thì không tự triệt tiêu trong hiệu ghép cặp (nó đảo dấu đóng góp của câu đó), nên đề tài kiểm thẳng nhãn của mọi câu đã rút (mục 10).

**Một kết quả "không xác nhận" có nghĩa là sai không?** Không hẳn. Nó nghĩa là trên câu mới, với quy tắc đã định trước, bằng chứng không đủ. Với H1, ước lượng nhỏ hơn một nửa con số thăm dò và khoảng tin cậy chứa 0, nên đề tài coi kết luận ban đầu là không đứng.

**Có cách nào biết các con số không bị chỉnh cho đẹp?** File đăng ký trước có thời điểm trên GitHub trước lượt gọi đầu tiên; mọi bảng sinh lại được bằng một lệnh; cổng `check_numbers.py` từ chối mọi con số trong tài liệu không khớp một dòng CSV.

**Đề tài tốn bao nhiêu tiền?** Chi phí thật từng đợt, từ 24/09/2026:

| Đợt | Tài khoản | Chi phí thật |
|---|---|---|
| `DR_k2`/`DR_k3`, `NAMES_ONLY`, `SCRAMBLE`, bậc thang trên `n600` | OpenAI | 15,62 USD |
| Kiểm độ trôi | OpenAI | 5,54 USD |
| `RAW_CLEAN` và kiểm độ trôi cho `price400`, `lex` | OpenAI | 2,53 USD |
| Llama 3.3 70B (B1) | OpenRouter | khoảng 1,09 USD |
| DeepSeek-R1 (B2) | OpenRouter | khoảng 3,10 USD |
| Giai đoạn xác nhận (B5) | OpenAI | 16,75 USD, cộng phần không đo được của một công cụ khác |
| CaLM, Llama | OpenRouter | khoảng 0,35 USD |
| CaLM, GPT-4.1 | OpenAI | 5,53 USD |
| B6 (9,31 + 9,15) và phép hỏi thẳng chiều (0,23) | OpenAI | 18,69 USD |
| B7, `gpt-5.6-luna` | OpenAI | 3,83 USD |
| B5 trên Llama 3.3 70B | OpenRouter | 0,98 USD |
| DeepSeek-R1 trên `KEEP` | OpenRouter | 2,49 USD |
| Hỏi thẳng chuyện có đường | OpenAI | 2,63 USD |
| B6 và hỏi thẳng trên Llama 3.3 70B | OpenRouter | 1,14 USD |
| Hỏi thẳng ngay trong câu hỏi đầy đủ | OpenAI | 1,85 USD |
| Câu mở đầu và tên nào mang phần lợi (Llama) | OpenRouter | 0,22 USD |
| Câu chuyện mới | OpenAI 1,14 USD, OpenRouter 0,06 USD | 1,20 USD |
| Hai phép trên, trên `gpt-5.6-luna` và GPT-4.1 (GPT-4.1 dừng ở ô cuối) | OpenAI | 4,38 USD |
| Tên snapshot của ba model GPT-4.1 | OpenAI | dưới 0,01 USD |
