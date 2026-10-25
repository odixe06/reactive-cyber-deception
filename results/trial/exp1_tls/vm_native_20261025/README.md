# TLS: baseline VM migration trên host native

Trial baseline cho thử nghiệm proxy. Không gộp với 6 lượt WSL cũ. Giữ image
`tls-golden-v1.qcow2`, profile basic, 1 vCPU/1 GiB, workload `m=1`, rate một chiều,
netem 150 ms, alert 100. Kỹ thuật ngoài bài: live migration VM; cơ chế giữ phiên
mã hóa không được bài công bố, như deviations N17.

Scouting HTTP/2 45 s/lượt; cửa sổ đo vẫn 20 s sau hoàn tất chuyển. Mỗi redirect
ghép control cùng số lượt, thêm control kế tiếp để đo nhiễu control–control.
Session checks vẫn đến cuối workload. N=1 chỉ chẩn đoán, chưa thay kết quả chính.

```bash
PYTHONPATH=. /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/isolated_trial.py --out results/trial/exp1_tls/vm_native_20261025/session -- /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/run_tls_comparison_20261025.py --branches vm_native
```


## Kết quả scouting / quyết định

1 redirect + 2 control/giao thức đã chạy; mọi lượt và lỗi giữ nguyên.

| Proto | Th (Mbit/s) | ΔTh (%) | ΔRTT (ms) | KS min | Phiên tiếp |
|---|---:|---:|---:|---:|---|
| h2 | 11.898855 | 0.000000 | -0.473022 | 4.92773e-23 | True |

Chưa chọn chính thức: KS chưa ổn định. MQTT compat đạt mọi ngưỡng ở một
lượt nhưng control–control vẫn trượt; không chọn riêng lượt đẹp. Phân tích
control noise, bảng mọi phương án và giới hạn tại
[comparison_20261026](../comparison_20261026/README.md). `redirect/rounds.csv`
ghi chi tiết; raw PCAP/log và điều kiện đo ở folder trial, không gộp cohort WSL.
