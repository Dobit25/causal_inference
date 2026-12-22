
# P1-v3 Statistical Ensemble Protocol Amendment
## Statistical Skeleton Robustness → Evidence-Selective Causal Orientation

### 0. Mục đích của tài liệu

Tài liệu này là **implementation handoff** cho việc mở rộng P1-v3 từ statistical parent đơn nhất sang **multi-algorithm statistical skeleton ensemble**, nhằm kiểm tra một trong những critique quan trọng nhất của mentor:

> **Liệu BOSS skeleton có phải là bottleneck khiến evidence-selective orientation chưa đạt mức precision yêu cầu hay không?**

Amendment này không nhằm thay đổi toàn bộ research direction. Nó chỉ mở rộng statistical layer để kiểm tra có hệ thống:

1. Single-BOSS có phải là bottleneck hay không?
2. Bootstrap-BOSS có tạo statistical evidence ổn định hơn Single-BOSS hay không?
3. Một ensemble của nhiều họ causal-discovery có giảm false-positive adjacency hay không?
4. Skeleton tốt hơn có thực sự cải thiện semantic selective orientation hay không?
5. Cải thiện statistical layer có dịch chuyển risk–coverage trade-off của final hybrid graph hay không?

Paper hiện tại đã có P0 positive result và P1 negative result: trên P1, Edge-Selective policy chỉ đạt **83/97 = 85.57% precision**, thấp hơn registered gate 95%, vì vậy protocol đã dừng trước holdout.

Amendment này phải bảo toàn nguyên tắc đó: **negative result không bị sửa hoặc xóa; experiment mới phải được freeze trước execution.**

---

# 1. Research hypothesis của amendment

## H1 — Statistical skeleton robustness

Một heterogeneous statistical ensemble có thể tạo skeleton chính xác hơn Single-BOSS, đặc biệt bằng cách giảm false-positive adjacencies.

Cần kiểm tra:

```text
Single-BOSS
vs
Bootstrap-BOSS
vs
Majority-Ensemble
```

trên:

- adjacency precision
- adjacency recall
- adjacency F1
- false-positive adjacency rate
- false-negative adjacency rate

---

## H2 — Bootstrap stability

Bootstrap-BOSS có thể cung cấp statistical evidence ổn định hơn Single-BOSS.

Cần kiểm tra:

```text
Single-BOSS
    vs
Bootstrap-BOSS
```

ở:

- adjacency quality
- stability distribution
- number of retained edges
- unresolved/compelled structure

Không được suy luận trước rằng stability cao = precision cao; đây chính là một trong những điểm mentor yêu cầu kiểm chứng.

---

## H3 — Skeleton quality → semantic orientation reliability

Nếu ensemble tạo skeleton tốt hơn, semantic selector sẽ ít có false-positive adjacency để orient hơn, từ đó final orientation precision có thể tăng.

Causal chain cần kiểm tra là:

```text
Better statistical skeleton
        ↓
fewer false-positive adjacencies
        ↓
fewer unsupported candidate edges
        ↓
fewer wrong semantic orientations
        ↓
higher selective precision
```

Đây là hypothesis trung tâm của amendment.

---

## H4 — Uncertainty-aware selective behavior

Cải thiện statistical evidence không nên đạt được bằng cách ép hệ thống publish thêm nhiều edges.

Mục tiêu phải là:

```text
higher precision
+
controlled coverage
+
preserved abstention
```

Do đó phải báo cáo cả:

- precision
- coverage
- abstention
- risk–coverage relationship

chứ không chỉ một accuracy number.

---

# 2. Phạm vi execution

## 2.1. Cohort

Giữ nguyên:

- P1-v3 development cohort
- 30 scenes
- scene IDs: `P1V3SD000–029`
- cùng SCM generation protocol
- cùng `N = 2,000`
- chưa gọi semantic model trong statistical-only stage

Không được:

- đổi SCM sau khi thấy kết quả
- đổi sample size để cải thiện một method
- tạo lại scene vì một thuật toán cho kết quả xấu
- thêm holdout scenes
- mở 80-scene holdout
- dùng oracle information làm input cho bất kỳ statistical method nào

