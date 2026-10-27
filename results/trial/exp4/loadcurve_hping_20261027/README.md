# Exp4: load curve cache + hping — thiết kế khóa trước chạy

## Vấn đề và dự đoán

Trial cũ: ping chiếm ~515% một core sau cache; hping3 giảm còn ~11% nhưng chỉ
đạt ~1968/2000 echo/s. Chưa biết Snort drop vì `-q` không xuất DAQ stats.
Đổi generator có thể đổi timing/rate; chưa chứng minh cache cải thiện tổng chi phí
ở cùng tải thực. Phép thử mới tách rate, chuyển phiên và detector visibility.

Hai phương án riêng: `loadcurve_hping_20261027`, `loadcurve_deadline_20261027`.
Cả hai giữ reactive ICMP exact-flow cache + IDS mirror, không bypass TCP/IDS.
Đối chiếu hping3 ngủ theo interval với Python raw ICMP dùng deadline tuyệt đối
`monotonic_ns`, ngủ đến slot kế tiếp; bỏ slot trễ, không gửi burst bù. Deadline
không cộng dồn chi phí send vào interval. Không busy-spin/real-time/đổi timer slack.
Sender không đọc reply; loss/rate request và reply đo ở collector, không từ RX queue sender.

Dự đoán: deadline tăng độ sát rate cấu hình, vẫn CPU thấp; nếu CPU/rate/timing
không tốt hơn hping thì giữ trial. Không gọi đạt nominal rate khi đã bỏ nhiều slot.
Không suy mọi jitter RTT là do migration khi placebo cũng dao động.

## Cấu hình và đối chứng

Mỗi phương án: 10 ICMP host × 100 hoặc 200 echo/s, IPv4 84B (ICMP payload56B),
120 request TCP/150ms link, alert100/cut101, controller CFS3000/10000us/4GiB,
lab/IDS ngoài quota. Đây là PC budget cũ, không phải GHz ARM hay Pi thật.
Hping payload và deadline payload cùng độ dài nhưng byte/ICMP identifier khác;
không tuyên bố packet contents giống tuyệt đối.

Mỗi load: 3 redirect + 3 placebo (`react:false`), đảo thứ tự phương án/phase
ở rep2. Thêm normal0load3redirect+3placebo dùng chung (không nhân đôi thành
replicate độc lập cho hai generator khi không có generator chạy).
Tổng30 full run. Cùng config cache và Snort binary/rules; bỏ `-q` bằng envopt-in
`IDS_VERBOSE_STATS=1` ở mọi nhánh qua Compose override bind mount entrypoint,
không rebuild image hay thêm packet logging. Signal USR1 chỉ sau workload;
thu startup/final Packet I/O Totals và giữ unknown nếu thiếu số DAQ thật.

## Phân tích và điều kiện chọn

Báo đủ reply/loss/RST/retrans/IP/MAC/TTL/header/alert/cut, actual echo/s và phân bố
IPI, Snort received/analyzed/dropped, collector drops, CPU/RSS/throttle controller,
IDS/lab và CPU generator. Không dùng collector PCAP thay Snort DAQ.
No-redirect yêu cầu mọi120reply ở victim, không cut; redirect phải cut101/honeyreply.
Báo RTTattack/steady và placebo; 3ms trong sat chỉ diagnostic, không ngưỡng Exp4 paper.
Báo mọi run, kể cả mất gói; không chọn official từ mean đẹp hoặc hạ load sau xem kết quả.

Cache đã có trước trial; phép so này chỉ cô lập generator tại cache cố định,
không có uncached baseline với IDS mirror tương đương. Không quy chênh chi phí
hping/deadline thành lợi ích riêng của cache hoặc claim đã tái lập CPU/RAM Pi.

## Kỹ thuật ngoài bài

Reactive learned ICMP cache, generator hping/Python absolute deadline, controller
cgroup trên PC, paired placebo/load curve và verbose DAQ instrumentation đều ngoài
cấu hình được công bố. Cách hoạt động nêu trên; không đổi công thức/ngưỡng metric.

Nguồn [Snort counters](https://snort.org/faq/readme-counts),
[Snort manual](https://snort-org-site.s3.amazonaws.com/production/document_files/files/000/000/249/original/snort_manual.pdf),
[cgroup CPU](https://docs.kernel.org/scheduler/sched-bwc.html).
Cohort đã hoàn tất; trạng thái theo [handover](../../../../docs/operation/handover.md). Chỉ bắt đầu sau queue mạng/boot hiện tại kết thúc và preflight đã kiểm
checksum84B/rate/DAQ. Mọi source/image/config hash được snapshot trước chạy.

Preflight cũ dùng bufferedtcpdump giữởsession/raw/preflight_buffered:199send,
149capture/drop0/checksumđúng. Fixture mới thêm --immediate-mode thu198/198,
offlineSnort396received/analyzed/drop0, parserknown. Chỉsửa fixture2s, khôngđổi
capturemode của maincohort. `-U`không bảođảm capturekernelbufferđãdrain trướcSIGINT;
không lấy0kernelcapture-drop làm bằng chứng hoànthiệnPCAP.

## Kết quả hoàn tất

Cảcohort30run exit0/clockOK/0steps/CPUhostTB9.01%; chức năng30/30, mỗi120reply, redirectcut101/placebonocut,0loss/RST/retrans/IP/MAC/TTL/headerđạt. SnortliveDAQknown30/30,dropped0 mọirun. [comparison](comparison.json), [raw hashes](raw_manifest.json). Bảng TB±SD, N3/hàng.

| Load/phase | Echo/s thực | RTTmean ms | Attackdev ms | LabCPU %/core | IDSCPU %/core |
|---|---:|---:|---:|---:|---:|
| 1000/placebo | 991.000±0.346 | 153.393±0.240 | 2.967±1.905 | 9.003±0.350 | 2.077±0.104 |
| 1000/redirect | 992.067±1.779 | 153.106±1.208 | 5.719±2.653 | 8.370±1.837 | 1.761±0.782 |
| 2000/placebo | 1970.967±3.653 | 153.533±0.544 | 2.362±1.355 | 13.588±1.298 | 4.121±0.407 |
| 2000/redirect | 1969.600±2.524 | 153.623±0.454 | 5.263±0.070 | 14.613±1.043 | 3.699±0.720 |

## Bài học / lựa chọn

Deadline đạt gần1000/2000pps hơnhping~991–992/~1970pps nhưng lab/IDSCPU thườngcao hơn, attackdeviation khônggiảm đồngđều. Khônggọi deadlineưu thếtoàndiện. Cùngnominalrate chưa làcùngachievedload: khôngquy toànCPUdelta choriêngtimer. Cache cốđịnh, khônguncachedbaseline mirror-matched, nênkhôngđo causalbenefit cache. Cả1000/2000 chưachứngminh bãohòaPi; controllerbudget0.30hostcore/4GiB,lab/IDSngoàibudget, khôngequivalentPiGHz/RAM. Giữtrial, khôngdùng30successPC claimtáilập CPU/RAMFig.8. Ngưỡng3ms ởExp4/sat chỉdiagnosticrebuild, khôngpaperacceptance.
