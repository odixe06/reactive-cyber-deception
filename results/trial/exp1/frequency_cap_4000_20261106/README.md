# Trial trần xung CPU lab4GHz — chuẩn bị 2026-11-06

Job `rcd-exp1-frequency-cap4000-20261106` hoàn tất 2026-11-06 14:35:12 UTC+7.
Audit raw đạt **6/6**, không guard reject;54sourceSHA/profile/CPU-RAM/images/
startup/CPUlock trước–sau khớp. [Audit](audit.json),[so sánh](comparison.csv),
[metric](audited_run_metrics.csv),[vận hành](operational_by_run.csv).
ChỉCPU2–7 maximum4GHz; giữ allocation CPU/RAM, Performance/powersave/EPP,
minimum/turbo/CPUhost,quạt tự động,WARNING30/images/rules/workload/metrics.

6attempt:one/two loaded author controls×3,guard98,cool≤80°C×10s trước mỗi
lượt,maxwait900s,khôngretry. Queue giống6lượt guard98 trong trial tham chiếu
[uncapped](../guard_calibration_20261106/README.md). Payload250/attacker,
30ICMPsources/2000PPS/56B. Source52SHA chung +helper/runner freeze trướctraffic.
Canonicalguard90 chưa đổi, không nhậpofficialN.

Tiêu chí đã khóa trước capdata tại trialthamchiếu:6/6complete+reply/capture/
IDS/DAQ/actualload/alert/controlroutechecks. Báo RTTmean/p99/throughput mỗi
case,giữ mọi rejection/error trong mẫu số; ưu tiêncap chỉ khi vận hành ổn hơn,
throughputkhônggiảm>5% vàRTTp99khôngtăng>5% so uncapped từngcase. N3/case là
screening,cácbatch khác thời gian chịuhostnoise; không chứng minh causalheat
penalty hoặc cấu hình tối ưu tuyệt đối. Thermal diagnostics chỉ vận hành,
không thêm vào officialresults/metric/module/ablation.

`protocol.json` chỉ tạo khi bắt đầu;`readiness.json` giữ mọiattempt và trạng
thái. Successmarker chỉ workflow hoàn tất/đã ghi trạng thái,phải audit raw.
Trần4GHz giữ saujob tới restore/reboot; agent không cósudo, user restore
khi stackdừng: `sudo python3 scripts/exp1_cpu_frequency.py restore`.

## Kết quả trial, N3 mỗi case

| Chỉ số | 1 attacker | 2 attacker |
|---|---:|---:|
| RTTmean cap, ms (mean±SD) |152,899±0,129|153,718±0,114|
| RTTp99 cap, ms (mean±SD) |155,037±0,397|156,167±0,493|
| RTTp99 đổi so uncapped |+0,657%|+0,612%|
| Tổng request/s cap |6,539±0,006|13,009±0,009|
| Throughput đổi so uncapped |−0,280%|−0,203%|
| Thermal-state uncapped→cap, s/lượt |9,159→0,0167|14,148→0,1713|

Đủ250reply/attacker;PCAP/IDS thiếu0;DAQdrop0;30sender/actualICMP≈2000PPS;
alert100/200 vàcontrolroute đúng. Thermal-state giảm99,818%/98,789% trong
hai batch,không suy thành mức tăng hiệu năng. CPU2median4GHz;Tmax toàn
monitor91–93°C;swapoutdelta0. Một lượt two/r2 outsideCPU p95=36,05%, giữ
nguyên vì protocol không đặt cutoff. N3/case,host/time confounding còn tồn tại.

Cap4GHz đạt điều kiện sơ bộ đã khóa. Chọn **guard95°C** làm ứng viên tiếp theo
vì Tmax≤93°C;resume80×10s giữ. Validation14 đủ6case+probe ở
[cap4000_guard95_validation_20261106](../cap4000_guard95_validation_20261106/README.md).
Chưa nhập officialN hoặc chọn ngưỡng từ stealthsuccess. Nhiệt chỉ vận hành.
Source54SHA đã snapshot dưới `source/` trước khi đổi policy/runner cho
validation tiếp; audit kiểm snapshot để có thể chạy lại sau này.