P1 hiện được thiết kế với synthetic linear non-Gaussian SCM, 5–7 nodes và development/holdout separation; holdout phải tiếp tục được giữ kín.

---

# 3. Statistical methods

## 3.1. Primary methods

Primary comparison gồm:

1. Single-BOSS
2. Bootstrap-BOSS
3. PC
4. MMPC
5. FGES

Tổng số statistical fits:

| Method | Fits |
|---|---:|
| Single-BOSS | 30 |
| Bootstrap-BOSS | 30 × 200 = 6,000 |
| PC | 30 |
| MMPC | 30 |
| FGES | 30 |
| **Primary total** | **6,120** |

---

## 3.2. GFCI — sensitivity analysis

GFCI không nằm trong primary majority ensemble.

Lý do:

- GFCI thuộc family khác về assumptions/output semantics.
- GFCI tạo PAG, không phải CPDAG.
- GFCI còn sử dụng FGES trong pipeline của nó, do đó không nên mô tả năm/sáu methods là hoàn toàn độc lập.

GFCI sẽ được chạy như **sensitivity condition**:

```text
GFCI = +30 fits
```

Tổng execution nếu chạy cả sensitivity:

```text
6,120 primary fits
+
30 GFCI sensitivity fits
=
6,150 statistical fits
```

Không được gọi đây là “6,150 independent fits”.

---

# 4. QUY TẮC FREEZE — BẮT BUỘC TRƯỚC KHI CHẠY

Đây là phần quan trọng nhất của amendment.

## Không được chạy 6,150 fits trước khi tất cả các mục dưới đây được khóa.

### 4.1. Implementation/version

Với từng method phải ghi rõ:

- library/framework
- package version
- exact implementation
- git commit/version nếu có
- Python/environment version
- dependency lockfile
- execution seed policy

Cần tạo một manifest dạng:

```text
algorithm_manifest.yaml
```

---

## 4.2. BOSS

Phải khóa:

- exact BOSS implementation
- score
- score parameters
- penalty configuration
- search configuration
- background knowledge configuration
- random seed policy

Không được thay BOSS settings sau khi xem ensemble results.

---

## 4.3. Bootstrap-BOSS

Successor protocol hiện đã freeze:

- 200 bootstrap repetitions/scene
- adjacency candidate thresholds: `0.60 / 0.80 / 0.95`
- direction candidate thresholds: `0.80 / 0.90`

Các threshold này là những candidate configuration đã có trong successor design.

**Quan trọng:** trước execution phải ghi rõ:

- configuration nào là **primary**
- configurations nào là **sensitivity**
- cách bootstrap sample được sinh
- seed schedule
- cách aggregation
- cách xác định stable adjacency
- cách xác định stable direction
- missing/failed bootstrap handling

Không được chạy xong rồi chọn threshold tốt nhất.

---

## 4.4. PC

Phải khóa:

- implementation
- CI test
- significance level / alpha
- conditioning depth
- stable-PC configuration nếu có
- background knowledge
- missing-value handling
- seed nếu implementation có stochastic component

Không được để “PC default configuration” mà không ghi rõ default đó là gì.

---

## 4.5. MMPC

Phải khóa:

- exact implementation
- target-wise execution procedure
- CI test
- alpha
- maximum conditioning set
- output interpretation
- symmetry rule

Đặc biệt phải quyết định trước cách chuyển local parent/children result thành global undirected skeleton.

Ví dụ các khả năng cần chọn **trước execution**:

```text
Conservative:
X ∈ PC(Y) AND Y ∈ PC(X)
→ X—Y
```

hoặc:

```text
Recall-oriented:
X ∈ PC(Y) OR Y ∈ PC(X)
→ X—Y
```

Đây là methodological decision, không được chọn dựa trên kết quả.

---

## 4.6. FGES

Phải khóa:

- exact implementation
- score
- penalty
- search settings
- background knowledge
- output normalization
- handling of unresolved directions

---

## 4.7. GFCI

Phải khóa:

- score
- CI test
- alpha
- search settings
- PAG parser
- deterministic PAG → skeleton conversion rule

**Không được ép PAG thành CPDAG.**

GFCI chỉ được dùng:

