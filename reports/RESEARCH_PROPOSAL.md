# ĐỀ CƯƠNG NGHIÊN CỨU

## Ngữ nghĩa hay cấu trúc? Mô hình ngôn ngữ sử dụng tên biến và đồ thị nhân quả như thế nào khi trả lời câu hỏi nhân quả

**Tác giả:** Nguyễn Dương Hiếu, Nguyễn Đại Quân, Trương Hoàng Tùng, Triệu Hải Đăng Trình  
**Đơn vị:** Trường Đại học Kinh tế Quốc dân, Hà Nội  
**Email:** [EMAIL]

## 1. Tóm tắt

Các benchmark suy luận nhân quả thường mô tả biến bằng những từ có nghĩa như *hút thuốc*, *điều trị* và *hồi phục*. Vì vậy, một câu trả lời đúng có thể phản ánh suy luận từ cấu trúc nhân quả được nêu trong câu hỏi, nhưng cũng có thể đến từ liên hệ ngữ nghĩa mà mô hình đã học trong quá trình huấn luyện. Nghiên cứu này tách hai nguồn tín hiệu đó bằng một thiết kế can thiệp chéo trên cùng câu hỏi. Trục thứ nhất thay đổi tên biến giữa tên gốc, từ thật không liên quan, tên hoán vị, ký hiệu và từ vô nghĩa. Trục thứ hai thay đổi cấu trúc được cung cấp giữa không có đồ thị, đồ thị đúng và đồ thị bị đảo từ một đến ba cạnh. Thiết kế được triển khai trên CLadder và CaLM, với ba họ mô hình từ hai nhà phát triển.

Nghiên cứu trả lời ba vấn đề chính. Thứ nhất, tên biến thật mang lại lợi thế bao nhiêu và lợi thế đó đến từ tri thức nhân quả đúng, việc nhớ câu chuyện benchmark, hay đơn giản từ việc các biến can thiệp và kết quả là những từ có nghĩa. Thứ hai, mô hình sử dụng đồ thị được cung cấp đến mức nào, đặc biệt khi đồ thị sai. Thứ ba, đồ thị đúng có thể thay thế phần thông tin bị mất khi tên biến bị ẩn danh hay không.

Bằng chứng hiện có cho thấy tên thật hơn ký hiệu khoảng 11-13 điểm phần trăm trong cả ba họ mô hình. Lợi thế vẫn tồn tại trên các câu chuyện mới và tập trung chủ yếu ở tên biến can thiệp và biến kết quả. Đồ thị sai gây hại chủ yếu khi phép đảo cạnh xóa mọi đường có hướng từ can thiệp đến kết quả, khiến đồ thị ngụ ý "không có tác động" mà không cần tính toán. Mô hình thường đọc đúng cấu trúc này nhưng vẫn nhận đồ thị làm tiền đề. Ngược lại, chưa có bằng chứng xác nhận rằng đồ thị đúng bù được phần mất do ẩn danh tên biến. Kết quả cho thấy độ chính xác trên benchmark nhân quả có thể trộn lẫn suy luận cấu trúc, neo từ vựng và sự phục tùng một cấu trúc được khẳng định trong prompt.

**Từ khóa:** mô hình ngôn ngữ lớn, suy luận nhân quả, đồ thị nhân quả, lexical prior, benchmark robustness, pre-registration.

## 2. Bối cảnh và ý nghĩa nghiên cứu

Một mô hình trả lời đúng câu hỏi "hút thuốc có làm tăng khả năng ung thư không?" có thể áp dụng quy tắc suy luận nhân quả lên mô hình cấu trúc, hoặc chỉ dựa vào liên hệ quen thuộc giữa hai khái niệm. Hai cơ chế tạo cùng một điểm số nhưng có khả năng chuyển giao rất khác nhau. Cơ chế thứ nhất có thể áp dụng cho biến trừu tượng và miền mới. Cơ chế thứ hai phụ thuộc vào tên gọi và phân phối ngôn ngữ đã gặp.

Vấn đề này quan trọng cả về đánh giá lẫn ứng dụng. Trong benchmark, lexical prior có thể làm tăng điểm mà không chứng minh được năng lực suy luận nhân quả. Trong ứng dụng, một LLM có thể được cung cấp DAG do chuyên gia xây dựng, do thuật toán học cấu trúc sinh ra hoặc do chính mô hình trích xuất. Nếu mô hình nhận một đồ thị sai làm tiền đề, lỗi cấu trúc có thể truyền thẳng vào kết luận nhân quả.

Đề tài vì vậy không chỉ hỏi mô hình có trả lời đúng hay không. Nó hỏi thông tin nào làm thay đổi câu trả lời, loại lỗi cấu trúc nào gây hại, và liệu phản ứng đó có phù hợp với đại lượng nhân quả mà câu hỏi yêu cầu hay không.

## 3. Cơ sở lý thuyết và tổng quan nghiên cứu

### 3.1. Suy luận nhân quả và thang nhân quả

