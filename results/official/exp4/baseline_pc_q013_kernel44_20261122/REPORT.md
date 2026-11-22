# Exp4 — baseline PC theo §4.5

Quota Ryu 0.13 core Intel, RAM 4 GiB, CPU2 trần 3,6 GHz.
Saturated dùng 40 ICMP request/s. Mỗi lượt gửi 120 yêu cầu TCP.
Đã kiểm 40 lượt, 360 SHA raw, image và guard trước/sau.

| Phép đo | Normal | Saturated |
|---|---:|---:|
| RTT trung bình theo lượt (ms) | 212.93 ± 9.58 (N=20) | 2748.00 ± 3505.94 (N=9) |
| RTT p99 theo lượt (ms) | 313.24 ± 32.82 (N=20) | 3940.67 ± 3636.03 (N=9) |
| Đỉnh RSS Ryu (MiB) | 54.80 ± 0.00 (N=20) | 54.83 ± 0.10 (N=20) |
| CPU Ryu (% quota) | 42.98 ± 3.91 (N=20) | 89.04 ± 9.02 (N=20) |
| Đỉnh RAM cgroup (MiB) | 45.62 ± 0.13 (N=20) | 45.71 ± 0.23 (N=20) |
| CPU cgroup (% quota) | 43.01 ± 3.88 (N=20) | 89.03 ± 9.02 (N=20) |
| Tốc độ ICMP đạt (request/s) | 0.00 ± 0.00 (N=20) | 40.00 ± 0.00 (N=20) |
| Đủ 120 phản hồi | 20/20 | 6/20 |
| Đúng mốc 100 | 20/20 | 2/20 |
| Chuyển tuyến | 20/20 | 6/20 |
| Không thấy RST | 20/20 | 9/20 |

Số đo dạng trung bình ± SD mẫu. Mỗi lượt là một quan sát.
Bài gốc dùng hai Raspberry Pi 4 trên LAN và chưa công bố phạm vi CPU/RAM,
mẫu số CPU hoặc offered rate. Profile x86 dùng quota ước lượng từ Geekbench.
[Bài gốc, §4.5](../../../../1-s2.0-S138912862600215X-main.pdf#page=13).

[Biểu đồ theo yêu cầu TCP](fig8_pc_baseline.png) vẽ trung bình và ±1 SD.
[Bảng lượt](rounds.csv) · [Tổng hợp](aggregate.csv) · [Manifest](manifest.json).