```text
PAG
 ↓
skeleton extraction
 ↓
sensitivity analysis
```

Không dùng endpoint orientation của PAG để vote direction trong primary ensemble.

---

# 5. Normalized representation

Tất cả statistical methods phải được đưa về **một canonical representation** trước khi ensemble.

## 5.1. Primary ensemble chỉ vote trên adjacency

Mỗi method phải xuất:

```text
undirected skeleton
```

Ví dụ:

```json
{
  "nodes": ["X000", "X001", "X002"],
  "adjacencies": [
    ["X000", "X001"],
    ["X001", "X002"]
  ]
}
```

Không vote direction ở primary ensemble.

---

## 5.2. Canonicalization

Phải khóa:

- node ordering
- edge ordering
- duplicate removal
- lexical normalization
- self-loop rejection
- unknown-node rejection

Ví dụ:

```text
X001-X000
```

và

```text
X000-X001
```

phải canonicalize thành cùng một edge.

---

# 6. Primary ensemble rule

## 6.1. Thành viên

Primary ensemble gồm:

```text
Single-BOSS
Bootstrap-BOSS
PC
MMPC
FGES
```

Mỗi method có đúng **1 vote**.

Bootstrap-BOSS:

```text
200 bootstrap runs
```

vẫn chỉ được tính là:

```text
1 method vote
```

Không được coi 200 bootstrap samples là 200 independent votes.

---

## 6.2. Majority rule

Primary rule:

```text
edge included if ≥ 3 / 5 methods
agree on adjacency
```

Ví dụ:

| Method | X—Y |
|---|---|
| Single-BOSS | Yes |
| Bootstrap-BOSS | Yes |
| PC | No |
| MMPC | Yes |
| FGES | No |
| **Ensemble** | **Yes (3/5)** |

---

## 6.3. Không được tự thay đổi majority rule

Không được sau khi thấy kết quả chuyển:

```text
3/5
→ 4/5
```

hoặc:

```text
3/5
→ weighted vote
```

Primary rule phải được freeze trước execution.

---

# 7. Sensitivity analyses

Ngoài primary majority rule, chỉ báo cáo dưới dạng sensitivity:

### Intersection

```text
edge ∈ all primary methods
```

### Union

```text
edge ∈ at least one primary method
```

### GFCI-inclusive variant

```text
BOSS
Bootstrap-BOSS
PC
MMPC
FGES
GFCI
```

với rule được freeze trước.

Mục tiêu của sensitivity:

> kiểm tra robustness của conclusion đối với cách xây skeleton.

Không được dùng sensitivity analysis để chọn “winner” sau khi xem kết quả.

---

# 8. Output statistical layer

Mỗi scene phải tạo đủ các artifact sau.

## 8.1. Raw method outputs

```text
single_boss/
bootstrap_boss/
pc/
mmpc/
fges/
gfci/
```

---

## 8.2. Canonical skeletons

```text
normalized/
    single_boss_skeleton.json
    bootstrap_boss_skeleton.json
    pc_skeleton.json
    mmpc_skeleton.json
    fges_skeleton.json
    gfci_skeleton.json
```

---

## 8.3. Ensemble outputs

```text
ensemble/
    primary_majority_3of5.json
    intersection.json
    union.json
    majority_plus_gfci.json
```

---

# 9. Statistical-layer metrics

Mỗi parent graph phải được đánh giá riêng.

## 9.1. Skeleton metrics

Bắt buộc:

- precision
- recall
- F1
- false-positive adjacency count
- false-negative adjacency count

---

## 9.2. Stability metrics

Đối với Bootstrap-BOSS:

- per-edge bootstrap frequency
- histogram/distribution of stability
- retained edge count at each threshold
- stability vs correctness

Không được chỉ báo cáo:

```text
mean stability = ...
```

cần giữ per-edge data để phân tích calibration sau này.

---

## 9.3. Structural metrics

Báo cáo riêng:

- total adjacencies
- compelled directions
- unresolved directions
- graph validity
- empty graph rate
- disconnected graph statistics nếu relevant

---

# 10. Critical diagnostic: False-positive adjacency analysis

