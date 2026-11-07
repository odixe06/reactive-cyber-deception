# Exp1 baseline — kiểm cấu hình khóa CPU mới, 2026-11-06

Trial N1/cell, 14lượt: sáu case one/two/seq × nosat/sat, mỗi case có no-redirect
control cùng cấu hình; thêm seq/nosat echo-ID baseline/control. Chưa official.
Author TCP core/rule/load/workload/cách đo giữ nguyên; cùng WARNING30.

Trước đo: source/images frozen, startup actual image/CPU/RAM/CLI/running đúng,
`rcd.slice` CPU2–7 và MemoryMin9GiB; host0–1,8–15; workqueue/default IRQ tránh
reservedCPU; lưu IRQ affinity trước/sau. Mọi plaintext nhánh/control dùng cùng
shared overlay và guard. Không đổi governor/C-state/NTP. Không chạy mạng song song.

Audit khi kết thúc: đủ14meta/outcome/integrity/study/allocation/startup/CPU lock,
SHA source, actual ICMP/PPS/senders/DAQ/capture/clock; quan sát tải ngoài/RAM/swap.
Các lỗi phương pháp/IDS/app vẫn là outcome, không dùng mức stealth làm điều kiện
runtime hợp lệ hoặc tự retry đến pass. N1 không chứng minh hiệu quả phương pháp.
Sau audit mới freeze môi trường cho baseline fresh20/cell; không nhập trial này.

[Resource profile](../../../../experiments/exp1/baseline_protocol.json),
[reset receipt](../../../../docs/operation/baseline-reset-20261106/README.md).
Job: `rcd-exp1-locked-validation-20261106`; log `validation.log`.

## Audit hoàn tất — 2026-11-06 11:39 UTC+7

Job succeeded/exit0,14/14 lượt hoàn tất,52snapshotSHA đúng; startup/allocation/
CPU lock trước–sau/CLIWARNING30/raw recompute đều khớp.0timeout/exception/
capturemissing/IDSmissing/DAQdrop,14/14 alert schedule đúng;6/6primary baseline
đúng route,250reply/attacker. Probe echo250/250 đúng ở baseline và control.
Các dấu vết header/repeatedseq của baseline vẫn giữ, không sửa TCPcore.

Control sat CPUmedian toàn samples89,69–89,82%,actualICMP1999,995PPS,
30senderreports/run. Housekeeping CPU p95 lớn nhất11,455%;availableRAM ít
nhất8215MiB;swap-outdelta0. Clockstep lớn nhất0,0501ms.

**Chưa duyệt môi trường official:** core/package throttle counters tăng ở cả14
lượt. Trường package_temp_millideg đang đọc thermal_zone10,boot này làiwlwifi_1,
không phảiCPU. Không dùng37–44°C cũ để phủ nhận throttling; không sửa raw cũ.
Đã sửa instrumentation chọn coretemp Package id0/theo typex86_pkg_temp,thêm
freq/thermalcount/cumulative-ms theo200ms; không đổi governor/C-state/workload.
Tiếp trial3run thermal diagnosis trước quyết định môi trường; không tự loại lượt
phương pháp tải cao chỉ vì nóng, cần tách nhiễu ngoài và nhiệt do workload.

Bằng chứng:[readiness](review/readiness.json),[run metrics](review/audited_run_metrics.csv),
[environment](review/environment_by_run.csv). Không nhập bất kỳ mẫu nào vào official.
