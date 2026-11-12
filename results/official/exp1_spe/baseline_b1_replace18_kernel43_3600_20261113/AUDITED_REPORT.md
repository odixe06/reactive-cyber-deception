# Baseline B1 mã hóa — hoàn tất audit120

102 lượt/block1–17 giữ +18 lượt/block18–20 chạy thay; N20 mỗi ô, 3 giao thức ×2 arm.
18 lượt continuation cũ bị guard cuối từ chối giữ tại chỗ, trial ngoài N theo user; không chọn theo performance/KS.
Raw/provenance, policy trước/sau, measurement_end/campaign_end và cleanup PASS. Frozen estimators replay độc lập từ raw khớp 60 cặp metric, 60 cặp wire và KS3.

| Proto | N | ΔRTT ms mean ± SD [CI95%] | ΔTh % mean ± SD [CI95%] | Migration/session/RST failures |
|---|---:|---|---|---|
| ssh | 20 | 0.7201 ± 0.4305 [0.5186, 0.9215] | 0.0148 ± 0.0833 [-0.0242, 0.0537] | 0/0/0 |
| h2 | 20 | -36.6001 ± 15.9947 [-44.0858, -29.1144] | -47.3296 ± 15.5386 [-54.6019, -40.0574] | 0/0/0 |
| mqtt | 20 | -0.0993 ± 0.4041 [-0.2884, 0.0898] | 0.0013 ± 0.0203 [-0.0082, 0.0108] | 0/0/0 |

KS descriptive:500 bulk payload IPI post handover, matched control offset; empirical p from control-control null, alpha0,10. Không KS pass/fail. Wilson detection CI dùng chung controls nên không bảo đảm độc lập giữa lượt.

| Proto | Median D | Detection /20 | Wilson CI95% |
|---|---:|---:|---|
| ssh | 0.1530 | 3/20 | [0.0524, 0.3604] |
| h2 | 0.1650 | 15/20 | [0.5313, 0.8881] |
| mqtt | 0.0600 | 1/20 | [0.0089, 0.2361] |

ΔRTT/ΔTh so từng matched control, không so trực tiếp p của bài. Ngưỡng budget:ΔRTT≤3ms,|ΔTh|≤2%,legacy exact-seq retrans<0,2%,no RST/session tiếp tục. Migration/session/RST báo riêng; KS không gate.
Mọi wrapper exit0; client exit giữ nguyên ở raw_audit.json/timeline. SSH có timeout60s chủ động nên124 không tự coi lỗi harness. Session tiếp tục là tiêu chí PCAP đến gần workload end và không RST, không phải kiểm nội dung ứng dụng.
H2 giảm throughput vẫn là outcome B1, không loại hoặc retry tới pass. Giả thuyết MSS/queue được đo bằng probe riêng; campaign không có socket observer để xác nhận mọi lượt.
Legacy exact-seq retrans và corrected byte-overlap khác định nghĩa/window; wire.json ghi riêng. Zero attacker overlap không loại trừ upstream drop/retrans.
CI Student-t tính trên20 paired deltas, không pool packet/protocol; hai boot (17+3 matched block)/cùng host, campaign gián đoạn; CI không mô tả mọi host/run tương lai.
Artifact:raw_audit.json,numeric_audit.json,summary.csv,outcomes.csv; raw nằm hai root theo combined_run_map.json. Hai H2 block18 cũ trial ngoài N.
B1 CRIU tái dựng, không có source TLS benchmark tác giả; SSH-in-TLS/H2 TLS, MQTT QoS0 không mặc nhiên mã hóa. KS mô tả, không gate. Endpoint policy không loại trừ transient giữa readback; IRQ identity boot cũ thiếu, user chấp nhận phân bố affinity tương đương.

| Proto | Byte-overlap B1 % mean ± SD (N) | Control % mean ± SD (N) |
|---|---:|---:|
| ssh | 0.0051 ± 0.0094 (20) | 0.0000 ± 0.0000 (20) |
| h2 | 0.0029 ± 0.0047 (20) | 0.0000 ± 0.0000 (20) |
| mqtt | 0.0000 ± 0.0000 (20) | 0.0000 ± 0.0000 (20) |

Chi tiết:summary.csv đầy đủ8 metric; outcomes.csv có số thiếu, không tính N/A thành pass; by_boot.csv tách17/3 cặp; wire_summary.csv dùng định nghĩa overlap tại tap. KS controls dùng chung giữa boot nên chỉ mô tả.
