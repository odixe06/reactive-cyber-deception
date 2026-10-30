# Notion — 30/10 đợt 2

Đích: [Phương pháp cải tiến đồ án](https://app.notion.com/p/406730cee68d80109b6bc472f5400e65).
Theo yêu cầu user, thêm 5 page: RSS ở nhóm giữ pipeline; op_id/retry, P4c identity+TSval,
Gemini/P4d pool và P6b online ở nhóm đổi pipeline. Không tạo trùng P1/P4/P6b cũ: sửa trạng thái,
thêm N=8 vào P4, liên kết sang trial mới; trang mẹ bỏ trạng thái N=0 đã lỗi thời và thêm bảng đợt 2.

Giữ mọi thất bại/giới hạn: manager gốc xóa overlay dưới QEMU khi retry; CRNG lặp; TS v1 async
overshoot; cold_hd bị teardown; pool dùng lại bộ Gemini; P6b false alarm 2/3; N=8 không phải
campaign 100 lượt hay N=8 cho tổ hợp P4c+TS. Official giữ nguyên.

Nguồn cố định commit `5ec9e0b`, không đính ZIP mới. [Payload](payloads.json),
[page IDs](manifest.json), [đọc lại 5 page](verification.json).
Backup lớn và bằng chứng xem [Release v2](../backup-20261030-v2/RESTORE.md).