Đây phải là một analysis riêng, không chỉ là một dòng trong bảng.

Mục tiêu:

> xác định liệu skeleton ensemble có thực sự giải quyết failure mode mà mentor nêu ra hay không.

Cho mỗi parent:

```text
all predicted adjacencies
        ↓
split:
    true adjacency
    false adjacency
```

Sau đó với false adjacencies:

```text
false adjacency
      ↓
was it presented to semantic selector?
      ↓
was it oriented?
      ↓
if oriented:
    correct / incorrect
```

Phải tạo bảng:

| Parent | FP adjacencies | FP presented to semantic stage | FP oriented | FP-oriented errors |
|---|---:|---:|---:|---:|
| Single-BOSS | ... | ... | ... | ... |
| Bootstrap-BOSS | ... | ... | ... | ... |
| Ensemble | ... | ... | ... | ... |

Đây là một trong những bảng quan trọng nhất của amendment.

---

# 11. Semantic stage — shared evidence design

Sau statistical stage mới bắt đầu semantic stage.

Các parent được so sánh:

```text
B = Single-BOSS
C = Bootstrap-BOSS
D = Primary Ensemble
```

Không cần chạy semantic model 3 lần độc lập.

---

## 11.1. Shared candidate universe

Tạo:

```text
U = B ∪ C ∪ D
```

trong đó `U` là union toàn bộ candidate adjacency pairs.

Chỉ chạy semantic model một lần trên `U`.

Như vậy:

```text
semantic calls ≈ one shared run
```

thay vì:

```text
B semantic calls
+
C semantic calls
+
D semantic calls
```

---

## 11.2. Shared semantic contract

Giữ nguyên:

- Nano snapshot
- prompt
- schema
- validators
- Full stories
- Partial stories
- six-vote agreement
- semantic cache
- response parser
- provenance format

Không được đổi semantic contract chỉ vì statistical ensemble cho kết quả chưa tốt.

P1 hiện đã có một semantic-contract confirmation riêng và kết quả đó phải tiếp tục được phân biệt với scientific holdout validation.

---

# 12. Parent-specific reconstruction

Raw semantic evidence được dùng chung, nhưng **graph reconstruction phải chạy riêng**.

Đúng:

```text
Shared semantic evidence
         ↓
    ┌────┼────┐
    ↓    ↓    ↓
    B    C    D
    ↓    ↓    ↓
 closure closure closure
```

Sai:

```text
Shared semantic evidence
        ↓
global closure
        ↓
reuse the same closure for B/C/D
```

Lý do: B, C và D có skeleton khác nhau.

Meek closure / graph closure phải được tính riêng trên từng parent graph.

---

# 13. Không được để semantic stage gây contamination giữa parent graphs

Ví dụ:

```text
B has:
X—Y
X—Z

D has:
X—Y
X—Z
Y—Z
```

Semantic model có thể nhận candidate universe:

```text
X—Y
X—Z
Y—Z
```

Sau đó:

### B

chỉ dùng semantic evidence cho:

```text
X—Y
X—Z
```

### D

dùng:

```text
X—Y
X—Z
Y—Z
```

Closure cũng được chạy riêng.

---

# 14. Fair-comparison rule

Để so sánh công bằng:

B, C và D phải dùng cùng:

- semantic model snapshot
- prompt
- schema
- parser
- candidate scoring contract
- voting rule
- confidence interpretation
- output validator
- story variant
- seed/replay mechanism nếu áp dụng

Sự khác biệt duy nhất cần được giữ lại là:

```text
statistical parent graph
```

Nếu không, reviewer sẽ không biết improvement đến từ statistical skeleton hay semantic-stage change.

---

# 15. Hybrid-layer metrics

Cho:

```text
B = Single-BOSS
C = Bootstrap-BOSS
D = Ensemble
```

phải báo cáo:

### Validation

- pair validity
- invalid response rate
- parsing failure
- semantic candidate validity

### Evidence categories

- Very High
- High
- Medium
- Uncertain
- `NO_DIRECT_EVIDENCE`

### Orientation

- semantic-selected precision
- semantic-selected coverage
- total published directions
- total abstentions

### Error decomposition