Theo Pearl (2009) và Bareinboim et al. (2022), các câu hỏi nhân quả nằm trên ba bậc: liên kết, can thiệp và phản thực tế. CLadder (Jin et al., 2023) sinh câu hỏi có/không từ mô hình nhân quả cấu trúc trên mười họ đồ thị và bao phủ cả ba bậc. CaLM (Chen et al., 2024) mở rộng đánh giá sang nhiều tác vụ, trong đó có câu hỏi hiệu ứng điều trị trung bình trên DAG ngẫu nhiên.

Đối với câu hỏi hiệu ứng, đồ thị có thể xác định tập điều chỉnh, đường front-door hoặc việc hoàn toàn không tồn tại đường có hướng từ can thiệp đến kết quả. Trường hợp cuối đặc biệt quan trọng: không có đường có hướng ngụ ý tác động bằng không mà không cần sử dụng các xác suất trong câu hỏi.

### 3.2. Suy luận hay tái hiện tri thức đã học

Kıcıman et al. (2024) cho thấy LLM có thể đạt kết quả cao trên nhiều tác vụ nhân quả. Ngược lại, Zečević et al. (2023) lập luận rằng mô hình có thể "nói ngôn ngữ nhân quả" mà không thực hiện suy luận nhân quả thực chất. Chi et al. (2024) tìm thấy giới hạn trên một corpus mới, còn Corr2Cause (Jin et al., 2024) kiểm tra khả năng suy ra nhân quả từ các phát biểu tương quan.

Ngoài lĩnh vực nhân quả, nội dung quen thuộc làm thay đổi hiệu năng suy luận (Lampinen et al., 2024), và các biến thể phản thực tế có thể làm giảm mạnh kết quả dù cấu trúc logic giữ nguyên (Wu et al., 2024). Những phát hiện này tạo cơ sở cho việc xem tên biến như một treatment thực nghiệm thay vì một chi tiết trình bày trung tính.

### 3.3. Các benchmark và khung đánh giá gần đây

| Công trình | Phạm vi | Quan hệ với đề tài |
|---|---|---|
| CLadder (Jin et al., 2023) | Câu hỏi sinh từ SCM trên ba bậc nhân quả | Nguồn câu hỏi chính; nghiên cứu tính lại mô hình và can thiệp vào tên cùng đồ thị |
| CaLM (Chen et al., 2024) | Bộ đánh giá nhân quả đa tác vụ | Benchmark thứ hai để kiểm tra khả năng chuyển giao |
| Caliper (Yu và Zhou, 2026) | Thay tên biến CLadder bằng placeholder | Đo lexical gap nhưng không cung cấp đồ thị đúng hoặc sai |
| Vernier (Yu, 2026) | Phân tích và huấn luyện để thu hẹp lexical gap | Tập trung vào biểu diễn, không đan chéo tên với đồ thị được cung cấp |
| Kasetty et al. (2024) | Cung cấp đồ thị và thay tên giữa tên thật, tên hoán đổi và tên ngẫu nhiên | Đề tài mở rộng thành bậc thang năm điều kiện tên và đồ thị đúng, vắng, sai |
| CausalGraph2LLM (Sheth et al., 2025) | Truy vấn trên đồ thị được mã hóa bằng ngôn ngữ | Gần với trục cấu trúc nhưng không tách đồng thời ảnh hưởng của tên biến |
| NoisyCausal (Xu và Fu, 2026) | Làm hỏng đồ thị bằng xóa, thêm và đảo cạnh | Tạo động lực nghiên cứu loại nhiễu, nhưng liều nhiễu chưa được tách khỏi việc estimand có đổi hay không |
| CausalDS (Leban và Sun, 2026) | Agent phân tích dữ liệu trong bối cảnh SCM | Đánh giá quy trình phân tích rộng hơn thay vì can thiệp ghép cặp trong cùng câu hỏi |
| SD-SCM (Bynum và Cho, 2025) | Dùng mô hình ngôn ngữ làm cơ chế cấu trúc để sinh phân phối quan sát, can thiệp và phản thực | Bổ sung góc nhìn dùng LLM bên trong SCM, trong khi đề tài kiểm tra LLM đọc một SCM được cung cấp |
| Linear-LLM-SCM (Yamaoka et al., 2026) | Yêu cầu LLM suy ra hệ số SCM tuyến tính khi DAG đã biết | Liên quan trực tiếp đến độ nhạy trước cấu trúc và ngữ nghĩa trong miền liên tục |
| InterveneBench (Shi et al., 2026) | Thiết kế nghiên cứu can thiệp trong bối cảnh xã hội thực, không có DAG cho sẵn | Mở rộng sang thiết kế nghiên cứu đầu cuối; khác với can thiệp có kiểm soát của đề tài |
| CausalVerify (Zhang et al., 2026) | Thực thi phân tích do LLM viết và kiểm tra khả năng khôi phục estimand | Bổ sung đánh giá dựa trên thực thi thay cho chỉ chấm câu trả lời bằng văn bản |

### 3.4. Khoảng trống nghiên cứu

Các công trình hiện có chưa giải quyết đồng thời năm khoảng trống:

