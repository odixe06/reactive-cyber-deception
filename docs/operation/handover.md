# Bàn giao — 2026-11-22

Stack đo đã dừng. Các campaign hiện hành đã audit.

| Experiment | Trạng thái và bằng chứng |
|---|---|
| Exp1 plaintext và SPE | [Baseline, full và ablation](../../results/official/README.md#exp1-plaintext) |
| Exp2 | 280 lượt, 20 khối. [Báo cáo và selection](../../results/official/README.md#exp2-kvm) |
| Exp3 | Canonical full và 4 LOO. [Báo cáo](../../results/official/README.md#exp3-honeydata), [Kaggle ledger](kaggle-runs.md) |
| Exp4 | 40 lượt baseline PC. [Báo cáo và giới hạn](../results.md#exp4--baseline-pc) |

Đã chuẩn hóa chỉ mục experiment, gom receipt vận hành theo nhóm và chạy
429 test. Evidence thuộc diện Git ignore của các campaign Exp2–4 mới đã
kiểm SHA trên [backup private](backup-20261122-evidence/RESTORE.md).
Root và snapshot kết quả giữ nguyên.

[Khởi động lại](restart.md), [runbook](../runbook.md),
[session log](session-log.md), [receipt](receipts/README.md).