- true-edge orientation
- false-adjacency orientation
- incorrect semantic orientation
- closure-induced error

---

# 16. Risk–coverage analysis

Đây là một deliverable bắt buộc.

Không chỉ report:

```text
precision = 85.6%
```

mà phải tạo risk–coverage / precision–coverage curve.

Trục:

```text
X = Coverage
Y = Precision
```

So sánh:

```text
Single-BOSS
Bootstrap-BOSS
Ensemble
```

trên cùng figure.

Mục tiêu:

> kiểm tra ensemble có dịch chuyển selective-orientation frontier theo hướng giảm risk tại cùng coverage hoặc tăng coverage tại cùng risk hay không.

Mentor đã yêu cầu trực tiếp precision–coverage characterization.

---

# 17. Không được chỉ báo cáo “best threshold”

Nếu có nhiều threshold:

```text
0.60
0.80
0.95
```

phải báo cáo toàn bộ đường cong hoặc bảng.

Không được:

```text
run all thresholds
→ choose best one
→ call it primary result
```

trừ khi selection procedure đã được freeze/register từ trước.

---

# 18. Downstream reasoner

Không chạy downstream reasoner cho tất cả conditions ngay từ đầu.

Execution order:

```text
Statistical screening
        ↓
Hybrid evaluation
        ↓
Check graph-validity / registered advancement criteria
        ↓
Only selected parent conditions
        ↓
Downstream reasoning
```

Primary candidates nên bao gồm:

```text
Single-BOSS
Bootstrap-BOSS
Primary Ensemble
```

GFCI chỉ cần downstream evaluation nếu nó được registered là condition quan trọng sau statistical/hybrid screening.

Không được chọn downstream conditions đơn thuần vì chúng có graph score đẹp nhất sau khi đã xem kết quả.

---

# 19. Downstream metrics

Giữ tách biệt:

### Official answer accuracy

và

### Uncertainty-aware correctness

P0 đã cho thấy hai metric này có thể kể hai câu chuyện khác nhau; raw CPDAG có thể có official accuracy thấp nhưng vẫn bảo toàn uncertainty tốt.

Do đó không được quay lại chỉ dùng một “graph accuracy” number.

---

# 20. Required statistical comparison table

Sau execution phải có một bảng tổng hợp kiểu:

| Condition | Skeleton P | Skeleton R | Skeleton F1 | FP adj. | Semantic precision | Coverage | Final orientation precision |
|---|---:|---:|---:|---:|---:|---:|---:|
| Single-BOSS | | | | | | | |
| Bootstrap-BOSS | | | | | | | |
| Ensemble 3/5 | | | | | | | |

GFCI để bảng sensitivity riêng.

---

# 21. Required error-flow table

Bắt buộc tạo:

| Condition | Total predicted adjacency | False adjacency | FP shown to semantic | FP oriented | Wrong FP orientation |
|---|---:|---:|---:|---:|---:|
| Single-BOSS | | | | | |
| Bootstrap-BOSS | | | | | |
| Ensemble | | | | | |

Mục tiêu là kiểm tra trực tiếp hypothesis:

```text
Ensemble
↓
fewer false adjacencies
↓
fewer unsafe semantic opportunities
↓
fewer final causal errors
```

---

# 22. Required agreement analysis

Tạo pairwise agreement matrix giữa statistical methods.

Ít nhất:

- adjacency Jaccard
- hoặc một metric agreement tương đương đã được freeze

Matrix:

```text
            BOSS  Boot  PC  MMPC FGES
BOSS
Boot
PC
MMPC
FGES
```

Mục đích:

> kiểm tra diversity thực sự của ensemble.

Nếu hai methods gần như luôn cho cùng skeleton, chúng không cung cấp nhiều independent evidence.

---

# 23. GFCI sensitivity report

GFCI phải có report riêng:

### Input

```text
same scene
same N
same SCM
```

### Output

```text
PAG
↓
deterministic skeleton extraction
```

### Compare

```text
GFCI skeleton
vs
primary ensemble
```

Không được diễn giải PAG endpoint marks như CPDAG direction trong primary analysis.

---

# 24. No-go rules

