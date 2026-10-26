# TLS: một bottleneck pacing tại frontend

Trial riêng; chưa chọn official. Giữ stable TCP frontend + backend CRIU/private
OVS, public OVS mirror IDS, một H2 connection16stream/response256KiB như các trial
trước. Netem return link vẫn delay150ms; upload attacker TBF vẫn52Mbit/s.

**Kỹ thuật ngoài bài, cơ chế:** `fq maxrate52mbit` tại frontend public egress dùng
pacing TCP/EDT theo flow; bỏ TBF52Mbit/s thứ hai ở return link, chỉ để netem delay.
Trial fq cũ giữ hai shaper cùng52Mbit/s và bị giảm Th; giả thuyết double shaping
làm thêm queue/biến thiên, cần thử tách. Theo
[manpage FQ](https://man7.org/linux/man-pages/man8/tc-fq.8.html), maxrate là trần
mỗi flow, không phải tổng nhiều flow; cấu hình này chỉ kiểm một TCP connection.
Không gọi đây là thiết kế bài, không khẳng định giả thuyết đúng trước đo.

Return qdisc và frontend qdisc được ghi trước/sau workload, để kiểm drop/cấu hình
thực tế. Giữ mọi packet/timestamp/KS500 và threshold hiện tại;1redirect+2control.
Không chọn một p cao hoặc chỉ dùng median để promote. Chỉ lặp mở rộng nếu lô
đầu đạt/có cải thiện cần xác nhận; mọi lượt lỗi giữ trong folder này.

```bash
PYTHONPATH=. python scripts/isolated_trial.py --out results/trial/exp1_tls/fq_source_only_20261026/session -- python scripts/run_tls_comparison_20261025.py --branches fq_source_only
```
