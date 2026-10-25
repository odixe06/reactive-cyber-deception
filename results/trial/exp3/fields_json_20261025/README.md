# Exp3: JSON trường nhạy cảm + renderer template

**Trial; chưa chọn chính thức.** User cho chạy trước trên model tự host/Groq,
không đợi Gemini baseline. Groq probe thành công rồi gặp TPM 429, đã dừng;
log/lỗi giữ nguyên. Hai model tự host đã hoàn tất pilot 2 × 100/model.

Ngoài bài: model trả JSON `{placeholder: giá trị giả}` thay vì viết lại toàn bộ
tài liệu. Pipeline thay giá trị vào template sanitized. Prompt thêm kiểu trường,
số ký tự gần đúng và số dòng của giá trị đã gỡ; không gửi PII gốc. Cách này làm
format được đảm bảo phần lớn bởi renderer, nên phải báo **LLM + template renderer**,
không gọi là khả năng giữ format của model thuần như baseline.

Validation: key đủ/đúng, chuỗi không rỗng, không placeholder còn sót, giá trị khác
nhau, không PII gốc trong output. Lỗi validation giữ record lỗi và được tính vào
coverage/error rate; không fallback âm thầm và không chỉ chấm mẫu thành công đẹp.
Sinh lại theo resumability vẫn giữ mọi lỗi trong JSONL để thống kê số lần thử.

Pilot: cùng 100 tài liệu đầu corpus v2 cho các model/nhánh, giữ temperature 0.7,
top_p 0.95, max_tokens 4096. Chấm baseline trên đúng tập con để so paired. Nếu
pilot tốt mới mở rộng đủ 2 × 1000; pilot chưa thay kết quả chính thức.

```bash
PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python
$PY -m rcd.honeydata.generate --provider gemini:gemini-3.5-flash-lite --strategy fields-json --corpus data/corpus/docs_v2.jsonl --max-tokens 4096 --limit 100 --out results/trial/exp3/fields_json_20261025/run1/generations/gemini.jsonl
```


## Kết quả strict / quyết định

Raw Llama đủ 100 ID/run nhưng strict validator chấp nhận **0/100** ở cả hai run:
output có câu dẫn/fence/key không đúng hoặc thiếu, không phải không có giá trị giả.
Giữ toàn bộ raw/lỗi. Nhánh strict không được chọn; parser và typed fallback được
thử riêng tại [fields-repaired](../fields_repaired_20261025/README.md), không âm thầm
sửa baseline hay loại mẫu lỗi khỏi mẫu số.
