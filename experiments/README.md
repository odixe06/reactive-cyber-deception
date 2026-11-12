# Thực nghiệm hiện hành

- `exp1/`: không mã hóa. [Cấu trúc và ứng viên](exp1/README.md).
- `exp1_spe/`: mã hóa/adaptive-window. [Cấu hình](exp1_spe/README.md).

Source/config/Compose theo experiment và phương pháp. Root `compose.yaml` là
runtime dùng chung Exp1–4; engine/controller, lab và measurement library dùng
chung vẫn ở `controller/`, `lab/`, `rcd/`. Không nhân bản engine theo nhánh.

`cpu_lock.py`, `compose.locked.yaml`: khóa cấu hình đo mạng dùng chung, xem `scripts/lock_cpus.sh`.

Kiểm chịu ngoại tải Exp1 hiện tại: `exp1/runtime_robustness.py`,
`runtime_robustness_protocol.json`, `background_challenge.py`,
`report_runtime_robustness.py`;[phạm vi/cách tính](../docs/analysis/exp1-runtime-robustness-20261106.md).
Chỉ chạy khi campaign chính thức đã dừng;mọi dữ liệu thuộc trial.

Exp1 plaintext baseline280/full280/ablation840 và baseline B1 mã hóa120 đã audit xong.
Full plaintext dùng T*+H+L (T*=T+Clock); full/ablation mã hóa chưa mở.
Trạng thái/N/giới hạn ở [kết quả](../docs/results.md), job và việc tiếp ở
[bàn giao](../docs/operation/handover.md). Cohort trước reset giữ trial; không nhập
lại vào N của campaign mới.

`archive/` chứa launchers/config/tài liệu đã thay thế; mặc định không đọc/tìm.
Ledger đổi đường dẫn/checksum: [cleanup](../docs/operation/cleanup-20261105.json).