1. Chưa có thiết kế đan chéo tên biến với đồ thị đúng, vắng và sai trên cùng câu hỏi để tách ngữ nghĩa khỏi cấu trúc.
2. Chưa rõ mô hình phản ứng với đồ thị sai vì thực sự sử dụng cấu trúc, vì phục tùng câu lệnh, hay vì tin một đồ thị được prompt khẳng định là đúng.
3. Liều làm hỏng tính theo số cạnh có thể trộn mức độ sai với thành phần mẫu, vì một phép đảo có thể giữ nguyên hoặc thay đổi identifying functional.
4. Chưa rõ lợi thế của tên thật phản ánh prior nhân quả đúng, việc nhớ câu chuyện benchmark hay chỉ việc can thiệp và kết quả được gọi bằng từ có nghĩa.
5. Nhãn và lời giải của CLadder được dùng rộng rãi nhưng chưa được kiểm toán toàn bộ từ các SCM nguồn.

## 4. Mục tiêu nghiên cứu

### 4.1. Mục tiêu tổng quát

Xác định mức độ mà LLM dựa vào ngữ nghĩa của tên biến và cấu trúc nhân quả được cung cấp, đồng thời mô tả cơ chế khiến một đồ thị đúng hoặc sai thay đổi câu trả lời.

### 4.2. Mục tiêu cụ thể

1. Định lượng lợi thế của tên biến thật so với các mức loại bỏ hoặc làm sai lệch ngữ nghĩa.
2. Đo tác động của đồ thị đúng và đồ thị bị đảo cạnh trong từng điều kiện tên biến.
3. Kiểm tra liệu đồ thị đúng có bù được chi phí của việc ẩn danh tên biến hay không.
4. Phân loại phép làm hỏng theo việc nó giữ hay thay đổi identifying functional và đáp án được đồ thị ngụ ý.
5. Xác định liệu mô hình đọc sai đồ thị hay đọc đúng nhưng nhận nó làm tiền đề.
6. Kiểm tra khả năng khái quát qua benchmark, họ mô hình và câu chuyện mới.
7. Kiểm toán các đại lượng và nhãn công bố của CLadder.

## 5. Câu hỏi nghiên cứu và giả thuyết

### 5.1. Câu hỏi nghiên cứu

- **RQ1 - Ngữ nghĩa và cấu trúc:** Đồ thị đúng thêm được gì và có bù được phần mất khi tên biến bị ẩn danh không?
- **RQ2 - Cơ chế sử dụng đồ thị:** Mô hình đi theo đồ thị sai trong những trường hợp nào, và phản ứng này đến từ cấu trúc, câu lệnh hay khẳng định thẩm quyền trong prompt?
- **RQ3 - Nội dung của lexical prior:** Tên biến mang prior nhân quả đúng, thông tin về vai trò biến, ký ức về benchmark hay lợi ích chung của từ có nghĩa?
- **RQ4 - Đo mức sai của đồ thị:** Số cạnh bị làm hỏng có phải thước đo hợp lệ, hay cần phân loại theo identifying functional và đường có hướng từ can thiệp đến kết quả?
- **RQ5 - Khả năng khái quát:** Các hiệu ứng có giữ qua họ mô hình, benchmark và câu chuyện mới không?

### 5.2. Giả thuyết chính

| Mã | Giả thuyết | Đại lượng kiểm định |
|---|---|---|
| H1 | Đồ thị đúng làm giảm chi phí của việc ẩn danh tên biến | DiD = [(KEEP - PSEUDO) dưới RAW] - [(KEEP - PSEUDO) dưới ORACLE] > 0 |
| H2 | Với tên ẩn danh, đồ thị đúng chính xác hơn đồ thị đảo một cạnh | acc(ORACLE) - acc(DR_k1) > 0 |
| H3a | Tên hoán vị không hại hơn từ thật không liên quan quá 5 điểm | TOST cho IRRELEVANT - PERMUTE trong [-5, +5] |
| H3b | Tên thật chính xác hơn ký hiệu | acc(KEEP) - acc(SYMBOL) > 0 |
| H4 | Khi phép đảo thay đổi identifying functional, độ chính xác giảm theo số cạnh đảo | Hệ số dốc theo k < 0 |
| C1-C3 | Lặp lại H1, H2 và hiệu ứng tên thật trên CaLM | Kiểm định riêng theo benchmark và họ mô hình |

Các phân tích về vị trí của hiệu ứng, loại câu hỏi, commonsense, chuỗi suy luận và khác biệt giữa từng model được xác định là thăm dò trừ khi có đăng ký riêng.

## 6. Dữ liệu và đối tượng nghiên cứu

### 6.1. CLadder

Nguồn chính là CLadder v1.5, gồm 10.112 câu hỏi có/không trên 10 họ đồ thị. Câu hỏi bao phủ liên kết, can thiệp và phản thực tế. Dữ liệu được chia theo họ đồ thị và bậc nhân quả, sau đó lấy mẫu tất định. Mẫu xác nhận loại toàn bộ 1.121 ID đã xuất hiện trong giai đoạn hình thành giả thuyết.

