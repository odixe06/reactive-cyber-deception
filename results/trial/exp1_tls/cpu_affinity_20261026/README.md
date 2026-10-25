# TLS: affinity cho process ứng dụng

**Trial scouting; chưa chọn chính thức.** Giữ proxy + OVS forwarding, H2 16 stream,
TBF/netem như `dataplane_proxy16_20261025`; pin shell Mininet front/victim/honey/
attacker và process con vào **CPU 2**, có trong affinity mask 0–15 của lab.

**Ngoài bài:** cấu hình CPU affinity không được công bố. Chỉ process ứng dụng RCD
được pin; không đổi governor/clocksource/NTP, không cô lập CPU của toàn host. Kiểm
xem việc process dịch chuyển giữa core có góp phần vào biến thiên IPI giữa lượt.
Không đổi metric/500 IPI/ngưỡng; có matched và repeat control.

Helper tạm pause watcher local để không poll/import CLI trong phép đo; kernel GPU
Kaggle vẫn chạy độc lập. Metadata `pin_cpu` và `conditions.json` ghi cấu hình/pause.

```bash
PYTHONPATH=. python scripts/isolated_trial.py --out results/trial/exp1_tls/cpu_affinity_20261026/session -- python scripts/run_tls_comparison_20261025.py --branches cpu_affinity
```

## Kết quả / quyết định

1 redirect + 2 control, không lọc: throughput 49.732749 Mbit/s, ΔTh −0.000521%,
ΔRTT **+4.422188 ms**, retrans/RST 0, phiên tiếp tục. KS min **1.0697e-9**,
median 0.459923 trên 171 cửa sổ; không được dùng median thay tiêu chí mọi p>0.10.
Control–control cũng trượt, min 1.18935e-7, median 0.172556, ΔTh 0%.

**Không chọn chính thức:** pin CPU không giải quyết KS, còn làm ΔRTT vượt 3 ms.
`redirect/rounds.csv`, `control/comparison.json` giữ số đo; monitor clock 0 bước
nhảy, CPU host TB 5.79%, watcher đã resume (`session/conditions.json`).
