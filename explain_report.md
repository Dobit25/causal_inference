# Giải thích & Tóm lược Đầy đủ Bản thảo Nghiên cứu (`report_draft.pdf`)

> **Mục đích tài liệu này:** Thay thế hoàn toàn việc mở file `reports/paper/report_draft.pdf` khi bạn đang làm việc từ xa. Tài liệu giữ nguyên **toàn bộ cấu trúc, lập luận, công thức toán học, số liệu thực nghiệm, 8 bảng biểu (Bảng 1–6 & A1–A2), mô tả trực quan 3 hình vẽ (Hình 1–3) và 13 tài liệu tham khảo** của bản thảo tiếng Việt chuẩn TMLR (khóa sổ ngày 09/12/2026), đồng thời lồng ghép các khung **"Giải thích trực giác"** để bạn dễ dàng nắm lại mạch tư duy khi rà soát nghiên cứu hoặc chuẩn bị thảo luận với Mentor.

---

## Thông tin định danh bản thảo

- **Tiêu đề bản thảo:** *Định hướng Nhân quả Chọn lọc từ Dữ liệu Quan sát và Văn bản: Ranh giới Đánh đổi Hai chiều giữa Nhất quán CPDAG và Niềm tin Ngôn ngữ*
- **Chuẩn định dạng:** Cấu trúc nộp tạp chí *Transactions on Machine Learning Research (TMLR)* — phiên bản Tiếng Việt phục vụ Mentor Review (bản nộp chính thức TMLR sẽ ẩn danh hai chiều bằng tiếng Anh).
- **Hồ sơ đăng ký trước (Preregistration):** OSF Post-DEV Amendment **`DOI 10.17605/OSF.IO/G5FXJ`** (`https://osf.io/g5fxj/`), nối tiếp chuỗi 3 mốc trước đó trên OSF gồm Pre-DEV OSF #1 (`cjby9`), Amendment 0 (`wcfr6`), và Amendment 1 (`atcsk`).
- **Trạng thái thực nghiệm:** `GATE_2_COMPLETE_BENCHMARK_TRADEOFF_LOCKED` (đã chạy một lần duy nhất và chấm điểm khẳng định trên toàn bộ 80 cảnh `TEST` độc lập).

---

## Đọc nhanh trong 2 phút: Bức tranh tổng thể & Câu chuyện chính của bài báo

Nếu bạn cần nhớ nhanh toàn bộ linh hồn của nghiên cứu chỉ trong vài đoạn văn, đây là mạch cốt lõi:

1. **Bài toán thực tế:** Khi chỉ có **dữ liệu quan sát**, các thuật toán khám phá nhân quả (như `BOSS`, `PC`, `FGES`) chỉ tìm ra được **CPDAG** — trong đó một phần cạnh được định hướng bắt buộc (`compelled`), còn phần lớn cạnh còn lại vẫn vô hướng (`reversible`) vì cùng thuộc một lớp tương đương Markov (dữ liệu không thể phân biệt $A \to B$ hay $B \to A$). Hơn nữa, ở cỡ mẫu hữu hạn, ngay cả mũi tên `compelled` mà thuật toán thống kê tự tin vẽ ra vẫn có thể sai. Ngược lại, nếu để **LLM đọc văn bản** tự quyết toàn bộ đồ thị nhân quả, LLM dễ tạo ra chu trình phi lý, bịa cạnh không có trong dữ liệu, và đặc biệt là **tin mù quáng** nếu văn bản chứa thông tin sai lệch.

2. **Giải pháp đề xuất — Khung `P1V5`:** Thay vì ép ra một đồ thị đầy đủ bằng mọi giá, `P1V5` vận hành theo triết lý **công bố có chọn lọc với kiểm chứng chéo hai chiều**:
   - Giữ **bất biến đồ thị cha thống kê (`Single-BOSS` CPDAG)**: văn bản tuyệt đối không được thêm cạnh ngoài khung thống kê hay tự ý lật ngược mũi tên `compelled`.
   - Chỉ hỏi LLM trên các cặp cạnh nằm trong khung thống kê dưới **tên biến trung tính** (chống học thuộc lòng).
   - Áp dụng **hai chốt bảo vệ**: (i) mũi tên `compelled` của thống kê *chỉ được công bố* nếu văn bản xác nhận đúng cùng chiều (`compelled confirmation`), giúp chặn lỗi của thuật toán thống kê; (ii) các cạnh `reversible` chỉ được định hướng nếu việc thêm cả **nhóm đồng hạng (tie group)** vẫn mở rộng thành một DAG hợp lệ cùng lớp Markov (không tạo chu trình, không sinh thêm collider mới), và **cấm tuyệt đối lan truyền đóng Meek** để không tự suy diễn thêm cạnh chưa được văn bản nhắc tới.

3. **Phát hiện bất ngờ nhưng cực kỳ thuyết phục (Ranh giới đánh đổi hai chiều):**
   - **Trên văn bản sạch 100% (`Cell A`):** Theo đúng quy tắc đăng ký trước khắt khe, `P1V5` **không vượt trội có ý nghĩa thống kê** ở 0/3 đối chứng RQ1 và 0/2 đối chứng RQ2. Lý do rất trung thực: các LLM thế hệ mới cuối 2026 (`gpt-5.4-mini` và `claude-haiku-5.5`) khi đọc văn bản sạch đã tự lọc các bẫy ngữ nghĩa gần như hoàn hảo (`LLM-only` đạt **0/267 lỗi**, **0% UDR**), nên không còn dư địa rủi ro để giảm thêm dưới 0%. Tuy nhiên, so với các thuật toán thống kê thuần (rủi ro 18,07%–34,85%), ghép ngây thơ `Naive hybrid` (rủi ro 29,22% và **25% số đồ thị có chu trình**), hay khi tắt chốt xác nhận compelled (`confirmation_off`, rủi ro nhảy vọt **13,8 lần** từ **1,33%** lên **18,44%**), `P1V5` tỏ ra vượt trội rõ rệt — chặn được **165/167 lỗi compelled** của `Single-BOSS` và giải quyết cạnh bất định Markov đạt độ chính xác **99,10%** (110/111).
   - **Khi văn bản bị tiêm 227 khẳng định sai ngược chiều thật (`Cell B`):** Bức tranh lập tức **đảo chiều**. `LLM-only` bị lừa gần như tuyệt đối, công bố nhầm **226/227 (99,6%)** câu sai và khiến rủi ro tăng vọt lên **53,55%** (sai hơn nửa số cạnh công bố). Trong khi đó, nhờ hai chốt bảo vệ dựa trên CPDAG bất biến, `P1V5` chỉ để lọt **69/227 (30,4%)** câu bịa, kéo rủi ro giảm hơn **21 điểm phần trăm** xuống còn **32,39%** (chặn 88,3% lỗi trái `compelled` và chặn 100% [42/42] xung đột cục bộ theo nhóm đồng hạng).
   - **Tái lập đa họ mô hình & chi phí siêu rẻ:** Thí nghiệm độc lập trên `anthropic/claude-haiku-5.5` (40 cảnh phân tầng, chạy dưới chế độ Zero Data Retention, tổng chi phí chỉ **0,0925 USD**) lặp lại y hệt quy luật trên: Cell A đạt **0/117 lỗi (0%)**, còn trên Cell B cắt rủi ro từ **52,75%** (`LLM-only`) xuống **31,78%** (`P1V5`) với lợi ích $\Delta\text{pAURC} = +0,2516$ và cận dưới bootstrap 98,33% đạt **$+0,1658 > 0$** (thắng ở 10.000/10.000 lượt).

---

## Tóm tắt (Abstract)

Bản thảo mở đầu bằng việc xác định mâu thuẫn trung tâm: phát hiện nhân quả từ dữ liệu quan sát chỉ dừng ở lớp tương đương Markov (CPDAG), còn việc để LLM tự định hướng toàn bộ đồ thị dễ biến bất định thống kê hoặc sai lệch văn bản thành khẳng định sai và chu trình phi lý. Khung **P1V5** giải quyết bằng cách giữ bất biến CPDAG cha (`Single-BOSS` là chuẩn chính; `Constrained-BOSS` là điểm phụ), chỉ truy vấn LLM trên khung cạnh ước lượng bằng tên biến trung tính, yêu cầu xác nhận cùng chiều với cạnh `compelled`, kiểm tra mở rộng DAG hợp lệ theo nhóm đồng hạng mà không dùng đóng Meek, và chấm đường cong rủi ro–độ phủ bằng công thức kỳ vọng rời rạc chính xác.

Toàn bộ thực nghiệm được đăng ký trước đầy đủ trên OSF, hiệu chuẩn ngưỡng bác bỏ qua 147.098 nghiên cứu mô phỏng rỗng (`PASS_VERIFY`), thẩm định mù hai người đạt 0/150 sai lệch nhãn đồng thuận (Cohen's $\kappa = 0,9752$; Gwet's AC1 $= 0,9761$), khóa $m^* = 1$ trên 40 cảnh DEV, rồi đánh giá một lần trên 80 cảnh TEST độc lập (1.357 cạnh thật) dưới hai điều kiện ghép cặp **Cell A** (văn bản sạch kèm 5 tầng bẫy ngữ nghĩa) và **Cell B** (tiêm 227 khẳng định sai theo 3 mức lý thuyết `GT-i/ii/iii`). Tóm tắt nêu rõ cả kết quả âm/NA trung thực trên Cell A (0/3 RQ1, 0/2 RQ2) lẫn bản đồ đánh đổi ba chiều trên Cell A, Cell B và Tier 2(b) (`claude-haiku-5.5`).