Đồng nghiệp **không được tự ý làm bất kỳ việc nào dưới đây**:

### No. 1

Đổi threshold sau khi xem kết quả.

### No. 2

Đổi algorithm implementation giữa scenes.

### No. 3

Tạo thêm synthetic scenes rồi gộp vào 30 development scenes mà không amendment.

### No. 4

Mở P1 holdout.

### No. 5

Dùng oracle DAG/CPDAG để influence statistical search.

### No. 6

Dùng semantic output để thay đổi statistical skeleton.

### No. 7

Cho bootstrap replicas bỏ phiếu ngang hàng với algorithms.

### No. 8

Dùng global closure chung cho B/C/D.

### No. 9

Chọn downstream condition sau khi xem hybrid performance mà không ghi rõ đây là exploratory analysis.

### No. 10

Xóa negative P1 result cũ.

---

# 25. Logging và provenance

Mỗi scene phải lưu:

```text
scene_id
SCM config/hash
data hash
method
implementation version
parameters
seed
runtime
status
output hash
normalization hash
```

Tạo manifest:

```text
p1v3_statistical_ensemble_manifest.json
```

Manifest phải cho phép truy ngược:

```text
final metric
    ↓
normalized graph
    ↓
raw method output
    ↓
scene
    ↓
SCM/data
    ↓
frozen configuration
```

Mục tiêu là bảo toàn auditability, vốn đã là một trong những điểm mentor đánh giá cao nhất của project.

---

# 26. Suggested execution order

## Phase A — Protocol freeze

Chưa chạy experiment.

Deliverables:

```text
protocol_amendment.md
algorithm_manifest.yaml
environment.lock
ensemble_spec.yaml
normalization_spec.md
semantic_reuse_spec.md
```

Phải được review nội bộ và commit.

---

## Phase B — Dry-run trên fixture nhỏ

Chỉ dùng fixture/debug graph.

Mục tiêu:

- parser đúng
- canonicalization đúng
- MMPC symmetry đúng
- PAG → skeleton đúng
- majority vote đúng
- cache reuse đúng
- closure per-parent đúng

Không dùng fixture result cho scientific metrics.

---

## Phase C — Statistical execution

Chạy:

```text
30 × Single-BOSS
30 × Bootstrap-BOSS
30 × PC
30 × MMPC
30 × FGES
30 × GFCI sensitivity
```

Tổng:

```text
6,150 fits
```

Primary = 6,120.

GFCI = sensitivity +30.

---

## Phase D — Statistical audit

Trước khi semantic model chạy:

- verify all 30 scenes completed
- verify no oracle leakage
- verify no duplicate/missing scene
- verify output canonicalization
- verify all methods use frozen config
- verify ensemble reproducibility
- generate statistical-only report

**Chỉ sau khi audit pass mới được chuyển sang semantic stage.**

---

# 27. Phase E — Shared semantic run

Tạo:

```text
Union candidate pool
=
Single-BOSS
∪ Bootstrap-BOSS
∪ Ensemble
```

Chạy semantic contract một lần.

Lưu raw responses không được sửa.

---

# 28. Phase F — Parent-specific reconstruction

Tạo ba graph families:

```text
H_B = Single-BOSS + semantic evidence
H_C = Bootstrap-BOSS + semantic evidence
H_D = Ensemble + semantic evidence
```

Mỗi family có:

- independent filtering
- independent orientation selection
- independent closure
- independent audit trail

---

# 29. Phase G — Hybrid audit

Tạo:

```text
hybrid_metrics.json
hybrid_error_analysis.csv
risk_coverage.csv
fp_orientation_analysis.csv
```

Đặc biệt kiểm tra:

```text
FP adjacency
→ semantic orientation
→ final error
```

---

# 30. Phase H — Advancement decision

Không chọn model “nhìn tốt nhất”.

Chỉ áp dụng **registered advancement rule**.

Ví dụ logic:

```text
If:
    graph validity passes
    AND registered minimum evidence requirements pass
then:
    candidate can advance
else:
    stop / report failure
```

Exact numerical gates phải lấy từ protocol đã freeze; không được đặt lại dựa trên kết quả mới.

Successor protocol hiện đang có primary gates gồm:

