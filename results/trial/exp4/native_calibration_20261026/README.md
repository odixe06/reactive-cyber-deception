# Exp4 native: kiểm phạm vi tài nguyên / period CFS / tải phối hợp

**Trial chẩn đoán N=1/profile/env, chưa chọn official.** Không có Pi4 thật;
không đồng nhất controller cgroup với toàn Pi. Không thêm CPU/RAM padding để
ép số. Cùng one-attacker120packet, alert100, Mininet/netem150ms,10saturators.

## Kỹ thuật ngoài bài và cách hoạt động

- Baseline native: controller CPU10000us/3000us (=0.30core host), mem4GiB,
  closed-loop ICMP preload25/host. Đây là giả lập nguồn lực, không phải Pi thật.
- Short-period: CPU3334us/1000us (=0.299940core), mem4GiB không đổi. Quota/period
  ngắn hơn giảm khoảng throttle liên tục lý tưởng từ7ms xuống2.334ms cho một
  thread; không hứa đây là bound RTT. Giảm artifact burst của CFS, không phải
  tăng phần CPU hoặc chứng minh IPC như Cortex-A72.
  [Linux CFS bandwidth](https://docs.kernel.org/scheduler/sched-bwc.html).
- Nhánh kết hợp riêng: giữ short-period, preload25→40, vẫn10host. So số backlog
  cấu hình400 với Exp1 750 chỉ là đếm preload, **không chứng minh rate/tải thấp
  hơn**; rate thực lấy ping logs và packet_in samples. Bài không công bố rate.
- Instrumentation thêm: đọc cgroup controller/IDS/lab mỗi0.5s, giữ usage_usec,
  memory.current, nr_periods/nr_throttled/throttled_usec, cpu.max/burst/ancestor
  limits và Docker quotas. Ryu RSS/CPU và host monitor vẫn giữ riêng. Không cộng
  lab chứa attacker/victim thành một “Pi controller” hoặc đổi mẫu số để khớp số.
  [cgroup v2 CPU/memory](https://docs.kernel.org/admin-guide/cgroup-v2.html).

Một profile chỉ đổi period, profile kế đổi thêm preload để tách/phối hợp yếu tố.
Các dịch vụ IDS/OVS không tự nhiên nằm cùng quota controller; paper không chỉ rõ
vị trí/phạm vi đo, phải khai báo điều đó. Memory4GiB là trần, không phải cấp sẵn;
RSS50MiB không trực tiếp so RAM1300MB toàn scope chưa biết của bài.

```bash
PYTHONPATH=. python scripts/isolated_trial.py --out results/trial/exp4/native_calibration_20261026/session -- python scripts/run_exp4_calibration_20261026.py
```

Chỉ analyze khi cả batch dừng; baseline cpu-fraction0.30, hai nhánh mới dùng
1000/3334. Kiểm stealth/latency, scope/counters/tải thật, giữ cả thất bại. Dù một
đường hình gần bài, chưa được gọi là tái lập số Pi thật khi thiếu hardware/scope.

## Kết quả / quyết định 2026-10-26

Đãchạy/analyze5case, N1/profile/env. SatmeanRTT: baseline8620.624ms,
shortperiod3858.344ms, short+preload401086.538ms; cả3sat cóloss và không
handover đúng, baselinecóRST. Normalmean155.488/156.430ms, ΔRTTattack
6.725/20.587ms. CSV nguồn tại từngprofile `aggregate.csv`/`rounds.csv`.

**Khôngpromote.** Shortperiod/kết hợp chưa khôi phục chức năng và chưa giống
điều kiện/đườngsố Pi của bài. Chưa phân tích sâu scope_samples/resource_scopes,
actualpingrate/packet_in; nguyênnhânchiphối chưa xác định. Không khẳngđịnh
period là nguyênnhân duy nhất hoặc preload cấuhình là rate thực. Bài học: loss/
cutphảiđạt trước khi xét gầnmean; N1 không đủ kết luận lặp lại.