| Mẫu | Số câu | Câu nhân quả | Vai trò |
|---|---:|---:|---|
| `lex` | 174 | 86 | Khám phá bậc thang từ vựng |
| `n600` | 580 | 292 | Kiểm tra độ ổn định khi mở rộng mẫu |
| `price400` | 399 | 199 | Phân tích liều nhiễu trên bảy họ đủ cạnh |
| Mẫu xác nhận | 986 | 484 | Kiểm định đăng ký trước trên câu chưa dùng |

Ba nhóm câu hỏi được phân biệt vì đồ thị có vai trò khác nhau:

- Nhóm số học bậc 1 gồm `marginal` và `correlation`, nơi câu hỏi đã cho đủ số cần dùng.
- Nhóm nhận dạng `backadj`, nơi đồ thị gần như trực tiếp là đáp án.
- Nhóm nhân quả gồm `ate`, `ett`, `nde`, `nie`, phản thực tất định, `collider_bias` và `exp_away`, nơi cấu trúc có thể dẫn một phép tính nhiều bước.

### 6.2. CaLM

Nghiên cứu sử dụng 520 câu ATE có tên thật và câu chuyện tự nhiên từ 92 câu chuyện của CaLM. Các câu được sinh trên DAG ngẫu nhiên 3-5 nút. Nhãn được tính lại từ đồ thị và xác suất, đồng thời đối chiếu với 100 nhãn mà CaLM công bố.

### 6.3. Mô hình

Panel chính gồm họ GPT-4.1, Llama 3.3 70B và `gpt-5.6-luna`, đại diện cho ba họ mô hình từ hai nhà phát triển. DeepSeek-R1 được dùng trong một phân tích thăm dò về chuỗi suy luận. Các kết luận theo họ được báo riêng; trung bình họ GPT-4.1 không được diễn giải như một model duy nhất.

## 7. Thiết kế thực nghiệm

### 7.1. Can thiệp vào tên biến

| Điều kiện | Can thiệp | Thông tin bị loại hoặc làm sai |
|---|---|---|
| `KEEP` | Giữ tên gốc | Không |
| `IRRELEVANT` | Thay bằng từ thật thuộc miền không liên quan | Prior đúng của tên gốc |
| `PERMUTE` | Hoán vị chính các tên trong câu | Gán prior vào sai vai trò |
| `SYMBOL` | Thay bằng chữ cái | Tư cách từ thật và nội dung từ vựng |
| `PSEUDO` | Thay bằng pseudoword | Nội dung từ vựng nhưng vẫn giữ hình thức một token giống tên |

Hai can thiệp bổ sung định vị nguồn lợi của tên thật. `PSEUDO_XY` chỉ ẩn danh biến can thiệp và kết quả. `PSEUDO_THIRD` chỉ ẩn danh các biến còn lại. Điều kiện `NEWSTORY` kể lại cùng đồ thị, số liệu, loại câu hỏi và nhãn trong một miền mới, với toàn bộ từ riêng của câu chuyện được thay.

### 7.2. Can thiệp vào cấu trúc

| Điều kiện | Nội dung |
|---|---|
| `RAW` | Loại các câu mô tả cấu trúc khỏi prompt gốc |
| `ORACLE` | Thêm đồ thị đúng dưới dạng các cạnh |
| `DR_k1`, `DR_k2`, `DR_k3` | Đảo tương ứng 1, 2 hoặc 3 cạnh nhưng giữ DAG |
| `NAMES_ONLY` | Giữ khối trình bày và tên biến nhưng bỏ cạnh |
| `ORACLE_NI`, `PERTURB_NI` | Giữ đồ thị nhưng bỏ câu lệnh yêu cầu sử dụng nó |
| `RAW_OPEN` | Bỏ mệnh đề đóng "không có yếu tố hay quan hệ nào khác" |

Thiết kế đan chéo tên và cấu trúc giữ nguyên câu hỏi, số liệu và nhãn trong mỗi cặp. Vì mọi khối đồ thị vẫn mở đầu bằng câu khẳng định "The causal structure of this world is:", nhánh không có câu lệnh chỉ tách được ảnh hưởng của mệnh lệnh trực tiếp, không tách được niềm tin vào một đồ thị được khẳng định là đúng.

### 7.3. Phân loại đồ thị sai

Mỗi phép làm hỏng được phát lại đúng theo seed và đối chiếu với prompt đã gửi. Phép đảo được phân loại theo ba tầng:

1. Có giữ identifying functional hay không.
2. Nếu functional đổi, đáp án được đồ thị sai ngụ ý có đổi hay không.
3. Phép đảo có xóa toàn bộ đường có hướng từ can thiệp đến kết quả hay không.

Với ATE và ETT, việc không còn đường có hướng ngụ ý hiệu ứng bằng không. Với NDE, NIE và phản thực tất định, phân loại còn xét việc cạnh trên đường nhân quả có bị thay đổi hay không.

### 7.4. Kiểm tra cách mô hình đọc đồ thị

