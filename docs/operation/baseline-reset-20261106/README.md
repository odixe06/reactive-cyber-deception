# Reset baseline Exp1 — 2026-11-06

User yêu cầu chỉ xóa baseline cũ, giữ trial cần thiết và trích bài học. Đã xóa
hai root `paper_baseline_20261105` và `paper_baseline_recovery_20261105` dưới
`results/official/exp1/`: 1.604.128.252 byte logic. Không xóa trial plaintext,
mã hóa hoặc kết quả experiment khác.

[Receipt](receipt.json) ghi phạm vi, thời gian, số file và SHA manifest.
Mỗi thư mục con giữ manifest/control map/log điều phối/checkpoint/README và
`run_inventory.json`; không giữ raw RTT/backend/PCAP/log controller lớn hoặc
snapshot source. Hai bộ 46 snapshot đã kiểm đúng SHA trước khi xóa. Hồ sơ chỉ
còn provenance lịch sử, không thể recompute toàn bộ từ raw đã xóa.

- Đợt đầu: 1 lượt hoàn tất, 1 timeout; cả hai có bộ artefact sau phục hồi.
- Đợt recovery: 168 lượt hoàn tất/12 block; thêm 1 lượt có metadata nhưng chưa
  finalize. Không phải 169 quan sát hoàn chỉnh. Không resume block 13.
- Không lượt nào dùng CPU lock mới; N chính thức mới bắt đầu bằng 0.

Bài học đã trích vào [lessons](../../lessons-learned.md), nguyên nhân logging/
timeout và cách sửa nằm ở [diagnosis](../../analysis/exp1-timeout-diagnosis-20261106.md).
Trial kiểm các kết luận vẫn giữ. Image IDs đã đối chiếu với calibration rồi
chuyển sang `experiments/exp1/image_manifest.json`, để runner plaintext và mã
hóa không phụ thuộc thư mục baseline đã xóa. Không rebuild image.
