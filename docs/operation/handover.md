# Bàn giao — 2026-12-13

Hồ sơ báo cáo cục bộ tại `submission/report/README.md` có chỉ mục bản nộp,
nhật ký Notion, LaTeX và nguồn hình.

Docker đã khởi động cho lượt Exp4 Full. Các campaign trước đã audit. Lần rà soát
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

[Batch Exp4 Full](../runbook.md#exp4-full-đủ-hai-tải) dừng ở job
`exp4-full-k48-20261213_203645` với exit 1. Dùng kernel 7.0.0-48,
quota 1.300/10.000 µs, Ryu RAM 4 GiB, 120 request TCP. Có 20 cặp 0/40 ICMP/s,
xen kẽ theo baseline. [Log](../../results/logs/exp4/exp4-full-k48-20261213_203645.log)
và [output](../../results/trial/exp4/full_pc_q013_kernel48_matched_20261213_203645/).
Đã nhận 1/20 lượt không tải và 0/20 lượt có tải. Lượt hợp lệ có 9 SHA raw
khớp, 120/120 reply. Ba lần thử có tải hoàn tất workload, nhưng bị loại do
CPU ngoài lab 12,68%, 11,57% và 14,39%, vượt 10%. Boot và source vẫn khớp
manifest. Stack đo đã dừng. Sau lỗi, ba cửa sổ CPU ngoài lab đo được 12,67%,
10,34% và 19,87%. Chrome chiếm phần lớn CPU trong mẫu tiến trình. Có thể tiếp
tục cùng output khi tải host ổn định dưới guard.

Setup báo `EXP2_HOST_READY`. [Lượt đơn](../../results/trial/exp4/full_pc_q013_kernel48_20261213_202245/)
kết thúc workload nhưng bị guard loại vì CPU ngoài lab 10,13%, ngưỡng 10%.
Lượt đơn nằm ngoài batch. Baseline lịch sử dùng kernel 7.0.0-44.

| Experiment | Trạng thái và bằng chứng |
|---|---|
| Exp1 plaintext và SPE | [Baseline, full và ablation](../../results/official/README.md#exp1-plaintext) |
| Exp2 | 280 lượt, 20 khối. [Báo cáo và selection](../../results/official/README.md#exp2-kvm) |
| Exp3 | Canonical full và 4 LOO. [Báo cáo](../../results/official/README.md#exp3-honeydata), [Kaggle ledger](kaggle-runs.md) |
| Exp4 | 40 lượt baseline PC. [Báo cáo và giới hạn](../results.md#exp4--baseline-pc). Trial envelope Pi khóa 500/600 MHz, 6 cặp mỗi mức: [kết quả](../../results/trial/exp4/pi_locked_20261214.md). Chốt 500 MHz, baseline và Full 10 khối: [kết quả](../../results/trial/exp4/pi500_baseline_full_20261215.md). |

Đã chuẩn hóa chỉ mục experiment, gom receipt vận hành theo nhóm và chạy
429 test. Evidence thuộc diện Git ignore của các campaign Exp2–4 mới đã
kiểm SHA trên [backup evidence](backup-20261122-evidence/RESTORE.md).
Root và snapshot kết quả giữ nguyên.

[Khởi động lại](restart.md), [runbook](../runbook.md),
[session log](session-log.md), [receipt](receipts/README.md).
