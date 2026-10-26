# Audit đa dạng / tính hợp lệ field hybrid

Chỉ phân tích output đã sinh, không sửa và không sinh thêm. Cả1000doc/run/model
Llama/gpt/Faker-style giữ template và cùngentity lặp (regexbackreference),
extractionfailed0. Không xuất rawgiá trị; JSON chỉ count/hash/frequency.

PHONE unique/2000field: Llama119/92(run1/2) =5.95/4.60%, gpt297/326
=14.85/16.30%, Faker2000/2000=100% (Faker hai file cùngmẫu, khôngindependent).
Giá trị phổ biến nhất Llama479/2000 ở cảhai run; gpt372/379. Đây là bằng chứng
định lượng thiếu đa dạng, mở rộng review4ID trước. Distinctfraction không tự
chứng minh attacker phát hiện hoặc dữ liệu không hợp lệ.

EMAIL regex cơ bản, PHONE7..15digit sau bỏextension là plausibility rộng,
khôngcountryvalidation. Card chỉ kiểm candidate13..19digit/Luhn; format không
nhận dạng đánhunchecked, **không đánhinvalid**. Không gọi cácheuristic này
là metricpaper. Renderer/Faker tăngFC/CC/SS không bảo đảm realism/diversity.

```bash
PYTHONPATH=. python scripts/audit_honeydata_fields_20261026.py
```

field_audit.json giữ hash nguồn/theo run/type. Hướng mới: typedvalidation và
entityconsistency/diversity phải báo bên cạnh macro; chưa triển khai/đo thêm
vì user yêu cầu đóng phiên. Khôngpromote phương án nào từ audit này.
