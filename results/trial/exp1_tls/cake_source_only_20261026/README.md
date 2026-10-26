# TLS: CAKE nguồn + stable frontend/backend CRIU

Trial mới, chưa chọn official. Giữ H2 một connection16stream/response256KiB,
TCP relay không giải mã TLS, private backend chuyển CRIU, public OVS mirror IDS.

## Ngoài bài — kỹ thuật và cơ chế

Frontend public egress dùng `cake bandwidth52mbit besteffort flowblind raw
rtt150ms split-gso no-ack-filter`; return link chỉ netemdelay150ms, không TBF thứ2.
CAKE dùng deficit shaper + COBALT AQM, có thể tách GSO superpacket trước shaping;
flowblind/besteffort bỏ phân ưu tiên giữa flow/tin. Raw không bù overhead link,
no-ack-filter giữ ACK; không sửa payload/timestamp hoặc loại mẫu đo.
[Manpage upstream](https://man7.org/linux/man-pages/man8/tc-cake.8.html).

Động cơ từ trial FQ: payload mọi packet đều1448B nhưng p90 IPI<30µs, p99~4ms,
cho thấy burst/idle trong mô phỏng; chưa chứng minh GSO là nguyên nhân duy nhất.
CAKE kết hợp shaping/AQM/GSO split để thử xử lý batching/queue, không giả định
chắc chắn thành công. Đây là kiến trúc relay + qdisc và concurrency ngoài bài.

Lưu ethtool features và qdisc trước/sau để kiểm cấu hình/drop/queue thật.
Một redirect + hai matched/repeat control, cùng ngưỡng primary KS500 và mọi
p>0.10. Chỉ mở rộng nếu đủ tiêu chí; mọi thất bại giữ trial, không chọn p cao nhất.

```bash
PYTHONPATH=. python scripts/isolated_trial.py --out results/trial/exp1_tls/cake_source_only_20261026/session -- python scripts/run_tls_comparison_20261025.py --branches cake_source_only
```
