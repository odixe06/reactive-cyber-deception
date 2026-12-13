# Kết quả demo

Các lượt dưới đây phục vụ quay và kiểm tra demo. Số liệu campaign ở [báo cáo kết quả](../../docs/results.md).
Tra bản gốc theo tên lượt dưới `submission/demo/runs/`.

| Lượt | Kết quả | Nguồn trong thư mục lượt |
|---|---|---|
| `exp1_two_vueh_qje` | A1 và A2 đều 250/250 reply đúng ID, cùng sang cổng 2. | `two_nosat_r1/integrity_run.json` |
| `exp1_two_5b_gtxza` | A1 và A2 đều 250/250 reply đúng ID, cùng sang cổng 2. | `two_nosat_r1/integrity_run.json` |
| `exp1_encrypted_539ta683` | CRIU thành công, sang cổng 2, quan sát phiên tiếp tục 57,43 s sau chuyển hướng và 0 TCP RST phía client. | `ssh_r1/summary.json` |
| `demo_prepare_2ybo327j` | Clone ready 0,335 s trước alert, nhận đầu tiên ID 101. Cả `prepare_70` và `rebuild_control` có 125/125 reply. Arm `prepare_70` có 0 ID thiếu, 0 ID lặp. | `prepare_70/r1/metrics_run.json`, `rebuild_control/r1/metrics_run.json` |
| `exp3_live_gpaz36ax` | 17/17 trường từ model, 0 fallback, FC 0,9799, SS_doc 0,9248. | `result.json` |
| `exp3_live_4fvtrd0c` | 17/17 trường từ model, 0 fallback, FC 0,9755, SS_doc 0,9185. | `result.json` |
| `exp4_sat_gfk5h528` | 40,00 ICMP request/s, 120/120 reply, cổng 2, RTT trung bình 159,82 ms, CPU 37,76% quota. | `one_sat_r1/admitted.json` |
| `exp4_sat_kl3gpfcz` | Bị ngắt khi chờ CPU ngoài lab, trước workload. | `housekeeping_admission.json`, `failure.txt` |
| `exp4_sat_hdgkgk_c` | Guard nhiệt dừng workload tại 100 °C, ngưỡng 98 °C. | `one_sat_r1/environment_invalid.json` |
| `exp4_sat_m7tdu3k4` | 40,00 ICMP request/s, 120/120 reply, cổng 2, RTT trung bình 211,51 ms, CPU 58,28% quota. CPU ngoài lab 13,12%. | `one_sat_r1/admitted.json`, `one_sat_r1/housekeeping_load.json` |
