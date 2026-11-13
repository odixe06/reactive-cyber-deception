# MQTT receiver witness — suite riêng 2026-11-13

User chốt MQTT kiểm nhận đủ/đúng message; không thêm honey-response khi workload
chỉ publish. Giữ B1/120. [Protocol](../../experiments/exp1_spe/mqtt_witness_protocol.json),
[launcher](../../experiments/exp1_spe/mqtt_witness_campaign.py).

## Ca kiểm đã khóa trước đo

Một Paho MQTT3.1.1 connection đóng cả publisher/subscriber cùng topic
`plant/line1/telemetry`. Chờ SUBACK QoS0 trước publish; 150message/s×58s=8700,
mỗi payload1000byte gồm run nonce16byte, index64bit, checksum và body.
Nonretained/QoS0, không reconnect/resubscribe/resend, không NODELAY/timer tuning.
Sender ghi/flush attempt trước publish rồi queue rc/mid; receiver callback ghi
mọi message/hash/size/topic/QoS/retain, kể cả corrupt/unknown. Cho drain tối đa5s,
không gửi lại để lấp missing. [Client](../../experiments/exp1_spe/mqtt_witness_client.py).

Witness nhận qua broker rồi quay lại cùng kết nối; chứng minh receiving app,
subscription còn hoạt động qua CRIU. Chưa chứng minh durable broker storage,
external downstream consumer, authenticated identity hoặc A legit isolation.
Transport vẫn TCP1883 như MQTT baseline hiện hành, **chưa TLS**. Thêm subscribe
và downstream echo đổi workload; mọi B1/F/control dùng cùng client mới, không
so trực tiếp throughput với publish-only B1/120.

Paho1.6.1 trùng lab image; chỉ thêm dependency local để test, không rebuild image.
Đã đối chiếu [source Paho1.6.1](https://github.com/eclipse-paho/paho.mqtt.python/blob/v1.6.1/src/paho/mqtt/client.py):
`reconnect_on_failure=False`, callback SUBACK/receiver. Queue return không phải
broker delivery; chỉ ledger nhận xác nhận nội dung.

## Audit và tiêu chí

[Analyzer](../../experiments/exp1_spe/mqtt_witness_analysis.py) so multiset
nonce/index giữa attempt/queue/receive; tái tạo hash payload độc lập, không chỉ
tin nhãn ok. Đếm missing/unexpected/duplicate/corrupt/reordered/latency riêng;
mọi attempt phải có queue return rc0 và receive đúng duy nhất.

Phase `before` có attempts queued trước cut (gồm inflight); `inflight.received`
là receipt sau cut cho attempt cũ; `after` là attempt queued từ cut. Không dùng
before.attempts−before.received làm missing: analyzer đối chiếu ID toàn ledger.
Missing thuộc nhóm request queued trước/sau cut, không giả thời điểm nhận.

PCAP phải đúng một public4tuple/SYN và trùng full socket identity trong client
ledger; không fallback longest-flow khi có nhiều flow. Wire bulk vẫn client→server,
fixed20s sau handover/matched offset owncontrol; kiểm actual alert_seq=PSH/ACK100.
Subscribe thêm setup packet nên không mặc định trigger tại thời điểm baseline cũ.
Kiểm đủ20s bulk hai arm/noRST/session/migration và clientexit0.

Functional gate bao gồm đầy đủ/đúng/thứ tự message và state/socket checks.
Performance giữ signed/absolute RTT3ms, abs wireTh2%, legacy exactseq và
corrected-overlap0.2%. App latency median/p99/max đo attempt→receive (có cả queue,
hai chiều đi-về, broker); không gọi RTT đường truyền. KS first500 c2s payload IPI
chỉ mô tả; empirical p N/A khi<6 controls, không KS gate.

## Hai phase, chưa tự mở full

`preflight`: F×redirect/control/N1=2freshtrial, seed2026111305; kiểm witness thực
và CRIU/trigger/window. Review trước `pilot`: B1/F×redirect/control/N2=8freshtrial,
seed2026111306, không import preflight. Không có F+D branch vì không thay honeydata.
Same profile3.6GHz/locked CPU-RAM-IRQ/images/WARNING30/MQTT CRIU compatibility.
Giữ mọi method/app/performance failures; lỗi operational/harness dừng ngay,
không retry tới pass. Full/ablation official chỉ sau chọn module/khóa protocol.

Tests dùng Paho thật với socket peer phân mảnh; kiểm complete/drop/duplicate/
corrupt/reorder, hash sai dù label ok, nonce/index lạ và common campaign scale.
Đây là collector/protocol test; chưa thay runtime Mosquitto/CRIU proof.
[Job/trạng thái](../operation/handover.md).

Preflight2 đã audit602checksPASS, mỗiarm8700message nhận đủ/đúng,
functional/candidate1/1. [Report/giới hạn](../../results/trial/exp1_spe/mqtt_witness_preflight_kernel43_3600_20261113/AUDITED_REPORT.md).
Fresh pilot8 vẫn cần B1/F/owncontrols; không import N1 hoặc gọi là full acceptance.

Pilot8 đã audit1486checksPASS/69600attempts=received, functional/candidate4/4.
B1/F đều nhận đủ; chưa chứng minh F cải thiện delivery. Giữ witness làm tiêu chí
suite, không gọi là module D cho MQTT. [Report/số liệu/giới hạn](../../results/trial/exp1_spe/mqtt_witness_pilot_kernel43_3600_20261113/AUDITED_REPORT.md).
