# Pipeline trial: mqtt_single_loop

Thiết kế khai báo trước chạy: 2026-10-27T08:33:52.434173+07:00.
Arm flags: ` --mqtt-single-loop`.

## Giả thuyết và cơ chế ngoài bài

NODELAY cũ vẫn trượt KS ở3rep; baseline có coalescing nhưng đôi khiKS đạt.
Do đó không thử lại Nagle như lời giải. Hai arm mới đềuTCP_NODELAY1,150msg/s,
QoS0,payload1000B/PUBLISH1026B,58sfeed/60srun, không FQ/GSO/TBFreturn củaH2.

`mqtt_thread_trace`: publish ở mainthread, Paho loop_start ở thread khác.
`mqtt_single_loop`: không loop_start, gọi loop(timeout=0) trước mỗi publish trong
cùng thread. Paho1.6.1 _packet_queue gọi loop_write đồng bộ khi không có thread;
loại đánh thức/scheduling giữa hai thread, vẫn poll network/keepalive mỗi6.667ms.
Không dùng busyspin, pinCPU, realtimepriority hoặc đổi nguồn/phần cứng.

Cả hai arm có probes giống nhau: perf_counter_ns tại publish-start/return,
QoS0on_publish và _sock_send; chỉ buffer RAM, dumpCSV sau feed. Hook gọi original
và giữ nguyên partial-send, không tạo packet/padding hoặc sửa timestamp PCAP.
MID join offline xử lý callback có thể tới trước publish-return. Socket-write là
chấp nhận bởi kernel, không phải lúc ra wire/broker nhận; QoS0done không phảiACK.
Probe có overhead nên cohort mới không quy mọi chênh so cohort cũ cho loop.

Dự đoán: nếu threadhandoff chi phối thì singleloop giảm publish→write/done tail
và jitter; nếu source đều nhưngarrival/controlKS vẫn trượt thì scheduling không
đủ giải quyết KS. Nếu D không giảm, giữ trial và phân rã đường đi, không nới metric.
Nguồn: [Paho1.6.1](https://github.com/eclipse-paho/paho.mqtt.python/blob/v1.6.1/src/paho/mqtt/client.py).

## So bài và giữ cấu hình

Paper Table2: H2RTT154.9→156.5ms,Th51.3→50.4Mbit/s,p.14; MQTTRTT156.1→157.0ms,
Th1.21→1.19Mbit/s,p.18. Bài không công bố MQTT rate/QoS/Nagle/networkloop hoặc
H2stream/object/shaper; không thể khẳng định các tham số rebuild giống hoàn toàn.
Máy i5-12500H/16GB/nativekernel khác i7-6700/16GB bài, không quota giả tương đương.
Giữ một TCPconnection, delay150ms, alertPSH100, cùng nguồn/size/rate/IDS mirror,
public fastpath/relay không giải mã và privateOVS/CRIU. Relay/CRIU/fastpath và
mọi kỹ thuật bên dưới là ngoài bài, khác seq/ack-only; không giấu độ lệch kiến trúc.

## Đối chứng và tiêu chí khóa

3rep mỗi arm, mỗi rep1redirect+2controls; đảo arm/phase order ởrep2, không gộp với
cohort cũ. Giữ primaryAttacker500IPI/mẫu, block rời,20s cùng offsetcompletion;
mọi p>.10, |ΔTh|<=2%, ΔRTT<=3ms, retrans<.2%,0RST, session/backend tiếp tục.
Báo D từng cửa sổ, failed/total và repeatcontrol, actualresources/capture drop/
CPU/clock. Không loại window/retrans, đổi ngưỡng, chọnp đẹp hoặc padding.
Không promote từ1lượt; số window không phải N mạng độc lập.
Source/image snapshot tại launch, hashguard giữarep; rawPCAP bất biến/ignored.
Default toàn dự án giữ; các option mới chỉ bật rõ trong trial.

## Tái lập

```bash
PYTHONPATH=. /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/run_pipeline_trials_20261027.py --experiment mqtt --reps 3
```

Chạy qua `scripts/isolated_trial.py --profile-processes` và systemd-inhibit;
không phân tích nặng/build image lúc đo. Root đã hoàn tất được skip, root dở bị
chặn để không ghi đè evidence. Trial mới phải dùng cohort mới nếu đổi source.

## Trạng thái

Đủ3redirect+6controls. Primary đạt mọi gate1/3; repeatcontrol đạt mọiKS1/3.
Giữtrial, không promote. Source/probes/clock và toàn bộwindow tạicomparison.json,
window_tests.csv/raw_manifest.json. Singleloop giảmhandoffdelay nhưngpolltrước
publish tăngdeadline lateness; refinepoll-after/timerslack là cohort khác chưa đo.
Các khácbiệt CPUnền/order và N3 không cho quy mọiKS riêngcho migration.
