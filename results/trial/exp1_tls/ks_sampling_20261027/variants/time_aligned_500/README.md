# KS: time_aligned_500

Giữ 500 IPI/mẫu nhưng ghép theo thời gian kết thúc IPI đầu block reference. Binary search cần timestamp đơn điệu; thiếu coverage hoặc đảo thứ tự ghi N/A.

Đây là diễn giải/phép đo bổ sung ở phần bài bỏ ngỏ, chưa được tác giả xác nhận; không phải thuật toán phòng thủ mới.
Tham số, cohort, tap, selector, N, coverage và kết quả trong [groups.csv](groups.csv). Zero test là N/A, không phải pass.
Cơ chế chung và phần ngoài bài: [thiết kế](../../README.md), [báo cáo](../../../../../../docs/analysis/ks-sampling-audit-20261027.md).
Giữ primary/official; raw test giữ group ID và cohort riêng.