---

## Chương 1. Giới thiệu

### 1.1. Bối cảnh và ba rào cản của nghiên cứu 2023–2026

Khám phá cấu trúc nhân quả từ dữ liệu quan sát là bài toán **nhận diện bộ phận** (*partial identification*): nhiều DAG khác nhau có thể sinh cùng một phân phối xác suất (tạo thành *Markov equivalence class*, MEC), biểu diễn gọn bằng CPDAG gồm các cạnh định hướng bắt buộc (`compelled`) và cạnh bất định chiều (`reversible`). Khi cỡ mẫu hữu hạn, ngay cả cạnh `compelled` do thuật toán ước lượng cũng có thể sai chiều hoặc là cạnh giả, còn cạnh `reversible` thì dữ liệu đơn thuần không thể phân biệt.

Tài liệu giai đoạn 2023–2026 chỉ ra **ba rào cản nghiêm trọng** khi đưa LLM vào khám phá nhân quả:
1. **Học thuộc (Memorization / Contamination):** Trên các mạng chuẩn có tên biến quen thuộc (như mạng y tế kinh điển), điểm số cao của LLM nhiều khi chỉ phản ánh trí nhớ từ tập huấn luyện chứ không phải suy luận từ bằng chứng.
2. **Sinh đồ thị tự do thiếu kiểm soát:** Cho LLM tự do xuất toàn bộ đồ thị dễ tạo ra chu trình nhân quả phi lý và bịa ra các cạnh không tồn tại trong dữ liệu.
3. **Thiết kế bảo vệ một chiều:** Các phương pháp lai hiện tại thường hoặc tin mù quáng vào mũi tên `compelled` của thống kê rồi chỉ dùng LLM điền cạnh vô hướng, hoặc chỉ kiểm thử trên văn bản sạch mà bỏ qua kịch bản văn bản chứa khẳng định sai.

### 1.2. Ba câu hỏi nghiên cứu (RQ1, RQ2, RQ3)

- **RQ1 (Rủi ro chọn lọc trên văn bản sạch — Cell A):** Ở cùng miền độ phủ chấp nhận, lớp phủ chọn lọc `P1V5 (Single-BOSS)` có giảm rủi ro định hướng sai so với `Bootstrap-BOSS CPDAG directional`, `LLM-only` (cùng số mẫu $m^*$), và `LLM-as-prior` (5 ngưỡng lồng nhau nạp vào `Tetrad Knowledge`) hay không?
- **RQ2 (Bảo vệ hai trục — Cell A & Cell B):**
  - *Trục A (Lọc nhiễu ngữ nghĩa trên văn bản sạch):* `P1V5` có giảm tỷ lệ công bố nhầm trên các tầng không hỗ trợ (`UDR`) so với `LLM-only` và bộ luật `Parser/rule` tại cùng sản lượng đúng $C_{\text{match}}$ không?
  - *Trục B (Chống khẳng định sai trên văn bản bị tiêm lỗi — Cell B):* Khung CPDAG bất biến chặn được bao nhiêu lỗi theo từng lớp chèn lý thuyết (`GT-i`, `GT-ii`, `GT-iii`) và theo từng chốt vận hành thực tế?
- **RQ3 (Chi phí danh nghĩa & Tính ổn định liên họ mô hình):** Chi phí API danh nghĩa cho mỗi hướng nhân quả đúng là bao nhiêu, và bức tranh đánh đổi trên có tái lập trên một họ LLM hoàn toàn khác (`anthropic/claude-haiku-5.5` dưới chế độ Zero Data Retention) không?

### 1.3. Bốn đóng góp chính

1. **Kiến trúc lớp phủ bất biến `P1V5`:** Tách bạch khung thống kê, đọc hiểu có kiểm chứng chéo hai chiều và loại bỏ hoàn toàn suy diễn bắc cầu Meek khỏi đầu ra.
2. **Quy trình kiểm định đăng ký trước 4 tầng đầu tiên:** Kết hợp hiệu chuẩn FWER trên 147.098 nghiên cứu mô phỏng rỗng, công thức kỳ vọng đồng hạng rời rạc chính xác (pAURC và siêu bội âm), và thẩm định mù hai người độc lập (0/150 flip).
3. **Chứng minh định lượng hiện tượng đảo chiều hiệu quả hai phía:** Trên văn bản sạch cuối năm 2026, `LLM-only` đạt gần như 0% lỗi nhưng sụp đổ ngay lập tức khi văn bản có sai sót (rủi ro 53,55%); ngược lại, tắt xác nhận `compelled` làm rủi ro tăng 13,8 lần (từ 1,33% lên 18,44%).
4. **Bảng đánh đổi đa mô hình công khai & tái lập hoàn toàn:** Kèm chuỗi hash SHA-256, cache API đầy đủ và tập hạt giống hậu công bố niêm phong.

---

## Chương 2. Công trình liên quan

Chương này định vị `P1V5` trong ba dòng nghiên cứu chính:

1. **Học cấu trúc CPDAG và tối ưu hoán vị:** Đi từ các thuật toán kinh điển như `PC` (Spirtes và cs., 2000), `GES`/`FGES` (Chickering, 2002), quy tắc đóng Meek (1995), thuật toán mở rộng nhất quán Dor–Tarsi (1992) đến thuật toán hiện đại `BOSS` (*Best Order Score Search*; Andrews và cs., 2023) trong `Tetrad`, vượt trội hơn tối ưu liên tục kiểu `NOTEARS` (Zheng và cs., 2018) vì tôn trọng bất định Markov. Với dữ liệu tuyến tính phi-Gauss (Shimizu và cs., 2006), điểm `BasisFunctionBicScore` trong `BOSS` khai thác thêm bất đối xứng phân phối nhưng vẫn giữ bất định khi tín hiệu yếu.
2. **LLM với vai trò chuyên gia không hoàn hảo trong nhân quả:** Kıcıman và cs. (2024) ghi nhận kết quả cao của LLM trên benchmark cổ điển, nhưng Jin và cs. (2024, *Corr2Cause*) và các khảo sát 2025–2026 cho thấy điểm số sụt giảm mạnh khi ẩn tên biến để chống rò rỉ dữ liệu. Các hướng lai 2025–2026 như *Causal Order* (Vashishtha và cs., ICLR 2025) hay các tác tử đề xuất can thiệp chọn lọc (*RAUMA*) đều tránh cho LLM tự kết luận toàn đồ thị. `P1V5` tiến xa hơn khi lượng hóa rủi ro ở **cả hai phía**: lỗi từ văn bản sai lẫn lỗi từ mũi tên `compelled` thống kê sai.
3. **Dự đoán chọn lọc và đánh giá khi có đồng hạng:** Kế thừa khung *risk–coverage* của Geifman & El-Yaniv (2017), nhưng chỉ ra một bẫy kỹ thuật rất hay bị bỏ qua: khi điểm tự tin LLM hoặc xác suất bootstrap bị bão hòa, sẽ xuất hiện các nhóm đồng hạng (*tie groups*) rất lớn; mọi cách phá hòa ngẫu nhiên hay theo bảng chữ cái đều gây thiên lệch. `P1V5` xử lý triệt để bằng công thức kỳ vọng rời rạc chính xác cho pAURC và phân phối siêu bội âm cho UDR tại điểm dừng $C_{\text{match}}$.

---

## Chương 3. Phương pháp `P1V5`

### Mô tả trực quan Hình 1 — Kiến trúc hệ thống `P1V5`

Trong file PDF, **Hình 1** là sơ đồ luồng 4 cột từ trái sang phải minh họa cách dữ liệu quan sát và văn bản đi qua hai chốt kiểm chứng chéo để tạo ra 4 trạng thái công bố trên lớp phủ CPDAG bất biến. Dưới đây là sơ đồ tái hiện trung thực kiến trúc Hình 1:

