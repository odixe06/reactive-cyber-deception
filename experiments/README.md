# Cấu trúc experiment

| Experiment | Source và protocol | Kết quả |
|---|---|---|
| Exp1 plaintext | [exp1/](exp1/README.md) | [Baseline, full, ablation](../results/official/README.md#exp1-plaintext) |
| Exp1 mã hóa | [exp1_spe/](exp1_spe/README.md) | [B1, full, ablation](../results/official/README.md#exp1-mã-hóa) |
| Exp2 KVM | [exp2/](exp2/README.md) | [Baseline, full, ablation và controls](../results/official/README.md#exp2-kvm) |
| Exp3 honeydata | [exp3/](exp3/README.md) | [Canonical full và ablation](../results/official/README.md#exp3-honeydata) |
| Exp4 Pi 4 | [exp4/](exp4/README.md) | [Baseline chính thức trên PC](../results/official/README.md#exp4-pi-4) |

Mỗi README dùng chung bốn mục gồm phạm vi, source và cấu hình, chạy lại,
kết quả và lượt chạy. Đặt cấu hình riêng trong `experiments/<experiment>/`.
Root `compose.yaml`, `controller/`, `lab/`, `ids/` và `rcd/` chứa runtime dùng
chung. Profile khóa mạng dùng [compose.locked.yaml](compose.locked.yaml),
[cpu_lock.py](cpu_lock.py) và [measurement_limits.json](measurement_limits.json).

[Runbook](../docs/runbook.md) ghi lệnh và guard. [Bàn giao](../docs/operation/handover.md)
ghi job đang chạy. [Cấu trúc kết quả](../results/README.md) ghi quy tắc đặt root
và tra raw, controls, báo cáo, provenance.

Kiểm chịu ngoại tải Exp1 nằm trong `exp1/runtime_robustness.py`,
`exp1/runtime_robustness_protocol.json`, `exp1/background_challenge.py` và
`exp1/report_runtime_robustness.py`. Chạy ngoài cửa sổ đo official và lưu trial.
[Phạm vi và cách tính](../docs/analysis/exp1-runtime-robustness-20261106.md).

Launchers/config đã thay thế nằm trong `archive/`. Phạm vi đọc mặc định là active.
[Ledger đường dẫn và SHA](../docs/operation/receipts/sessions/cleanup-20261105.json).
