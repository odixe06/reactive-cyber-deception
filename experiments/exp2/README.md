# Exp2 — TCP redirection và KVM copy on-demand

## Phạm vi

Baseline dùng code KVM tác giả qua adapter. Full `prepare_70` khởi động clone
tại gói 70 và chuyển tuyến theo MIGRATE tại gói 100. Ma trận gồm bốn ablation
trên mỗi chế độ, clone chuẩn bị sẵn và chờ clone. `direct_boot` là arm mở rộng.
Hai control ghép cùng khối. [Quyết định kỹ thuật](../../docs/decisions.md).

## Source và cấu hình

| Mục | Vị trí |
|---|---|
| Ma trận, workload và guard | [Protocol](protocol.json), [study.py](study.py) |
| Baseline | [Code tác giả, adapter và Compose](baseline/) |
| Cấu hình | [Controller](configs/), [rule Snort](rules/), [tài nguyên](compose.common.yaml), [rebuild overlay](rebuild.compose.yaml) |
| Chạy và phân tích | [Runner](run.py), [launcher official](retry_cooldown.py), [analyzer](analysis.py) |

Các cấu hình `async`, `hybrid_k*` và `prepare_80` thuộc trial. Protocol
ghi danh sách arm chính thức, KPI và ràng buộc cùng image/VM/workload.

## Chạy lại

Chạy preflight trước khi mở campaign. Dùng khóa host, root mới và kiểm guard
trong [runbook Exp2](../../docs/runbook.md#exp2). Sau reboot, nối bằng root mới
và xác minh SHA của các khối đã đủ.

## Kết quả và lượt chạy

Đã audit 20 khối × 14 lượt. [Danh mục official](../../results/official/README.md#exp2-kvm)
dẫn tới báo cáo gộp và selection. Một lượt ở `<arm>/rN/`, tra control cùng
root và khối qua `control_map.json`. [Cấu trúc results](../../results/README.md).
