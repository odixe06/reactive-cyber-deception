# TLS: TCP frontend cố định + chuyển backend CRIU

Ngày bắt đầu: 2026-10-25. **Trial, chưa chọn chính thức.**

## Giả thuyết và kỹ thuật ngoài bài

CRIU làm socket backend thay đổi delayed-ACK; VM migration giữ toàn kernel nhưng
controller giữ gói trong toàn thời gian migrate. Thử frontend TCP cố định bằng
`socat`: socket attacker không bị restore; backend dịch vụ và socket riêng chuyển
qua CRIU giữa hai netns. Relay chỉ chuyển byte, không giải mã TLS/SSH.

**Ngoài bài §4.2.3:** relay TCP thường trực, kết nối TCP private thứ hai, switch
private `s2`, CRIU chuyển backend. Controller public giữ port frontend, agent đổi
đường backend trên `s2`. Đây là kiến trúc có proxy; không được mô tả là sửa header
L3/L4 thuần túy như bài. Nơi kết thúc TLS vẫn là backend được chuyển sang honey;
nơi kết thúc TCP public là frontend. PCAP `h1.pcap`/`h2.pcap` kiểm lưu lượng thực sự
đến honey sau chuyển, tránh coi relay về victim là deception thành công.

## Thiết kế

- Giữ workload, rate, netem 150 ms, alert gói 100, 60 s/giao thức.
- Redirect: `exp1_tls_proxy.yaml`, `lab/exp1_tls_proxy.py`.
- Control: `exp1_tls_ctrl.yaml`, cùng script và frontend; không chuyển backend.
- Baseline VM hiện tại đo riêng trên cùng host. Không gộp số Linux native với WSL.
- Analyzer hiện có: cùng cửa sổ 20 s, RTT trung vị, KS từng 500 IPI.
- Tiêu chí: ΔRTT ≤3 ms, |ΔTh| ≤2%, retrans <0.2%, **mọi** KS p>0.10,
  không RST, phiên tiếp tục, backend honey thực sự nhận dữ liệu sau chuyển.
- Đo cả control–control để tách nhiễu giữa lượt; không dùng kết quả này đổi ngưỡng.

## Chạy

```bash
PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python
BASE=results/trial/exp1_tls/tcp_proxy_20261025
$PY -m rcd.netexp.run_exp1_tls --reps 3 --script exp1_tls_proxy.py --config exp1_tls_proxy.yaml --out "$BASE/redirect"
$PY -m rcd.netexp.run_exp1_tls --reps 3 --script exp1_tls_proxy.py --config exp1_tls_ctrl.yaml --out "$BASE/control"
$PY -m rcd.netexp.analyze_exp1_tls --root "$BASE/redirect" --ctrl "$BASE/control"
```

Không chạy hai nhánh đồng thời. Probe đồng hồ và kiểm tải host trước/suốt phép đo.
Tất cả lượt được giữ, kể cả thất bại. Kết quả/kết luận bổ sung sau khi đo.

## Functional trước đo cô lập

`functional/redirect/h2_r1`: lỗi khai báo MAC trùng keyword của Mininet, log giữ
nguyên; đã sửa dùng `addr1`. `h2_r2`: 20 s, chưa đủ alert 100, không dùng đánh giá
migration. `h2_r3`: 60 s, chuyển backend thành công; 0 RST, còn 39.09 s lưu lượng
sau chuyển. Sau `migrate.json.t + 0.1 s`: h1 0 gói payload, h2 44.200 gói payload.
Chạy lúc Gemini/tải backup còn hoạt động, chỉ kiểm chức năng, không dùng so metric.

## Scouting cô lập

`scripts/run_tls_comparison_20261025.py`: HTTP/2 45 s, SSH/MQTT 35 s; mỗi redirect
ghép control cùng rep và thêm control kế tiếp. Cửa sổ metric vẫn 20 s sau chuyển;
chỉ dùng nếu workload còn đủ cửa sổ. Thời lượng scouting khác 60 s gốc được công
khai, không gộp trực tiếp vào lô WSL hay dùng một lượt để chọn chính thức.
Điều kiện toàn lô ở `comparison_session/`; Gemini tạm dừng rồi tự tiếp tục.


## Kết quả scouting / quyết định

1 redirect + 2 control/giao thức đã chạy; mọi lượt và lỗi giữ nguyên.

| Proto | Th (Mbit/s) | ΔTh (%) | ΔRTT (ms) | KS min | Phiên tiếp |
|---|---:|---:|---:|---:|---|
| h2 | 11.899193 | 0.000097 | -0.063896 | 1.28838e-100 | True |
| mqtt | — | — | — | — | Dump thất bại |
| ssh | 9.564330 | -0.001539 | -0.014067 | 3.01032e-33 | True |

Chưa chọn chính thức: KS chưa ổn định. MQTT compat đạt mọi ngưỡng ở một
lượt nhưng control–control vẫn trượt; không chọn riêng lượt đẹp. Phân tích
control noise, bảng mọi phương án và giới hạn tại
[comparison_20261026](../comparison_20261026/README.md). `redirect/rounds.csv`
ghi chi tiết; raw PCAP/log và điều kiện đo ở folder trial, không gộp cohort WSL.
