# Scheduler partition + local Kaggle budget — chuẩn bị 2026-11-07

**Batch đã cancel khi chuyển ưu tiên; xem [pauseaudit](pause_audit.json).**
Có3finalized+1rawpending,khôngCIcuối/khôngimportlômới.
Đã áp dụng host và launch pilot24 sau user sudo. Readback04:01:43 UTC+7
khớp:root/exclusive2–7,quota200%/8–15/read-write16MiB/s,knownlaunchercoverage
đủ,16policy3,6GHz/images/CPU-RAM/IRQ/source đúng. [Prelaunch](prelaunch.json).
[Preparation receipt](preparation.json):127 targeted tests pass,syntax/plan
và D-Bus introspection/property/PIDFD construction pass; chưa là kernel apply.

Runtime mới: lab partition `root`, exclusiveCPU2–7 (giữ balancing); controller/
lab/IDS CPU/RAM giữ, trần3,6GHz/Performance/guard98 giữ. Known local launchers
`run_y50_transfer.py`, `kaggle_as.py` cùng descendants vào scopes dưới **một**
`rcdkaggle.slice` chung quota200% CPU trên8–15; blockread/write mỗi chiều
16MiB/s trên/dev/nvme0n1. Slice tên không dấu gạch để không thành con của
rcd.slice. Không capRAM taskKaggle,không stop/signal/remoteGPUactions.

[Protocol](../../../../../experiments/exp1/runtime_partition_pilot_protocol.json):
24fresh/N6pairs/caseone/twosat; proxy/workload/rule/core/metric/seed/CI±1%
giữ. Không import24lượt trước hoặc thay ngưỡng để pass. Source đã freeze sau khi
host readback đúng; job đang chạy (xem metadata bên dưới). Pilot kiểm cấu hình phối hợp,
không quy riêng lợi ích partition/quota, không bảo đảm cache/DRAM riêng.

Việc tay từ repo root:

```bash
sudo python3 scripts/exp1_kaggle_budget.py apply
sudo python3 scripts/exp1_scheduler_partition.py apply
```

Cần cảhai output; agent verify actual cgroup/UID/coverage/quota/images/
CPU-RAM/16policy và nguồn trước launch. Thiếu/quota sai/partition invalid hoặc
known launcher ngoài budget sẽ chặn. Child sinh sau từ parent đã chuyển thừa
hưởng; launcher độc lập mới không tự enroll. Đo chỉ với nhóm đã xác định.
Helper giữ receipt0600 dưới/run, dùngpidfd vàđối chiếu startticks, không ghi
cmdline/env/credential. Theo dõi originalUID,naturalexitkhôngkill.

Hoàn tác, khi stack đo đã dừng:

```bash
sudo python3 scripts/exp1_kaggle_budget.py release
sudo python3 scripts/exp1_scheduler_partition.py restore
```

Release gỡ giới hạnCPU/IO,cấp lạihostCPU0–1,8–15 tronggroup; **không stop scope**,
không tự đưa PID vềsession cũ. Group hết tasks sẽ không còn process; receipt
vẫn giữ đểaudit. CPU partitionrestoremember/exclusiveempty,CPU/RAMbasegiữ.
Mọi cấu hìnhruntime mất sau reboot. Không thao tácbootloader/module/quạt.

## Job đã cancel

- `rcd-exp1-partition-budget-cap3600-20261107`, supervisorPID96810,deliveryqueue.
- State `/home/odixe/.codex/long-jobs/jobs/rcd-exp1-partition-budget-cap3600-20261107/state.json`.
- Log [pilot.log](pilot.log);24planned tuần tự,freshroot,noimports.
- Successpattern yêu cầu JSON statusall_planned_attempts_recorded/attempts24/
  planned24; không dùng phase-complete vô điều kiện để gọi đủlượt. Statistical
  timingpass vẫn phải audit/report saucallback,không tựpromoteprofile.
- Không sửa frozen source,build/perf/benchmark/đổiCPU-RAM-IObudget khi đo.

Owner sau đó làm rõ: hoàn tất kiểm nghiệm isolation trước baseline.
Lô mới [restart](../scheduler_budget_cap3600_restart_20261107/README.md),
24fresh,noimports;khôngrepeatoutcomeselection. Baseline chưa chạy.
