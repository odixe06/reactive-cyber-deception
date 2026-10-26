# TLS: frontend cố định + OVS/16stream + serialization tại link

**Trial riêng, chưa chọn official.** Theo yêu cầu tiếp26/10 cho phép kết hợp kỹ
thuật nhằm giảm lệch. Giữ TCP frontend/kernel public cố định, backend dịch vụ
vẫn chuyển CRIU qua private switch; OVS chuyển tiếp public và mirror IDS;
H2 một connection16stream, payload256KiB, attacker shaping cũ, netem150ms.

## Kỹ thuật thêm ngoài bài và cách hoạt động

Thay TBF52Mbit/s + netem child bằng **netem root rate52Mbit/s delay150ms
limit4096** ở s1-eth3 (link ngay trước attacker). Netem cộng thời gian theo kích
thước packet để mô phỏng tốc độ link; giả thuyết giảm burst của token bucket,
ổn định phân phối IPI. Limit tăng từ default1000 lên4096 để chứa BDP cùng burst;
đây là hai thay đổi kết hợp, không quy tác dụng riêng cho một biến.
[Manpage iproute2](https://man7.org/linux/man-pages/man8/tc-netem.8.html) nói rõ
rate vẫn phụ thuộc timer kernel/có thể tạo packet compression; không giả định
pacing hoàn hảo. Giữ `return_qdisc.txt` chứng minh cấu hình kernel nhận.

Toàn bộ relay/private switch/CRIU/OVS concurrency/qdisc cụ thể là ngoài mô tả bài;
không giải mã TLS tại relay, không sửa timestamp/PCAP, thêm jitter giả, hoặc
đổi ngưỡng/định nghĩa primary KS. Một redirect + hai matched/repeat control.
Nếu mọi tiêu chí tốt mới lặp thêm; không chọn một cửa sổ p cao để promote.

```bash
PYTHONPATH=. python scripts/isolated_trial.py --out results/trial/exp1_tls/netem_serialization_20261026/session -- python scripts/run_tls_comparison_20261025.py --branches netem_serialization
```

Kết quả/quyết định sẽ ghi sau phân tích mọi lượt; quan sát field KS theo nhiều
định nghĩa được giữ riêng trong `../ks_definition_audit_20261026/`.