Mỗi đồ thị trong nghiên cứu cơ chế được hỏi lại bằng câu hỏi trực tiếp về việc có tồn tại đường có hướng từ X đến Y. Một biến thể giữ nguyên câu chuyện, xác suất và đồ thị của câu hỏi gốc nhưng thay câu hỏi nhân quả bằng câu hỏi về đường. Hai phép đo phân biệt lỗi đọc cấu trúc với việc đọc đúng nhưng chấp nhận cấu trúc sai làm tiền đề.

## 8. Kế hoạch phân tích thống kê

Đơn vị ghép cặp là câu hỏi. Với CaLM và các phân tích lexical phụ thuộc câu chuyện, bootstrap theo câu chuyện để giữ các câu dùng chung tên trong cùng cụm. Mỗi ước lượng sử dụng 4.000 bootstrap draws và khoảng phân vị (Efron và Tibshirani, 1993).

- Phép kiểm xác nhận dùng Holm trong từng họ giả thuyết được đăng ký trước, với mức alpha toàn họ bằng 0,05. Các họ phân tích thăm dò ban đầu dùng Benjamini-Hochberg trong từng họ đã định nghĩa.
- Phép kiểm tương đương dùng hai phép kiểm một phía với biên ±5 điểm và báo khoảng 90% tương ứng.
- Mọi kết luận chính được kiểm tra qua năm seed bootstrap. Nếu phán quyết đổi theo seed, kết quả được ghi là sát ngưỡng.
- Câu trả lời không đọc được được xử lý theo quy tắc đã đăng ký và kèm phân tích độ nhạy.
- Các phân tích thăm dò được đánh dấu riêng. Chúng không được hiệu chỉnh chung trên toàn dự án và chỉ được diễn giải như bằng chứng tạo giả thuyết.

H1 là difference-in-differences ở cấp câu hỏi:

`DiD_i = [(KEEP - PSEUDO) dưới RAW] - [(KEEP - PSEUDO) dưới ORACLE]`.

DiD dương nghĩa là đồ thị đúng làm giảm chi phí của việc ẩn danh. Không được xem việc chưa bác bỏ giả thuyết không là bằng chứng tương đương nếu chưa có TOST đăng ký trước.

## 9. Bằng chứng thực nghiệm

### 9.1. Tên thật tạo lợi thế ổn định nhưng không chứng minh một prior đúng

H3b được xác nhận trong cả ba họ: `KEEP - SYMBOL` bằng +11,61 điểm [+8,33; +14,92] với GPT-4.1, +13,02 [+9,50; +16,53] với `gpt-5.6-luna` và +11,23 [+6,57; +15,89] với Llama 3.3 70B. Với GPT-4.1, hiệu ứng nằm chủ yếu ở câu có nhãn Có, nhưng balanced accuracy vẫn tăng +11,42 [+8,23; +14,65], nên đây không chỉ là một dịch chuyển ngưỡng trả lời.

Phép tách commonsense không cho thấy lợi thế nhỏ hơn khi tên gợi ra tác động khó tin. Trên 37 câu chuyện, balanced-accuracy gain là +10,68 ở nhóm commonsense và +11,83 ở nhóm anticommonsense; chênh lệch -1,15 [-6,96; +4,53]. Kết quả không chứng minh rằng tên thật mang prior nhân quả đúng. Nó phù hợp hơn với việc từ có nghĩa giúp mô hình xử lý quan hệ giữa biến can thiệp và kết quả.

Trên các câu chuyện mới, tên thật vẫn hơn ký hiệu ở cả ba họ: +11,09 [+7,70; +14,52] với GPT-4.1, +15,73 [+10,97; +20,50] với Llama và +10,54 [+5,94; +15,02] với `gpt-5.6-luna`. Điều này loại được cách giải thích dựa trên việc nhớ nguyên câu chuyện CLadder, nhưng không loại được ảnh hưởng của khuôn câu vì câu chuyện mới vẫn giữ template của benchmark.

Khi chỉ ẩn danh biến can thiệp và kết quả, độ chính xác giảm +14,26 [+9,52; +19,33] với Llama và +12,81 [+8,41; +16,70] với `gpt-5.6-luna`. Khi chỉ ẩn danh các biến còn lại, hiệu ứng không được xác nhận và không nhất quán về chiều. Lợi thế của tên thật vì vậy tập trung ở hai biến xác định câu hỏi hiệu ứng.

Trên CaLM, tên thật lại giảm độ chính xác: -7,33 [-9,58; -5,15] với GPT-4.1 và -6,63 [-10,90; -2,66] với Llama. Tác hại tập trung ở câu không có đường nhân quả, nơi tên thật làm mô hình trả lời Có nhiều hơn. Kết quả cho thấy tên có nghĩa có thể giúp trên một benchmark và gây false positive trên benchmark khác.

### 9.2. Đồ thị sai gây hại khi nó trực tiếp quyết định đáp án

Trong nghiên cứu cơ chế trên 335 câu ATE và ETT mới, phép đảo cắt mọi đường từ X đến Y gây giảm -27,42 điểm [-32,14; -22,48] với họ GPT-4.1 và -18,27 [-23,49; -12,89] với Llama. Khi so với phép đảo đổi đáp án nhưng vẫn giữ đường, chênh lệch là -30,60 [-36,66; -24,60] và -19,02 [-26,57; -11,76].

