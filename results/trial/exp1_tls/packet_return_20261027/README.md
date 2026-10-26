# TLS packet pacing — packet_return

Giữ GSO mặc định/FQ; return egress root TBF 52mbit, burst1540 byte, child netem delay150ms/limit1000.

## Đối chiếu trước chạy

Paper §4.1: i7-6700 3.4GHz/16GB; máy hiện i5-12500H/~15.3GiB khả dụng cho OS,
Ubuntu native kernel7.0.0-38. Không có cách cấu hình quota để chứng minh hai CPU
bằng nhau. Trial chỉ so **matched cùng host**, không tuyên bố tái lập hardware hoàn toàn.
§4.2.3: Mininet/OVS/Ryu/Snort, H2/nginx, alert packet100. Table2 H2: RTT154.9→156.5ms,
Th51.3→50.4Mbit/s, retrans.08%, p.14. Bài không nêu stream/object/qdisc hay đầy đủ
KS sampling. Rebuild giữ một H2 TCP connection,16stream/object256KiB, delay150ms,
line52Mbit/s; payload kỳ vọng thấp hơn line vì header, không tăng rate để fit bảng.
Không thuộc đợt giả lập Pi/Exp4, không áp quota. Giữ controller fastpath+IDS mirror.

## Nguyên nhân và dự đoán, khóa trước chạy

Trial FQ/BBR cũ: KS primary156/171,125/163fail và repeat control152/171,125/164fail;
ΔTh gần0. Công thức KS/precision đã audit, không đổi ngưỡng. FQ backlog từng ghi
~25KiB/1skb dù wire payload1448B/offload off: nghi GSO được pace trước segmentation;
**chưa xác nhận**. Nếu đúng, giới hạn GSO phải giảm IPI<=10us tại frontend.
Netem có thể gom timing; nếu nguồn đều nhưng attacker burst, nguồn chưa phải bottleneck.
TBF bucket một frame sau child netem thử tái định nhịp departure; có thể giảm throughput
vì kernel timer, không mặc định thành công. Nếu hai control vẫn khác mạnh, không quy KS
cho migration. Pacing/TBF không sửa payload, thêm padding hoặc chỉnh timestamp.

## Kỹ thuật ngoài bài, cách hoạt động

Ngoài bài kế thừa: frontend TCP relay socat cố định (không giải mã TLS), private OVS,
CRIU chuyển backend/sockets, public OVS fastpath+mirrorIDS,16stream và FQ maxrate52Mbit/s.
Relay giữ TCP endpoint; backend đổi trên private path, khác cơ chế seq/ack đơn thuần bài.
GSO cap giới hạn số segment trên frontend device để TCP tạo skb nhỏ hơn trước qdisc;
không đụng CC/state của backend phục hồi. TBF root chỉ dequeue gói đã hết delay ở child
netem khi đủ token; bucket1540B chứa khoảng một full Ethernet frame1514B, thêm26B để
tránh tc rounding1514→1513B. Parent TBF limit2600000 không thay child netem1000packet;
khi thay inner qdisc, limit parent không đại diện end-to-end queue bound.
Hai capture96B ở frontend public và attacker áp mọi nhánh, có thể thêm CPU/I/O.
Mọi traffic conditioning là tradeoff hiện thực, không chứng minh đúng tác giả.

