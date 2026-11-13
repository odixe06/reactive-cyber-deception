# SSH content preflight2 — audit 2026-11-13

Job `rcd-exp1-spe-ssh-content-preflight2-20261113` succeeded 11:51:31+07,
exit0, marker `EXP1_SPE_SSH_CONTENT_PREFLIGHT_COMPLETE`. Workflow thành công;
**functional PASS, performance FAIL**. N1/F+D và own control, official N0.

[Audit](review_audit.json): 546 checks PASS, 81 artifact SHA, 137 source SHA,
2 application ledgers và 1 network pair replay khớp. 510 attempts = 510 terminal;
containers stopped/no OOM. Không sửa frozen source/raw/REPORT/metrics.

| Kiểm | Redirect | Control |
|---|---:|---:|
| Attempts = terminal | 254 | 256 |
| Public connections / distinct initial SYN | 1 / 1 | 1 / 1 |
| RST / failed terminal | 0 / 0 | 0 / 0 |
| Downstream wire throughput, 20s (Mbit/s) | 9.2789600 | 9.5310504 |
| TS-echo median RTT, 20s (ms) | 753.067970 | 688.987970 |
| Completion gap quanh cut (ms) | 221.071005 | 220.685005 |

Authenticated SSH/TLS giữ phiên; client exit0, request IDs/nonces/counters/size
khớp. Redirect: before29 real, inflight3 real+1 honey, after221 honey và
real/other/failed0. Control256 real. Alert xác nhận PSH/ACK100, đủ20s bulk hai
arm; migration ok, agent wall0.151s. Exact-seq duplicate và interval-overlap0.

ΔRTT +64.080ms vượt3ms; ΔTh −2.644938% vượt±2%. Giữ cả ba failed checks
(signed RTT, absolute RTT, absolute throughput). KS D0.088/p_ref0.041586 chỉ
mô tả, empirical p N/A. Completion gap gồm read cycle, chưa phải downtime thuần.

[Chẩn đoán offline](../../../../docs/analysis/exp1-spe-ssh-performance-20261113.md)
cho thấy thiếu hụt throughput tập trung 5s đầu; RTT nhạy tỷ lệ echo kèm data.
Không dùng cửa sổ khác hoặc pure ACK thay primary để đổi verdict.
Preflight không có F-noD/B1 cùng workload nên chưa quy failure riêng cho D.
Fresh pilot12 theo protocol đã chốt sẽ tách các nhánh; không nhập preflight,
không chạy lại đến pass. Random-byte honey/reopen-per-request/N1 không chứng
minh độ thật, retained FD/cache, mọi business state, MQTT/A/P hoặc full acceptance.