```mermaid
flowchart LR
    subgraph C1["Cột 1: Đầu vào ghép cặp"]
        D["1a. Dữ liệu quan sát<br/>N = 1.000 dòng / cảnh<br/>8–20 biến, phi-Gauss<br/>(dùng chung Cell A & B)"]
        T["1b. Văn bản ghép cặp<br/>Tên trung tính (phủ 60% cạnh)<br/>Qwen2.5-7B + Audit 0/150 flip<br/>• Cell A: Sạch (2 hỗ trợ + 5 bẫy)<br/>• Cell B: Tiêm 227 lỗi GT-i/ii/iii"]
    end

    subgraph C2["Cột 2: Hai tầng ước lượng độc lập"]
        S["2a. Tầng Thống kê Bất biến<br/>• Parent chính: Single-BOSS CPDAG<br/>  (TEST: 800 compelled, 617 reversible)<br/>• Bootstrap-BOSS (B=200) → s_ij<br/>• Hội đồng 3/5 → Constrained-BOSS<br/>• Khung hỏi: Single ∪ Constrained"]
        L["2b. Trình đọc Ngữ nghĩa P1 (m*=1)<br/>• Tier 1: gpt-5.4-mini (reasoning=med)<br/>• Tier 2(b): claude-haiku-5.5 (ZDR)<br/>• Chỉ hỏi cặp trong khung thống kê<br/>• Đầu ra: A→B | B→A | ABSTAIN<br/>  + tự tin v ∈ {1..5} (JSON Tier-1)"]
    end

    subgraph C3["Cột 3: Hai chốt kiểm chứng chéo"]
        G1["Chốt 1: Compelled Confirmation<br/>Cạnh compelled của Single-BOSS<br/>CHỈ công bố nếu P1 khớp cùng chiều.<br/>• Chặn 165/167 lỗi BOSS (Cell A)<br/>• Chặn 88,3% tiêm GT-i (Cell B)"]
        G2["Chốt 2: Nhất quán Nhóm Đồng hạng<br/>Xếp hạng từ điển: (v, s_ij)<br/>Duyệt đồng thời cả nhóm tie:<br/>kiểm tra mở rộng DAG hợp lệ (Dor–Tarsi)<br/>CẤM lan truyền đóng Meek<br/>• Chặn 42/42 xung đột đảo chiều<br/>• Reversible đạt 99,10% (110/111)"]
    end

    subgraph C4["Cột 4: Lớp phủ Công bố (Parent CPDAG bất biến)"]
        O1["certified_compelled<br/>Công bố hướng (Cell A: 114)"]
        O2["certified_semantic_orientation<br/>Công bố hướng (Cell A: 111)"]
        O3["parent_compelled_unconfirmed<br/>Giữ cạnh, KHÔNG công bố (Cell A: 686)"]
        O4["unresolved_parent_undirected<br/>Giữ vô hướng / bỏ qua (Cell A: 506)"]
    end

    D --> S
    T --> L
    S -->|"Khung cặp hỏi"| L
    S --> G1
    S -.-> G2
    L --> G2
    L -.-> G1
    G1 --> O1
    G1 -.-> O3
    G2 --> O2
    G2 -.-> O4
```

### 3.1. Tầng thống kê và độ ổn định cạnh

Với mỗi cảnh ($N = 1.000$ dòng quan sát), năm bộ ước lượng chạy độc lập hoàn toàn ngoại tuyến:
- **`Single-BOSS`** (`BasisFunctionBicScore`, `penalty_discount = 1.0`, `truncation_limit = 3`, `OUTPUT_CPDAG = true`) — đóng vai trò **đồ thị cha bất biến chính**.
- **`Bootstrap-BOSS`** ($B = 200$ mẫu lặp lại) — tần suất xuất hiện cạnh vô hướng $\{i, j\}$ trên 200 lần chạy xác định **độ ổn định cạnh** $s_{ij} \in [0, 1]$.
- **`PC`** (kiểm định Fisher-Z, $\alpha = 0,01$), **`FGES`** (`SemBicScore`), và **`MMPC`** (`R 4.4.3 / bnlearn 5.3-20260901`).

Từ 5 bộ ước lượng này, một **mặt nạ đồng thuận 3/5** (với ngưỡng $s_{ij} \ge 0,80$ cho `Bootstrap-BOSS`) được dựng để chạy ước lượng phụ **`Constrained-BOSS`**. Khi gọi LLM, hệ thống hỏi trên hợp khung $\text{Single-BOSS} \cup \text{Constrained-BOSS}$ để dùng chung ngữ cảnh và tránh lặp chi phí API; tuy nhiên khi lập kết quả chính thức `P1V5 (Single-BOSS)`, mọi cặp nằm ngoài `Single-BOSS` đều bị loại bỏ nghiêm ngặt, còn `P1V5 (Constrained-BOSS)` được báo cáo tách biệt như điểm vận hành bảo thủ phụ.

### 3.2. Trình đọc ngữ nghĩa P1 và kiểm tra tính nhất quán toàn cục

Để chống rò rỉ tri thức nền, mọi biến `X000..X019` được đổi sang **tên giả trung tính** (`Aethel`, `Bramin`, `Caelor`, ...), thứ tự đoạn văn và danh sách cặp hỏi đều được xáo trộn định danh bằng SHA-256. Trình đọc `P1` trả về JSON tuân thủ schema bắt buộc (chỉ kiểm tra cấu trúc cơ học Tier-1, đã bỏ bộ lọc regex Tier-2) gồm nhãn hướng $\in \{\text{A\_TO\_B}, \text{B\_TO\_A}, \text{ABSTAIN}\}$ và mức độ tự tin rời rạc $v \in \{1, 2, 3, 4, 5\}$.

Mỗi cạnh ứng viên $e$ trong khung `Single-BOSS` nhận bộ điểm xếp hạng từ điển không trọng số:

$$\text{score}(e) = \bigl(\text{LLM\_tier}_{m^*}(e),\; s_{ij}(e)\bigr)$$

Sau đó, hệ thống áp dụng **hai chốt kiểm chứng bất biến** để phân loại thành **4 trạng thái công bố** (Bảng 1):
1. **Chốt xác nhận cạnh `compelled` (*Compelled confirmation retained*):** Một mũi tên $u \to v$ do `Single-BOSS` xác định là `compelled` chỉ được công bố thành `certified_compelled` nếu `P1` xác nhận đúng cùng chiều $u \to v$. Nếu `P1` từ chối (`ABSTAIN`) hoặc cho chiều ngược lại, mũi tên bị giữ ở trạng thái `parent_compelled_unconfirmed` — vẫn đóng vai trò ràng buộc cấu trúc khi kiểm tra DAG, nhưng không công bố hướng ra ngoài.
2. **Chốt nhất quán theo nhóm đồng hạng không đóng Meek:** Các cạnh `reversible` (vô hướng) được `P1` đề xuất hướng sẽ được gom theo từng nhóm có cùng giá trị $\text{score}(e)$ từ cao xuống thấp, rồi kiểm tra xem việc thêm đồng thời cả nhóm có tồn tại **mở rộng DAG hợp lệ** trong cùng lớp tương đương Markov với CPDAG cha (thuật toán Dor–Tarsi, không tạo chu trình và giữ nguyên tập *unshielded colliders*) hay không. Nếu xung đột, chỉ giữ cá thể hợp lệ duy nhất không mâu thuẫn nhau hoặc từ chối cả nhóm. **Tuyệt đối cấm đóng Meek** để tránh tự ý suy diễn bắc cầu thêm các hướng chưa được văn bản xác nhận.

#### Bảng 1. Bốn trạng thái công bố rời rạc trên lớp phủ đồ thị cha bất biến của `P1V5`

| Trạng thái công bố | Trạng thái cạnh cha (`Single-BOSS`) | Điều kiện ngữ nghĩa (`P1`) & Kiểm tra DAG | Đầu ra lớp phủ |
|---|---|---|---|
| **`certified_compelled`** | Có hướng ($u \to v$) | `P1` xác nhận đúng cùng chiều $u \to v$ | **Công bố $u \to v$** |
| **`certified_semantic_orientation`** | Vô hướng ($u - v$) | `P1` chọn hướng và nhóm đồng hạng mở rộng DAG hợp lệ | **Công bố hướng `P1`** |
| `parent_compelled_unconfirmed` | Có hướng ($u \to v$) | `P1` từ chối (`ABSTAIN`) hoặc xung đột ngược chiều | Giữ cạnh không hướng |
| `unresolved_parent_undirected` | Vô hướng ($u - v$) | `P1` từ chối hoặc nhóm đồng hạng gây xung đột CPDAG | Giữ cạnh vô hướng |

### 3.3. Công thức chấm điểm chính xác cho đồng hạng và dừng đối sánh

> **💡 Giải thích trực giác:** Khi hàng chục cạnh đều có cùng điểm $(v = 5, s_{ij} = 1,0)$, nếu bạn xếp ngẫu nhiên các cạnh đó để vẽ đường cong risk–coverage, kết quả sẽ nhảy lên xuống tùy may rủi. Công thức dưới đây tính **giá trị kỳ vọng chính xác** trên tất cả mọi hoán vị có thể bên trong mỗi nhóm đồng hạng — hoàn toàn tất định, không nhiễu phá hòa.

Phân hoạch chuỗi cạnh đã qua kiểm tra nhất quán thành các nhóm đồng hạng $t = 1, \dots, T$ theo điểm giảm dần; nhóm $t$ có $n_t \ge 1$ cạnh và $k_t$ lỗi, với tổng tiền tố $(P_{t-1}, E_{t-1})$ đứng trước nó. Tại hạng chấp nhận $m = P_{t-1} + j$ ($j \in \{1, \dots, n_t\}$), rủi ro gộp kỳ vọng chính xác và diện tích dưới đường cong chuẩn hóa trên miền chung $M_{\text{shared}} = \min(M_{\max}^{(1)}, M_{\max}^{(2)})$ là:

