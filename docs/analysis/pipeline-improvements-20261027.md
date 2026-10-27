# Cải tiến pipeline: lý thuyết và bằng chứng

Mỗi cải tiến có trial riêng và đối chứng cùng cấu hình. Phải kiểm chức năng,
coverage, chi phí và mọi lượt thất bại trước khi chọn official. Trạng thái chạy ở
[handover](../operation/handover.md); nguồn bài và các chi tiết chưa công bố ở
[đối chiếu phép đo](../paper/measurement-clarifications.md).

## 1. Tạo tải → TCP: kiểm packetization trước khi tối ưu migration

**Lý thuyết.** TCP là byte stream; Nagle, GSO và pacing có thể đổi IPI mà không
đổi thông lượng ứng dụng. Tắt offload chưa bảo đảm qdisc nhận từng frame nhỏ.
Nguồn: [TCP](https://man7.org/linux/man-pages/man7/tcp.7.html),
[segmentation](https://www.kernel.org/doc/html/latest/networking/segmentation-offloads.html).

**Bằng chứng.** H2 một stream bị giới hạn BDP; multiplex khôi phục throughput.
[GSO1](../../results/trial/exp1_tls/single_segment_20261027/README.md) bỏ burst nhưng
KS vẫn trượt. MQTT feeder đã dùng deadline tuyệt đối; không đề xuất lại kỹ thuật
cũ. NODELAY đủ3rep cho payload segment1026B đồng nhất; baseline thường1448B.
Primary NODELAY2/3 đạt so baseline3/3, repeat mỗi arm1/3. Không chọn official.
ACK decomposition cho thấy phần giảm RTT nằm trước frontend echo; return path vẫn150ms.
[Đo và giới hạn](../../results/trial/exp1_tls/mqtt_nodelay_20261027/README.md).

**Cải tiến đã kiểm.** Publisher TCP_NODELAY, giữ150msg/s/QoS0/payload1000B;
[thiết kế và tradeoff](../../results/trial/exp1_tls/mqtt_nodelay_20261027/README.md).
Phải báo số window vì segmentation đổi. Bước tiếp do KS vẫn trượt: đo delay từ publish-call
đến socket-write rồi mới thử một event loop thay publish/network hai thread.
Một loop đã đủ3rep: publish→write giảm, nhưng deadline lateness tăng và primary chỉ1/3.
[Full trial](../../results/trial/exp1_tls/mqtt_single_loop_20261027/README.md).
Cohort pollafter/slack1ns đã đủ27run: giảm lateness nhưng primarycontrol1/3,
pollafter/slack0/3. Tiếp phân rã intervalsocket→source→attacker, không coi scheduler
là nguyên nhân đầy đủ; [bằng chứng](../../results/trial/exp1_tls/mqtt_poll_after_slack_20261027/README.md).

## 2. Hàng đợi → forwarding: nguồn và đầu ra cần capacity phù hợp

**Lý thuyết.** Nếu tốc độ vào bằng hoặc vượt capacity thực đầu ra, backlog có thể
phát triển. Hai shaper cùng rate danh nghĩa chưa chắc cùng capacity do frame overhead,
bucket/timer và cách dequeue; không cần giả sử mô hình Poisson để kiểm bảo toàn byte.
Nguồn: [TBF](https://man7.org/linux/man-pages/man8/tc-tbf.8.html),
[FQ](https://man7.org/linux/man-pages/man8/tc-fq.8.html).

**Bằng chứng.** TBF một frame giảm burst nhưng RTT tăng; thêm shaper đồng tốc chưa
thành công. [Ghép cùng packet](../../results/trial/exp1_tls/path_decomposition_20261027/README.md)
cho thấy source GSO1 KS19/171 fail, arrival96/171; timing đường đi và source đều
còn biến thiên. Không quy mọi lỗi cho một tầng hoặc chỉ nhìn outputvariance.

**Đề xuất kế tiếp.** FQ nguồn + GSO1; TBF đầu ra có headroom cố định5%/10%,
đo backlog, pathdelay, throughput, KS và CPU. Không tăng rate nguồn để sửa p-value.
Riêng hiệu chuẩn workload: 52Mbit/s tính frame1514B chỉ cho TCP payload1448B khoảng
49.73Mbit/s. Bài cho pre-throughput51.3 nhưng không công bố linkrate/measurement
layer. Có thể khảo sát line53.64Mbit/s từ tỷ lệ header, ghi rõ giả định về lớp đo;
không gọi đây là cải tiến thuật toán hoặc cấu hình tác giả đã xác nhận.
Headroom đã đủ36run:5/10% bỏpathdelay dư~11–18ms nhưng mọiarm0/3primaryKS;
[full evidence](../../results/trial/exp1_tls/headroom_control_20261027/README.md).
Thành công sửaqueue không đồng nghĩa sửaIPI. Load-calibration chưa chạy; không
tăngrate để gọi đây là cải tiến thuật toán.

## 3. Packet-in → IDS/quyết định: xử lý theo flow, giữ visibility

**Lý thuyết.** Ryu single-thread có capacity hữu hạn; xử lý từng ICMP tranh CPU
với TCP/alert. Cache flow giảm packet-in nhưng có thể chuyển chi phí sang nơi khác.
[Linux CPU bandwidth](https://docs.kernel.org/scheduler/sched-bwc.html).

**Bằng chứng.** [Reactive cache](../../results/trial/exp4/reactive_icmp_cache_20261026/README.md)
giữ TCP/alert/cut nhưng tăng lab cost. [Process profile](../../results/trial/exp4/icmp_process_profile_20261026/README.md)
quy phần lớn CPU bộ phát về ping; hping giảm CPU nhưng jitter chưa tốt đồng đều,
rate thực khác. Không coi collector PCAP là bằng chứng Snort không drop.

**Đề xuất.** Cache+hping với load curve rate cố định; matched no-redirect/normal/sat,
đo achieved rate, DAQdrop thật và cost từng role. Đã khóa [cohort30run](../../results/trial/exp4/loadcurve_deadline_20261027/README.md),
sohping/absolute-deadline sender ở1000/2000pps,6normalreferences dùngchung.
Phép so giữcache cố định, không quy lợiích riêng cache; đã hoàn tất preflight/fullcohort.
Đủ30run/30functional/liveDAQdropped0; deadline đạt offeredrate sát hơn nhưng CPU không giảm đồng đều. Giữtrial; không có uncachedbaseline mirror-matched và không Pi thật.

## 4. Clone → chuyển phiên: tách coldboot, ACK và state mã hóa

**Lý thuyết.** Giữ ACK có thể gây RTO dù ứng dụng không mất data. Coldboot nằm
trên critical path nếu payload bị chặn. Seq/ack translation không tái tạo TLS key,
SSH/H2 state; giữ phiên không đồng nghĩa giữ phân phối timing.

**Bằng chứng.** Mask ISO wait/repack giảm readiness. ACK splitting loại retrans
trong3cặp và đã chọn; direct boot giảm mean nhưng RSS tăng/không đồng đều.
Relay+private CRIU giữ phiên nhưng KS còn trượt cả controls.
[Nguyên nhân và nguồn artefact](performance-root-causes.md).

**Đề xuất.** ACK official + direct kernel + quiet console theo factorial, cùng
rootfs/CoW/1vCPU/2048MiB/two probes/noLLM. Quiet screen đủ5cặp đạtgate4/5win/23.99%median; fullcũ bịdừngvậnhành.
[Full3cặp cùng phiên mới](../../results/trial/exp2/quiet_console_resumed_20261027/README.md)
kiểm readiness/pause/retrans/RSS, không dùng boot-only thay Nfull. Pool/prewarm nếu thử phải là nhánh
kiến trúc riêng, không gọi coldboot. Sau khi hiểu null noise mới mở so relay/VM
cùng workload; không thêm cơ chế chuyển state chỉ vì KS chưa đạt.

## 5. Honeydata → renderer: type, diversity và entity trước macro

**Lý thuyết.** JSON schema ép ngữ pháp, không bảo đảm nghĩa hoặc entropy. Renderer
giữ structure/index giúp FC/CC nhưng chưa chứng minh dữ liệu đáng tin/LLM vượt Faker.

**Bằng chứng.** Hybrid full tăng FC/CC; Faker cùng style ngang/hơn. Schema pilot
không chọn; PHONE audit toàn bộ cho thấy lặp. [Bài học](../lessons-learned.md),
[trials và cohort](../results-trial.md).

**Đề xuất.** Typed validator + deterministic entity registry: chỉ sửa field sai
kiểu/trùng quá mức, giữ mapping trong document, seed theo doc/entity. So raw hybrid,
typed repair và Faker trên cùng holdout900ID; báo model retention, type validity,
PHONE unique, entity consistency và FC/CC/SS. Typed/entity đã sinh hậu xử lý đủ2×1000×3models, GPU chấm/pull/import đủ.
Qualityaudit/pairedholdout đãxong: PHONEsurfaceunique vẫn còncollisiondigits,
phải sửa canonicalkeys ởphươngán mới, chưa chọn thêmofficial.
không dùng Faker thay hết rồi gọi LLM thuần, không sửa metric.

## 6. Phép đo → kết luận: kiểm null, scope và phần cứng

**Lý thuyết.** KS nhạy toàn phân phối; nhiều window phụ thuộc không tương đương
một p-value Table2. p cao không chứng minh hai phân phối bằng nhau. Khác hardware,
corpus/model/scope là confound cần nêu trước khi so giá trị tuyệt đối.

**Bằng chứng.** Công thức/tick precision đã audit; control-repeat vẫn có fail.
Pi calibration khác4vs1worker đã bác bỏ. H2 scout có CPU background lệch; user xác
nhận máy rảnh, chưa rõ nguồn spike. Không quy cho user hoặc kỹ thuật khi thiếu trace.

**Cải tiến phép đo.** Source/arrival capture giống mọi nhánh, profile CPU1Hz theo
PID/name không arguments, matched window/counterbalanced order. Phân rã cùng packet
và adjacent-window chỉ là diagnostic, không thay primary500IPI/minp. Không fit
CPU/RAM theo hình hoặc đổi quota Intel thành GHz ARM; [giới hạn Pi](../paper/pi4-hardware-profile.md).


## 7. Sau audit sampling: tách giả thuyết phép đo khỏi sửa pipeline

[Audit KS](ks-sampling-audit-20261027.md) không tìm thấy lỗi D, nhưng mẫu pre/post,
cross-run và nhiều cửa sổ cho kết luận khác nhau. Không thể tối ưu endpoint chỉ từ
min p: controls cũng trượt, pre500 có thể thiếu khi trigger sớm. Sắp timestamp gộp
hai chiều sửa IPI âm nhưng không đổi primary bulk trong dữ liệu đã kiểm.

Thứ tự đề xuất: khóa thiết kế và coverage → đo source/arrival cùng packet → đo
publish-call/socket-write để quy scheduling → thử event loop duy nhất, rồi kiểm
GSO1+shaper headroom ở H2. Giữ workload, offered load, IDS và metric giống đối chứng;
N>=3 cặp mới cho mỗi kỹ thuật, báo mọi window/gap/D/p, không chỉ p cao. Các bước
publish instrumentation, một event loop và headroom đã triển khai/chạy đầy đủ;
MQTTdeadline refinement, qualityaudit và Exp4loadcurve đã hoàn tất;
trạng thái thực theohandover. Không gọi cơ chế đãđo thành đềxuất chưa triển khai.

## 8. Chốt kiểm nghiệm và hướng thay đổi pipeline

Native-ns đã kiểm9run:354/2052verdict đổi khi floor-us cùngpacket nhưng cảhai0/3KS;
không đổi resolution để đạtp. Quietfull3cặp giảmreadiness24.75%, QEMURSS+10.55%.
CanonicalPHONE đủ2×1000×3model/audit/scoring: hếtcollisionPHONE/EMAIL theo khóa đã
khai báo; macro gầnentityv1, không chứng minh LLM vượtFaker. MQTTordinalaudit45run
bịguard loại do TCPpacketization; chưa đủ attribution tầng jitter.

Các thay đổi pipeline có mục tiêu an toàn/hiệu quả riêng nằm trong
[3đềxuất và kế hoạch](pipeline-safety-references-20261027.md). Căn cứ paper/source,
threat model, baseline/ablation, fault scenarios và safety/availability/cost metrics
đều đã ghi. **Chưa code/test** các module này theo yêu cầu kết phiên.

## 9. Trial giữ pipeline và kiểm chứng KS tiếp phiên tối27/10

[Freshconfirmation](ks-fresh-confirmation-20261027.md):22run mới và45runMQTT
tái phân tích. Byte-offset giải quyết ordinalmapping nhưng không sửa primaryKS.
D40872testkhớp; nearestpre/post6/6 đạt nhưng indexed/fixedpre-allpost0/6, controls
cũngtrượt. ACF lag1 thực âm, blockperm không cho cải thiện ổnđịnh; không chọn p.

FQ53.64 đưaTCPpayload~51.30Mbit/s nhưng lộNginx1.18requestbudget;4control đổi
cap1000/100000 hỗ trợ configfix, chưa fullhandover. Cả3phươngán mới thuộc delta
cấu hình/phépđo, không bổsungmodulepipeline. P1/P2/P3 vẫnNOTRUN nhưkếhoạch.
