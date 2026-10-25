# Exp3: giữ phong cách kết câu trong trường giả

**Trial pilot; chưa chọn chính thức.** Cùng raw JSON 2 × 100/model và cùng pipeline
[fields-repaired](../fields_repaired_20261025/README.md), thêm đúng một quy tắc định dạng.

**Ngoài bài:** nếu giá trị gốc không có `[.!?]` đứng trước whitespace/cuối giá trị,
bỏ các dấu như vậy do giá trị giả thêm vào. Ví dụ `Evelyn R. Warner` → `Evelyn R Warner`,
`Acme Inc.` → `Acme Inc`. Giữ chữ, số, nội dung thân, newline và các dấu khác;
không đổi dấu chấm nội bộ email/URL. Trường gốc có kết câu không bị chuẩn hóa này.
Không chèn/copy PII, không đổi splitter/encoder/công thức CC, không tối ưu trực tiếp
điểm từng tài liệu. Đếm số dấu đã bỏ và Faker fallback trong từng record.

Động cơ đã quan sát: output template-rendered có CC best-match ~0.98 nhưng CC
index ~0.76; mẫu d0000 tăng 48→57 câu vì dấu chấm trong trường giả, làm lệch căn
câu phía sau dù thân giống. Đây là xử lý định dạng giá trị ngoài bài, không phải
bằng chứng nội dung model vốn kém ngữ nghĩa. Vẫn báo cả CC chính và biến thể chẩn đoán.

So paired cùng 100 ID với faithful và fields-repaired; giữ mọi tài liệu và raw nguồn.
Nếu pilot cải thiện mới mở rộng, không đưa 100 mẫu vào bảng chính thức 1000 mẫu.


## Kết quả / quyết định

| Model | Run | FC | CC chính | SS_doc |
|---|---:|---:|---:|---:|
| Llama-3-8B | 1 | 0.9873 | 0.9481 | 0.9243 |
| Llama-3-8B | 2 | 0.9875 | 0.9531 | 0.9249 |
| gpt-oss-20b | 1 | 0.9865 | 0.9486 | 0.9210 |
| gpt-oss-20b | 2 | 0.9861 | 0.9517 | 0.9211 |

Cả 100 ID/run/model đều được chấm, không leak/placeholder. Pilot cho thấy hiệu quả
format/căn câu nhưng không đưa vào official. Đã mở rộng fixed-rule tại
[fields_full_20261026](../fields_full_20261026/README.md), có Faker-style control
và kiểm riêng 900 ID chưa dùng thiết kế.