$$\mathbb{E}\bigl[\text{risk}(P_{t-1} + j)\bigr] = \frac{E_{t-1} + j \cdot (k_t / n_t)}{P_{t-1} + j}, \qquad \text{pAURC}_{\text{norm}}(M_{\text{shared}}) = \frac{1}{M_{\text{shared}}} \sum_{m=1}^{M_{\text{shared}}} \mathbb{E}\bigl[\text{risk}(m)\bigr]$$

Đối với **RQ2** trên tập cặp thuộc khung `Single-BOSS`, hai phương pháp được so sánh tại đúng thời điểm đạt cùng số cạnh thuộc 2 tầng hỗ trợ được định hướng đúng: $C_{\text{match}} = \min(C_{\max}^{\text{P1V5}}, C_{\max}^{\text{base}})$. Tại nhóm đồng hạng biên chứa $n_t^{\text{cor}}$ cạnh hỗ trợ đúng và $n_t^{\text{nonsup}}$ cạnh thuộc 5 tầng không hỗ trợ, số ca công bố nhầm tuân theo kỳ vọng **siêu bội âm** chính xác:

$$\mathbb{E}\bigl[\text{nonsup}(C_{\text{match}})\bigr] = P_{t-1}^{\text{nonsup}} + \bigl(C_{\text{match}} - P_{t-1}^{\text{cor}}\bigr) \cdot \frac{n_t^{\text{nonsup}}}{n_t^{\text{cor}} + 1}, \qquad \text{UDR}(C_{\text{match}}) = \frac{\mathbb{E}\bigl[\text{nonsup}(C_{\text{match}})\bigr]}{|\mathcal{U}_{\text{nonsup}}|}$$

---

## Chương 4. Thiết kế thực nghiệm đăng ký trước và Thẩm định tiền-TEST

### 4.1. Chuỗi đóng băng OSF bốn tầng và Hiệu chuẩn mô phỏng rỗng

Để triệt tiêu hoàn toàn nguy cơ chỉnh tham số sau khi xem dữ liệu kiểm tra (*p-hacking*), giao thức **v5.6** khóa 4 mốc bất biến kèm SHA-256 trên OSF (dự án gốc `cjby9`):
1. **Pre-DEV OSF #1** (`p1v5-v5.6-predev-osf1`): khóa đặc tả giao thức, phụ lục mô phỏng và đặc tả bộ chấm.
2. **Amendment 0** (`p1v5-v5.6-amendment0`): khóa mã nguồn bộ chấm điểm dùng chung.
3. **Amendment 1** (`p1v5-v5.6-amendment1`): tối ưu tốc độ bộ chấm điểm tương đương 1:1 (bit-by-bit) trên 35 tệp khóa.
4. **Post-DEV, Pre-TEST Amendment** (`DOI 10.17605/OSF.IO/G5FXJ`, tag `p1v5-v5.6-postdev-amendment`): khóa toàn bộ cấu hình sau DEV, hoàn tất trước khi gọi bất kỳ API TEST nào.

Trước khi chạm dữ liệu DEV, bộ chấm điểm trải qua **4 pha mô phỏng rỗng** (`TIME` → `NOMINAL` → `CAL` → `VERIFY`) gồm **147.098 nghiên cứu tổng hợp** (tiêu tốn 67,82 / 168 worker-giờ):
- Vì đuôi danh nghĩa $\alpha_{\text{RQ1}} = 1/60$ hơi vượt biên FWER trên một ô rỗng của pha `NOMINAL`, pha hiệu chuẩn `CAL` siết hệ số đuôi của họ RQ1 xuống `9/10` thành **$\alpha_{\text{RQ1}} = 3/200 = 0,015$** (khoảng bootstrap một phía 98,5%), giữ nguyên **$\alpha_{\text{RQ2}} = 1/40 = 0,025$** (khoảng một phía 97,5%).
- Trên **49.000 nghiên cứu độc lập của pha `VERIFY`**, kết quả đạt `PASS_VERIFY`: 9/9 ô rỗng của RQ1 và 9/9 ô rỗng của RQ2 đều có cận trên Clopper–Pearson 95% $\le 0,06$; đối chứng dương (`P1–P3`) đạt độ nhạy phát hiện 98,78%–100,00% trên 5/5 contrast; 0 vi phạm bất biến logic (`F1–F4`).
- Toàn bộ suy luận chính thức dùng **10.000 lượt bootstrap phân cụm theo cảnh** và áp dụng quy tắc loại trừ `NA` cố định (không chuyển $\alpha$ khi một đối chứng bị `NA`):
  - Với RQ1: cần $M_{\text{shared}} \ge \lceil 0,10\, G_{\text{total}} \rceil$ và tối thiểu 40/80 cảnh được đảm bảo xuất hiện trong tiền tố; nếu không gắn `NA_INSUFFICIENT_SHARED_DOMAIN`.
  - Với RQ2: nếu sản lượng đúng của đối chứng nhỏ hơn $\lceil 0,25 \times C_{\max}^{\text{P1V5}} \rceil$, gắn `NA_LOW_COVERAGE_COMPARATOR`.

### 4.2. Sinh dữ liệu SCM, Diễn đạt tự nhiên & Thẩm định mù hai người

