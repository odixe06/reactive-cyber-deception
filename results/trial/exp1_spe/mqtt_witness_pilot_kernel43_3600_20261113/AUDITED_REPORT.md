# MQTT receiver witness pilot8 — audit 2026-11-13

Job `rcd-exp1-spe-mqtt-witness-pilot8-20261113` succeeded12:51:11+07,
exit0/marker. [Audit](review_audit.json): **1486 checks PASS**, 264 artifact SHA,
143 source SHA, 8 application ledgers và4 network/wire/KS pairs replay khớp.
CPU/RAM/IRQ/host policy/admission/allocations đúng; containers stopped/no OOM.
N2/cell, trial/official N0; không import preflight hoặc đổi B1/120.

| Branch | Rep | ΔRTT ms | ΔTh % | Functional | Candidate | KS D / p_ref |
|---|---:|---:|---:|---|---|---|
| B1 | 1 | −1.070499 | +0.004029 | PASS | PASS | 0.036 / 0.902691 |
| B1 | 2 | −0.043869 | −0.023389 | PASS | PASS | 0.042 / 0.770437 |
| F | 1 | +0.131130 | −0.007796 | PASS | PASS | 0.070 / 0.172556 |
| F | 2 | +0.323892 | −0.082487 | PASS | PASS | 0.114 / 0.002990 |

Mean±sampleSD, N2: B1 ΔRTT−0.557184±0.725937ms,
ΔTh−0.009680±0.019387%; F ΔRTT+0.227511±0.136303ms,
ΔTh−0.045142±0.052814%. Signed/absoluteRTT3ms, absoluteTh2%, legacy exactseq/
corrected-overlap0.2% đều đạt. KS chỉ mô tả, empiricalpN/A; p thấp ở F2 giữ
nguyên, không dùng làm gate hoặc chọn p khác. Legacy rolling-window p cũng giữ.

**69600 attempts =69600 queue returns =69600 received**: mỗi run8700 IDs duy
nhất, đầy đủ/đúng nonce/size/fullpayloadSHA/topic/QoS0/nonretained/order.
Missing/duplicate/unexpected/corrupt0, clientexit0. Mỗiarm đúngmột publicTCP
connection/initialSYN khớp full socket ledger, một CONNACK/SUBACK, không reconnect/
resubscribe/disconnect bất ngờ/RST. ActualPSH/ACK100, đủ20s c2s bulk cảhaiarm,
migrationok/session tiếp tục. B1 witness wrapper đã kiểm runtime trong pilot.

| Branch | Rep | Postcut attempts=received | Inflight receipts | App latency median / p99 / max ms |
|---|---:|---:|---:|---:|
| B1 | 1 | 6570 | 27 | 167.072 / 181.097 / 295.222 |
| B1 | 2 | 6575 | 26 | 169.267 / 183.738 / 304.252 |
| F | 1 | 6657 | 24 | 158.196 / 171.383 / 287.463 |
| F | 2 | 6664 | 25 | 158.470 / 171.816 / 235.569 |

App latency đo attempt→callbackreceive, gồm queue/broker/đi-về; chưa propagation
RTT hoặc downtimeP. Inflight receipts không biến thành postcut attempts.
Mọi control8700 uncut; primary wire throughput không gọi application goodput.

Giữ witness làm tiêu chí chung suite ứng dụng B1/full/ablation. B1 và F đều nhận
đủ nên **chưa có bằng chứng F tăng delivery** trong ca này; N2 không kết luận
causal hoặc general reliability. Self-subscription chứng minh receiving app và
subscription qua CRIU, chưa durable broker storage/external downstream consumer.
TCP1883 như baseline, chưa MQTT-over-TLS; không honey substitution/D/A proof.
[Scope/protocol](../../../../docs/analysis/exp1-spe-mqtt-witness-20261113.md).

Auditor đầu đòi field mqtt_criu_compat mà B1 direct meta không emit; sửa helper
kiểm flag qua exact invocation đã lưu và metadata nếu có. Frozen source/runtime/
raw không đổi, replay PASS; không workload retry.
