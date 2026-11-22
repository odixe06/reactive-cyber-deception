# Receipt vận hành

Receipt giữ dữ liệu của từng thời điểm. Trạng thái hiện hành ở
[bàn giao](../handover.md), trình tự ở [session log](../session-log.md).

| Thư mục | Nội dung |
|---|---|
| [exp1](exp1/) | Audit baseline và preflight resume |
| [exp1_spe](exp1_spe/) | Telemetry của full mã hóa |
| [exp2](exp2/) | Audit prefix, lượt loại và các lần nối campaign |
| [exp3](exp3/) | Audit partial Gemini và probe đã ẩn thông tin nhạy cảm |
| [host](host/) | Snapshot lúc dựng môi trường |
| [sessions](sessions/) | Kiểm tra, tạm dừng và đóng phiên |

Các bộ receipt nhiều file như backup và reset giữ chung với
[thư mục operation](../). Root dữ liệu và snapshot của campaign giữ nguyên.
