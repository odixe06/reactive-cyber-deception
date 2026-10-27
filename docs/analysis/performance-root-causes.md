# Nguyên nhân sai lệch và phép thử phân biệt — 2026-10-26

Bản phân tích đang cập nhật. Phân biệt: **đã xác minh** bằng can thiệp/artefact,
**bằng chứng hỗ trợ** chưa đủ nhân quả, **giả thuyết** cần kiểm. Kết quả chính
thức tại [results](../results.md), lịch chạy tại [handover](../operation/handover.md),
kinh nghiệm tránh lặp tại [lessons](../lessons-learned.md). Không chọn kết quả đẹp,
đổi threshold hoặc thêm tài nguyên/tải vô ích để khớp biểu đồ bài.

## 1. TLS: chưa tách được dấu vết migration khỏi phép đo và tải

- **Đã xác minh:** công thức KS D khớp ECDF/SciPy, exact/asymp không giải quyết
  lỗi. Epochfloat làm sai lượng tử IPI; sửa bằng integerticks chỉ đổi8/513window,
  cả3case vẫnfail. Bởi vậy không tiếp tục sửa công thức hay ngưỡng khi lỗi còn lại
  thuộc phân phối/thiết kế đo. [Audit](../../results/trial/exp1_tls/ks_definition_audit_20261026/).
- **Đã xác minh:** control–control cũng fail; liveVM/privateCRIU vẫn có trường
  hợp phiên tiếp tục/Th tốt mà KSfail. Chưa chứng minh migration là nguồn chính.
  Dùng hai control cùng cấu hình/phiên để xác định nền nhiễu; giữ primary hiện có.
- **Đã xác minh:** H2 một stream/object256KiB bị giới hạn gần14Mbps khi RTT150ms;
  multiplex khôi phục gần50Mbps. Cải thiện tải ứng dụng không đồng nghĩa cải thiện
  migration. Giữ cùng workload khi so thuật toán.
- **Bằng chứng hỗ trợ batching:** FQ payload đều1448B, IPI phần lớn vài microsecond
  xen khoảngnghỉ~4ms. Payloadlength không đổi nhưng timing khác; GSO chưa được
  chứng minh là thủ phạm. CAKE/FQ/pinCPU đã thử, không mặc định thử lại sẽ tốt.
- **Thiết kế đánh giá:** paper chưa nêu đầy đủ hai mẫu/window/aggregation. KS
  giả định mẫu độc lập và phân phối liên tục; IPI có phụ thuộc/ties. Nếu giả sử
  lý tưởng171test độc lập, p đồng đều dưới H0, xác suất mọi p>.1 chỉ .9^171;
  đây là minh họa multiplicity, **không phải xác suất thực của PCAP hiện có**.
  Không đổi minp→median hoặc dùng hiệu chỉnh để tự tuyên bố đạt bài.
  [SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ks_2samp.html).