- precision lower bound 95%
- coverage lower bound 20%
- graph validity 100%
- FWER 5%

và high guardrail precision lower bound ≥90%.

Nếu amendment muốn thay đổi gate, đó phải là **một amendment riêng**, không được lẫn vào implementation.

---

# 31. Deliverables cuối cùng cho paper

Sau implementation, đồng nghiệp phải giao tối thiểu:

### A. Protocol

```text
P1-v3_statistical_ensemble_protocol_amendment.md
```

### B. Configuration

```text
algorithm_manifest.yaml
ensemble_spec.yaml
normalization_spec.yaml
```

### C. Raw evidence

```text
raw/
```

### D. Canonical outputs

```text
normalized/
```

### E. Statistical results

```text
statistical_metrics.csv
statistical_agreement.csv
bootstrap_stability.csv
```

### F. Hybrid results

```text
hybrid_metrics.csv
risk_coverage.csv
fp_orientation_analysis.csv
```

### G. Reproducibility

```text
run_manifest.json
environment.lock
checksums.json
```

### H. Human-readable report

```text
p1v3_ensemble_results.md
```

---

# 32. Expected figures/tables cho paper

Sau implementation, tối thiểu chuẩn bị:

### Figure 1
Architecture:

```text
Multiple statistical parents
        ↓
Skeleton ensemble
        ↓
Shared semantic evidence
        ↓
Parent-specific reconstruction
        ↓
Selective orientation / abstention
```

### Figure 2
Skeleton precision–recall/F1 comparison.

### Figure 3
Bootstrap stability vs edge correctness.

### Figure 4
Precision–coverage curves:

```text
Single-BOSS
Bootstrap-BOSS
Ensemble
```

### Figure 5
False-positive adjacency → semantic orientation → final error flow.

### Table 1
Statistical comparison.

### Table 2
Hybrid comparison.

### Table 3
GFCI sensitivity.

### Table 4
Error decomposition.

---

# 33. Interpretation rules

Kết quả phải được diễn giải theo đúng logic sau.

## Case A — Ensemble cải thiện skeleton + final precision

Đây là kết quả mạnh:

```text
better skeleton
→ fewer false adjacencies
→ better selective orientation
```

Có thể dùng làm evidence rằng BOSS dependency thực sự là một bottleneck.

---

## Case B — Ensemble cải thiện skeleton nhưng semantic precision không cải thiện

Đây vẫn là kết quả có giá trị.

Kết luận:

> Statistical skeleton quality alone is insufficient to guarantee selective semantic orientation.

Khi đó cần chuyển trọng tâm sang:

- semantic calibration
- semantic agreement
- thresholding
- error motifs

---

## Case C — Ensemble không cải thiện skeleton

Khi đó hypothesis “BOSS is the major bottleneck” không được hỗ trợ.

Không được tuning ensemble để ép nó tốt hơn.

Đây phải được báo cáo là negative finding.

---

## Case D — GFCI rất khác nhưng không tốt hơn

Không được kết luận GFCI “bad”.

Chỉ kết luận:

> Under the current P1 synthetic SCM and the registered skeleton-extraction procedure, GFCI did not improve the target metric.

---

# 34. Những thứ amendment này CHƯA giải quyết

Đừng claim rằng sau experiment này paper đã hoàn tất.

Mentor vẫn yêu cầu các hướng khác:

### 1. Semantic calibration

Ví dụ:

- calibration curve
- isotonic
- Platt-style calibration

Mentor hỏi trực tiếp về điểm này.

### 2. Comparison với DMCD / ABAPC-LLM

Đây vẫn là missing baseline.

### 3. Larger / broader validation

P1 vẫn synthetic 5–7 nodes; P0 còn nhỏ.

### 4. Effect identifiability / causal effect estimation

Mentor muốn biết uncertainty-aware graph có practical downstream causal-value hay không.

Do đó amendment này chỉ giải quyết:

> **statistical-parent robustness / BOSS dependency**

chứ chưa giải quyết toàn bộ NeurIPS gap.

---

# 35. Definition of Done

Amendment chỉ được coi là **DONE** khi toàn bộ các điều kiện sau đúng:

