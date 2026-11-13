# MQTT witness preflight2 — audit 2026-11-13

Job `rcd-exp1-spe-mqtt-witness-preflight2-20261113` succeeded12:35:22+07,
exit0/marker. [Audit](review_audit.json): **602 checks PASS**, 79 artifact SHA,
143 source SHA, 2 application ledgers/1 network-wire-KS pair replay khớp.
Containers stopped/no OOM. Functional và candidate PASS1/1, N1/trial/official N0.

| Kiểm | Redirect | Control |
|---|---:|---:|
| Attempts / queue returns / received | 8700 / 8700 / 8700 | 8700 / 8700 / 8700 |
| Missing / unexpected / corrupt | 0 / 0 / 0 | 0 / 0 / 0 |
| App attempt→receive median ms | 158.213 | 164.348 |
| App p99 / max ms | 171.305 / 294.001 | 171.571 / 265.672 |
| TS-echo median RTT ms, primary20s | 150.535107 | 150.404930 |
| c2s wire throughput Mbit/s, primary20s | 1.2309328 | 1.2310320 |

IDs/nonces/fullpayload SHA/size/topic/QoS/retain đúng và thứ tự giữ; không duplicate,
queue rc0, clientexit0, một socket/CONNACK/SUBACK/initialSYN, không reconnect/
disconnect bất ngờ. Full4tuple PCAP khớp role/socket ledger, noRST. Sau cut có
6659 attempts=receipts đúng; inflight25 receipt báo riêng, không đếm là postcut
attempt. Control8700 uncut. Subscription duy trì qua CRIU trên cùng connection.

Actual alert PSH/ACK100, cut≈14.07s từ public SYN; đủ20s c2s bulk hai arm.
Migrationok, agentwall0.108s; session còn43.73s sau cut. ΔRTT+0.130177ms,
ΔTh−0.008058%; signed/absolute RTT3ms, absoluteTh2%, legacy exactseq và
corrected-overlap0.2% đều đạt; duplicate/overlap0. KS first500 D0.044/
p_ref0.718919, empiricalpN/A, chỉ mô tả. Các p ở legacy rolling windows cũng
giữ trong metrics.json, không dùng làm gate hoặc chọn p đẹp.

Đây là receiving app witness qua broker rồi quay lại cùng connection, không
chứng minh durable storage/external consumer/honey-response/legit isolation.
Transport TCP1883 như baseline, chưa TLS. N1 không hiệu lực full; workload có
subscribe/echo khác publish-only B1/120. Fresh pilot8 B1/F theo cùng suite sẽ
báo riêng; không import preflight, không sửa baseline hoặc promote official.
[Scope/protocol](../../../../docs/analysis/exp1-spe-mqtt-witness-20261113.md).

Auditor lần đầu vấp serialize numpy.bool; sửa helper ngoài frozen source dùng
cùng conversion `.item()` như writer. Raw/collector/primary giữ nguyên; replay
sau sửa PASS. Không có workload retry.