**Giải pháp đã thử:** giữ relay/privateCRIU/OVS+IDS/fqsource52Mbps, chỉ đổi
CUBIC→BBR ở namespace endpoint. BBR đặt pacing/cwnd theo ước lượng delivery/minRTT;
kiểm burst/Th/RTT/KS/session và control-repeat. Hai thư mục riêng:
[CUBIC](../../results/trial/exp1_tls/cubic_fq_20261026/README.md),
[BBR](../../results/trial/exp1_tls/bbr_fq_20261026/README.md).
[BBR upstream](https://github.com/google/bbr/blob/master/README.md).
Nếu control-repeat vẫnfail, ưu tiên mô hình nhiễu/paired effect và xác nhận
script tác giả, tránh vô hạn đổi qdisc theo pmin.

## 2. Exp1/4: queue controller, tải vòng kín và scope tài nguyên

**Dữ liệu mới:** [scope_diagnosis.json](../../results/trial/exp4/native_calibration_20261026/scope_diagnosis.json)
tính từ raw cgroup counters, không đổi nhãn process thành wholePi. Trong3case
sat cũ:96.6–99.5%period bịthrottle; wall-average controller24.0–27.7%một core
trênquota30%; packet_in927–1480/s; alerts/handover đều0. CFSperiod ngắn chỉ đổi
cách chiaCPU, không tăng capacity bình quân. Normal cũng có jitter vàthrottle.
[Linux bandwidth](https://docs.kernel.org/scheduler/sched-bwc.html).

**Bằng chứng hỗ trợ nguyên nhân:** ICMPtable-miss xử lý từng request/reply trong
Ryu singlethread, tranh quota với TCP/alert. Closed-loop preload250/400 không
định nghĩa rate cố định; RTT/backlog đổi thì offered traffic cũng đổi. Giảm
period/preload riêng lẻ có thể chỉ dịch điểm làm việc, không giải quyết đường
đi perpacket. Phải kiểm client đạt packet100 trước đổ lỗi IDS không alert.

**Lỗi đánh giá đã tái hiện từ run thật:** TCPconnectfailed tạo tập RTT rỗng,
analyzer crash khi int(NaN); earlytimeout chỉđếm dòng lỗi mà chưađếm số request
cònthiếu tới count. Đã sửa và kiểm regression đỏ→xanh; thấtbại phải có
coverage/loss rõ, không bị bỏ khỏi aggregate hoặc thành passno_loss.

**Giải pháp đã thử:** proactive exactICMP rules trênOVS cho backgroundhosts,
vẫn mirrorIDS, TCPattacker/translator nguyênluồng. Cùng nominalinterval5ms,
10hosts,120packet,0.30core;3cặp xen kẽ. Đo actualrate/counters để không ngầm
coi nominal là achievedofferedrate. [Trial](../../results/trial/exp4/icmp_offload_20261026/README.md).
Nếu thành công, mở rộng pairedloadcurve/caseTwo/Seq; nếu IDSdrop thì đo chính
DAQdrop/portcounter trước đề xuất batching/ratepolicy tiếp.

**Scope/RAM:** RyuRSS~50MiB, cgroup~42–46MiB, hostRAM là các đại lượng khác nhau.
Trần4GiB không cấp sẵn4GiB; ICMP không tạo stateTCP như mô tả state/buffer của
bài. Thiếuscope/hardwarePi/rate từ tác giả, không có cơ sở thêmmemorypadding
hay chuẩn hóa CPU tùy ý để giống1300/2800MB. Cần workload/statecount và các
scope cùngthời điểm; tái lậpPi vật lý cầnhardwarethật.

## 3. Exp2: tách boot chain và chính sách chặn request

- **Đã xác minh:** honeydataunit chờISO~2.04s dùwithoutLLM; mask+repack giảm
  readiness33.8% trong3cặpfull. Repack-only control cho biết layout cũng thayđổi;
  không quy mọi hiệu quả cho mask. Guest networkwait~20ms, không ưu tiên tối ưu
  nhầm unit chỉ vì tênwait-online. Dùng critical-chain, không cộng mọi blame.
- **Đã xác minh:** blocking khiến attacker chờ boot; async giảm RTTmax~4.28s
  xuống159ms nhưng handover122–128 thay101. Không thể vừa đợi coldboot3–4s vừa
  giữ liên tục mọi RTT150ms và chuyển ngay saupacket100 mà không đổi kiến trúc.
  Tăng tốcboot không tự giải quyết mâu thuẫn chính sách này.

**Giải pháp đã thử:** directLinuxboot dùng chính kernel/initramfs lấy read-only
trong image đangchọn, cùngrootfs/CoW/2048MiB/1vCPU/hai probe, bỏ bước boot từ disk/GRUB;
trialriêng. Nhánh quietconsole kế tiếp phải tách riêng để biết firmware và
seriallogging đónggóp thế nào. Bắtđầu5cặpboot-only, đủ hiệu quả mới3cặpfull;
không gọi boot-only là fullExp2. Ngoài bài, vẫn coldboot, không snapshot/prewarm.
Nếu muốn asyncpreclone/snapshot vềsau phải công khai tradeoff tài nguyên/thời
điểm nhậnattack và không trộn baselinecoldboot.

## 4. Exp3: output hợp lệ, sự phụ thuộc metric và độ thật của dữ liệu

- **Đã xác minh:** whole-doc generation có rewrite/wrapper/residue; bỏwrapper
  hoặc điềnresidue không tự khôi phụcCC. FieldsJSON+exactrenderer giảm cơ hội
  sửa thân văn bản, nhưng Llama strictschema lỗi1000/1000 dù86%field khôi phục.
- **Đã xác minh:** tên/viết tắt thêm dấu kếtcâu làm splitter lệch, CCindexed
  thấp dù bodygiữnguyên. Sentence-style cố định khôi phụcCC~.95; không thaymetric.
- **Đã xác minh:** Faker cùngrenderer/style ngang/hơnhybrid; GPTSS giảm nhẹ
  sovớifaithful. Do đó chưa có bằng chứng tăngđiểm nhờreasoningLLM hơnFaker.
- **Bằng chứng giới hạn:** review4ID địnhtrước thấy phone555/testcard4111 lặp;
  full audit đã xác nhận PHONE lặp mạnh, xem trial fieldvalidityaudit. MacroFC/CC/SS cao không chứng minh tính hợp lệ
  theo type, nhấtquán entity/liên tài liệu, hay đánhlừa attacker.

**Giải pháp đã thử:** constrainedJSONdecoding để bắtkey/schema ngay lúc
sinh, so cùngprompt/seed/ID và renderer vớiunconstrained; báovalidity, fallback,
latency, diversity/type checks bêncạnhFC/CC/SS. JSONschema không đảm bảo nghĩa,
regex đúng hoặc liênhệbusinessđúng. Pilot phải giữriêng, fullholdout saukhi chốtrule.
[vLLM structuredoutputs](https://docs.vllm.ai/en/latest/features/structured_outputs/).
Qwenfull và constrainedpilot đã sinh/chấm đủ; giữ nguyênpipelineđãkhóahash.
Constrained không cải thiện đồng đều; xem kếtquả/đối chứng trong [trialmap](../results-trial.md).

## Tiêu chí chọn hướng tiếp

1. Lỗi phépđo: regressionđỏ→sửa→xanh; giữversion/raw, báo ảnhhưởngsố cũ.
2. Cải tiến thuậttoán: matchedcontrol, mộtbiến hoặc factorial táchbiến, chức năng
   đạt trước xét điểm; báomọi lượt, N, uncertaintyvàcost CPU/RAM/storage/latency.
3. Nhánh khôngđạt: giữtrial, ghi nguyênnhânxácnhận/giảthuyết và testnào cònthiếu;
   không nhận gầnmeanlà tái lập đầy đủ hoặc đổ mọi lệch cho mộtnguyênnhânchưađo.

Directboot dùng -kernel/-initrd/-append, không khẳng định bỏ mọi firmware x86. [QEMU docs](https://www.qemu.org/docs/master/system/linuxboot.html).

## Kết luận sau các phép thử trong phiên

ICMPoffload3cặp hỗ trợ giảthuyết perpacketRyu là bottleneck cho TCP trong tải
này; chưa chứng minh giảm toànplatform vì hostCPU cao và achievedrate đổi.
BBRtrial thấtbại ởCRIUbind, chưa có bằngchứng BBRTCPpacing sửaKS. Bootpath
bỏdiskGRUB giảm20.83% boot-only; fullpaired hợp lệ đã có ở phần bổ sung bên dưới.
ConstrainedJSON làm format dễparse hơn nhưng max_tokens vẫn cắt3/400output;
Qwenmodel-fieldfraction giảm~7.5điểm% trênmatched100ID; macro đã chấm, không chọn (phần bổ sung).
Audit1000docxácnhận PHONE lặp mạnh (Llamaunique4.6–5.95%, gpt14.85–16.3%,
Faker100%); phải xử lý diversity/type/nghĩa trướcclaimhoneydata thực hơn.
Mọi số/giới hạn/raw dẫn tại [bản đồtrial](../results-trial.md); các hướng mới
chưachạy giữproposal/prototype, không gọi đãkiểmchứng.

## Bằng chứng bổ sung từ phiên tiếp tục

- **Directboot full:** readiness giảm trungbình nhưng mộtcặp bằngnhau, RSS tăng;
  cảcontrol/treatment có cùng4serverpayloadretrans. Đây là vấn đề khác bootpath;
  [cohort fullpaired hợp lệ](../../results/trial/exp2/direct_kernel_resumed_20261026/README.md).
- **Giảthuyết ACK starvation:** blockingbuffer chứa cảACK, gồm ACKpiggyback trên
  requestkếtiếp. Mẫu lặpseq/payload cách~0.37/0.75/1.49/2.93s hỗ trợ TCPtimer hơn
  giảthuyết duplicatecapture. Handlerrepro táihiện khôngforwardACK; trialtáchACK
  thật khỏipayload đã kiểmTCPstack3cặp,4→0retrans, chọn official; bootpause còn.
- **ICMP:** reactiveflowcache không cần topologyoracle, giữIDSvisibility và giảm
  controllerCPU; costlab/host tăngmạnh, actualrate tăng nên chưa có hiệuquả toàn
  platform. DAQstatskhôngxuất, PCAPmirror không thay sốSnortdrop. [Cohort](../../results/trial/exp4/reactive_icmp_cache_20261026/README.md).
- **Exp3:** Qwenpipeline tăngFC/CC nhưngSSgiảm; faithfulcònplaceholder khiếnSS
  cao không tự chứngminh thayPIIđạt. ConstrainedLlamaCCgiảm, Qwentăngnhỏ nhưng
  dùngfallbacknhiềuhơn. Format/schemahợp lệ không đồngnghĩa chấtlượng trường hay
  ưu thếLLM; Fakercontrol vẫnngang/hơn, PHONEfullQwenlặp. [Qwen](../../results/trial/exp3/qwen3_full_20261026/README.md),
  [schema](../../results/trial/exp3/constrained_json_20261026/README.md).

## Đợt kiểm tiếp 2026-10-26, sau 22:45 UTC+7

Các tiêu chí còn mở, không đồng nhất "chưa đạt" với "chưa so tương đương":

| Phạm vi | Chưa đạt / chưa chứng minh | Nguyên nhân và test phân biệt |
|---|---|---|
| TLS KS | SSH/H2 không đạt mọi500IPI p>0.10; MQTT chỉ4/6 official cũ | Công thức đã kiểm; control–control cũng lệch. Giữ primary, so control-repeat cùng offset; cần đặc tả sampling tác giả để gọi tương đương hoàn toàn |
| TLS throughput | Chỉ5/6SSH,2/6H2,4/6MQTT đạt delta<=2% trong cohort cũ | H2 single-stream/RTT giới hạn tải; multiplex/fq đã gần50Mbps nhưng KS vẫnfail. Trial mới tách BBR namespace cố định khỏi backend restore |
| Exp1 normal | one chỉ6/7 đạt deviation<=3ms | Jitter host/controller là ứng viên; N nhỏ, không quy mọi lệch cho migration; cần native paired no-redirect |
| Exp1/4 tài nguyên | Không cùng phạm vi RAM/CPU và Exp4 không Pi thật | Phải giữ process/cgroup/host riêng. Không padding RAM hoặc tăng CPU để khớp hình |
| Exp2 | Boot~3.9s đã dưới~4.8s hình; blockingpause vẫn~3.9s | Coldboot và giữ payload tạo pause theo thiết kế; ACK đã loại retrans nhưng không thể loại thời gian chờboot. Async từng giảm pause nhưng cut muộn; không gọi đồng thời đạt mọi điều kiện |
| Exp3 baseline | Llama FC/CC~.823/.818 so .905/.891; gpt-oss CC~.747 so GPT3.5 .859 | Whole-doc sửa thân/câu; model/corpus khác. Hybrid đã nâng điểm nhưng Faker ngang/hơn, PHONE lặp; đây là thiếu chất lượng/ưu thếLLM chưa được macro chứng minh |
| Campaign | N mạng3–7, chưa đủ100 | Thiếu độ chắc chắn, không tự diễn giải điểm gầnmean là tái lập đầy đủ |

Ưu tiên lượt này: [profile ICMP](../../results/trial/exp4/icmp_process_profile_20261026/README.md)
đang chạy ba nhánh×3; [BBR endpoint cố định](../../results/trial/exp1_tls/public_bbr_20261026/README.md)
chuẩn bị để chạy sau, tránh tranh tài nguyên mạng. Chi tiết và kết quả nằm từng
trial; bảng trên dùng cohort đã có, không phải kết quả mới.

Profile ICMP mới đã hoàn tất9lượt: [kết quả/phân bổCPU/rate/tradeoff](../../results/trial/exp4/icmp_process_profile_20261026/README.md#kết-quả-hoàn-tất--2255-utc7).
Xác minh chi phíprocessping chi phối phần tănglab; chưatracecallstackspinning.
Hping giảmCPUnhưngjitter không cải thiện đồng đều; giữtrial. User xácnhậnkhôngcóPi4,
tiếpPC/cgroup và công khai giới hạn, không yêu cầu phầncứng tay trong phiên này.

TLSscout mới cũng đã hoàn tất: [D/KS/controlrepeat/throughput/cost](../../results/trial/exp1_tls/public_bbr_20261026/README.md#kết-quả-hoàn-tất--2305-utc7).
BBRfrontend giảm burst/Dtrong1lượt nhưng KSvẫnfail và Thgiảm. RepeatcontrolDmedian
lớn hơn primaryởcảhaiCC, nên chưa quy toàn bộKScho migration. Giữtrial; ưu tiên
nềnnhiễu/capturepoint/sampling tácgiả trướcfullBBR hoặc tuningqdisc tiếp.

## Phiên 2026-10-27: phép thử packet pacing mới

User yêu cầu tiếp tối ưu sau phân tích, giữ cấu hình so sánh đồng nhất tối đa.
Đã đọc lại PDF §4.1/4.2.3, không khẳng định hostIntel hiện tại bằng i7bài/Pi.
Tái hiện primaryKSfail bằng assertion từ comparison cũ, exit1 đúng triệu chứng.
[Thiết kế factorial GSO/TBF](../../results/trial/exp1_tls/single_segment_return_20261027/README.md)
giữ workload/line/delay/metric, đo nguồn và attacker. Giả thuyết trước chạy và
chi tiết kỹ thuật ngoài bài nằm từng README, chưa có kết luận mới.

### Kết quả packet pacing và vòng điều tra tiếp

[H2factorial](../../results/trial/exp1_tls/single_segment_return_20261027/README.md):
GSO1xóaburstIPI<=10usởcảnguồn/attacker, KSprimary130→96/171 nhưngrepeat90/171
vẫnfail. TBFđơn171/171fail,ΔRTT+46.398ms; kết hợp85/171nhưngΔRTT+3.416ms và
repeat155/171fail. Queue/pathdelaytăng dù cùngnominal52Mbit/s làcăn cứ tránh
thêmshaperđồngtốc màkhôngđo actualcapacity/queue. Cảba cải tiến giữtrial.
MộtvàirunCPUnền cao,thiếuperprocessprofile nên không quy nguồnload; vẫn giữmọiraw.

Tiếpđiềutra MQTTpacketization: feederđãdeadline nênkhônglặp lại cáchcũ. ActualPaho1.6.1
khôngtựsetNODELAY,PCAPoldđa sốsegment1448B dùPUBLISH1026B. [Nagletrial](../../results/trial/exp1_tls/mqtt_nodelay_20261027/README.md)
giữrate/payload/QoS/capture,ghi actualoption/profilesprocessCPU. Khôngcoiđây lànguyênnhân
đãxácnhậnKSchođếncanthiệp. [Cảipipelinetoàncục](pipeline-improvements-20261027.md).

### Tách nguồn/đường đi, không đổ mọi lệch cho migration

[Diagnostic cùng packet](../../results/trial/exp1_tls/path_decomposition_20261027/README.md)
ghép100%payload: GSO1source-primary19/171fail vs arrival96/171; source-repeat45vs90.
Cảsourcevàđườngđicònkhácbiệt; adjacent-blockfailtrongcontrolkhôngphảimộtreplicate
độc lập. GSO1controlsource std~2.32us/arrival5.02us/path-increment4.39us; covariance
được giữ, không cộngvariance nhưđộc lập. Không đổiKSđểlàmđẹp. Hướng tiếp từqueue
TBFthấtbại: headroomđầu ra cốđịnhvàđối chiếulớpđo throughput, xem pipeline doc.


### Kết luận đóng phiên — 2026-10-27

MQTT NODELAY đã đủ3rep mỗi arm, path/ACK decomposition và audit sampling hoàn tất.
Không có phương án mới được promote. Nguyên nhân, bằng chứng và giới hạn cuối ở
[audit KS](ks-sampling-audit-20261027.md); hướng can thiệp kế tiếp chỉ là đề xuất
chưa chạy, xem [pipeline](pipeline-improvements-20261027.md). Không đọc giả thuyết
trước chạy bên trên thành kết luận đã xác nhận.
