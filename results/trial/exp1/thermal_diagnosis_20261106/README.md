# Exp1 — thermal diagnosis, 2026-11-06

Trial3run,N1: baseline one/nosat; no-redirect author controls one/sat,two/sat.
Theo protocol `experiments/exp1/baseline/diagnostic_protocol.json`, khóa trước đo.
Bối cảnh:[audit14run](../locked_runtime_validation_20261106/review/readiness.json).

Không đổi source tác giả/rule/workload250/ICMP30×2000PPSaggregate/CPU/RAM/images/
WARNING30/governor/C-state/NTP. Chỉ sửa instrumentation nhiệt: tìm coretemp
Package id0,theo typex86_pkg_temp nếu thiếu; không đọc số thermal_zone cố định.
HostMonitor200ms ghi temperature/CPU2frequency/thermalcounts/cumulative-ms,
ngoài tải CPUhost/RAM/swap/clocks; `host_monitor_sources.json` lưu đường dẫn.

Probe: so thermal events trong active request window với setup/drain,so no-load
và satcontrols; đọc cùng ngoài-labCPU. Đếm event không cho biết trực tiếp thời
gian throttling; dùng thêm tổng ms. Nhiệt200ms có thể bỏ lỡ spike ngắn. N1
không xác định nhân quả duy nhất. Không tự giảm ICMP,capfrequency hoặc đổi power
policy để cứu kết quả. Không tự loại methodfail do tự sinh tải.

Job `rcd-exp1-thermal-diagnosis-20261106`; log `diagnosis.log`. Chưa official.

Nguồn định nghĩa: [Linux coretemp](https://docs.kernel.org/hwmon/coretemp.html), [thermal counters](https://docs.kernel.org/admin-guide/thermal/intel_thermal_throttle.html). Counter là event; total_time_ms là thời gian tích lũy, core/package có thể chồng nhau nên không cộng hai scope.

## Kết quả đã audit — 2026-11-06 11:51 UTC+7

3/3complete/exit0;51sourceSHA(snapshot và source hiện tại) đúng. Allocation/
startup/lock trước–sau/CLIWARNING30/raw recompute khớp.0timeout/exception/
capturemissing/IDSmissing/DAQdrop;alert100/200 đúng,250reply/attacker.
Coretemp đúng label Package id0,giới hạn critical được driver báo100°C.

| Ca | Nhiệt package đo cao nhất trong request | Core thermal state tích lũy / cửa sổ mẫu | Housekeeping CPU trung bình |
|---|---|---|---|
| Baseline one/nosat | 68°C | 0 /39,06s | 9,09% |
| No-redirect control one/sat | 97°C | 17,704 /37,99s | 2,87% |
| No-redirect control two/sat | 98°C | 18,132 /38,00s | 3,35% |

Tần số CPU2 mẫu active ở hai control: median4,10–4,13GHz,p5≈3,76–3,80GHz,
p95≈4,20GHz. Đây là mẫu cpufreq,không phải xung cố định hay busyMHz chính xác.
Thermal state chiếm≈46,6–47,7% thời gian cửa sổ mẫu; không quy đổi thành phần
trăm giảm throughput/độ chính xác. Core/package có thời gian chồng lấn. Nhiệt
200ms có thể bỏ lỡ spike ngắn.

No-load không có event trong setup/request/drain. Control có tải có event cả
trước request(saturators đã bật),trong request,và tới khi tắt bộ phát. Do đó
nhiệt gắn với workload ICMP ngay khi không redirect,tải ngoài thấp;chưa chứng
minh đây là nguyên nhân duy nhất hoặc loại hết nhiễu host. Không gọi là lỗi
redirection hoặc loại outcome phương pháp.

Cửa sổ:lo=min(t_send) với i>0;hi=max(t_send+rtt_ms/1000),RTTmissing dùng10s
như analyzer chung. Chọn timestamp monitor trong[lo,hi]. Thời gian thermal =
chênh cumulative-ms giữa mẫu đầu/cuối trong phase /1000; mẫu ngoài phase tách
setup/drain. Percentile dùng nội suy tuyến tính pandas.

**Chưa launch official,N=0.** User đang chọn: cải thiện làm mát giữprofile,cho
pilot trầnxung chung thấp hơn,hoặc giữpolicy hiện tại và báo thermal outcomes.
Không tự đổi governor/C-state/CPUfreq/load. Stack sẽ dừng để nhường máy.

[Readiness](review/readiness.json),[metrics](review/audited_run_metrics.csv),
[thermal theo phase](review/thermal_by_phase.csv),
[biểu đồ](review/thermal_diagnosis.png),[PDF](review/thermal_diagnosis.pdf).
