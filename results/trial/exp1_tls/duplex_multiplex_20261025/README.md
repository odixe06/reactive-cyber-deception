# TLS HTTP/2: multiplexing và shaping hai chiều

**Trial đã đo; chưa chọn chính thức.** Tách khỏi trial đổi cơ chế migration.

Code cũ dùng `h2load -m 1`, response 256 KiB, RTT ~150 ms: giới hạn tuần tự chỉ
khoảng 14 Mbit/s lý thuyết; khó đạt ~51 Mbit/s Table 2. TBF trước đây chỉ ở chiều
attacker→server nên không giới hạn trực tiếp download HTTP/2.

Thử 4 stream HTTP/2 cùng một kết nối (`-c 1 -m 4`), thêm TBF 52 Mbit/s chiều
server→attacker, giữ netem 150 ms. **Ngoài bài/chi tiết không công bố:** số stream,
kích thước response, cấu trúc TBF/netem và burst 64 KiB. Bài nói HTTP/2 multiplexing
nhưng không nêu cách tạo tải/giới hạn băng thông. Không đổi định nghĩa KS/throughput.

So redirect/control cùng workload. Baseline `m=1` và nhánh `m=4` phải báo riêng;
không gộp kết quả để tuyên bố chỉ proxy/migration tạo ra cải thiện. Nếu thay cả
proxy và shaping, phải so với proxy `m=1` ở trial tương ứng, ghi rõ hai yếu tố.

```bash
PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python
BASE=results/trial/exp1_tls/duplex_multiplex_20261025
$PY -m rcd.netexp.run_exp1_tls --protos h2 --h2-streams 4 --duplex-rate --script exp1_tls_proxy.py --config exp1_tls_proxy.yaml --out "$BASE/redirect"
$PY -m rcd.netexp.run_exp1_tls --protos h2 --h2-streams 4 --duplex-rate --script exp1_tls_proxy.py --config exp1_tls_ctrl.yaml --out "$BASE/control"
```

Scouting qua `scripts/run_tls_comparison_20261025.py` dùng 45 s/lượt, cùng cửa sổ
20 s; 1 redirect và 2 control. Điều kiện cô lập dùng chung tại
`../tcp_proxy_20261025/comparison_session/`. Chưa chọn chính thức.


## Kết quả scouting / quyết định

1 redirect + 2 control/giao thức đã chạy; mọi lượt và lỗi giữ nguyên.

| Proto | Th (Mbit/s) | ΔTh (%) | ΔRTT (ms) | KS min | Phiên tiếp |
|---|---:|---:|---:|---:|---|
| h2 | 43.783027 | -0.284603 | 0.405550 | 3.10357e-37 | True |

Chưa chọn chính thức: KS chưa ổn định. MQTT compat đạt mọi ngưỡng ở một
lượt nhưng control–control vẫn trượt; không chọn riêng lượt đẹp. Phân tích
control noise, bảng mọi phương án và giới hạn tại
[comparison_20261026](../comparison_20261026/README.md). `redirect/rounds.csv`
ghi chi tiết; raw PCAP/log và điều kiện đo ở folder trial, không gộp cohort WSL.
