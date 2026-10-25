# TLS: OVS forwarding + 16 stream HTTP/2

**Trial tham số đã đo; chưa chọn chính thức.** Giữ mọi kỹ thuật của
[dataplane_proxy](../dataplane_proxy_20261025/README.md), chỉ tăng H2 4→16 stream
trên **một** TCP connection. TBF return path vẫn 52 Mbit/s, netem vẫn 150 ms.

Chi tiết không công bố/ngoài bài: concurrency 16, object 256 KiB, shaping TBF,
TCP proxy/private switch/CRIU và rule offload cụ thể. Lý do: lượng dữ liệu của
4 response chỉ xấp xỉ bandwidth-delay product; kiểm xem nhiều stream hơn có lấp
đầy đường truyền hay không. Báo riêng, không gộp để quy tác dụng cho migration.

```bash
PYTHONPATH=. python scripts/isolated_trial.py --out results/trial/exp1_tls/dataplane_proxy16_20261025/session -- python scripts/run_tls_comparison_20261025.py --branches dataplane_proxy16
```


## Kết quả scouting / quyết định

1 redirect + 2 control/giao thức đã chạy; mọi lượt và lỗi giữ nguyên.

| Proto | Th (Mbit/s) | ΔTh (%) | ΔRTT (ms) | KS min | Phiên tiếp |
|---|---:|---:|---:|---:|---|
| h2 | 49.733008 | 0.000000 | 0.000954 | 1.62072e-09 | True |

Chưa chọn chính thức: KS chưa ổn định. MQTT compat đạt mọi ngưỡng ở một
lượt nhưng control–control vẫn trượt; không chọn riêng lượt đẹp. Phân tích
control noise, bảng mọi phương án và giới hạn tại
[comparison_20261026](../comparison_20261026/README.md). `redirect/rounds.csv`
ghi chi tiết; raw PCAP/log và điều kiện đo ở folder trial, không gộp cohort WSL.
