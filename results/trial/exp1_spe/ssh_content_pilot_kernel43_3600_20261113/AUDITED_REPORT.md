# SSH application pilot12 — audit 2026-11-13

Job `rcd-exp1-spe-ssh-content-pilot12-20261113` succeeded12:22:28+07,
exit0/marker. [Audit](review_audit.json): **1802 checks PASS**, 410 artifact SHA,
137 source SHA, 12 application ledgers/6 network pairs replay khớp; independent
D extra checks/candidate replay khớp. Containers stopped/no OOM; official N0.

| Branch | Rep | ΔRTT ms | ΔTh % | Functional | All performance | D candidate |
|---|---:|---:|---:|---|---|---|
| B1 | 1 | −181.497 | −0.567849 | PASS | FAIL | N/A |
| B1 | 2 | −212.819 | −0.543113 | PASS | FAIL | N/A |
| F | 1 | +52.778 | −2.730402 | PASS | FAIL | N/A |
| F | 2 | −111.889 | −0.002669 | PASS | FAIL | N/A |
| F+D | 1 | −9.400 | −0.004180 | PASS | FAIL | FAIL |
| F+D | 2 | −76.306 | −0.009568 | PASS | FAIL | FAIL |

3067 attempts=3067 terminal, missing/duplicate/nonce/counter/body errors0;
single authenticated SSH/TLS connection, clientexit0, PSH/ACK100, đủ20s bulk,
CRIUok, noRST cả6 pairs. Exact-seq duplicates/interval-overlap0.

D: postcut223 honey mỗi rep, real/other/failed0; inflight4 real mỗi rep.
NoD postcut real B1:222/222, F:220/222; controls chỉreal. D wall0.138/0.132s
vs F0.140/0.127s (median0.1335); cảhai ≤medianF+10ms. Đây là bằng chứng
chức năng và overhead trong N2, chưa acceptance: cảhai trượt absolute RTT3ms.
F1 trượt cả signed RTT và throughput±2%; mọi outcome giữ, không retry tới pass.

**D-SSH chưa đủ điều kiện chọn full theo protocol hiện hành.** Signed RTT giảm
không chứng minh giữ wire fingerprint; không bỏ absolute RTT gate sau kết quả.
Preflight có transient nhưng pilot D throughput gầncontrol; F1 cũng hụt2.73%,
chưa đủ quy riêng D gây hụt. [Diagnostic/giới hạn TS echo](../../../../docs/analysis/exp1-spe-ssh-performance-20261113.md).

Random bytes/reopen-per-request và nonce/counter không chứng minh semantic
credibility, retained FD/cache hoặc mọi business state. KS chỉ mô tả/N2,
không empirical p/KS gate. Chưa MQTT/A/P/full; B1/120 giữ nguyên.
