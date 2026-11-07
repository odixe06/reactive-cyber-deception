# Trial guard Exp1 — 2026-11-06

So hai guard vận hành 95/98°C, không nhập official N. User đã cho tiếp tục
calibration và thử trần xung CPU lab; đợt này **chưa đổi trần xung**.
Quạt firmware tự điều khiển; [kiểm giao diện](../fan_capability_20261106/README.md).

- Performance + governor powersave; CPU/RAM/images/WARNING30/rule/workload giữ
  nguyên. Controller CPU2/2GiB, CPU3 reserved; lab4–7/6GiB, IDS4–7/1GiB;
  orchestration8–15; CPUlock chung. Max CPU lab vẫn4,5GHz, turbo bật, cắm AC.
- Mỗi guard: one/sat và two/sat ×3 lần =6attempt; tổng12. No-redirect author
  controls,250request/attacker,30ICMPsources/2000PPS/56B. Chạy tuần tự, ghép
  hai guard theo case/rep; thứ tự seed20261106, khóa trong protocol trước traffic.
- Mỗi attempt chờ ≤80°C liên tục10s, tối đa900s. Không retry. Rejection, lỗi
  workload, lỗi instrumentation đều giữ trong mẫu số. Không chọn chỉ lượt đẹp.
- Chỉ trial override max guard; `experiments/measurement_limits.json` vẫn90°C.
  Không vô hiệu hóa bảo vệ CPU. Profile mọi CPU/canonical guard/source52SHA
  kiểm trước/sau. Dừng nếu policy hoặc nguồn đổi. Nếu admission hết hạn thì
  controlled pause, không suy job success nghĩa đủ12attempt.
- Candidate sơ bộ đủ điều kiện khi6/6plannedattempt complete và pass reply,
  PCAP/IDS/DAQ, actualload, alertschedule, controlroute. N3/case chỉ screening;
  chưa khóa official từ một lượt. Lỗi được giữ, không gọi mọi lỗi là do nhiệt.
- RTTmean/p99, throughput và vận hành phân tích sau khi job xong. Thermal-state
  duration khác thời gian mất hiệu năng; cap sau này cũng đổi năng lực CPU,
  không thể diễn giải toàn bộ chênh lệch là tác động riêng nhiệt.

`protocol.json` đóng băng queue/source/image/profile; `readiness.json` giữ mọi
attempt/check/outcome. Marker `GUARD_CALIBRATION_WORKFLOW_COMPLETE` chỉ xác
nhận workflow ghi xong và stack dừng. Audit artifacts trước chọn bước tiếp.
Không thêm nhiệt/throttling vào analyzer hay kết quả chính thức.

## Audit sau hoàn tất, 2026-11-06 13:52 UTC+7

Job succeeded; [audit raw độc lập](audit.json) pass:12/12attempt đúngqueue,
7complete/5guardreject,52sourceSHA/profile/image/actualCPU-RAM/startup/cpulock
trước–sau khớp; canonical90°C giữ nguyên. Common analyzer tính lại7complete,
khớp metrics đã ghi. Cả5rejection xảy ra trước request đầu, không phải timeout.

| Guard | Planned | Complete + checks | Reject | Đủ điều kiện sơ bộ theo protocol |
|---|---:|---:|---:|---|
|95°C|6|1|5|Không|
|98°C|6|6|0|Có; chưa chốt final profile|

Guard98, N3/case, mean±SD giữa các lượt:

| Case | RTTmean ms | RTTp99 worst-client ms | Tổng request hoàn tất/s |
|---|---:|---:|---:|
|one/sat|152,471±0,163|154,025±0,323|6,558±0,007|
|two/sat|153,410±0,210|155,217±0,388|13,035±0,018|

Đủ250reply/attacker, capture/IDS thiếu0, DAQdrop0, đủ30sender,
actualICMP1999,953–1999,996PPS, alert100/200 vàcontrolroute đúng ở6lượt98.
File [metric từng lượt](audited_run_metrics.csv).

Chẩn đoán vận hành riêng [operational_by_run.csv](operational_by_run.csv):
guard98 one/two core thermal-state mean9,159/14,148s trong active~38s,
fraction sampledspan24,1%/37,2%; không phải slowdown24/37% hoặc mất9/14s.
CPU2median4,2GHz, activeTmax96–97°C. Span sampling phủ≥99,17% activewindow.
Tất cả135cửa sổ2s của7complete có thermal-counter tăng: không có cool window
cùng tải để ước lượng latency penalty do riêng nhiệt. RTT ổn định không chứng
minh ảnh hưởng bằng0. [Cửa sổ](operational_windows_2s.csv).

Một lượt guard98/two/r2 có outsideCPU p95=20,55%, cao hơn các lượt còn lại;
không loại/hủy hồi tố vì protocol này không đặt noise cutoff. RAMavailablemin
7100MiB, swapoutdelta0 ở7complete. Không tuyên bố loại hết nhiễu host.

Bước tiếp đã được user cho phép: trial cap4,0GHz chỉCPU2–7, cùngguard98 và
one/two×3; CPU/RAM/governor/EPP/turbo/hostCPU/workload giữ. So operating
configurations, không gọi là can thiệp nhiệt thuần túy. Khóa tiêu chí trước
captrial:6/6complete+integrity/loadchecks; báo RTTmean/p99/throughput từngcase;
chỉ ưu tiêncap nếu ổn định vận hành cải thiện và throughput không giảm>5%,
RTTp99 không tăng>5% so uncapped trên từngcase. N3/case chỉ screening, batch
khác thời điểm có nhiễu; không kết luận cấu hình tối ưu tuyệt đối. Chưa có cap
nào áp dụng. Helperroot vàrestore: `scripts/exp1_cpu_frequency.py`.