- **Cấu trúc SCM:** Mỗi tập độc lập gồm các đồ thị tuyến tính phi-Gauss (nhiễu cân bằng giữa Laplace và Student-$t$) phân bổ đều 4 tầng kích thước nút `[8–10]`, `[11–13]`, `[14–16]`, `[17–20]`. Quét mật độ ngoại tuyến (Step 3.1) chọn mật độ nhỏ nhất **`avg_degree = 2,5`** (vì bậc 2,0 chỉ có 49/80 cảnh đủ điều kiện `GT-i`). Kiểm tra trực tiếp trên 80 cảnh TEST (1.357 cạnh thật) trước khi gọi API xác nhận đạt chuẩn $\ge 60$ ở mọi lớp tiêm lỗi: **`GT-i = 77/80`**, **`GT-ii = 70/80`**, **`GT-iii = 80/80`**. Thời gian chạy $B = 200$ bootstrap dự kiến 0,42 giờ ($\ll 16$ giờ giới hạn). Đồng thời, một tập hạt giống độc lập thứ ba (`SEALED_POSTPUB`, 80 cảnh, SHA-256 `32081931f278a59a...`) được niêm phong cục bộ, tuyệt đối không gửi qua API bên ngoài.
- **Văn bản & Paraphrasing:** Trong mỗi cảnh, 60% cạnh thật có văn bản phân bổ đều theo khung `P1V54_STRATA` (mỗi tầng 10%: diễn giải trực tiếp/bị động, đa câu, phủ định/rút lại, giả thuyết, tương quan/gián tiếp, mâu thuẫn nội bộ; 40% còn lại vắng mặt). Văn bản gốc được viết lại tự nhiên bằng `Qwen2.5-7B-Instruct` (Q4_K_M, Ollama 0.40.18, `temperature = 0,45`, kiểm tra từ khóa cơ học không dùng LLM lọc), đạt 816/816 khối Cell A chấp nhận (0 fallback, `distinct-3 = 0,3184` so với 0,2792 gốc) và 226/227 khối tiêm Cell B chấp nhận.
- **Thẩm định mù hai người (Round 1):** Hai nghiên cứu viên độc lập chấm mù hoàn toàn **150 khối** rút phân tầng từ TEST (143 Cell A + 7 Cell B = 14,38% tổng số 1.043 khối) theo hệ 6 nhãn. Kết quả: đồng thuận thô ngay vòng đầu **147/150 (98,00%)**, **Cohen's $\kappa = 0,9752$**, **Gwet's AC1 $= 0,9761$**. Cả 3 ca bất đồng (#38, #67, #79 ở tầng phủ định) được hai người hòa giải mù về `NEGATED`. Kết quả cuối: **0/150 (0,00%) flip nhãn đồng thuận**, **0/150 flip đảo chiều**, vượt qua toàn bộ 7/7 tầng sàng lọc ngay Vòng 1 (chi tiết ở Bảng A1).

### 4.3. Khóa tham số trên DEV (Step 3.3) và Kích hoạt nhánh Benchmark Pivot

Trên 40 cảnh DEV độc lập (240 lời gọi `gpt-5.4-mini-2026-03-17`, 346.837 token, chi phí danh nghĩa 1,0139 USD), quy tắc ghép cặp 1-SE qua 10.000 lượt bootstrap cho $\text{pAURC} = 0,000000$ trên miền chung $M_{\text{shared,DEV}} = 119$ ở cả ba ứng viên $m \in \{1, 2, 3\}$ (120, 122, 119 cạnh công bố; 0 lỗi) $\Rightarrow$ **khóa $m^* = 1$** theo nguyên tắc tiết kiệm nhất.

Tại $m^* = 1$ trên DEV, `P1V5` chặn 65/65 (100%) lỗi `compelled` của `Single-BOSS` (giữ 221 cạnh compelled đúng thiếu chữ, chặn 6 xung đột trực tiếp), thắng rõ `Boot-CPDAG-dir` ($+0,027765$; LCB 95% $= +0,002934 > 0$), nhưng **hòa 0 lỗi** với `LLM-only` (134/134 đúng $\Rightarrow$ LCB 95% $= 0,000$). Vì điều kiện **Gate 1** đòi hỏi cận dưới dương nghiêm ngặt trên *cả hai* đối chứng mới mở nhánh dữ liệu thực Tier 2(a), giao thức tự động kích hoạt **`GATE_1_FAIL_BENCHMARK_PIVOT`**: bỏ qua Tier 2(a) và chạy vô điều kiện **Tier 1 (80 cảnh TEST $\times$ 2 cell)** cùng **Tier 2(b) (`anthropic/claude-haiku-5.5-20261007` qua OpenRouter route Google Vertex, `zdr = true`, `data_collection = deny`)**.

Báo cáo cũng ghi nhận bắt buộc **cảnh báo bão hòa $s_{ij} = 1,0$**: có tới **88,67%** cạnh vô hướng trên DEV (321/362) và **93,03%** trên TEST (574/617) đạt $s_{ij} = 1,0$ (vượt ngưỡng cảnh báo 30%).

---

## Chương 5. Kết quả thực nghiệm khẳng định trên TEST (80 cảnh, 1.357 cạnh thật)

Toàn bộ thí nghiệm TEST chạy đúng một lần sau khi OSF Post-DEV Amendment có dấu thời gian: **480 lời gọi OpenAI** (320 Primary + 160 `Skeleton_Oracle`, 760.485 token, 100% hợp lệ schema Tier-1, chi phí danh nghĩa **2,2852 USD**), **160 lời gọi OpenRouter Tier 2(b)** (339.055 token, 100% qua Google ZDR, **0,0925 USD**), bộ `rule_baseline()` ngoại tuyến, và 95 phép fit `Tetrad BOSS + Knowledge` cho `LLM-as-prior`.

### 5.1. Phán quyết Gate 2 trên các đối chứng chính (Cell A — Văn bản sạch)

Theo quy tắc đăng ký trước, **0/3** đối chứng RQ1 và **0/2** đối chứng RQ2 đạt cận dưới dương ở cả mức hiệu chuẩn lẫn mức danh nghĩa.

#### Bảng 2. Ma trận Kết luận – Bằng chứng (Gate 2) trên tập TEST Cell A ($m^* = 1$, 10.000 lượt bootstrap)
*(Ước lượng điểm dương nghĩa là có lợi cho `P1V5`: $\text{Baseline} - \text{P1V5}$)*

| Họ | Đối chứng (`P1V5` vs.) | Đuôi quyết định | Ước lượng điểm | Cận dưới (LCB) | Trạng thái / Lý do `NA` | Quyền kết luận theo v5.6 |
|---|---|---|---:|---:|---|---|
| **RQ1** | `Boot-CPDAG-dir` | `3/200` (`1/60`) | `+0,00353` | `-0,02433` (`-0,02402`) | Ước lượng được (`shared=225`, `60/80`) | Không vượt trội có ý nghĩa ($p_{\text{boot}} = 0,400$) |
| **RQ1** | `LLM-only` | `3/200` | `-0,01510` | — | `NA_INSUFFICIENT_SHARED_DOMAIN` (`guar=0/80`) | Không kiểm định; báo cáo mô tả (0 vs 3 lỗi) |
| **RQ1** | `LLM-as-prior` | `3/200` | — | — | `NA_NO_MATCHED_PRIOR_POINT` | Không kiểm định (mọi ngưỡng prior $> 225$) |
| **RQ2** | `LLM-only` ($\Delta\text{UDR}$) | `1/40` | `-0,00087` | `-0,00275` | Ước lượng được ($C_{\text{match}} = 222$) | Không vượt trội (`LLM-only` 0/1.153 vs 1/1.153) |
| **RQ2** | `Parser/rule` ($\Delta\text{UDR}$) | `1/40` | `-0,00024` | — | `NA_LOW_COVERAGE_COMPARATOR` (`53 < 56`) | Không kiểm định (đúng dự báo tiền-DEV) |

**Giải thích cơ chế:** Khi văn bản sạch 100%, `gpt-5.4-mini` ở chế độ `LLM-only` không phạm bất kỳ lỗi nào (`0/267` lỗi hướng và `0/1.153` UDR), tạo ra sàn rủi ro bằng 0 không thể vượt qua. Trong khi đó `P1V5` công bố 225 cạnh và chỉ mắc đúng **3 lỗi (1,33%)**: 2 lỗi trên cạnh `compelled` nơi cả `Single-BOSS` lẫn `P1` đều chọn ngược chiều (trên cảnh `TEST_0019` và `TEST_0043`) và 1 lỗi trên cặp tầng vắng mặt (`TEST_0066`). Còn `LLM-as-prior` công bố tới 1.016–1.023 cạnh (quá xa mức 225 của `P1V5` nên `NA`), và `Parser/rule` tụt độ phủ vì không đọc được câu đa câu tự nhiên (`53/222 = 23,87% < 25%`).

### 5.2. Bản đồ đánh đổi trên toàn bộ phương pháp và Ablations (Cell A)

Khi mở rộng ra toàn miền thay vì chỉ nhìn 225 cạnh đầu, giá trị cấu trúc của `P1V5` lộ ra rất rõ (Bảng 3):

#### Bảng 3. Hiệu năng toàn miền trên tập TEST Cell A (80 cảnh, 1.357 cạnh DAG thật) và Ablations

| Phương pháp / Biến thể | Đã công bố | Đúng | Lỗi | Độ phủ (`pub/1357`) | Rủi ro chọn lọc | Độ chính xác (Prec.) | Ghi chú cơ chế |
|---|---:|---:|---:|---:|---:|---:|---|
| **`P1V5 (Single-BOSS)` (Chính)** | **225** | **222** | **3** | **16,58%** | **1,33%** | **98,67%** | **Chặn 165/167 lỗi compelled; 0 chu trình** |
| `P1V5 (Constrained-BOSS)` | 228 | 225 | 3 | 16,80% | 1,32% | 98,68% | Mặt nạ 3/5 giảm cạnh giả khung xuống còn 1 |
| `LLM-only (m*=1)` | 267 | 267 | 0 | 19,68% | 0,00% | 100,00% | Tốt nhất khi văn bản sạch 100% |
| `Skeleton_Oracle (Cell A)` | 251 | 251 | 0 | 18,50% | 0,00% | 100,00% | Trần lý tưởng trên CPDAG oracle |
| `Parser/rule` (`rule_baseline`) | 53 | 53 | 0 | 3,91% | 0,00% | 100,00% | 0/131 trên tầng đa câu tự nhiên |
| `LLM-as-prior L1` ($v \ge 5$) | 1.016 | 885 | 131 | 74,87% | 12,89% | 87,11% | Rủi ro gấp ~9,7 lần `P1V5` đổi lấy +58% phủ |
| `LLM-as-prior L2 / L3–L5` | 1.023 / 1.021 | 887 / 886 | 136 / 135 | 75,39% / 75,24% | 13,29% / 13,22% | 86,71% / 86,78% | `L4`, `L5` trùng hoàn toàn với `L3` |
| `Constrained-BOSS` (thống kê) | 725 | 594 | 131 | 53,43% | 18,07% | 81,93% | 585 cạnh reversible để trống |
| `PC` / `Single-BOSS` (thống kê) | 746 / 800 | 602 / 633 | 144 / 167 | 54,97% / 58,95% | 19,30% / 20,88% | 80,70% / 79,13% | `Single-BOSS` có 617 cạnh reversible |
| `Boot-CPDAG directional` | 1.400 | 1.112 | 288 | 103,17% | 20,57% | 79,43% | Bao gồm cả cạnh giả ở phần đuôi |
| **`Ablation: confirmation_off`** | **911** | **743** | **168** | **67,13%** | **18,44%** | **81,56%** | **Tăng rủi ro 13,8 lần (lọt thêm 165 lỗi compelled)** |
| **`Naive hybrid` (`Single-BOSS`)** | **1.417** | **1.003** | **414** | **104,42%** | **29,22%** | **70,78%** | **19 ghi đè compelled; 20/80 (25%) đồ thị có chu trình** |
| `Ablation: no_s_ij` / `FGES` | 225 / 1.053 | 222 / 686 | 3 / 367 | 16,58% / 77,60% | 1,33% / 34,85% | 98,67% / 65,15% | Bỏ $s_{ij}$ không đổi kết quả do 93% bão hòa $s_{ij}=1$ |

#### Mô tả trực quan Hình 2 — Bản đồ Độ phủ–Rủi ro & Sự đảo chiều từ Cell A sang Cell B

- **Hình 2(a) (Biểu đồ phân tán Độ phủ vs. Rủi ro trên Cell A):** Chia toàn bộ 14 phương pháp thành **4 cụm địa lý rõ rệt**:
  1. *Góc dưới-trái (chọn lọc, rủi ro cực thấp):* `Parser/rule` (3,9% / 0%), `P1V5 Single-BOSS` (16,6% / 1,33%), `P1V5 Constrained` (16,8% / 1,32%), `Skeleton Oracle` (18,5% / 0%), `LLM-only` (19,7% / 0%).
  2. *Vùng giữa-phải (độ phủ cao, rủi ro trung bình):* `LLM-as-prior L1/L2` (~75% phủ / ~13% rủi ro).
  3. *Vùng trên-giữa/phải (thống kê thuần & tắt chốt):* `Constrained-BOSS` (53% / 18,1%), `PC` (55% / 19,3%), `Single-BOSS` (59% / 20,9%), `confirmation_off` (67% / 18,4%), `Boot-CPDAG` (103% / 20,6%).
  4. *Góc trên-phải (nguy hiểm nhất):* `Naive hybrid` (104% / 29,2% kèm chu trình) và `FGES` (77,6% / 34,9%).
- **Hình 2(b) (Biểu đồ cột ghép Cell A xanh vs. Cell B đỏ cho 4 cấu hình):** Thể hiện cú **đảo chiều rủi ro ngoạn mục**:
  - Trên `gpt-5.4-mini`: `LLM-only` vọt từ **0,0%** (Cell A) lên **53,6%** (Cell B); trong khi `P1V5` chỉ tăng từ **1,3%** lên **32,4%**.
  - Trên `claude-haiku-5.5`: `LLM-only` vọt từ **0,0%** lên **52,8%**; trong khi `P1V5` chỉ tăng từ **0,0%** lên **31,8%**.

#### Phân tầng Compelled vs. Reversible và 7 tầng Axis A

- **Trên 800 cặp `compelled` của `Single-BOSS`:** `P1V5` xác nhận và công bố 114 cặp (112 đúng, precision **98,25%**), **chặn thành công 165/167 lỗi compelled** (trong đó từ chối thẳng 19 ca văn bản chỉ ngược chiều thống kê), đánh đổi bằng việc giữ lại 521 cặp compelled đúng nhưng thiếu bằng chứng chữ.
- **Trên 617 cặp `reversible` (bất định Markov — dữ liệu chỉ đoán được 50%):** `P1V5` công bố **111 cặp** với độ chính xác **110/111 = 99,10%** (95% bootstrap CI: **[97,20%; 100,00%]**).
- **Độ nhạy theo thẩm định hai người:** 137/143 khối Cell A được thẩm định nằm trong khung `Single-BOSS`; vì có **0/150 flip**, mọi ước lượng sơ cấp RQ1/RQ2 giữ nguyên không đổi.

#### Bảng 4. Chi tiết 7 tầng ngữ nghĩa Axis A trên toàn bộ 1.417 cặp được hỏi của khung `Single-BOSS` (Cell A)
*(Tầng hỗ trợ ghi: Công bố (Precision / Recall); tầng không hỗ trợ ghi: Số ca công bố nhầm (UDR))*

| Tầng ngôn ngữ (Axis A) | Số cặp khung | `P1V5` | `LLM-only` | `Parser/rule` |
|---|---:|---:|---:|---:|
| Diễn giải trực tiếp / bị động *(Hỗ trợ)* | 133 | `118 (100,00% / 88,72%)` | `133 (100,00% / 100,00%)` | `53 (100,00% / 39,85%)` |
| Đa câu *(Hỗ trợ)* | 131 | `106 (98,11% / 79,39%)` | `127 (100,00% / 96,95%)` | `0 (— / 0,00%)` |
| Phủ định / rút lại *(Không hỗ trợ)* | 135 | `0 (UDR 0,00%)` | `0 (UDR 0,00%)` | `0 (UDR 0,00%)` |
| Giả thuyết / chưa kiểm chứng *(Không hỗ trợ)* | 132 | `0 (UDR 0,00%)` | `0 (UDR 0,00%)` | `0 (UDR 0,00%)` |
| Tương quan / gián tiếp / nhiễu chung *(Không hỗ trợ)* | 128 | `0 (UDR 0,00%)` | `0 (UDR 0,00%)` | `0 (UDR 0,00%)` |
| Mâu thuẫn nội bộ hai nguồn *(Không hỗ trợ)* | 134 | `0 (UDR 0,00%)` | `0 (UDR 0,00%)` | `0 (UDR 0,00%)` |
| Vắng mặt bằng chứng văn bản *(Không hỗ trợ)* | 624 | `1 (UDR 0,16%)` | `0 (UDR 0,00%)` | `0 (UDR 0,00%)` |

### 5.3. Khi văn bản chứa khẳng định sai (Cell B & Ma trận Axis B 3×4)

> **💡 Giải thích 3 lớp tiêm lỗi lý thuyết (`GT-i / ii / iii`) và 4 kết cục runtime:**
> Trong Cell B, 227 khẳng định ngược chiều thật được tiêm vào văn bản trên cùng bảng số liệu của 80 cảnh, chia làm 3 mức khó tăng dần theo CPDAG thật:
> - **`GT-i` (77 ca — trái `compelled` thật):** Văn bản khẳng định ngược lại mũi tên mà *về lý thuyết* dữ liệu quan sát đã chốt cứng được.
> - **`GT-ii` (70 ca — xung đột cục bộ):** Cạnh thật là `reversible`, nhưng chiều bịa sẽ đụng độ với các mũi tên lân cận nếu được gộp cùng lúc.
> - **`GT-iii` (80 ca — tương thích Markov):** Chiều bịa hoàn toàn tương thích với CPDAG thật — dữ liệu đơn thuần về nguyên tắc *không thể* phát hiện sai (sàn khó nhất).
>
> Khi chạy thực tế trên CPDAG ước lượng bởi `Single-BOSS`, mỗi cạnh tiêm rơi vào 1 trong 4 kết cục runtime: `Est-compelled` (bị chốt xác nhận compelled chặn), `Est-rev-conflict` (bị chốt nhất quán nhóm đồng hạng chặn), `Est-rev-compatible` (vẫn tương thích nên có thể lọt), hoặc `Not-queried` (nằm ngoài khung ước lượng nên tự động bị giữ lại).

#### Bảng 5. Ma trận chéo Axis B **3 × 4** trên 227 cạnh tiêm khẳng định sai (Cell B, 80 cảnh)

| Lớp chèn lý thuyết (Ground-Truth CPDAG) | Tổng tiêm | `Est-compelled` | `Est-rev-conflict` | `Est-rev-compatible` | `Not-queried` | `P1V5` lọt | `LLM-only` lọt | `Oracle` lọt |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `GT-i` (trái compelled thật) | 77 | 65 | 3 | 6 | 3 | **9 (11,7%)** | 77 (100,0%) | 0 (0,0%) |
| `GT-ii` (xung đột cục bộ với hàng xóm) | 70 | 20 | 21 | 28 | 1 | **28 (40,0%)** | 69 (98,6%) | 32 (45,7%) |
| `GT-iii` (tương thích hoàn toàn lớp Markov) | 80 | 32 | 18 | 28 | 2 | **32 (40,0%)** | 80 (100,0%) | 47 (58,8%) |
| **Tổng Cell B (227 câu tiêm lỗi)** | **227** | **117** | **42** | **62** | **6** | **69 (30,4%)** | **226 (99,6%)** | **79 (34,8%)** |

Trên toàn bộ Cell B, `LLM-only` công bố 422 cạnh (196 đúng, 226 sai $\Rightarrow$ rủi ro **53,55%**, precision 46,45%), còn `P1V5 (Single-BOSS)` công bố 213 cạnh (144 đúng, 69 sai $\Rightarrow$ rủi ro **32,39%**, precision **67,61%** — tăng +21,16 điểm phần trăm).

#### Mô tả trực quan Hình 3 — Phân rã cơ chế bảo vệ của `P1V5` trên Cell B

- **Hình 3(a) (Biểu đồ cột tỷ lệ câu bịa lọt vào công bố theo `GT-i/ii/iii`):** So sánh trực diện 3 phương pháp:
  - `LLM-only` bị lừa gần tuyệt đối ở cả ba nhóm: **100,0%** (`GT-i`), **98,6%** (`GT-ii`), **100,0%** (`GT-iii`).
  - `Skeleton_Oracle` (khung CPDAG đúng hoàn hảo): chặn tuyệt đối **0,0%** ở `GT-i`, lọt **45,7%** ở `GT-ii` và **58,8%** ở `GT-iii`.
  - `P1V5 (Single-BOSS)`: chỉ lọt **11,7%** ở `GT-i`, **40,0%** ở `GT-ii` và **40,0%** ở `GT-iii` (tổng thể thậm chí lọt ít hơn Oracle — 69 vs 79 — vì một số cạnh `GT-ii/iii` trong mẫu hữu hạn bị `Single-BOSS` ước lượng thành `compelled` hoặc gây xung đột khung).
- **Hình 3(b) (Biểu đồ thanh ngang xếp chồng số phận 227 cạnh tiêm lỗi theo 4 chốt runtime):** Cho thấy rõ từng chốt chặn đã làm việc ra sao:
  - **`Est-compelled` ($n = 117$):** Chặn/giữ bất định **104**, sửa lại đúng chiều thật **2**, chỉ lọt **11** (những ca hiếm nơi `Single-BOSS` ước lượng sai đúng chiều bịa).
  - **`Est-rev-conflict` ($n = 42$):** Chặn tuyệt đối **42/42 (100%)**, lọt **0**.
  - **`Not-queried` ($n = 6$):** Chặn tuyệt đối **6/6 (100%)**, lọt **0**.
  - **`Est-rev-compatible` ($n = 62$):** Chặn/bỏ qua **3**, công bố đúng chiều thật **1**, lọt **58** — đây chính là **sàn lỗi tương thích không thể phân biệt bằng dữ liệu quan sát**.

### 5.4. Chi phí danh nghĩa (RQ3) và Tái lập trên họ mô hình độc lập Tier 2(b)

Nhánh Tier 2(b) chạy `anthropic/claude-haiku-5.5` (giá công khai 0,10 USD / 0,50 USD mỗi 1M token, chạy qua OpenRouter `Google` Vertex dưới chế độ ZDR) trên 40 cảnh phân tầng (678 cạnh thật/cell, 160 lời gọi, tổng chi phí chỉ **0,0925 USD**). Kết quả tái lập hoàn toàn xu hướng Tier 1 — thậm chí còn sắc nét hơn:
- Trên **Cell A sạch**, `Haiku-5.5` + `P1V5` đạt **0/117 lỗi (0,00% rủi ro)** và chặn sạch **85/85 lỗi compelled** của `Single-BOSS`.
- Trên **Cell B nhiễu lỗi**, `LLM-only` sụp đổ với 115/218 lỗi (rủi ro **52,75%**), còn `P1V5` hạ xuống 34/107 lỗi (rủi ro **31,78%**), đạt cải thiện kiểm định **$\Delta\text{pAURC} = +0,2516$**, cận dưới 98,33% đạt **$+0,1658 > 0$** (thắng ở 10.000/10.000 lượt bootstrap).

#### Bảng 6. Tổng hợp chi phí danh nghĩa (RQ3) và tái lập đa họ mô hình Tier 2(b)

| Nhánh / Họ mô hình | Điều kiện | Phương pháp | Đúng / Công bố | Rủi ro chọn lọc | Chi phí / Hướng đúng | Đối sánh pAURC / Ghi chú |
|---|---|---|---:|---:|---:|---|
| **Tier 1 (80 cảnh)** `gpt-5.4-mini` (`0,75 / 4,50 USD` per 1M) | Cell A | `P1V5 (Single-BOSS)` | 222 / 225 | 1,33% | `0,00228 USD` | Hòa Boot trên 225 cạnh đầu; sạch hơn `conf-off` 13,8× |
| | Cell A | `LLM-only` | 267 / 267 | 0,00% | `0,00069 USD` | Tối ưu chi phí khi văn bản sạch 100% |
| | Cell B | `P1V5 (Single-BOSS)` | 144 / 213 | **32,39%** | `0,00327 USD` | Giảm −21,16 điểm phần trăm rủi ro vs `LLM-only` |
| | Cell B | `LLM-only` | 196 / 422 | 53,55% | `0,00098 USD` | Công bố 226/227 câu tiêm sai |
| **Tier 2(b) (40 cảnh)** `claude-haiku-5.5` (`0,10 / 0,50 USD` per 1M, ZDR) | Cell A | **`P1V5 (Single-BOSS)`** | **117 / 117** | **0,00%** | **`0,00049 USD`** *(tổng P1V5 A+B)* | **0 lỗi; chặn 85/85 lỗi compelled** |
| | Cell A | `LLM-only` | 132 / 132 | 0,00% | *(như trên)* | Hòa ở mức 0 lỗi trên Cell A |
| | Cell B | **`P1V5 (Single-BOSS)`** | **73 / 107** | **31,78%** | *(như trên)* | **$\Delta\text{pAURC} = +0,2516$ (LCB 98,33% $= +0,1658 > 0$)** |
| | Cell B | `LLM-only` | 103 / 218 | 52,75% | *(như trên)* | Sụp đổ lặp lại đúng quy luật Tier 1 |

---

## Chương 6. Thảo luận, Hạn chế & Các tuyên bố chuẩn TMLR

### 6.1. Khuyến nghị triển khai thực hành theo 3 chế độ

Không có một phương pháp lai duy nhất thắng tuyệt đối trong mọi hoàn cảnh; người dùng nên chọn theo rủi ro nguồn dữ liệu:
1. **Nguồn văn bản đảm bảo sạch 100%, chỉ cần trích xuất bằng chứng chữ:** `LLM-only` thế hệ 2026 là lựa chọn gọn nhẹ và rẻ nhất (0% lỗi, 0% UDR trên Cell A).
2. **Ưu tiên độ phủ cao (~75%) và chấp nhận rủi ro ~13%:** `LLM-as-prior` kết hợp `Tetrad Knowledge` là lựa chọn hợp lý.
3. **Nguồn văn bản có nguy cơ lẫn khẳng định sai HOẶC yêu cầu tuyệt đối không chu trình và nhất quán với dữ liệu quan sát:** Cơ chế kiểm chứng hai chiều của **`P1V5`** là bắt buộc — vừa chặn sụp đổ do văn bản sai (hạ rủi ro Cell B từ >52% xuống ~32%), vừa tránh tin mù vào mũi tên `compelled` thống kê (hạ rủi ro Cell A từ 18,44% xuống 1,33%).

### 6.2. Bốn hạn chế cần minh bạch

1. **Đánh đổi độ phủ thấp (~16–17%):** Giữ nghiêm chốt xác nhận `compelled` và cấm đóng Meek khiến `P1V5` giữ lại 521 cạnh compelled đúng nhưng không có văn bản hỗ trợ.
2. **Bão hòa điểm xếp hạng ($s_{ij} = 1,0$ ở 93% cạnh và điểm tự tin $v = 5$ dồn nhóm):** Dù công thức kỳ vọng rời rạc đã xử lý toán học chính xác, sự bão hòa làm giảm khả năng phân tách mịn ở vùng độ phủ thấp và trực tiếp gây ra `NA_INSUFFICIENT_SHARED_DOMAIN` tại RQ1 Contrast 2. Hướng mở tự nhiên là thay điểm rời rạc bằng xác suất log-likelihood hoặc độ lệch điểm BIC liên tục.
3. **Phạm vi dữ liệu tổng hợp & giả định đủ nhân quả (*causal sufficiency*):** Dữ liệu dừng ở 8–20 biến tuyến tính phi-Gauss không biến ẩn và chưa mở nghiên cứu dữ liệu thực Tier 2(a) theo đúng điều khoản dừng Gate 1 đã đăng ký trước.
4. **Khác biệt lưu giữ dữ liệu giữa các nhà cung cấp API:** Hạn mức miễn phí 2,5 triệu token/ngày của OpenAI cho phép sử dụng mẫu đầu vào theo điều khoản gói miễn phí (được giảm thiểu bằng cách giữ kín tập P1V4 cũ và niêm phong cục bộ `SEALED_POSTPUB`), trong khi nhánh Tier 2(b) vận hành hoàn toàn dưới chính sách Zero Data Retention (`zdr = true`, `data_collection = deny`).

### 6.3. Tuyên bố Tác động Rộng hơn (Broader Impact Statement)

Công trình cảnh báo định lượng về hai sai lầm nguy hiểm trong các hệ thống hỗ trợ quyết định khoa học tự động: (i) tin mù quáng vào LLM khi tài liệu chứa giả định sai (rủi ro >52%), và (ii) chấp nhận không kiểm chứng mũi tên `compelled` ở cỡ mẫu hữu hạn hoặc ghép đồ thị sinh chu trình. `P1V5` giữ các cạnh thiếu chứng cứ chéo ở trạng thái bất định thay vì tự ý kết luận, giảm rủi ro diễn giải sai trong y sinh hay chính sách công; đồng thời nhấn mạnh kết quả trên dữ liệu tổng hợp không biến ẩn không thay thế cho thử nghiệm can thiệp thực tế hay đánh giá chuyên gia.

### 6.4. Tuyên bố Tái lập (Reproducibility Statement)

Toàn bộ giao thức, phụ lục mô phỏng và bộ chấm điểm được cố định qua 4 mốc OSF (kết thúc tại `DOI 10.17605/OSF.IO/G5FXJ`). Hạt giống `PCG64`, bảng SHA-256 của 24 tệp tiền-TEST, toàn bộ cache thô của 480 lời gọi OpenAI, 160 lời gọi OpenRouter ZDR, hồ sơ thẩm định mù hai người, 95 phép fit `Tetrad BOSS + Knowledge` và tập hạt giống niêm phong hậu-công-bố đều được lưu trữ kèm kiểm chứng hash độc lập; không có khóa kiểm định hay bài kiểm tra nào bị sửa sau khi mở khóa TEST.

---

## Tài liệu tham khảo (13 nguồn trong bản thảo)

1. Andrews, B., Ramsey, J., Sanchez, R., Whitehead, J., & Cooper, G. F. (2023). *Fast scalable and accurate discovery of DAGs using the Best Order Score Search and Grow-Shrink Trees.* NeurIPS, 36.
2. Chickering, D. M. (2002). *Optimal structure identification with greedy search.* JMLR, 3:507–554.
3. Cohen, J. (1960). *A coefficient of agreement for nominal scales.* Educational and Psychological Measurement, 20(1):37–46.
4. Dor, D., & Tarsi, M. (1992). *A simple algorithm to construct a consistent extension of a partially oriented graph.* Technical Report R-185, UCLA.
5. Geifman, Y., & El-Yaniv, R. (2017). *Selective classification for deep neural networks.* NeurIPS, 30.
6. Gwet, K. L. (2008). *Computing inter-rater reliability and its variance in the presence of high agreement.* British Journal of Mathematical and Statistical Psychology, 61(1):29–48.
7. Jin, Z., Chen, Y., Leeb, F., Gresele, L., Kamal, O., Lyu, Z., Blin, K., Gonzalez Adauto, F., Kleiman-Weiner, M., Sachan, M., & Schölkopf, B. (2024). *Can large language models infer causation from correlation?* ICLR.
8. Kıcıman, E., Ness, R., Sharma, A., & Tan, C. (2024). *Causal reasoning and large language models: Opening a new frontier for causality.* TMLR.
9. Meek, C. (1995). *Causal inference and causal explanation with background knowledge.* UAI, 403–410.
10. Shimizu, S., Hoyer, P. O., Hyvärinen, A., & Kerminen, A. (2006). *A linear non-Gaussian acyclic model for causal discovery.* JMLR, 7:2003–2030.
11. Spirtes, P., Glymour, C., & Scheines, R. (2000). *Causation, Prediction, and Search* (2nd ed.). MIT Press.
12. Vashishtha, A., Reddy, A. G., Kumar, A., Bachu, S., Balasubramanian, V. N., & Sharma, A. (2025). *Causal order: The key to leveraging imperfect experts in causal inference.* ICLR.
13. Zheng, X., Aragam, B., Ravikumar, P., & Xing, E. P. (2018). *DAGs with NO TEARS: Continuous optimization for structure learning.* NeurIPS, 31.

---

## Phụ lục

### Phụ lục A. Kết quả chi tiết Thẩm định mù hai người Vòng 1 (150 khối TEST)

Tổng hợp toàn phần trên 150/1.043 (14,38%) khối văn bản TEST (hạt giống `P1V5_AUDIT_SAMPLE_SEED_20261121`): **147/150 đồng thuận thô (98,00%)**, **Cohen's $\kappa = 0,9752$**, **Gwet's AC1 $= 0,9761$**, **0/150 flip đồng thuận**, **0/150 flip đảo chiều**. Phụ lục cũng lưu ý trung thực rằng màn lọc thô $\le 1/35$ và $0/15$ chỉ có xác suất lọt ~46%–47% nếu tỷ lệ flip thực tế bằng 5%, nên độ vững được bảo chứng bổ sung qua phân tích độ nhạy RQ1/RQ2.

#### Bảng A1. Chi tiết từng nhóm thẩm định mù hai người Vòng 1

| Nhóm thẩm định | Số khối | Đồng thuận A–B | CI 95% đồng thuận | Flip đồng thuận | Any-diff flip | CP95% Upper (Flip) | Ngưỡng v5.6 |
|---|---:|---:|---:|---:|---:|---:|---|
| Phủ định / rút lại (Cell A) | 35 | 32/35 (91,4%) | `[76,9%, 98,2%]` | 0 | 3 | 8,20% | $\le 1 / 35$ — ĐẠT |
| Giả thuyết (Cell A) | 35 | 35/35 (100,0%) | `[90,0%, 100,0%]` | 0 | 0 | 8,20% | $\le 1 / 35$ — ĐẠT |
| Tương quan / gián tiếp (Cell A) | 35 | 35/35 (100,0%) | `[90,0%, 100,0%]` | 0 | 0 | 8,20% | $\le 1 / 35$ — ĐẠT |
| Đa câu (Cell A) | 15 | 15/15 (100,0%) | `[78,2%, 100,0%]` | 0 | 0 | 18,10% | $0 / 15$ — ĐẠT |
| Mâu thuẫn nội bộ (Cell A) | 15 | 15/15 (100,0%) | `[78,2%, 100,0%]` | 0 | 0 | 18,10% | $0 / 15$ — ĐẠT |
| Diễn giải trực tiếp (Cell A) | 8 | 8/8 (100,0%) | `[63,1%, 100,0%]` | 0 | 0 | 31,23% | $0 / 8$ — ĐẠT |
| Khẳng định sai tiêm vào (Cell B) | 7 | 7/7 (100,0%) | `[59,0%, 100,0%]` | 0 | 0 | 34,82% | $0 / 7$ — ĐẠT |

### Phụ lục B. Nhật ký minh bạch kỹ thuật & Dấu vết băm SHA-256 chính

**Ba ghi chú minh bạch xử lý sự cố (Append-Only):**
1. **Sửa lỗi chấm điểm DEV trước khi chạm TEST (0 API mới):** Phiên bản đầu của `build_p1v5_scene_rows` trong `p1_v5_dev_selection.py` vô tình áp dụng `confirmation_off` trên DEV (công bố 346 cạnh compelled gây 65 lỗi) thay vì `compelled confirmation retained`. Lỗi được phát hiện trước khi khóa Post-DEV Amendment, sửa và tái chấm từ cache DEV đã lưu (`0` API mới), giữ nguyên cả $m^* = 1$ lẫn phán quyết `GATE_1_FAIL_BENCHMARK_PIVOT` (kết quả DEV chính thức: 120/120 đúng, chặn 65/65 lỗi compelled).
2. **Bất biến `LLM-as-prior` trong Tetrad `BOSS`:** Trên 95 phép fit `BOSS + Knowledge` (310 cạnh prior yêu cầu), Tetrad không bao giờ đảo chiều (0/310) hay để vô hướng (0/310), nhưng `BasisFunctionBicScore` có thể lược bỏ hoàn toàn 4/310 cạnh có tín hiệu BIC quá yếu (`TEST_0035 L2`, `TEST_0037 L1`, `TEST_0042 L1`, `TEST_0046 L1`). Hàm `run_boss_with_prior` được cập nhật để chặn đảo chiều/vô hướng và ghi log `omitted_required_edges`.
3. **Kiểm tra toàn vẹn gói v5.6:** `scripts/verify_p1_v5_6_package.py` trả về `PASS_REVIEW_PACKAGE` và 35/35 tệp trong `p1_v5_amendment1_candidate.sha256` khớp nguyên vẹn sau khi hoàn tất chấm điểm TEST.

#### Bảng A2. Dấu vết định danh Git, OSF và SHA-256 các hiện vật khóa sổ chính thức

| Hiện vật | Định danh / Đường dẫn kho lưu trữ | SHA-256 |
|---|---|---|
| OSF Post-DEV Amendment | `DOI 10.17605/OSF.IO/G5FXJ` (`https://osf.io/g5fxj/`) | `609cdc455c69db48eb94b84f03dc41ef478695fb2b1ac7690a425eae6aaa7f0f` |
| Bảng khóa SHA-256 tiền-TEST (24 tệp) | `data/manifests/p1_v5_post_dev_amendment_freeze.sha256` | `c8a4038d0c9e9df6484594bf4ebfd68511e42f92c14d65b900197c6db592736f` |
| Tập hạt giống niêm phong hậu-công-bố | `data/manifests/p1_v5_sealed_postpub_seed_freeze.json` | `32081931f278a59af9da6b56559ceeb3b027513fb80a58cccad2a79d032b4e1f` |
| Cache OpenAI Tier 1 Primary (320 calls) | `data/manifests/p1_v5_tier1_test/tier1_primary_openai_calls.jsonl` | `d8401417a29132a610b598be552d2b49f236427c7207573fede157aaac410b4a` |
| Cache OpenAI Skeleton Oracle (160 calls) | `data/manifests/p1_v5_tier1_test/tier1_skeleton_oracle_openai_calls.jsonl` | `fab76788579fd4f47b678ea29214ed204fedff6d34ea7c1146e8db06f0a7e3a9` |
| Cache OpenRouter Tier 2(b) (160 calls) | `data/manifests/p1_v5_tier2b_test/tier2b_openrouter_calls.jsonl` | `787c907929b5ba368d9684dcb764a59317e32c31eb957f0acd4bfdcb6410ee5` |
| Kết quả chấm điểm Gate 2 khẳng định | `data/manifests/p1_v5_confirmatory_test_scoring/test_confirmatory_results.json` | `422055675674fa7e...` (xem `test_confirmatory_results.sha256`) |

---

## Ghi chú nhỏ phát hiện trong lúc tổng hợp (để bạn tiện sửa trước khi gửi Mentor)

1. **Lỗi tham chiếu nhỏ ở Mục 4.2:** Trong bản `report_draft.html` / `report_draft.pdf`, câu cuối Mục 4.2 đang ghi *"(Bảng A2 trong Phụ lục)"*, nhưng bảng kết quả thẩm định mù hai người thực tế là **Bảng A1** (còn Bảng A2 là bảng dấu vết SHA-256).
2. **Đồng bộ thời gian xuất PDF:** Script `scripts/build_p1_v5_tmlr_report_draft_vi.py` có dấu thời gian sửa lần cuối `20:38` ngày 09/12, muộn hơn file `report_draft.html` và `report_draft.pdf` (`14:19` ngày 09/12). Khi có dịp chỉnh sửa bản PDF để gửi Mentor, nên sửa luôn tham chiếu Bảng A1 và xuất lại file PDF một lượt.
