# KS: adjacent_rolling

So block 500 IPI với block 500 kế tiếp, bước 500. Hai test kế nhau dùng chung một block, không độc lập.

Đây là diễn giải/phép đo bổ sung ở phần bài bỏ ngỏ, chưa được tác giả xác nhận; không phải thuật toán phòng thủ mới.
Tham số, cohort, tap, selector, N, coverage và kết quả trong [groups.csv](groups.csv). Zero test là N/A, không phải pass.
Cơ chế chung và phần ngoài bài: [thiết kế](../../README.md), [báo cáo](../../../../../../docs/analysis/ks-sampling-audit-20261027.md).
Giữ primary/official; raw test giữ group ID và cohort riêng.