Bỏ câu lệnh "Use this causal structure when reasoning" không loại hiệu ứng: mức giảm còn -20,85 [-24,78; -16,91] với GPT-4.1 và -16,33 [-21,36; -11,28] với Llama. Vì câu mở đầu vẫn khẳng định đồ thị là cấu trúc của thế giới, kết quả chứng minh hiệu ứng không chỉ do mệnh lệnh trực tiếp, nhưng chưa tách được sự tuân theo cấu trúc khỏi niềm tin vào một đồ thị được khẳng định là đúng.

Khi được hỏi trực tiếp, các model GPT-4.1 đọc đúng gần như toàn bộ đồ thị cắt đường mà chúng trả lời đúng định dạng. Trên chính các ô đọc đúng, tác hại vẫn là -31,25 [-36,59; -25,61]. Khi câu hỏi về đường được đặt trong đầy đủ ngữ cảnh câu hỏi gốc, tác hại trên ô đọc đúng là -30,51 [-35,82; -24,97]. Mô hình không chủ yếu thất bại vì không nhìn thấy cấu trúc; nó nhìn thấy việc không còn đường và sử dụng điều đó như một tiền đề.

Các xác suất trong câu mâu thuẫn với đồ thị ở 29 trong 307 phép đảo cắt đường. Mô hình vẫn theo đồ thị ở 68,10% các trường hợp này. Kết quả phù hợp với cơ chế dùng đồ thị ở nơi đồ thị cho một đáp án không cần tính toán.

### 9.3. Số cạnh đảo trộn liều với thành phần mẫu

Một phép đảo duy nhất giữ nguyên identifying functional trong khoảng một phần tư trường hợp, trong khi phép đảo hai hoặc ba cạnh gần như luôn thay đổi functional trên mẫu nghiên cứu. Đồng thời, xác suất cắt mọi đường X đến Y tăng theo số cạnh đảo. Vì vậy, độ dốc theo số cạnh không thể tự động được diễn giải là tác hại cận biên của "một đơn vị sai".

Sau khi giới hạn ở các câu mà functional thay đổi, H4 được xác nhận với GPT-4.1 và `gpt-5.6-luna`, nhưng không với Llama. Phân tích ở cấp phép đảo cho thấy phần lớn tác hại đến từ trường hợp đáp án được đồ thị ngụ ý đổi, đặc biệt khi đường nhân quả bị cắt. Các nghiên cứu làm hỏng đồ thị vì vậy cần báo đồng thời số cạnh, thay đổi functional và trạng thái đường X đến Y.

Việc mô hình có lấy đúng adjustment formula từ đồ thị sai hay không không thể kiểm tra đáng tin cậy trên CLadder. Khi phép đảo giữ đường nhưng thay tập điều chỉnh, chỉ 20,59% trường hợp có đủ số trong câu để tính công thức của đồ thị sai. Thiếu dữ liệu cần thiết không phải bằng chứng rằng mô hình không sử dụng tập điều chỉnh.

### 9.4. Đồ thị đúng chưa thay thế được tên biến

H1 không được xác nhận trong bất kỳ họ mô hình nào: +2,67 [-1,15; +6,54] với GPT-4.1, +0,00 [-4,13; +4,34] với `gpt-5.6-luna` và +1,56 [-4,02; +6,93] với Llama. Các khoảng tin cậy vẫn cho phép bù một phần, nhưng không hỗ trợ kết luận rằng đồ thị đúng thay thế được thông tin từ tên.

Trên CaLM, H1 không áp dụng theo cùng cách vì ẩn danh không làm giảm độ chính xác. Ở đó, đồ thị đúng chủ yếu gỡ thiên lệch trả lời Có do tên thật tạo ra. Việc một model-level result dương xuất hiện sau khi xem dữ liệu không thay đổi kết luận xác nhận ở cấp họ.

### 9.5. Kiểm toán dữ liệu CLadder

Toàn bộ 7.064 SCM được dựng lại và 66.824 đại lượng được đối chiếu. Năm lỗi tái lập được gồm phép nhân sai các xác suất biên của nút cha, lỗi lan sang các estimand ở họ `arrowhead`, hai lỗi trong lời giải `marginal` và sáu file test không chứa câu hỏi hoàn chỉnh.

Trên bản CSV 10.112 câu dùng trong nghiên cứu, 36 nhãn đi theo một giá trị công bố sai. Ngoài ra, 118 câu không thể được giải chỉ từ số được in trong câu vì làm tròn, thiếu xác suất hoặc số đã làm tròn dẫn sang phía đối diện của ngưỡng. Trong mẫu xác nhận chính, năm câu thuộc một trong hai nhóm này, nên mức ảnh hưởng tối đa lên trung bình là 1,03 điểm. Nghiên cứu giữ nhãn công bố để so sánh với literature và báo riêng sensitivity cùng audit.

## 10. Độ tin cậy, minh bạch và khả năng tái lập

