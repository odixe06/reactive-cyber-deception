# TLS: frontend cố định, public flow chuyển tiếp tại OVS

**Trial đã đo; chưa chọn chính thức.** So với proxy reactive cùng 4 stream H2
và shaping hai chiều. Quan sát trước thử: Ryu dùng ~80% một core khi H2 ~44 Mbit/s;
mỗi gói phải đi packet-in/out, có thể thêm jitter controller.

Sau bắt tay, cài 2 rule public ở OVS chuyển tiếp trực tiếp frontend↔attacker và
mirror **mọi TCP packet** sang IDS. Snort vẫn kích hoạt ở PSH/ACK thứ 100; controller
gọi CRIU chuyển backend private như trial proxy. Public TCP/địa chỉ/sequence/port
giữ nguyên, nên rule public không cần rewrite lúc đổi backend.

**Ngoài bài/chi tiết bổ sung:** TCP relay và private switch/CRIU vẫn là cơ chế ngoài
bài; offload flow có trạng thái chỉ áp cho frontend cố định, idle timeout 120 s.
Bài mô tả OpenFlow/data plane, nhưng không công bố các rule cụ thể và không dùng
kiến trúc proxy này. Không áp fastpath lên VM migration hay flow cần dịch seq.
Mỗi lượt chạy fresh controller/switch; trial không chứng minh vòng đời đa phiên.

Counter packet-in không còn đếm payload sau offload. Vì vậy event ghi `alert_seq`;
analyzer xác định ordinal PSH/ACK từ PCAP attacker, đồng thời giữ counter controller
ở cột riêng. Không giả đặt counter thành 100, không đổi rule hay ngưỡng KS.

Chạy H2 scouting trước, cùng 4 stream/cửa sổ metric 20 s, thêm repeat control.

```bash
PYTHONPATH=. python scripts/isolated_trial.py --out results/trial/exp1_tls/dataplane_proxy_20261025/session -- python scripts/run_tls_comparison_20261025.py --branches dataplane_proxy --protos h2
```


## Kết quả scouting / quyết định

1 redirect + 2 control/giao thức đã chạy; mọi lượt và lỗi giữ nguyên.

| Proto | Th (Mbit/s) | ΔTh (%) | ΔRTT (ms) | KS min | Phiên tiếp |
|---|---:|---:|---:|---:|---|
| h2 | 45.767396 | -0.499781 | -0.016093 | 4.97743e-15 | True |

Chưa chọn chính thức: KS chưa ổn định. MQTT compat đạt mọi ngưỡng ở một
lượt nhưng control–control vẫn trượt; không chọn riêng lượt đẹp. Phân tích
control noise, bảng mọi phương án và giới hạn tại
[comparison_20261026](../comparison_20261026/README.md). `redirect/rounds.csv`
ghi chi tiết; raw PCAP/log và điều kiện đo ở folder trial, không gộp cohort WSL.
