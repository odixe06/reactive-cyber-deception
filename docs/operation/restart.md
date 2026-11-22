# Kiểm / khởi động lại

Đọc [bàn giao](handover.md) và [runbook](../runbook.md). Khóa runtime cần áp
lại sau reboot khi stack dừng. Đối chiếu notification với trạng thái job thật.

## Kiểm host và trạng thái job

```bash
uname -r
docker ps
cat /sys/devices/system/clocksource/clocksource0/current_clocksource
```

Đối chiếu job active, PID và boot trong [bàn giao](handover.md) với manifest.
Sau reboot, khi stack dừng, áp profile đo theo
[runbook](../runbook.md#khôi-phục-khóa-sau-reboot). Snapshot `/run/rcd-*` của boot
cũ giữ provenance tại root đo. Setup tạo snapshot mới. IRQ có thể đổi số,
đối chiếu phạm vi CPU và policy theo checkpoint.

## Điểm vào theo experiment

- **Exp1 plaintext và mã hóa** đã audit. Xem [report và controls](../../results/official/README.md).
- **Exp2** đã audit 280 lượt. Với campaign mới, dùng
  `sudo bash scripts/exp2_host_setup.sh` khi stack dừng sau reboot.
  `EXP2_HOST_READY` xác nhận khóa host. [Runbook Exp2](../runbook.md#exp2).
- **Exp3** xem [Kaggle ledger](kaggle-runs.md) và [publisher canonical](../runbook.md#exp3--công-bố-canonical-từ-output-đã-audit).
- **Exp4** đã audit 40 lượt baseline PC. [Runbook Exp4](../runbook.md#exp4--baseline-pc).
- Backup/runtime: [restore](backup-20261030-v2/RESTORE.md).

Native host tham chiếu dùng `tsc`. Lịch sử vận hành ở [session log](session-log.md).
