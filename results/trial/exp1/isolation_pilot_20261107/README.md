# Pilot khóa tài nguyên dưới tác vụ Kaggle — 2026-11-07

Mọi dữ liệu ở đây là trial. Cả hai phía giữ task user; challenge thêm CPU/RAM
proxy. Không đo Kaggle bật/tắt, không ablation RAM policy, không import official.
Controller2GiB/lab6GiB/IDS1GiB; parent min=max9GiB, cấm swap lab;
CPU/IRQ lock, Performance, guard98 và metric chung giữ.

| Nhánh | Trạng thái | Bằng chứng |
|---|---|---|
| 3,8GHz | 5/24 attempt,4 complete; lượt5 guard99>98; chưa đủ CI | [Raw/audit](ram_cpu_lock/README.md) |
| 3,6GHz | 24/24 complete,12 cặp; p99 ca one chưa đạt ±1%; chưa chốt profile | [Raw/audit/CI](ram_cpu_lock_cap3600/README.md) |
| MemGuard | Build compat pass, chưa load; default PMU không phù hợp và init failure path cần sửa | [Offline](memguard/README.md), [audit PMU](../../../../docs/analysis/exp1-memguard-pmu-compatibility-20261107.md) |

3,6GHz được user chọn sau lô3,8 guard fail; fresh source/protocol freeze,
211 tests pass trước launch, không import raw3,8. Không nâng guard/nới biên
hay retry tới khi đạt. Chưa can thiệp task Kaggle hoặc thay đổi quạt/EC.
[Quạt đúng model](../../../../docs/analysis/exp1-fan-control-tools-20261107.md).

- [Scheduler partition + budget Kaggle](scheduler_budget_cap3600/README.md):
  candidate mới127tests; userapply/readbackđúng, job96810 đãcancel3finalized+1pending; [restart24fresh](scheduler_budget_cap3600_restart_20261107/README.md) job105793 đangđo.
