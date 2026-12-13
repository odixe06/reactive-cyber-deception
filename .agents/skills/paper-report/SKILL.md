---
name: paper-report
description: Chạy cả quy trình viết báo cáo đồ án theo bố cục một bài báo gốc rồi đăng lên Notion.
disable-model-invocation: true
---

# Báo cáo theo bố cục bài báo

Router cho bốn skill con. Chạy theo thứ tự; mỗi bước xong khi đạt điều kiện ghi bên cạnh.

1. **Tổng hợp nội dung**: skill `report-synthesis`. Xong khi có dàn ý đủ mọi đề mục của bài gốc, mỗi đề mục có nguồn evidence official, và danh sách hình/biểu đồ cần vẽ.
2. **Vẽ hình**: skill `report-drawio` cho kiến trúc, sequence, pipeline và topo từng experiment. Xong khi mọi PNG đã được mở ra xem và không còn chữ đè lên đường hoặc icon.
3. **Vẽ biểu đồ**: skill `report-charts`, một biểu đồ cho mỗi experiment và một cho ablation. Xong khi mọi PNG đã xem và số trên biểu đồ khớp bảng.
4. **Đăng Notion**: skill `report-notion`. Xong khi đọc lại trang thấy đủ đề mục, đủ ảnh, đủ link tài liệu tham khảo.

Sau bước 4: ghi receipt vào `submission/report/publication.md` (trang đích, lựa chọn của user, nguồn hình), thêm một mục vào `docs/operation/session-log.md`, rồi báo user các việc tay còn lại (tên nhóm, MSSV, giảng viên, property Notion, commit).

Khi user sửa yêu cầu giữa chừng, cập nhật quy tắc tương ứng trong skill con, để lần sau khỏi phải nhắc lại.
