# Pipeline trial: headroom_05

Thiết kế khai báo trước chạy: 2026-10-27T08:33:52.434173+07:00.
Arm flags: ` --packet-return --return-headroom .05`.

## Giả thuyết và cơ chế ngoài bài

H2GSO1 đã bỏburst; returnTBF cùng52Mbit/s với sourceFQ tạoqueue, ΔRTT+3.416ms
khi kết hợp và+46.398ms ởTBFđơn. Cùng nominalrate không bảo đảm cùng actualcapacity.
Mọi arm mới đềuFQnguồn52Mbit/s+gso_max_segs1,16H2streams/object256KiB/45srun.

`headroom_control`: chỉ netem150ms, không returnTBF.
`headroom_0`: TBF52Mbit/s; `headroom_05`:54.6; `headroom_10`:57.2.
TBFroot bucket1540B (actualrounded được kiểm), childnetem150ms/limit1000packet.
Nguồn giữ52, chỉ tăng capacity đầu ra nhằm ổn định queue, không tăng offeredload
để fitthroughput. H2metadata ghi actual qdisc và requestedmargin.

Dự đoán: nếu mismatch capacity gâyqueue,5%/10% phải giảm backlog/pathdelay so0%
nhưng giữgoodput. Nếuqueue giảm màKS còn trượt cảrepeatcontrol thì mismatch chưa
đủ giải thíchKS. Nếu outputbucket tạoburst/variance mới, báo rõ và giữtrial.
4arm matched, không chọnmargin từp tốt nhất rồi bỏmargin khác.
Nguồn: [TBF](https://man7.org/linux/man-pages/man8/tc-tbf.8.html),
[FQ](https://man7.org/linux/man-pages/man8/tc-fq.8.html).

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
PYTHONPATH=. /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/run_pipeline_trials_20261027.py --experiment h2 --reps 3
```

Chạy qua `scripts/isolated_trial.py --profile-processes` và systemd-inhibit;
không phân tích nặng/build image lúc đo. Root đã hoàn tất được skip, root dở bị
chặn để không ghi đè evidence. Trial mới phải dùng cohort mới nếu đổi source.

## Trạng thái

Đã khóa thiết kế. Kết quả sẽ ghi sau hoàn tất; chưa có căn cứ promote.

## Kết quả đầy đủ: 3 replicate, 9 lượt/arm

| Rep | KS fail/tổng | Repeat-control fail/tổng | ΔRTT ms | ΔTh % | Path p50 redirect/control/repeat, ms |
|---|---|---|---|---|---|
| 1 | 125/171 | 57/171 | 0.028 | -0.030 | 150.015/150.013/150.014 |
| 2 | 87/171 | 74/171 | 0.008 | 0.002 | 150.015/150.008/150.009 |
| 3 | 56/171 | 40/171 | -0.004 | -0.001 | 150.011/150.017/150.015 |

Mọi arm0/3 đạt toàn bộ primary gates, tất cả giữtrial. Session/backend tiếp tục,
0RST/0retrans; throughput gần49.73Mbps và delta thấp. Không thayprimaryKS hay
đếm window nhưreplicateđộc lập. [Toàn bộ D/p](window_tests.csv), [comparison](comparison.json),
[manifest raw](raw_manifest.json), [conditions](../headroom_session_20261027/conditions.json).

### Bài học và nguyên nhân

TBF52Mbit/s có matched path p50~160.7–167.6ms; margin5%/10% đưa về~150.0ms,
trong khi nguồn52Mbit/s không đổi. Điều này hỗ trợ mismatch capacity tạoqueue
ở52/52, không phải chỉ thiếuthroughput. Tuy vậy margin5% và10% vẫnKSfail
268/513 và238/513, so control184/513; repeat cũngfail. Loạiqueue dư là thành công
định thời đườngđi, **chưa sửa phân phốiIPI**. Không chọnmargin bằngp đẹp nhất.
Cần phân rã nguồn/arrival theo cùngpacket và scheduling trước can thiệp mới;
medianpath ổn không chứng minh jitter IPI ổn. Cuốiqdiscbacklog không mô tả
transientqueue, không dùng riêng cuốirun để bác bỏqueue.
