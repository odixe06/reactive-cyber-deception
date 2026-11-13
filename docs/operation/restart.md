# Kiểm / khởi động lại

Đọc [bàn giao](handover.md), rồi [runbook](../runbook.md). Không tự resume job từ
notification cũ. Runtime locks mất sau reboot; setup5lệnh chỉ khi boot mới/stackdừng.

## Trạng thái cần kiểm

```bash
uname -r
docker ps
cat /sys/devices/system/clocksource/clocksource0/current_clocksource
```

Baseline280/full280/ablation840 đã hoàn tất raw audit và báo cáo;
stack dừng, không còn lượt Exp1 plaintext cần resume.
Root/receipt/report ở [bàn giao](handover.md); không tựlaunch cohort mới.

Sau reboot, khi stack dừng, chạy5lệnh trong
[runbook](../runbook.md#khôi-phục-khóa-sau-reboot). Snapshot `/run/rcd-*` của boot
cũ không được restore sang boot mới; setup tạo snapshot mới. Raw/source/manifest/
checkpoint và longjobs state trên disk vẫn giữ. IRQ có thể đổi số: đối chiếu
identity/phạm vi CPU và policy theo checkpoint, không mặc định tương đương.

## Phần khác

- Exp1 mã hóa: baseline120 đã đo và audit; trạng thái cuối ở [bàn giao](handover.md),
  [report](../../results/official/exp1_spe/baseline_b1_replace18_kernel43_3600_20261113/AUDITED_REPORT.md).
  User2026-11-13 mở pilotF→D→A→P để chọnfull; job/trạngthái hiện hành ở bàn giao.
  Không tựresume/relaunch khi chưa reviewfailure hoặc từnotificationcũ; officialfull/ablation chưa mở.
- Exp3: [Kaggle ledger](kaggle-runs.md); không sinh lại corpus đã đủ. Chỉ xem kernel dự án đã push.
- Exp2–4: chỉ chạy khi có yêu cầu mới; historicalcohort là trial theo registry.
- Backup/runtime: [restore](backup-20261030-v2/RESTORE.md).

Nativehost dùngtsc; không áp workaroundWSL/Hyper-V hoặc dừngNTP của phiên cũ.
Các findings và lệnh lịch sử ở [runbook](../runbook.md), [findings](../findings.md),
[session-log](session-log.md); không cần đọc toàn bộ khi restart.
