# Bàn giao — 2026-12-13

Hồ sơ báo cáo cục bộ tại `submission/report/README.md` có chỉ mục bản nộp,
nhật ký Notion, LaTeX và nguồn hình.

Docker daemon đang dừng. Các campaign đã audit từ phiên trước. Lần rà soát
này chạy 432 test offline và kiểm 13 chế độ xem bằng dữ liệu demo cũ.

[Demo](../../submission/demo/README.md) có năm kịch bản quay.
[Kết quả](../../submission/demo/results.md) tổng hợp 10 lượt đã chuyển cùng
336 file dữ liệu. Raw và con trỏ lượt hiện hành ở `submission/demo/runs/` trên
máy này. Theo dõi các lượt Exp4 bị ngắt hoặc chạm giới hạn nhiệt trong bảng kết quả.

Khi cần quay lượt mới, khởi động Docker và kiểm profile theo
[runbook](../runbook.md#khôi-phục-khóa-sau-reboot). Kiểm CPU đã nguội trước Exp4.
Xem kịch bản từng clip để chọn tín hiệu cần quay.

Hướng dẫn tải output và tài khoản Kaggle đã cập nhật theo helper trong repo.
Ba bản hướng dẫn huấn luyện cũ lưu cục bộ dưới `archive/20261213-kaggle-training-references/`.

[Chỉ mục khôi phục PCAP Exp1 SPE](orico-pcap-move-20261212.md) ghi vị trí
và checksum sau đợt dọn 12/12.

Lượt [Exp4 Full](../runbook.md#exp4-full-một-lượt) đã kiểm luồng chạy và
Compose offline. Chưa có số đo live. Docker đang tắt và setup host cần sudo.
Kernel hiện tại 7.0.0-48, baseline dùng 7.0.0-44. Chốt kernel trước khi chạy.

| Experiment | Trạng thái và bằng chứng |
|---|---|
| Exp1 plaintext và SPE | [Baseline, full và ablation](../../results/official/README.md#exp1-plaintext) |
| Exp2 | 280 lượt, 20 khối. [Báo cáo và selection](../../results/official/README.md#exp2-kvm) |
| Exp3 | Canonical full và 4 LOO. [Báo cáo](../../results/official/README.md#exp3-honeydata), [Kaggle ledger](kaggle-runs.md) |
| Exp4 | 40 lượt baseline PC. [Báo cáo và giới hạn](../results.md#exp4--baseline-pc) |

Đã chuẩn hóa chỉ mục experiment, gom receipt vận hành theo nhóm và chạy
429 test. Evidence thuộc diện Git ignore của các campaign Exp2–4 mới đã
kiểm SHA trên [backup evidence](backup-20261122-evidence/RESTORE.md).
Root và snapshot kết quả giữ nguyên.

[Khởi động lại](restart.md), [runbook](../runbook.md),
[session log](session-log.md), [receipt](receipts/README.md).
