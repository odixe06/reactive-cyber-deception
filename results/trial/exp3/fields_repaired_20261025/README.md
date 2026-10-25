# Exp3: JSON-fields + parser + renderer + fallback theo kiểu

**Pilot 2 × 100/model; chưa chọn chính thức.** Dùng đúng 100 `doc_id` đầu corpus v2,
cùng tập cho Llama-3/gpt-oss và baseline faithful; mọi mẫu đều được giữ, không chọn
theo FC/CC/SS. Raw model nằm ở trial [fields-json](../fields_json_20261025/README.md).

## Kỹ thuật ngoài bài

1. Model sinh JSON giá trị giả thay vì viết lại tài liệu; prompt có kiểu, số ký tự
   gần đúng và số dòng, không PII gốc.
2. Parser lấy JSON object hợp lệ đầu tiên, bỏ câu dẫn/fence/note; key `TYPE_N` được
   chuẩn thành `[[TYPE_N]]`. Key không tồn tại trong template bỏ, có đếm.
3. Trường thiếu/rỗng/còn placeholder/trùng giá trị/chứa PII gốc/sai số dòng dùng
   Faker đúng kiểu, seed theo `doc_id`; literal `\\n` ở trường nhiều dòng chuẩn thành
   newline. Đây là fallback công khai, không gọi là model tự sinh toàn bộ giá trị.
4. Renderer thay vào template sanitized; kiểm đủ key, không residue/PII gốc.
   Không sửa thân theo điểm metric, không cắt/pad để ép điểm, không đổi corpus/metric.

Đây là **LLM + template renderer + parser + Faker**, không phải baseline LLM thuần
của bài. Format được renderer đảm bảo phần lớn. Quy tắc xử lý cố định trước khi chấm.
Mỗi record có `upstream_error`, `processing_stats`, SHA-256/đường dẫn raw nguồn.

Llama: giá trị lấy từ model **86.92% / 85.36%** trường (run 1/2), fallback 219/245
trên 1674 trường/run. gpt-oss: **99.46% / 99.04%**, fallback 9/16 trường. Không giấu
chi phí sinh đầu vào lỗi hoặc gọi nhánh có nhiều fallback là cải thiện riêng model.

## So paired

`run{1,2}/generations/*__faithful-subset.jsonl` = output baseline chính thức trên
đúng 100 ID này; `*__fields-repaired.jsonl` = phương án mới. Chấm cùng corpus con,
metric/encoder; không so điểm pilot với mean của 1000 baseline khác tập.
`manifest.json` giữ nguồn. Chỉ mở rộng/chọn chính sau khi kiểm kết quả và coverage.

```bash
python -m rcd.honeydata.ablation --mode fields-repaired --corpus results/trial/exp3/fields_json_20261025/corpus_100.jsonl --source <raw-generation.jsonl> --out <trial-generation.jsonl>
```


## Kết quả / quyết định

TB 2 × 100 paired: Llama FC 0.9866, CC 0.7680, SS_doc 0.9246; gpt-oss FC 0.9756,
CC 0.7289, SS_doc 0.9210. Faithful trên cùng ID: CC 0.811 và 0.750. **Không chọn**:
FC tăng nhưng CC giảm; không dùng format tốt để che metric kém.

Dấu chấm trong tên/viết tắt giả tăng số câu, làm lệch căn i↔i dù thân giữ nguyên.
Nhánh định dạng riêng [sentence-style](../fields_sentence_style_20261026/README.md)
kiểm nguyên nhân này; metric/encoder/splitter vẫn giữ nguyên.
