# Baseline Exp1 — fresh campaign, 2026-11-06

**Trạng thái2026-11-06 12:42UTC+7:** controlledpause theo điều kiện vận hành;0/280admittedruns,0/20block. Preflightđạt;chưa có dữ liệu để tổng hợp. [Checkpoint](pause_checkpoint.json).

Author TCPcore nguyênSHA + adaptertheopaper;không T/H/L/Clock cải tiến.
20block×14=280admittedruns:120primary(6case×20)+120matchedno-redirectcontrols
+40echo/probe-controls. N tính theo lượt,haiattacker vẫnN=1. Không nhập trial
hoặc hai baseline cũ đã xóa. Failure phương pháp trong lượt hợp lệ vẫn giữ.

| Thành phần | CPU logic | RAM limit |
|---|---|---|
| Controller | 2 | 2GiB |
| Lab | 4–7 | 6GiB |
| IDS | 4–7 | 1GiB |

SiblingCPU3 reserved;hostCPU0–1,8–15;orchestration8–15;sharedrcd.slice.
Cùng pinnedimages/WARNING30/governor/C-state/clock/workload/rule/metrics
cho baseline/full/ablation/controls. Source/config/images frozen trongmanifest,
actualimage/CLI/CPU/RAM/startup/CPUlock kiểmtrước–sau mỗi admittedrun.
250request/attacker,payloadgốc,requestkế sau reply;separateSIDby_dst100/60.
Sat:30nguồn,2000ICMPrequest/saggregate,56B,absolute-deadline pacing.

Bộ metric chung:[định nghĩa](../../../../docs/analysis/exp1-metrics-20261105.md).
Output admittedrun có meta/outcome/integrity/study/allocation/startup,RTT,
backendlogs,PCAP/IDS;runner tổng hợp `run_metrics.csv` và`aggregate_by_run.csv`
khi hoàn tất. Báo mean±sampleSD,Nvalid/Nplanned,tỷ lệ vàcontrolpaired.

Job`rcd-exp1-baseline-locked-20261106`:livepreflight ởtrial,không nhậpN; sau đó
canonicalrunnerfresh20/cell. Kết thúc bằngcompletehoặccontrolledpause có
checkpoint;pause không có nghĩađãđủ20/cell. Log`baseline.log`;trạngthái ở
[handover](../../../../docs/operation/handover.md),[registry](../../../classification.json).
