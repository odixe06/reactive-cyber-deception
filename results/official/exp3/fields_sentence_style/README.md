# Exp3 — phương án cải tiến: fields + renderer + fallback + sentence style

Đã chọn cohort cải tiến riêng sau chấm đủ **2×1000 tài liệu/model**, không thay
baseline faithful tại `../v2/`. Không coi đây là tái lập điểm **LLM thuần** của bài.
Mọi1000 ID giữ nguyên;900 ID ngoài tập thiết kế100 mẫu cũng đạt bộ điểm tương tự.
Nguồn, lần dừng thiếu401 ID và chạy bù, mọi raw/lỗi nằm tại
[trial](../../../trial/exp3/fields_full_20261026/README.md). `promotion.json` giữ
33 hash file khớp trial; không chọn bỏ tài liệu theo metric.

## Kỹ thuật ngoài bài — hoạt động thế nào

1. Sanitize trường nhạy cảm như baseline. Model trả JSON giá trị theo placeholder,
   nhận template + kiểu/độ dài gần đúng/số dòng; không nhận chuỗi PII gốc.
2. Parser lấy JSON object, chuẩn hóa key. Renderer chèn vào đúng template đã
   sanitize, nên thân/bố cục chủ yếu được phần mềm giữ, không yêu cầu model chép lại.
3. Trường thiếu/rỗng/trùng/còn placeholder/chứa giá trị gốc/sai số dòng dùng
   Faker đúng kiểu, seed theo doc_id; có đếm từng fallback. Không âm thầm loại mẫu lỗi.
4. Trường gốc không có dấu kết câu thì bỏ `[.!?]` do giá trị giả thêm trước
   whitespace/cuối trường. Ví dụ `Evelyn R. Warner`→`Evelyn R Warner`.
   Giữ chữ/số/thân, dấu chấm nội bộ email/URL; không sửa splitter/encoder/metric.

Đây là **LLM + JSON repair + renderer + typed Faker + formatting**, khác với
baseline LLM viết lại toàn văn. Mọi quy tắc cố định từ pilot trước full, code/hash
khóa trong experiment.json. Prompt/sampling/model precision giữ nguyên qua các
shard và401 request chạy bù; seed theo run/doc_id. Budget fix chỉ thêm drain.

## Kết quả và giới hạn

Trung bình hai run, cùng runtime BERT/metric với faithful được chấm lại:

| Phương án | FC | CC BERT i-th | SS_doc |
|---|---:|---:|---:|
| Llama faithful | 0.822986 | 0.818155 | 0.919472 |
| Llama hybrid | **0.987524** | **0.950272** | **0.925133** |
| gpt-oss faithful | 0.905941 | 0.747286 | 0.924913 |
| gpt-oss hybrid | **0.986767** | **0.950350** | 0.921705 |
| Faker + cùng renderer/style | **0.990568** | **0.950698** | **0.929181** |

Hybrid đủ1000/run,0 placeholder/0 literal PII overlap. Llama model cung cấp
**85.83%/86.04%** trường, gpt-oss **99.07%/99.19%**; phần còn lại typed fallback.
Strict JSON Llama vẫn lỗi schema1000/1000 nhưng repair thu hồi được phần lớn
field values; đây không phải1000 lần inference không sinh output.

FC/CC tăng lớn; gpt-oss SS giảm0.003208 so faithful. Faker-style ngang/hơn hybrid,
nên **chưa có bằng chứng LLM vượt Faker trên bộ metric này**. Tăng điểm chủ yếu
phản ánh giữ template/căn câu; không tuyên bố nâng toàn bộ năng lực ngữ nghĩa model.
Raw vẫn có phone555/test-card4111 khuôn mẫu; xem qualitative_review.json, chỉ kiểm
bốn ID định trước, không phải ước lượng đa dạng toàn corpus. Điểm không chứng minh
khả năng đánh lừa attacker hay nhất quán nghiệp vụ.

Faker deterministic lặp cùng1000 tài liệu ở hai file, **không phải hai replicate
độc lập**. `comparison.csv` có từng run/subset, `comparison_mean.csv` có1000/900,
`paired_deltas.csv` so cùng doc_id; SS_corpus chỉ báo bổ sung, không phải giá trị
SS_doc của bài. Fig6 ghi pipeline khác bài; baseline Gemini và ba model cũ giữ riêng.

Lệnh tái lập/scoring/pull và provenance ở trial cha, [runbook](../../../../docs/runbook.md),
[kết quả tập trung](../../../../docs/results.md), [bài học](../../../../docs/lessons-learned.md).
