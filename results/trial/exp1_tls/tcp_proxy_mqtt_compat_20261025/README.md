# MQTT proxy: broker lab tương thích CRIU trên native Linux

Trial riêng sau khi nhánh proxy chuẩn gặp policy AppArmor host. Các lượt lỗi giữ
ở `../tcp_proxy_20261025/failed_mqtt_apparmor/` và `../tcp_proxy_20261025/redirect/mqtt_r1`.

**Chi tiết ngoài bài:** TCP frontend/private switch/CRIU như trial proxy, cộng
Mosquitto executable riêng `/usr/local/libexec/rcd-mosquitto` (copy nguyên binary
cùng phiên bản), kế thừa profile `unconfined` hiện có của container privileged.
Profile host gắn đường dẫn `/usr/sbin/mosquitto` chặn socket UNIX seqpacket của CRIU
parasite, nên broker đang chạy nhưng không checkpoint được. Không đổi thuật toán
MQTT, QoS, payload, rate hoặc tiêu chí metric; config/log ở đường dẫn Mosquitto chuẩn.

AppArmor native là khác biệt môi trường so WSL cũ, không phải lỗi mã hóa hoặc
migration thành công. Lỗi helper cũng được sửa: chỉ `waitpid` sau dump thành công;
dump thất bại không giết service nên không được chờ nó kết thúc workload mới trả lỗi.

Scouting 60 s/lượt, 1 redirect + 2 control, cùng cửa sổ metric 20 s. Rule vẫn
PSH/ACK thứ 100; không nhầm với payload segment thứ 100 (PSH không có trên mọi
segment). Event `alert_seq` và PCAP kiểm ordinal này, counter controller giữ riêng.

```bash
PYTHONPATH=. python scripts/isolated_trial.py --out results/trial/exp1_tls/tcp_proxy_mqtt_compat_20261025/session -- python scripts/run_tls_comparison_20261025.py --branches tcp_proxy_mqtt_compat
```


## Kết quả scouting / quyết định

1 redirect + 2 control/giao thức đã chạy; mọi lượt và lỗi giữ nguyên.

| Proto | Th (Mbit/s) | ΔTh (%) | ΔRTT (ms) | KS min | Phiên tiếp |
|---|---:|---:|---:|---:|---|
| mqtt | 1.231442 | 0.037108 | -0.099063 | 0.560022 | True |

Chưa chọn chính thức: KS chưa ổn định. MQTT compat đạt mọi ngưỡng ở một
lượt nhưng control–control vẫn trượt; không chọn riêng lượt đẹp. Phân tích
control noise, bảng mọi phương án và giới hạn tại
[comparison_20261026](../comparison_20261026/README.md). `redirect/rounds.csv`
ghi chi tiết; raw PCAP/log và điều kiện đo ở folder trial, không gộp cohort WSL.
