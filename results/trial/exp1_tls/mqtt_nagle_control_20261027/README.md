# MQTT packetization — mqtt_nagle_control

Baseline socketoption mặcđịnh0, chỉ instrument giốngtreatment.

## Phân tích khóa trước chạy

MQTT compat cũ đã có một primary pass nhưng control-repeat fail; không chọn lượt đẹp.
Kiểm raw ba PCAP cũ: đa số segment1448B, PUBLISH tính từ MQTTheader/topic/payload là1026B (segment1034B cũ không phải ranhgiớimessage), medianIPI~6.75ms/
p90~13.45ms. Paho1.6.1 actualimage không cóTCP_NODELAY trongsource; chưa chứng minh
Nagle là nguyênnhân KS. Feeder cũ **đã dùng deadline tuyệt đối**, không thử lại như
cải tiến mới. Clock native đã kiểm, không đổi NTP.

Dự đoán: nếu gộp do Nagle là nguyênnhân packetization, TCP_NODELAY phải tăng fraction
payload1026B và giảm1448B, nhịp gần6.667ms. Nếu primary/repeatKS vẫnfail thì Nagle
không đủ giải quyết stealth; kiểm scheduling/timer/queue/independence tiếp, không
nới ngưỡng hoặc lọc mẫu. Đo cả ý nghĩa packetization và thành công primary riêng.

## Cấu hình giống nhau / giới hạn so bài

Paper Table2 MQTT: RTT156.1→157.0ms,Th1.21→1.19Mbit/s,retrans.05%,p.18. Bài không
chỉ định MQTTversion/QoS/rate/payload/tùychọnNagle/KSsampling; không khẳng định exact.
Hosti5-12500H/~16GB khác i7-6700 bài; không có quyđổiGHz/quota tươngđương. Matched
cùnghost/nativekernel/image, delay150ms,150msg/s,payload1000B,topicgiữnguyên,QoS0,
TCPconnection1,60srun,58sfeed. Hìnhthứcmessage MQTT1026B gồmheader/topic.
Baseline/nodelay cùng stablefrontend socat+nodelay, privateCRIU/OVS, publicfastpath
vàIDSmirror; brokerbinarylabcompat cùngversion. Publicfastpath khác cohortcompatcũ,
không quy khácbiệt giữa cohortcũ/mới riêngcho socketoption. Không dùngFQ/GSO1/TBFreturn
của H2; attackerTBF10mbit/burst64kb+returnnetem150ms như proxybase. Không quotaPi.

## Ngoài bài và cơ chế

Kế thừa relaykhônggiảimã/privateOVS/CRIU/brokercompat, khác seq/ack-only bài.
Chỉ interventionmới: publisher socketTCP_NODELAY=1. Nagle bình thường có thể giữ
partialsegment khi còn dữliệu chưaACK; nodelay cho gửi message nhỏ ngay, giảm
coalescing nhưng tăng sốpacket/ACK/CPU. Không bảo đảm callbackthread/OS gửi đúng
thời điểm, không sửa rate/QoS/payload/timestamp, không padding.
Feeder callback on_socket_open ghi actualbefore/after; mọi reconnect cũng ghi,
runner reject khi không đúng một publisher socket. Baseline chỉ đọc/logoption0.
Haiđiểmcapture giốngmọiarm, processprofile1Hz ghi tên/PID/CPU, **không arguments**.
Không tự dừng appuser; CPUhostnền phải báo và điều tra, không mặc định idle.