Nguồn kỹ thuật: [Linux segmentation](https://www.kernel.org/doc/html/latest/networking/segmentation-offloads.html),
[Linux TCP source](https://github.com/torvalds/linux/blob/master/net/ipv4/tcp.c),
[netem](https://man7.org/linux/man-pages/man8/tc-netem.8.html),
[TBF](https://man7.org/linux/man-pages/man8/tc-tbf.8.html).
Nguồn mô tả cơ chế chung, không thay actual runtime/packet evidence kernel máy hiện tại.

## Thiết kế / tiêu chí

Factorial2×2: baseline, single_segment, packet_return, kết hợp; mỗi phương án root riêng.
Scout một redirect+hai control/nhánh,45s/run; sau đó nếu can thiệp hợp lệ có thể thêm
hai replicate, đảo arm/phase order ởrep2. Giữ cả thất bại; không chọn theo p lớn nhất.
Metric primary analyzer cũ: window[r,r+20s] attacker,500IPI/mẫu,mọi p>.10,
|ΔTh|<=2%,ΔRTT<=3ms,retrans<.2%,noRST/session+CRIU/backendport2 thật.
Không bỏ window/outlier hoặc đổi aggregation. Báo N/raw/chi phí và control-repeat.
Chẩn đoán thêm frontend/arrival IPI/payload/matched seq-delay không thay primary.
Mọi run phải xác minh actual CPU/RAM limits không còn quota/cpuset Pi cũ; clock monitor
native không đổi NTP. Source/image/PCAP hashes lưu, không lưu compose environment/secrets.
Không promote scout; nếu chưa đạt mọi primary giữ trial và ghi bài học.

## Chạy

```bash
PYTHONPATH=. /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/isolated_trial.py --out results/trial/exp1_tls/packet_pacing_session_20261027 -- /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/run_packet_pacing_trials_20261027.py --reps 1
PYTHONPATH=. /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/summarize_packet_pacing_20261027.py
```

## Trạng thái / bài học

Đã kiểm capability ephemeral veth GSO1/TBF/netem;82test pass2.62s trước chạy.
Chưa có số đo network mới; kết quả cập nhật sau mỗi batch hoàn tất.

## Kết quả scout — 12run hoàn tất02:07 UTC+7

Root này1redirect+2controls; cảbatch4arm/12run, clockOK/0step.

| Metric | Kết quả root này |
|---|---|
| Throughputcontrol→redirect | 49.729533→49.541587Mbit/s |
| ΔTh / ΔRTT | -0.377936% / 46.397924ms |
| KSprimaryfail / Dmedian | 171/171 / 0.236 |
| KSrepeatcontrolfail / Dmedian | 124/171 / 0.096 |
| Source / arrival IPI<=10us | 86.816% / 0.000% |
| Source / arrival medianIPI | 1.0 / 233.0us |
| CRIUwall | 0.161s |
| Retrans / RST / session | 0.0% / 0 / True |

Cả4redirect0RST/retrans/sessiontiếp, backend2thật. Tất cảattacker/frontcapture
báo0kernel dropped; cấu hìnhruntime không quota/cpuset/memorylimit. PCAP/sourcemanifest
vàcomparison.json lưu, ngưỡngkhôngđổi. **Giữtrial, khôngpromote.**

### Bài học / giới hạn

GSO1hếtburst<=10us ởsource/arrival trongcả3run; phùhợp cơ chếđổi segmentation
trướcqdisc. Không đủbằngchứng mọi timingnoise doGSO: KSvẫnfailvàcontrols lệch.
TBFarrivalđều nhưngpathdelaytăng theoqueue: TBFđơnredirectpathdelaymedian195.1ms
so control152.5ms; kết hợp173.7msso170.4ms. Hai shaper cùngnominalratekhông
đảm bảo capacitythực bằngnhau doheader/timer/bucket, cóthểtíchqueue. Chưa
đo riêngtừng contribution; không suy chỉnetem hoặc migration gâytất cảdelay.

CPUhosttrongwindow20s (căn theooffsett_start) lệch ởmộtvàirun: GSO1redirect
mean21.29%,control8.60%,repeat8.70%; TBFcontrol23.82%so redirect7.34%.
Không cóprocessprofile ởbatchnày nên nguyênnhânload chưa biết; không quy choGSO
haychọnbỏrun. Nhánhkếthợplại matchednhẹ4.98–5.78% nhưngKSvẫnfail; vìvậy
backgroundloadkhônggiảithíchtoànbộlỗi. N1/timeorderconfound, khôngkếtluận
hiệuquảKSđịnhlượng/chọnphươngán bằngpmin. Thêmprocessprofilecho cohortkế.