### Protocol

- [ ] protocol amendment được viết trước execution
- [ ] algorithms/version/config frozen
- [ ] ensemble rule frozen
- [ ] MMPC normalization frozen
- [ ] PAG → skeleton rule frozen
- [ ] Bootstrap configuration frozen
- [ ] semantic reuse rule frozen
- [ ] advancement rule frozen

### Statistical

- [ ] 30 scenes đều hoàn tất
- [ ] 6,120 primary fits complete
- [ ] 30 GFCI sensitivity fits nếu chạy sensitivity
- [ ] no oracle leakage
- [ ] reproducible normalization
- [ ] statistical audit passes

### Ensemble

- [ ] 3/5 majority implemented đúng
- [ ] bootstrap replicas không vote riêng
- [ ] intersection/union được báo cáo như sensitivity
- [ ] GFCI không tham gia primary direction voting

### Semantic

- [ ] shared candidate pool built
- [ ] shared semantic responses cached
- [ ] B/C/D reconstruct riêng
- [ ] closure chạy riêng
- [ ] no semantic cross-contamination

### Analysis

- [ ] skeleton precision/recall/F1
- [ ] FP/FN adjacency
- [ ] bootstrap stability
- [ ] method agreement
- [ ] FP → semantic orientation → final error
- [ ] precision–coverage curve
- [ ] B/C/D comparison
- [ ] GFCI sensitivity

### Reproducibility

- [ ] manifests saved
- [ ] hashes saved
- [ ] environment frozen
- [ ] raw outputs preserved
- [ ] no post-hoc configuration edits

---

# 36. Instruction trực tiếp cho người triển khai

**Không bắt đầu bằng việc chạy 6.150 fits.**

Thứ tự bắt buộc là:

```text
1. Read this amendment
        ↓
2. Inventory current implementations
        ↓
3. Fill every unresolved configuration
        ↓
4. Freeze versions/configs/rules
        ↓
5. Commit protocol amendment
        ↓
6. Run fixture dry-run
        ↓
7. Verify canonical outputs
        ↓
8. Run 30-scene statistical cohort
        ↓
9. Audit statistical outputs
        ↓
10. Build shared semantic union pool
        ↓
11. Run shared semantic contract
        ↓
12. Reconstruct B/C/D independently
        ↓
13. Run hybrid/error/risk-coverage analysis
        ↓
14. Apply registered advancement rule
        ↓
15. Prepare reproducibility bundle
```

**Bất kỳ ambiguity nào về algorithm/version/parameter/conversion rule phải được giải quyết ở bước 3–4, không được tự quyết định giữa execution.**

---

# 37. Research objective cuối cùng của amendment

Không phải:

> “Find the best causal discovery algorithm.”

Cũng không phải:

> “Make the precision exceed 95% at all costs.”

Mà là:

> **Determine whether strengthening the statistical skeleton through heterogeneous causal-discovery methods improves the reliability of evidence-selective semantic orientation, while preserving abstention and uncertainty.**

Đây là câu hỏi nên giữ xuyên suốt amendment.

P1 hiện tại đã cho thấy selective orientation với BOSS chưa đạt registered precision gate: **85.57% vs 95%**. Amendment này có nhiệm vụ kiểm tra một giả thuyết rất cụ thể: **có phải phần statistical skeleton đang là nguyên nhân chính khiến semantic selector thất bại hay không?**

Nếu câu trả lời là **có**, bạn có một bằng chứng rất tốt để tiến tới successor protocol.

Nếu câu trả lời là **không**, bạn vẫn có một negative result có giá trị: **skeleton improvement alone does not solve evidence-selective causal orientation**, từ đó xác định chính xác cần chuyển effort sang calibration/semantic uncertainty.

## Final principle

> **Không tối ưu để “đạt 95%”.**
>
> **Tối ưu để kiểm chứng một hypothesis đã được freeze bằng một experiment có audit trail.**

Đây là cách giữ cho amendment phù hợp với chính điểm mạnh mà mentor đã ghi nhận ở project: transparent negative findings, preregistered gates, frozen holdouts và phân biệt rõ statistical evidence, semantic evidence và uncertainty.