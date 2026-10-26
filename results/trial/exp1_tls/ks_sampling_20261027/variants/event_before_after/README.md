# KS: event_before_after

Lấy N+1 packet gần nhất mỗi phía completion trong cùng flow; không lấy interval bắc qua event. Thiếu packet ghi N/A.

Đây là diễn giải/phép đo bổ sung ở phần bài bỏ ngỏ, chưa được tác giả xác nhận; không phải thuật toán phòng thủ mới.
Tham số, cohort, tap, selector, N, coverage và kết quả trong [groups.csv](groups.csv). Zero test là N/A, không phải pass.
Cơ chế chung và phần ngoài bài: [thiết kế](../../README.md), [báo cáo](../../../../../../docs/analysis/ks-sampling-audit-20261027.md).
Giữ primary/official; raw test giữ group ID và cohort riêng.