Nguồn: [TCP_NODELAY](https://man7.org/linux/man-pages/man7/tcp.7.html),
[Paho1.6.1 source](https://github.com/eclipse-paho/paho.mqtt.python/blob/v1.6.1/src/paho/mqtt/client.py),
[Linux TCP](https://github.com/torvalds/linux/blob/master/net/ipv4/tcp_output.c).
Nguồn minh họa cơ chế; rawactual là căn cứ kết luận.

## Kế hoạch và tiêu chí

Scout1redirect+2controls/arm, sau đó mở thêm2rep nếu có bằngchứnghữuích; giữmọifail.
Đảo arm/phaseorder ởrep2. Đủsocketactual/runtimequota/CRIUok trước metric.
Primary analyzer unchanged: attackerwindow[r,r+20s],500IPI,allp>.10,ΔRTT<=3ms,
|ΔTh|<=2%,retrans<.2%,noRST/session. SốIPI/window có thể đổi vìsegmentation;
báo denominators/cảrepeatcontrol, không so rawfailedcounts khácN nhưhiệuquả.
Không promoteN1; falsepositive/statisticaldependence không chữa bằng thaymetric.
Source/image/PCAPhash lưu; kiểmdrop/cost/CPUnền từngrun. Sự cốngoài ởincidents.

```bash
PYTHONPATH=. /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/isolated_trial.py --profile-processes --out results/trial/exp1_tls/mqtt_nodelay_session_20261027 -- /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/run_mqtt_nodelay_20261027.py --reps 1
PYTHONPATH=. /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/summarize_mqtt_nodelay_20261027.py
```

## Trạng thái / bài học

Đã hoàn tất3redirect+6controls mỗi arm. Scout và extension giữ source hash riêng;
không chọn scout đạt rồi bỏ các lượt trượt. Kết quả cuối ở phần sau.

### Sửa diễn giải trước replicate2–3

PUBLISH1026B = payload1000 +topic21+topiclength2+fixedheader/remaininglength3.
1034B trướcđó là segmentquan sát, không phải messagechuẩn; không thể suy ranhgiới
MQTTtừTCPsegment. NODELAYscout có3000/3000payloadsegment1026B/window20s;
baseline~94.1%segment1448B. Cảhaiprimary/repeatKSscoutđạt, chưa chứngminhNODELAY
cải thiệnKS sovớicontrol. Thêm2rep theo kếhoạch, coregenerator/lab/metric hashgiữ.
Runnerchỉthêm --start-rep đểkhôngghiđèevidencecũ; xemrepeat_source_manifest.json.

AlertPSH/ACK100 xảyra14.12s baselinevs1.15sNODELAY; thaypacketization đổi thờiđiểm
đếmPSH, nên không quy mọi chênhlệch RTT/KSgiữa haiarm cho một yếutố. Giữ primary
theo từngtrigger; so cùngelapsedtime sauchuyển chỉlàdiagnostic, không thayprimary.

## Kết quả cuối — 3 replicate

Baseline primary3/3 đạt mọi cửa sổ; repeat control1/3. NODELAY primary2/3, repeat
control1/3: **không chọn official**, không chứng minh cải thiện KS so baseline.
NODELAY r2 trượt3/5 cửa sổ, r1/r3 đạt; giữ mọi lượt trong comparison.json.
Mỗi lượt đủ8700 message, một socket, actual TCP_NODELAY0/1 đúng arm, không RST/
retransmission, backend transfer/session đạt. Có process CPU1Hz; clock0step.

NODELAY làm payload segment1026B đồng nhất và giảm publisher→frontend echo median
khoảng6.74–6.97ms xuống.13–.21ms. Return path vẫn150.05–150.21ms; đây là thay đổi
ACK/packetization/uplink processing, không phải propagation nhanh hơn. Đo cùng
first-echo TSval, ghép packet hai tap; không gọi toàn bộ phần giảm là timer delayed ACK.
[ACK decomposition](ack_decomposition.json), [công cụ](../../../../scripts/diagnose_mqtt_ack_20261027.py).

Bài học: packetization đều hơn không đồng nghĩa cùng phân phối IPI; biến thiên
scheduling/đường đi và null assumptions vẫn cần kiểm. Thay segmentation làm trigger
PSH100 sớm14.12→1.15s, đồng thời đổi số cửa sổ: confound phải giữ trong kết luận.
[Audit sampling tiếp theo](../ks_sampling_20261027/README.md).