Các phép kiểm xác nhận được đóng băng trong `prereg/` trước lượt gọi đầu tiên của từng nghiên cứu. Mã phân tích tái lập các con số thăm dò dùng để xây giả thuyết trước khi đọc dữ liệu xác nhận. Mọi sai lệch so với đăng ký được báo cùng kết quả thay vì bị hợp thức hóa sau khi xem dữ liệu.

Mỗi câu trả lời được lưu ở cấp response. Snapshot công khai chứa khóa prompt, model và nguyên văn output cần cho các phân tích chuỗi suy luận. Pipeline offline tự đặt `NO_API=1`, chạy 51 script phân tích và bốn cổng kiểm:

1. Mọi đại lượng trong tài liệu phải truy được về một dòng kết quả.
2. Các script tính cùng đại lượng phải đồng ý.
3. Thứ tự pipeline phải bảo đảm file được tạo trước khi được đọc.
4. Chạy lại phải tái tạo các file kết quả từng byte.

Pipeline có 55 bước, không gọi API và có thể chạy trên clone sạch sau khi người dùng tải riêng dữ liệu CLadder và CaLM rồi kiểm checksum. Hướng dẫn tái lập nằm trong `WALKTHROUGH.md`.

## 11. Đóng góp khoa học

1. **Thiết kế nhận dạng:** một phép can thiệp chéo tên biến và đồ thị trên cùng câu hỏi, giúp tách lexical anchoring khỏi phản ứng với cấu trúc được cung cấp.
2. **Kết quả về ngữ nghĩa:** bằng chứng đăng ký trước rằng tên thật hơn ký hiệu trong ba họ mô hình, tồn tại trên câu chuyện mới và tập trung ở tên biến can thiệp cùng kết quả.
3. **Kết quả về cấu trúc:** bằng chứng rằng mô hình đi theo đồ thị sai chủ yếu khi đồ thị tự quyết định "không có tác động", kể cả khi mô hình đọc đúng đồ thị.
4. **Khuyến nghị đo lường:** số cạnh làm hỏng không đủ mô tả mức sai; benchmark cần báo thay đổi identifying functional, đáp án được ngụ ý và trạng thái đường nhân quả.
5. **Tài nguyên kiểm toán:** phép tính lại độc lập CLadder, danh mục lỗi có thể tái lập, kiểm tra toàn bộ nhãn CSV, nhãn CaLM tính lại và bộ 37 câu chuyện mới.
6. **Thực hành an toàn:** một đồ thị do chuyên gia hoặc agent cung cấp không nên được xem là scaffold vô hại; sai đường can thiệp đến kết quả có thể trở thành kết luận không có hiệu ứng mà mô hình chấp nhận.

## 12. Giới hạn và đe dọa đối với tính hợp lệ

- CLadder và CaLM đều được sinh theo template; CaLM còn sử dụng khuôn gần CLadder. Kết quả chưa đại diện cho mọi văn bản nhân quả tự nhiên.
- Panel gồm ba họ mô hình từ hai nhà phát triển. Nghiên cứu đánh giá các mô hình đa dụng, không tuyển chọn hệ thống được tinh chỉnh chuyên biệt cho suy luận nhân quả.
- Nghiên cứu 3 và phép dò đường chạy trên GPT-4.1 và Llama, chưa chạy trên `gpt-5.6-luna`. DeepSeek-R1 chỉ có mẫu thăm dò nhỏ.
- Mọi prompt có đồ thị đều khẳng định "The causal structure of this world is:". Bỏ câu lệnh sử dụng đồ thị không tách được phản ứng với cấu trúc khỏi niềm tin vào lời khẳng định đó.
- Phép dò đường thay câu hỏi nhân quả bằng câu hỏi về đường. Nó đo việc đọc đồ thị trong cùng ngữ cảnh, không quan sát trực tiếp trạng thái nội bộ khi mô hình trả lời câu hỏi nhân quả.
- Câu chuyện mới loại được việc nhớ câu chuyện CLadder nhưng chỉ gồm một bộ, được viết sau khi kết quả chính đã biết và vẫn giữ template.
- Phân tích commonsense chỉ có 37 câu chuyện và không loại được một tác động plausibility nhỏ hơn khoảng 4,53 điểm balanced accuracy.
- Điều kiện ẩn danh vẫn giữ các từ của câu chuyện ngoài bảng ánh xạ biến. `SYMBOL` gán chữ theo thứ tự vai trò cố định, có thể làm ký hiệu dễ hơn và khiến lợi thế ước lượng của tên thật mang tính bảo thủ.
- `gpt-5.6-luna` chạy ở nhiệt độ 1 với một câu trả lời mỗi câu. API cũng không hoàn toàn tất định ở nhiệt độ 0.
- Holm kiểm soát family-wise error trong từng họ phép kiểm đăng ký trước, không trên toàn bộ hơn 200 phân tích thăm dò. Các kết quả thăm dò chỉ có vai trò định hướng giả thuyết.
- Một số câu CLadder thiếu số cần cho công thức của đồ thị sai. Vì vậy, dữ liệu hiện tại không trả lời được liệu mô hình có dùng adjustment set do đồ thị cung cấp hay không.

