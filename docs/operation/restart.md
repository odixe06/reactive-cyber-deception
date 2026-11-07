# Kiểm / khởi động lại

Đọc [bàn giao](handover.md), rồi [runbook](../runbook.md). Không tự resume job từ
notification cũ. Runtime locks mất sau reboot; setup5lệnh chỉ khi boot mới/stackdừng.

## Trạng thái cần kiểm

```bash
uname -r
docker ps
cat /sys/devices/system/clocksource/clocksource0/current_clocksource
```

Baseline kernel42 đã xóa raw theo user; không còn continuation. Kế hoạch freshN0
trên kernel43 cần validation trước official và phải push snapshotGitHub trước đo.
Không dùng launcher/root lịch sử hoặc bỏ kernel/source/profile guard.

## Phần khác

- Exp1 mã hóa: [source/state](../../experiments/exp1_spe/README.md).
- Exp3: [Kaggle ledger](kaggle-runs.md); không sinh lại corpus đã đủ. Chỉ xem kernel dự án đã push.
- Exp2–4: chỉ chạy khi có yêu cầu mới; historicalcohort là trial theo registry.
- Backup/runtime: [restore](backup-20261030-v2/RESTORE.md).

Nativehost dùngtsc; không áp workaroundWSL/Hyper-V hoặc dừngNTP của phiên cũ.
Các findings và lệnh lịch sử ở [runbook](../runbook.md), [findings](../findings.md),
[session-log](session-log.md); không cần đọc toàn bộ khi restart.