## 13. Hướng nghiên cứu tiếp theo

Ba mở rộng có giá trị khoa học cao nhất là:

1. Thay câu mở đầu khẳng định bằng một đồ thị được giới thiệu như giả thuyết có thể sai, đăng ký trước phép so sánh với prompt hiện tại.
2. Ngẫu nhiên hóa ánh xạ chữ cái sang vai trò để định lượng role leakage của điều kiện `SYMBOL`.
3. Xây một benchmark nhỏ trong đó cả đồ thị đúng và đồ thị sai đều có đủ số để tính adjustment formula, nhằm phân biệt việc sử dụng đường đi với việc sử dụng identifying functional đầy đủ.

Các mở rộng này phải được xem là nghiên cứu mới. Chúng không được dùng để diễn giải lại hồi tố các treatment và kết quả hiện có.

## 14. Đạo đức nghiên cứu

Nghiên cứu sử dụng benchmark công khai và API mô hình, không thu thập dữ liệu cá nhân và không có người tham gia. Các lỗi dữ liệu được báo upstream trước khi công bố. Kết quả được trình bày ở cấp hệ thống và không được dùng để suy luận về cá nhân. Artifact cần giữ giấy phép của nguồn dữ liệu, tách dữ liệu không được phép phát hành lại và bảo đảm bản nộp ẩn danh không chứa tên, URL, issue hoặc commit hash nhận diện tác giả.

## Tài liệu tham khảo

1. Bareinboim, E., Correa, J. D., Ibeling, D., và Icard, T. (2022). On Pearl's hierarchy and the foundations of causal inference. Trong *Probabilistic and Causal Inference: The Works of Judea Pearl*, 507-556. ACM.
2. Benjamini, Y., và Hochberg, Y. (1995). Controlling the false discovery rate. *Journal of the Royal Statistical Society: Series B*, 57(1), 289-300.
3. Bynum, L. E. J., và Cho, K. (2025). Language models as causal effect generators. *EMNLP 2025*, 2096-2115.
4. Chen, S., và cộng sự (2024). Causal evaluation of language models. arXiv:2405.00622.
5. Chi, H., và cộng sự (2024). Unveiling causal reasoning in large language models: Reality or mirage? *NeurIPS 2024*.
6. Efron, B., và Tibshirani, R. J. (1993). *An Introduction to the Bootstrap*. Chapman & Hall/CRC.
7. Jin, Z., và cộng sự (2023). CLadder: Assessing causal reasoning in language models. *NeurIPS 2023*.
8. Jin, Z., và cộng sự (2024). Can large language models infer causation from correlation? *ICLR 2024*.
9. Kasetty, T., và cộng sự (2024). Evaluating interventional reasoning capabilities of large language models. *NeurIPS 2024 Workshop on Causality and Large Models*.
10. Kıcıman, E., Ness, R., Sharma, A., và Tan, C. (2024). Causal reasoning and large language models: Opening a new frontier for causality. *Transactions on Machine Learning Research*.
11. Lampinen, A. K., Dasgupta, I., và cộng sự (2024). Language models, like humans, show content effects on reasoning tasks. *PNAS Nexus*, 3(7), pgae233.
12. Leban, A., và Sun, Y. (2026). CausalDS: Benchmarking causal reasoning in data-science agents. arXiv:2607.08093.
13. Pearl, J. (2009). *Causality: Models, Reasoning, and Inference*, 2nd ed. Cambridge University Press.
14. Sheth, I., Fatemi, B., và Fritz, M. (2025). CausalGraph2LLM: Evaluating LLMs for causal queries. *Findings of NAACL 2025*, 2076-2098.
15. Shi, S., và cộng sự (2026). InterveneBench: Benchmarking LLMs for intervention reasoning and causal study design in real social systems. arXiv:2603.15542.
16. Wu, Z., và cộng sự (2024). Reasoning or reciting? Exploring the capabilities and limitations of language models through counterfactual tasks. *NAACL 2024*.
17. Xu, Z., và Fu, Y. (2026). NoisyCausal: A benchmark for evaluating causal reasoning under structured noise. *ACL 2026*. arXiv:2605.04313.
18. Yamaoka, K., Mukherjee, S., Gärtner, T., Selby, D. A., Konigorski, S., Hüllermeier, E., Bengs, V., và Vollmer, S. J. (2026). Linear-LLM-SCM: Benchmarking LLMs for coefficient elicitation in linear-Gaussian causal models. arXiv:2602.10282.
19. Yu, Z. (2026). Vernier: Probing representational misalignment behind lexical gaps in causal reasoning. arXiv:2606.15733.
20. Yu, Z., và Zhou, S. (2026). Caliper: Probing lexical anchors versus causal structure in LLMs. arXiv:2606.04915.
21. Zečević, M., Willig, M., Dhami, D. S., và Kersting, K. (2023). Causal parrots: Large language models may talk causality but are not causal. *TMLR*.
22. Zhang, Y., Correia, R., Parra, I. M., và Xie, Y. (2026). CausalVerify: End-to-end verification of causal analyses by language models. arXiv:2609.07944.
