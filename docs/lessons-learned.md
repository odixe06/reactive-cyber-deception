# Bài học rút ra

## Phân biệt final campaign guard với guard từng lượt — 2026-11-12

B1 đủ120 raw/per-run guard PASS nhưng policy cuối campaign lệch sau37 phút
phân tích. Không gọi job succeeded hoặc suy lỗi ở một block cụ thể khi không có
measurement block active. Giữ final rejection, timeline/readback và raw; audit offline
trước chốt disposition. Restore hiện tại không chứng minh policy quá khứ.
SSH workload chủ động timeout60s trả124; không dùng client_exit0 để lọc raw.
Wrapper exit, client exit, migration/session/RST và campaign acceptance báo riêng.
[Sự cố/evidence](operation/incidents.md).

## TCP highwater không xác nhận retrans — 2026-11-12

Packetbắtđầudướiseqcao nhấtcóthểlấplỗchưanhận;796H2/30controlhit trongsmoke
khôngcóbyteoverlap. Phảiduytrìuniondảibyte,phânbiệtout-of-order với
resegmentedduplicate;testcầnba trườnghợp:đảo thứtự/partialoverlap/seqwrap.
Khônggọihighwater%làretrans hoặcđổilỗimethodtrướckiauditestimator.
[Regression/replay/đínhchính](analysis/exp1-spe-baseline-diagnosis-20261112.md).

## Drift lặp lại cần trace writer, không chỉ restore — 2026-11-11

Sauprofileđúng/rebootvà5blockmớihợplệ,lượt234vẫnđổiCPU0–7maximum3697000,
rồivề4500000ởCPU2–7. Daemonactive/binarycósetterchỉchứngminhkhảnăng,không
xácnhậnactor. CầnPID/comm/pathwritecapture;khôngtắtthermaldhoặcnớiguardbằng
suyđoánvìđổimôitrườngbaseline/full/ablation. [Evidence](operation/incidents.md).

## Guard policy đúng dù workload exit0 — 2026-11-10

Ablationlượt186exit0nhưngCPU2–7maximumđổi3,6→4,5GHz sauworkload;guarddừngđúng.
Khôngdùngactualcurrentfrequencythấp/exit0đểbỏconfiguredpolicyguard. Phânbiệt
CPUceilingdriftvớilỗithuậttoán;giữprefixđủblockvàquarantinenguyênpartialblock,
khôngrglobmọimeta.jsonđểđếmN. Actorđổipolicychưarõ;khôngsuydoAC/daemon/user.
[Evidence](operation/incidents.md).

## Không đồng nhất tiến trình còn tồn tại với công việc chưa xong — 2026-11-07

Gateđợi cgroup.populated0 giữ baseline ở0 dù userđãxongKaggle. Cgroupnonempty
chỉnóicònprocess,khôngchứngminh task còn làm việc. Khôngtựthêmabsoluteempty
condition thay điều kiện tải thực tế/profileđãkiểm. Đã bỏwait/strictemptygate,
giữquotas/CPU-RAM/IRQ/partitionguards;42regressiontestsPASS,raw14validationgiữ.

## Nhiều lượt smoke test chưa chứng minh chịu ngoại tải — 2026-11-06

4GHz đạt screening6 và14case nhưng không có ngoại tải chủ động;chưa đủ chốt
ổn định nhất khi user vẫn dùng máy. User yêu cầu pause official,so bật/tắt
challenge theo cặp vànhiều trần trước restart. Không coi guard98 là chống
giảm xung hoặc bootstrapN6 là miễn nhiễu mọi tiến trình.

Proxy multiprocessing từng lỗi shutdown:Event.set trong signalhandler có thể
reenter Conditionlock;đổi sang RawValue mộtbyte. Sau SIGTERM,worker dừng phải
được phân biệt với worker chết bất ngờ trong healthcheck. Preflightv3 đo đúng
CPU/RAM/affinity,exit0/childrenstopped mới đưa vào calibration;không sửa trong
lượt đo hoặc giấu lỗi công cụ thành lỗi phương pháp.

## Helper đổi tài nguyên host — 2026-11-06

Unit test vàread-onlyplan không chứng minh kernel nhận đúng giá trị ghi.
Applycap4GHz thất bại nhưng thông báo cũ thiếu readbackdiff, mất bằng chứng
để xác định nguyên nhân. Cần lưu expected/actual,verifyrollback,giữsnapshot
root; nếu root cầnuser thì chuẩn bị probe tựrestore trước khi yêu cầu chạy.
Không nới kiểm tra hoặc suy cap không hỗ trợ khi chưa có diff thực tế.
Rootprobe choCPU2/3readbackmaxcũ ngay sauwrite,khớptarget sau250ms. Cần
boundedwait+stablefullreadback trước phát workload,khôngchỉoneshotsnapshot
hoặcsleepmù. Giữfailfast khifieldngoài6labmaximums đổi.

Ghi cả thành công và thất bại; phân biệt nguyên nhân đã kiểm chứng với giả thuyết.
Số đo đầy đủ ở [results.md](results.md), [results-trial.md](results-trial.md),
PCAP/log/manifest ở từng trial. Cơ chế ngoài bài được khai báo trong
[deviations.md](deviations.md). Cập nhật mục tương ứng khi có bằng chứng mới,
không xóa thất bại cũ hoặc chỉ giữ lượt đẹp.

## Job workflow thành công không đồng nghĩa đủ mẫu — 2026-11-06

Marker`EXP1_ENVIRONMENT_PAUSED` là đường controlledexit,córeceipt vàexcluded
raw. Phải audit marker/checkpoint/validrunfiles trước báoN;không lấy jobexit0
làm chứng cứ đủ20/cell. Guardkilllabexit137 được phân biệtOOM bằngevent/
State.OOMKilled;invalidattempt nằmngoài rootofficial đểanalyzer rglob không
nhậplại. [Audit](operation/receipts/exp1/baseline-locked-20261106-audit.json).

## Khóa tài nguyên và xóa baseline — 2026-11-06

`cpuset` của container chỉ giới hạn container; không ngăn host dùng chung CPU.
Baseline cũ hoàn tất168 lượt vẫn chưa có khóa host nên không dùng lại cho cohort
mới. Khóa CPU2–7 cho `rcd.slice`, host sang0–1,8–15; kiểm cả effective CPUs,
MemoryMin9GiB, cgroup parent, workqueue/IRQ masks trước/sau traffic. MemoryMin
là bảo vệ khỏi reclaim, không phải RAM vật lý được cấp sẵn hay khóa băng thông.
IRQ không chuyển được/cache/RAM bandwidth/nhiệt/công suất vẫn có thể gây nhiễu.
User dùng máy đồng thời: ghi tải CPU ngoài lab, available RAM và swap-out; không
hứa mọi lượt hoàn toàn giống nhau. Giữ nguyên công thức metric cũ.

Trước xóa raw, kiểm SHA snapshot, giữ manifest/inventory/receipt và tách image
manifest khỏi đường dẫn kết quả; runner mã hóa từng phụ thuộc baseline plaintext.
Chỉ xóa hai root được duyệt, không xóa trial giải thích lựa chọn rule/load/module/
logging. [Hồ sơ](operation/baseline-reset-20261106/README.md).

## Cảm biến nhiệt không dùng số thứ tự cố định — 2026-11-06

Trong boot hiện tại,thermal_zone10 là Wi-Fi,không phảiCPU;14run dùng field
package_temp_millideg cũ không có nhiệtCPU đáng tin. Chọn sensor coretemp
Package id0 hoặc typex86_pkg_temp,ghi đường dẫn,thiếu thìN/A. Không suy cùng
ánh xạ sang boot cũ. Đọc thêm thermal cumulative-ms và tần số trong request
window; endpoints hoặc nhiệt200ms thấp không loại trừ spike ngắn. Thermal
do workload có thể là outcome phương pháp,không mặc định ngoại nhiễu để loại
lượt. [Audit](../results/trial/exp1/locked_runtime_validation_20261106/README.md).

## CPU lock không cố định xung/nhiệt — 2026-11-06

CùngCPU/RAM/IRQ,có tảiICMP vẫn đo97–98°C và≈18/38s thermal state ở no-redirect
controls,tải ngoài trung bình≈3%;no-load0event. Chính workload có thể làm CPU
đổi trạng thái nhiệt/xung. Không coi mọi event là nhiễu ngoài để chạy lại tới
pass; ghi cùng outcomes hoặc chốt môi trường làm mát/power mới trước toàn bộ
baseline/full/ablation. User chưa cho đổi powerpolicy,trầnxung phải chốt riêng.
[Audit](../results/trial/exp1/thermal_diagnosis_20261106/README.md).


Làm rõ guard:90°C là admissionlimit agent chọn thận trọng,không phải ngưỡng
giảm hiệu năng đã đo. Intel i5-12500H Tjunction100°C,coretempcrit cũng100°C;
trip phụthuộc CPU/BIOS. Vượt90 không tự chứng minh kết quả sai. Tăngguard
chỉ giảmhủy,không ngăn throttling. Review/citations ở
[operatoraudit](operation/receipts/exp1/baseline-locked-20261106-audit.json);policy90chưa đổi.

## Baseline Exp1: hoàn tất không đồng nghĩa hết bottleneck — 2026-11-06

Hosttimeout/thiếumetadatađãsửa;3lượttrialđủartefactvẫnthấyno-redirectcontrol
875–1145s/250request,CPUcontroller~100%,thiếualert. Khônggọilượtchạyxonglà
baselineđãổnhoặclỗimethodredirect. Calibration150requestkhôngđảmbảotiming
duytrì250request; fixedcpuset/RAMkhônggiữtầnCPU/nhiệttuyệtđối. Kiểmactualrate,
controlvàruntimecosttrướcrestartdài; thửloggingbằngCLIriêng,khaibáorõ,không
sửacoreauthor/tuneoutcomes. [Evidence](analysis/exp1-timeout-diagnosis-20261106.md).

## TLS / đo mạng

| Đã thử / kết quả | Nguyên nhân, mức chắc chắn | Lần sau thực hiện |
|---|---|---|
| Redirect TCP sang instance dịch vụ mới: phiên mã hóa gãy | **Đã xác nhận:** instance honey không có khóa/trạng thái TLS/SSH/HTTP2/MQTT của victim; rewrite seq/ack không đủ | Kiểm phiên tầng ứng dụng và traffic trên honey, không chỉ TCP/RST. Cơ chế chuyển trạng thái phải ghi ngoài bài; xem [trial trước audit](results-trial.md#exp1--giao-thức-mã-hóa--adaptive-window-423-table-2) |
| CRIU direct giữ phiên nhưng RTT/Th/KS lệch | **Đã quan sát:** ACK pattern sau TCP_REPAIR khác đối chứng, delayed-ACK kernel không được giữ tương đương. Chưa chứng minh đây là toàn bộ nguyên nhân H2 giảm Th | Giữ matched/repeat control và phân tích ACK; tách dấu vết kernel socket khỏi trạng thái ứng dụng. [Findings CRIU](findings.md#criu-exp1-mã-hóa) |
| Chuyển cả VM giữ phiên, vẫn chưa đạt KS/Th như bài | **Đã đo:** VM mang kernel nhưng workload và phép so giữa lượt vẫn gây lệch; control–control cũng trượt. Chưa đủ bằng chứng quy KS cho migration | Kiểm control noise trước đổi cơ chế chuyển; không xem live migration là bảo đảm toàn bộ Table 2. [VM native](../results/trial/exp1_tls/vm_native_20261025/README.md) |
| H2 một stream chỉ ~11.9 Mbit/s; multiplex + return shaping tăng tải gần 50 Mbit/s | **Đã kiểm:** response 256 KiB/RTT ~150 ms giới hạn tải tuần tự khoảng 14 Mbit/s; TBF cũ nằm chiều upload, chưa shape trực tiếp download | Ghi concurrency/object size, hướng bulk và qdisc cả hai phía; so control cùng workload. Đừng quy tăng Th do đổi tải cho migration. [Multiplex](../results/trial/exp1_tls/duplex_multiplex_20261025/README.md) |
| Frontend TCP cố định + backend CRIU + OVS/16 stream: Th/RTT gần bài, backend thực sự chuyển | **Đã kiểm:** giữ public socket, chuyển private service/socket; PCAP sau handover hết payload victim, có payload honey ở 8/8 lượt thành công. OVS giảm packet-in của public flow | Kiểm cả private PCAP và app session; ghi rõ relay/private switch/CRIU/OVS ngoài bài. Chưa chọn chính do KS. [Tổng hợp](../results/trial/exp1_tls/comparison_20261026/README.md) |
| MQTT CRIU trên native lỗi; bản broker lab tương thích chuyển được | **Đã có log:** AppArmor chặn config `/dev/shm`, sau đó chặn UNIX seqpacket của CRIU parasite. Helper cũ còn chờ tiến trình không bị kill sau dump lỗi | Đọc log dump trước sửa giao thức. Dùng đường dẫn config chuẩn; executable copy riêng cùng binary dưới profile lab, ghi provenance. Chỉ waitpid sau dump thành công. [Trial](../results/trial/exp1_tls/tcp_proxy_mqtt_compat_20261025/README.md) |
| Thêm fq pacing: trượt throughput và KS | **Đã đo:** ΔTh −2.99%, p min ~6.48e-142 dù kernel nhận qdisc. **Chưa xác định** nguyên nhân vi mô; chưa đủ kết luận microburst là nguồn lỗi chính | Qdisc được cài thành công chưa chứng minh hiệu quả; giữ matched control và bỏ phương án kém theo số đo. [Trial](../results/trial/exp1_tls/fq_pacing_20261026/README.md) |
| Pin ứng dụng CPU 2: ΔRTT +4.42 ms, KS vẫn trượt | **Đã đo** cấu hình pin chung core; **chưa cô lập** đóng góp scheduler/OVS/contending processes | Không mặc định affinity giảm jitter. Kiểm RTT cùng Th/KS; không chọn khi một tiêu chí mới trượt. [Trial](../results/trial/exp1_tls/cpu_affinity_20261026/README.md) |
| B1 H2 mất 50% Th và phát lại 1–1.4% nhưng KS D=0.012, analyzer retrans 0% | **Đã đo:** packet rate gần như không đổi nên IPI giống control; `retrans_rate` so trùng seq, không thấy dữ liệu cắt lại segment | Không dùng một chỉ số đơn: đọc KS cùng Th, segment và retrans theo dải byte (`experiments/exp1_spe/wire.py`). Unwrap seq trước khi đếm. [Trial](../results/trial/exp1_spe/f_pilot_20261106/README.md) |
| Container `cpuset` đúng profile vẫn dính tải ngoài 6 run | **Đã đo:** cpuset chỉ giới hạn container, không cấm host dùng CPU đó | Khóa bằng `scripts/lock_cpus.sh` trước mọi đo mạng; kiểm allowed CPU của thread, không đọc `psr` vì tiến trình ngủ giữ số cũ. [Quyết định](decisions.md) |
| MQTT một lượt đạt KS, nhưng control–control vẫn trượt; H2 median p cao nhưng min thấp | **Đã kiểm:** kết quả nhạy pairing/windows; bài thiếu raw PCAP và cách aggregate. Nhiều phép thử làm tiêu chí “mọi p>0.10” rất nghiêm; IPI cũng có phụ thuộc | Không chọn N=1 may mắn, không thay min bằng median, không bỏ cửa sổ xấu/đổi ngưỡng. Cần artefact Table 2 của tác giả để đối chiếu định nghĩa, hiện KS vẫn mở. [Phân tích](../results/trial/exp1_tls/comparison_20261026/README.md) |
| So trước/sau trong một phiên và đồng hồ WSL tạo kết luận sai | **Đã kiểm:** pre còn handshake/slow-start; WSL realtime nhảy giây dù process không đứng, tên clocksource đúng vẫn chưa đủ | Kiểm clock bằng probe và monitor suốt lô, tách cohort host, giữ trial bị nhiễu. Native `tsc` đã ổn; không áp workaround WSL lên native. [Findings](findings.md), [restart](operation/restart.md) |

## Exp2 / khởi tạo VM

| Đã thử / kết quả | Nguyên nhân, mức chắc chắn | Lần sau thực hiện |
|---|---|---|
| Golden Exp2 chậm vì chờ honeydata không dùng; mask + repack giảm thời gian, đã chọn | **Đã kiểm:** unit honeydata chờ ISO ~2.040 s trong Exp2 không LLM. 3 cặp full và control repack hỗ trợ bỏ overhead này | Đo `blame` cùng `critical-chain` và readiness cả hai port; không cộng thời gian unit chạy song song. Giữ image gốc cho demo LLM. [Boot profile](../results/trial/exp2/boot_profile_20261025/README.md) |
| Sửa qua raw làm image 351 MiB → ~1.1 GiB, không chỉ thay mask | **Đã xác nhận:** layout/compression cũng đổi. Control repack-only có guest bytes giống golden gốc qua `qemu-img compare` | Ghi SHA/footprint và control tách biến; không quy toàn bộ giảm 33.8% cho mask hoặc nén image rồi gộp số cũ. [Control](../results/trial/exp2/repack_control_20261026/README.md) |
| Boot nhanh hơn nhưng blocking vẫn làm attacker chờ | **Theo thiết kế đã kiểm:** gói alert bị giữ đến khi clone sẵn sàng; rtt_max đi cùng boot time | Báo KPI#2 riêng latency attacker; không gọi tái lập đường latency phẳng Fig. 5. Không dùng prewarm/snapshot thay cold boot mà không khai báo. [Kết quả](results.md#exp2--phương-án-chính-từ-2026-10-25) |

## Exp3 / honeydata

| Đã thử / kết quả | Nguyên nhân, mức chắc chắn | Lần sau thực hiện |
|---|---|---|
| Bỏ wrapper lồng nhau không cải thiện CC, FC Llama còn giảm | **Đã chấm 2 × 1000/model:** wrapper trước đó vô tình ảnh hưởng thống kê format; sửa biểu hiện không giải quyết nội dung/placeholder | Giữ raw và so paired mọi tài liệu; không thêm lại text rác chỉ để tăng FC. [Wrappers](../results/trial/exp3/wrappers_20261025/README.md) |
| Điền residue bằng Faker: gpt-oss hết placeholder nhưng CC gần như không tăng | **Đã kiểm:** CC lệch do nhiều yếu tố ngoài placeholder. Placeholder do model tự thêm không có mapping để điền đúng nghĩa | Chỉ sửa placeholder có mapping; báo cả residue chưa xử lý và giới hạn nhất quán entity, không loại tài liệu khó. [Residue](../results/trial/exp3/residue_20261025/README.md) |
| Prompt JSON-fields strict: Llama 0/100 hợp lệ mỗi run, gpt-oss 100/100 | **Raw xác nhận:** Llama sinh câu dẫn/fence/key khác hoặc thiếu; JSON hợp lệ cú pháp chưa đủ đúng schema. Chưa kiểm kiểu chất lượng giá trị chỉ qua strict success | Đếm cả inference coverage và schema/field validity, giữ raw/lỗi. Không chấm riêng mẫu qua parser để làm đẹp điểm. [Pilot](../results/trial/exp3/fields_json_20261025/README.md) |
| Parser + renderer + typed fallback tăng FC nhưng giảm CC | **Đã kiểm:** tên/viết tắt giả thêm dấu kết câu; ví dụ 48→57 câu, lệch căn i↔i dù thân giữ nguyên và CC best-match cao | Đọc số câu/biến thể chẩn đoán trước kết luận model kém ngữ nghĩa. Ghi tỉ lệ model/fallback; renderer đảm bảo format không phải công lao riêng LLM. [Repaired](../results/trial/exp3/fields_repaired_20261025/README.md) |
| Sentence-style tăng CC pilot ~0.95, FC ~0.987 | **Paired pilot xác nhận:** bỏ kết câu giả thêm khi trường gốc không có giúp giữ căn câu; metric/splitter/encoder không đổi. Full kiểm ở lô riêng | Cố định rule trước full, thêm Faker cùng renderer/style control, báo 900 ID ngoài 100 pilot. Không dùng pilot thay 1000 tài liệu hoặc quy mọi điểm tăng cho LLM. [Pilot](../results/trial/exp3/fields_sentence_style_20261026/README.md), [full](../results/trial/exp3/fields_full_20261026/README.md) |
| Groq probe được nhưng pilot gặp TPM 429; Gemini resume còn dòng lỗi cũ | **Đã có log:** API vẫn có quota; số dòng JSONL không bằng số ID thành công duy nhất | Kiểm quota thực tế, resume theo successful ID; không xóa raw lỗi để đủ số dòng. Dùng self-host khi cần full batch, kiểm coverage trước scoring. [Gemini](results.md#exp3--honeydata), [Groq pilot](../results/trial/exp3/fields_json_20261025/README.md) |
| Metric leak baseline có 5 lần trùng NAME nguyên văn | **Audit xác nhận:** chuỗi gốc không có trong sanitized template ở cả 5 trường hợp. Chưa xác định vì sao model sinh trùng; metric overlap không tự chứng minh model đã được gửi PII gốc | Giữ điểm leak như công thức, phân biệt trùng chuỗi với bằng chứng luồng dữ liệu. Pipeline mới từ chối giá trị gốc trên toàn output. [Audit không chứa chuỗi PII](../results/trial/exp3/fields_full_20261026/baseline_literal_overlap_audit.json) |
| Điểm macro có thể tăng dù trường giả khuôn mẫu | **Bốn ID định trước** cho thấy phone555 và test-card4111 lặp trong raw gpt-oss; đây là quan sát định tính, chưa phải ước lượng toàn corpus | Báo Faker cùng định dạng để tách tác dụng renderer; không gọi FC/CC/SS cao là bằng chứng đa dạng trường hay đánh lừa attacker. [Phạm vi review](../results/trial/exp3/fields_full_20261026/qualitative_review.json) |

## Vận hành / lưu bằng chứng

- **Full gpt-oss báo COMPLETE nhưng thiếu 401 ID run 2:** guard 75 phút có
  `draining(REQUEST_TIMEOUT_S=900)` nên ngừng nhận việc từ phút 60. Setup thực tế
  ~31–33 phút, tốc độ full 26.66/28.74 docs/min, thấp hơn pilot 32.85; chỉ xong
  799/800 trên 1000 job/kernel, errors=0. Đây là lỗi ước lượng ngân sách của phiên,
  không phải model từ chối sinh và không được coi đủ coverage. **Cách tránh:**
  ngân sách = setup + work/rate × 1.3 + 15 phút drain; default đã sửa và có
  regression test. Kiểm unique ID + `left` trong RESULT, không chỉ trạng thái
  COMPLETE. Chạy bù đúng 401 ID, seed/prompt/model không đổi; giữ nguyên output
  ban đầu và audit mọi shard. [Manifest bù](../results/trial/exp3/fields_full_20261026/resume1/manifest.json).

- Chạy phép đo mạng một mình; pause watcher/generator local và tự resume khi exit/lỗi.
  Remote GPU vẫn chạy. Giữ `conditions.json`, log và mọi lượt lỗi; không xóa dữ liệu
  nhiễu chỉ để chạy lại cùng tên. Tách Linux native khỏi WSL.
- Kernel/dataset title trùng từng làm push trả 409: dùng slug khác cho scorer,
  kiểm upload/status; push trả thành công chưa bằng score đủ coverage. Mọi kernel
  cần guard theo tốc độ **đã đo**, ledger owner/slug và pull kiểm đủ file.
- Raw output cùng slug trên account khác có thể ghi đè cache `kaggle/out/<slug>`:
  import/copy log và hash provenance vào trial trước khi tái dùng slug/cache.
- Chỉ dùng `docs/README.md` làm đầu mối; bàn giao mô tả trạng thái cuối thật sự,
  kết quả trong results, bài học tại đây. Không để thông tin quan trọng chỉ trong chat.

## Checkpoint 2026-10-26: precision, async và calibration

| Thử | Kết quả | Nguyên nhân đã biết / chưa biết | Tránh lặp |
|---|---|---|---|
| KS IPI bằng epochfloat | Sai lượng tử microsecond; 8/513window đổi ngưỡng, cả3case vẫnfail | Float không biểu diễn chính xác epoch+1us; regression PCAPUS/NS tái hiện | Trừ integer timestamp ticks trước đổi đơn vị; giữ CSV cũ và version phân tích. Không gọi fixprecision là fixKS tổng thể |
| Exp2 async clone | RTTmax~159ms thay~4278ms; handover122–128, sai đích101 | Victim tiếp tục xử lý khi cloneboot nên khôngpause nhưng redirect trễ; chênhboot giữa nhóm chưa đủ chứng minhcausal | Báo latency và điểmcut cùng nhau; không chọn đường latency đẹp để thay officialblocking |
| Exp4 short CFSperiod/preload40 | Satmean giảm8.62→3.86→1.09s nhưng mọi nhánh mấtgói/khôngcut; khôngpromote | Đãquan sát overload; nguyênnhânchiphối chưa phân tích từcounter/rate. CFSperiod không bảo đảm RTTbound hoặc tươngđươngPi | Kiểm loss/cut trước promote; phân tích scope/counters/tảithực. Không padRSS/CPU hoặc ép mean500ms |

Chi tiết kỹ thuật và raw: [KS audit](../results/trial/exp1_tls/ks_definition_audit_20261026/),
[async](../results/trial/exp2/async_no_honeydata_20261026/README.md),
[calibration](../results/trial/exp4/native_calibration_20261026/README.md).

## Đóng phiên 2026-10-26

| Thử / kết quả | Nguyên nhân xác nhận / giới hạn | Lần sau |
|---|---|---|
| ICMP OVS+mirror3/3 chức năngđạt, control3/3khôngconnect | Giảm perpacketRyu hỗ trợ giả thuyết queuecontroller; achievedrate và hostCPU cònkhác, chưa táchIDS/generator | Đo costtừngscope/DAQdrop, không gán CPUcontroller giảm thành CPUwholeplatform giảm |
| BBRtrial dumpđạt/restorefail | Log xác nhận bindAddressalreadyinuse, chưa cô lập BBR hay race | Kiểm migrate.ok và PCAPbackend; thử scopepublic/replicate sau, không gọi noRST là migrationđạt |
| Constrainedschema vẫn có3JSONdở/400 | Cả3 finishlength; schema không đảm bảo uniquevalue/privacy/type nghĩa | Ghi finish/coverage/fallback; không tuyên bố JSONvalid100% hay chỉ tăngmax_tokens vôđiều kiện |
| PHONE outputhybrid rất lặp | Audit1000doc mở rộng review4ID, Faker đa dạnghơn; chưa đo attackercredibility | Báo diversity/typechecks bêncạnhFC/CC/SS, không tối ưu chỉmacro |
| Analyzer crash/đếmthiếu khi connectfail/EOF | int(NaN), chỉđếm dòngtimeout thay planned−successful | 3regressioncase, thấtbại vẫn vàoaggregate/loss; khôngNaN→0RTT |
| Watcher mấtjob khi status chưa rõ/pullfail | Mọi statuskhácRUNNING bịcoi terminal và remove dùpullfail | Chỉterminal rõràng; retryunknown/pullfail, regressionđỏ→xanh; kiểmreceipt/coverage trước đóng |

## Phiên tiếp tục — kết luận đã kiểm

| Thử | Kết quả / nguyên nhân được kiểm | Lần sau |
|---|---|---|
| Blocking chỉ kiểm noRST/noappLoss | PCAP vẫn có cùng response lặp trước cut; ACK bị giữ trong buffer lúc clone boot | Báo retrans riêng, không dùng noRST thay TCPstealth. Exp2analyzer thêm chẩn đoán no_server_retrans, không đổi ngưỡng paper |
| Tách ACK thật khỏi request đang giữ | Handler đỏ→xanh; full ba cặp4→0retrans, payload vẫn chờ clone | Giới hạn lúc clonewait, giữ SYN/FIN/RST và handshake; kiểm TCPstack/cut/đủreply. Không suy đã xóa blockingpause |
| Directboot full hợp lệ | TB nhanh hơn nhưng mộtcặp bằngnhau, RSS tăng; cùng4retrans nhưcontrol | Tách bootpath khỏi ACKstarvation, báo từngpair vàcost. Không chọn riêng hai lượt nhanh |
| ReactiveICMP + IDS | Chức năng/RTT tốt, controllerCPU giảm; lab/hostCPU tăng, actualrate cũng tăng | Profile perprocesslab trước quy CPU cho Snort/cache; không gộp costscope hoặc gọi tiếtkiệm toànhost |
| SnortSIGUSR1 trong cấu hình-q | Signalexit0 nhưng logkhông cóDAQstats | Đánh unknown; collectorPCAP/OVScounter không chứng minh IDS phân tích đủ/khôngdrop |
| ConstrainedJSON | LlamaFC/CC giảm; Qwentăngnhỏ, fallbacknhiềuhơn/PHONEdiversitygiảm | Không chọn bằng JSONparse alone, không dùng pilot100 thayfull1000 |
| Qwenhybrid full | FC/CC tăng và hếtplaceholder; SS giảm, Faker ngang/hơn, PHONElặp | Báo đủmetric/tradeoff/fallback/diversity; không coi SSfaithfulcao với nhiềuplaceholder là outputđạt |
| Nhãn generationpilot/scoring | Constrained output ban đầu dùng stem thường, scorer thêm suffix để so control | Lưu scoring/runN/generations đúng stem cạnh metric; giữ nguồn gốc riêng, tránh summary trỏ nhầm constrained thành control |

Sự cố ngoại cảnh và cách xử lý chỉ ở [hồ sơ vận hành](operation/incidents.md),
không quy thành nguyên nhân kỹ thuật của phương pháp. Chi tiết số đo/raw trong
[trialmap](results-trial.md), phương án đã chọn tại [results](results.md).

## ICMP: chi phí bộ phát bị lẫn với chi phí dataplane — 2026-10-26

[Ba nhánh×3 và raw](../results/trial/exp4/icmp_process_profile_20261026/README.md):
cache+ping CPUlab527.15%mộtcore, riêngping~514.75%; cache+hping3 CPUlab15.66%,
hping~10.83%, rate2000→1968echo/s/IP84B. Đây là thành công giảm chi phí bộ phát,
không phải bằng chứng OVS chiếm500%CPU hoặc Pi tiếtkiệm tươngứng. Control mới
0/3chức năng, giữ đủloss116/120/120; không chỉ báo4reply còn lại của r1.

Jitterattack không tốt đồng đều, controller/IDSCPU còn tăng với hping; **giữtrial**.
Nguyênnhân phíping được canthiệp/PIDcounters hỗtrợ mạnh; nhánh spinning trong
upstream iputils20211215 phùhợp nhưng chưa tracecallstack. Lần sau phải đo từng
process, rate thật/packetlength/phân bốtiming, thêm no-redirect/normal cùng bộphát;
không nới ngưỡng3ms hay nhận collectorPCAP là Snort xửlýhết.

## TLS: BBR không tự giải quyết KS — 2026-10-26 sau22:45

[Matched+repeatcontrol mới](../results/trial/exp1_tls/public_bbr_20261026/README.md):
CUBIC/BBRnamespace cốđịnh đều migrateOK/0RST/retrans, deltaTh<=0.021%; KSfail
156/171 và125/163, repeatcontrol152/171 và125/164. Dmedianprimary .254/.140,
repeat .274/.168: nền khácbiệt đángkể, chưa quy riêng migration. BBRđổiIPIburst
nhưng Th49.73→47.49Mbps; giữtrial. Mộtredirect/phươngán/timeorderconfound không
đủ kếtluận BBRtốt hơn hoặc lỗibindcũ doCCbackend. Không mởfullchỉvìpminlớnhơn.
Lần sau đo nhiềurepeatcontrols/capturepoint trước tuning, giữprimary/khônglọcwindow.

## Pi4 reference calibration: CPUusage100% không có nghĩa một worker — 2026-10-27

[Trial đãbácbỏ](../results/trial/exp4/pi4_indirect_calibration_20261026/README.md):
đãkiểm p7zip16.02 vàdict24chung nhưng đọc thiếu actualworkerheader. Reference
1500 taskset1core/4worker,1800 là1worker; aggregateMIPSkhớpkhôngkhôi phục
comparisonhợp lệ. Nguồn1GB/armhf khácpaper4GB vàx86host, componentcompress/
decompresscũnglệch. Đây là nguyênnhân từchối mapping quota0.46/0.50→PiGHz,
khôngphải lỗivận hành/khônggọi 4lượtmạng làbằngchứng frequency.

Đãthêmrawheaderguard cho cảcalibrator/networkrunner,82testspass cóactualrawreject
vàfixturematchingaccept. Lần sau kiểm **version, workers, affinity, bitness,
dict, ratingwall/RU, clockactual, nhiệt/OS** trước benchmark tốnthờigian. Không
fitquota từlatency/CPU/RAMhình. Giữmọi log vàđánh dấuđủrawkhôngđồngnghĩađủfidelity.

## Packetization và shaper — 2026-10-27

- Tắt offload không đồng nghĩa pacing từng frame: GSO1 là canthiệpriêng, đã xóa burst
  ởhaiđiểmcapture nhưngKSvẫnfail. Đo nguồn/arrival để không mặcđịnh netem tạo mọi burst.
- Hai shaper cùngnominalrate cóthể tạoqueue vì actualcapacity/header/timer khác;
  TBFoneframe đềuIPI nhưng RTTxấu. Không chọn kỹthuậtchỉbằnghistogramđẹp.
- HostmeanCPU che lấp CPUwindow20s; mộtvàirunbackgroundcao khôngcóPIDprofile nên
  không kếtluậncause. Ghi cảconfound/giữraw, thêmprocessCPU1Hzkhôngargs cho lượt mới.
- FeederMQTTđãdeadline; đọc lạiimplementation trước đềxuấtdeadline nhưcải tiếnmới.
  Nagle/segmentpacketization là giảthuyếtmới đang kiểm, không gọi đãxácnhậnKS.
- Chỉhash dữliệu/source bấtbiến, khônghashREADME sống vào rawmanifest rồi cập nhật
  README làmchecksumlệch. PCAPrawkhôngchỉnh, manifest tách docs/summary.

[Chi tiết/số liệu và giới hạn](../results/trial/exp1_tls/single_segment_return_20261027/README.md).

## MQTT và audit KS — 2026-10-27

| Cách đã thử | Kết quả và nguyên nhân/giới hạn | Tránh lặp lại |
|---|---|---|
| NODELAY ở publisher | Bỏ coalescing, RTT echo giảm; KS không tốt hơn baseline ở3rep | Đo ACK path, trigger timing và denominators; không suy packet đều là KS đạt |
| Pre/post500 thay cross-run | Một cửa sổ có p cao, nhưng fixed-pre/all-post vẫn trượt; control cũng biến thiên | Báo toàn bộ cửa sổ/placebo/gap, không chọn reference sau khi thấy p |
| Hiểu500 là tổng/packet/mỗi mẫu | Đổi N chưa cứu SSH/H2 VM; một số prewindow thiếu dữ liệu | Phải có N+1 packet; N/A không là pass, không padding/ghép flow |
| Exact/asymp và float/integer | Rất ít hoặc không đổi verdict; không phải nguyên nhân phần lớn KS gap | Kiểm D độc lập và dùng integer ticks; không đổ lỗi thư viện thiếu bằng chứng |
| Gộp chiều theo record order | Có IPI âm nhỏ; sorting giữ packet/ties sửa thứ tự nhưng primary không đổi | Kiểm monotonic trước binary search; thiết kế time-aligned sai điều kiện phải ghi N/A |
| Block permutation/null AR1 | P nhạy phụ thuộc và ties; block cũng có giả định/power tradeoff | Không chọn block/method theo p; mô phỏng cơ chế không chứng minh PCAP có đúng rho |

[Số đo, theory và provenance](analysis/ks-sampling-audit-20261027.md);
[cải tiến pipeline tiếp theo](analysis/pipeline-improvements-20261027.md).

## Scheduling MQTT và headroom H2 — 2026-10-27

- Hai thread → một loop giảm publish→socketwrite median~240–311us xuống78–98us,
  nhưng polltrước publish làm deadline lateness tăng. Primary0/3→1/3, repeat0/3→1/3:
  giảm một độ trễ nội bộ chưa đủ chứng minh IPI/KS ổn. QoS0done là kernelacceptance,
  không brokerACK/wiretime. Tiếp thử pollafter vàtimerslack1ns ởcohort riêng.
- H2headroom đủ36run: rateđầu ra0/5/10% so nguồn52 cốđịnh. Cùng52/52 tạo
  pathp50~161–168ms;5/10% trở về150ms nhưng mọiarm0/3primaryKS. Thành công
  xử queue dư; thất bại sửaKS vì phân phối còn biến thiên cảrepeatcontrols.
  Không suy RTTmedian/Th đạt thìKSphảiđạt, không chọnheadroom chỉ từpmin.
  [Bảng từngrun và D/p](../results/trial/exp1_tls/headroom_control_20261027/README.md).

## Audit nối tiếp — 2026-10-27 13:30

- [MQTTdeadline](../results/trial/exp1_tls/mqtt_poll_after_slack_20261027/README.md):
  deadline lateness giảm nhưng KS chưa ổn; scheduleruserspace không đủ giải thích
  IPIattacker. Đừng tối ưu tiếp chỉ theo lateness; ghép packets/source/socket để
  tách noise từng tầng, giữ repeatcontrols và mọi cửa sổ.
- [Entityrepair](../results/trial/exp3/entity_repair_20261027/README.md): registry
  so surface bỏ sót PHONE cùng digits khác dấu; audit chuẩn hóa phát hiện8–44
  collisiongroups/run. Thành công tăngdiversity/EMAILconsistency, thất bại điều
  kiện uniquePHONE đã hứa. Phải dùng canonicalkey nhất quán ở lookup/candidate/
  reserve và regression có2format+2entities; không chỉ đếm stringunique.
- [Quietscreen](../results/trial/exp2/quiet_console_20261027/README.md): đạt gate
  nội bộ nhưng chưa đủ full. Bước~1s không chứng minh probe1s (code sleep50ms);
  ARP chỉ là ứng viên, cần trace. Không đổi cơ chế vì đoán unit/timer sai.

- [Quietfull3cặp mới](../results/trial/exp2/quiet_console_resumed_20261027/README.md):
  tất cảgiữ chức năng, readinessgiảm24.75% nhưng QEMURSS+10.55%; giữtrial vì
  tradeoff, không gọi thời gian tốt hơn là mọi cost tốt hơn. Payload vẫn blocking.
  Cần smaps/guestmemory trước quy nguyên nhân RAM hoặc sửa initramfs; không hạ
  VMmemory/disable services để khớp biểu đồ.

- [H2nano audit](../results/trial/exp1_tls/timestamp_ns_20261027/README.md):9run,
  cùngrecords đổi resolution làm354/2052verdictflip, nhưng cảns/us đều0/3primaryKS.
  Micro thường che khác biệt nhỏ; không đổiresolution/round dữ liệu để đạtp.
  Paper chưa nêu precision/sampling, không quy tác giả sai; repeatcontrols cũngfail.
- Exp4wirepreflight:199send/149captured/drop0; immediatecapture→198/198 vàoffline
  Snort396received/analyzed/drop0. `-U`flushfile không đảm bảo mọipacket đã được
  đưa khỏi kernelcapturebuffer lúcSIGINT. Chỉ sửa fixturepreflight; không đổi
  capturemode cohort khác giữa chừng. Tracebuffered giữ để tái hiện, không coi
  drop0 là đủ chứngminhPCAPcomplete. Nguồn [tcpdump manual](https://raw.githubusercontent.com/the-tcpdump-group/tcpdump/master/tcpdump.1.in).

## Kết phiên 2026-10-27: giới hạn bằng chứng

- [Exp4 loadcurve](../results/trial/exp4/loadcurve_deadline_20261027/README.md): deadline
  đạt rate sát hơn nhưng CPU không giảm đồng đều; phải so achievedload và cost từng
  role, không coi timer chính xác là tiết kiệm tài nguyên.30run/DAQ0drop không là
  xác nhận toàn Pi hoặc lợi ích causal riêngcache khi không có baseline tương ứng.
- [MQTT mapping](../results/trial/exp1_tls/mqtt_interval_decomposition_20261027/README.md):
  8700fullwrites không bảo đảm8700frame cùng độ dài.45run bịguard loại, không gán
  jitter từngtầng từ ánhxạordinal sai. Witness thấy coalescingstartup trướcwindow;
  muốn tiếp cần byte-offsetmapping cócoverage, không hạguard để chọnp.
- [CanonicalPHONE](../results/trial/exp3/entity_normalized_repair_20261027/README.md):
  sửauniqueness thật, macro gầnv1.900ID ngoài promptpilot không là freshvalidation
  khi rule sửa được thiết kế sau auditfull1000. Offlinequality không tự bảo vệ
  đường publish/ISOonline; artifactgate mới chỉđềxuất, chưa nhận đã triển khai.
- [Proposals](analysis/pipeline-safety-references-20261027.md): race/managementreachability
  là nguy cơ qua đọcsource, chưa tái hiện/exploit. Phải có threatmodel vàfaulttest;
  không so startupCPU/RAM khác phần cứng hay gọi bad-outputfixtures là AgentDojoASR.

## TCP byte stream và giới hạn attribution — 2026-10-27 tối

- [MQTT byte-offset](../results/trial/exp1_tls/mqtt_byte_offsets_20261027/README.md):
  ordinal mapping0/45 do split/coalesce; byte-range mapping45/45 hợp lệ cho20s.
  Ghép cả CONNECT/PING, kiểm SYN/seq prefix và socketwrite completion; không ghép
  packet thứi với message thứi khi framecount khác. Không lọc split/coalesce.
- Completion ở tap là khi thấy byte cuối trong frame, không brokerACK/consume.
  Thời gian syscall có clock khác epoch; chỉ so intervals, giữ drift/quantization
  limitations. Captureprefix đủ20s không có nghĩa full58s hoặc zero data loss.
- Publish-call và repeat-control cũng có KS fail. Giảm delay trung vị hoặc một
  thành phần jitter chưa chứng minh toàn phân phối cùng null. Cần freshcontrols
  và định nghĩa sample khóa trước, không đổi công thức/threshold để chọn p đẹp.

## Fresh KS và giới hạn ứng dụng — 2026-10-27 tối

- [40872test mới](analysis/ks-fresh-confirmation-20261027.md) khớp D độc lập;
  requestedexact có30fallback, phải ghi actualmethod. Exact/asymp không đổi
  verdict; không coi warning là nguyên nhân mọi KS fail khi dữ liệu không hỗ trợ.
- Nearestpre/post6/6 nhưng fixedpre-allpost/indexed0/6: đổi hai mẫu, khoảng thời
  gian và số test có thể đổi kết luận. Không chọn cách vì p đẹp, không coi một
  window ngắn đạt là toànflow stealth. Control-repeat trượt cũng phải giữ.
- ACFlag1 thực âm−.482..−.168, khác mô phỏngAR1dương. Blockperm không cứu ổnđịnh;
  không chọnblock theo p hoặc đồng nhất mô phỏng với PCAP thật.
- [Requestcap](../results/trial/exp1_tls/h2_request_cap_20261027/README.md): tăng
  throughput có thể chạm requestbudget củaserver. Nginx1.18 dùng directiveHTTP2
  riêng; đọcversion thật. Capcao cho>1000request/RST0/2control, chưa fullredirect
  và chưa chứng minh mọiRST do cùng nguyên nhân. Clientexit0/failed0 chưa đủ
  passnoRST hoặc mọi startedrequest hoàn tất. Không loạiRSTcuốiflow để promote.

## Phân tích nguyên nhân KS và harness pipeline — 2026-10-30

| Cách đã thử | Kết quả / nguyên nhân | Tránh lặp lại |
|---|---|---|
| Tối ưu pacing/queue/scheduler để cứu KS (GSO1, FQ, BBR, headroom, NODELAY, single loop) | Không cách nào đạt: tiêu chí mọi cửa sổ có P(đạt)≈0 khi K lớn, và nền control-vs-control trượt 30% | Tính P(đạt) dưới null theo K **trước** khi tối ưu; so với control-vs-control trước khi quy cho redirect |
| Pace IPI thành hằng số để giảm biến thiên | Làm KS nhạy jitter µs của host; D theo tỉ lệ IPI ở mode, không theo tốc độ | Báo phân phối quanh mode và jitter đường đi; đừng mặc định IPI đều hơn thì KS dễ đạt |
| Chuẩn hóa IPI theo mean block | Trượt 87–96% do ties µs bị dịch | Không chia scale trên dữ liệu số nguyên nhiều ties |
| Harness P3 trong netns | `pkill -f <tên script>` khớp chính shell gọi và giết nó (exit 144); `sh -c` trong ngoặc kép nuốt `$4` của awk; nft cũ cần mỗi rule một dòng | Không pkill theo pattern có trong lệnh hiện tại; parse output bằng Python; viết nft nhiều dòng |
| Harness P1 | 500 text/plain từ race làm client parse JSON crash; set chia sẻ đổi kích thước khi duyệt | Coi 500 không-JSON là kết quả đo; copy dưới lock |
| QEMU `-daemonize` trong container | Thành zombie dưới PID 1; `pgrep` đếm cả zombie, ca kill QEMU kill nhầm (run0) | Lọc trạng thái Z khi đếm; giữ run lỗi riêng |
| Snapshot `stop` rồi `migrate` | Runstate paused đi theo stream, clone restore kẹt paused 0/3 | Live-migrate không stop; kiểm `query-status` trên đích |
| CC BERT trên CPU | ~20 phút/arm/200 tài liệu; chặn lượt đo mạng phải chạy một mình | CC đầy đủ để GPU; local chỉ cặp nhỏ khóa trước |
| `until pgrep -f <pattern>` chờ tiến trình | Pattern khớp chính shell chờ nên vòng lặp không bao giờ dừng | Neo pattern bằng đường dẫn interpreter `^/…/python scripts/…` |
| Đồng hồ guest sau restore | Lùi bằng tuổi snapshot; `hwclock --get` mất ~1 s nên service sửa giờ chậm | Đọc RTC qua sysfs; manager chỉ báo ready khi lệch < 1 s |
| Kaggle watcher | Kernel COMPLETE nhưng pull lỗi ConnectTimeout, watcher thoát | Kiểm status rồi pull tay bằng helper; xác nhận 0 missing trước import |
| Builder gọi gate trong container | `rcd` không có trên sys.path khi chạy script lab | Truyền `-e PYTHONPATH=/work` cho mọi lệnh lab dùng gate |
| Exp2 async + LLM: manager báo "QEMU exited during readiness" 3/3 | **Đã xác nhận** (lượt debug, PID clone là zombie): phiên còn ~3.75 s sau alert, LLM+coldboot ~7 s; teardown `exp2.py` `pkill -f qemu-system` giết clone đang boot | Đọc lỗi fail-fast cùng thời điểm client kết thúc; lỗi giờ kèm PID/trạng thái; so readiness với thời lượng phiên còn lại trước khi kết luận lỗi manager |
| Ngưỡng monitor hiệu chỉnh từ cohort cũ dùng cho phiên mới | **Đã xác nhận:** false alarm 2/3 (offline LOO 1/12); phân bố null của r trôi theo phiên | Hiệu chỉnh trong cùng phiên/cùng flow; không mang ngưỡng qua phiên |
| `df.flags` trên DataFrame pandas | Trùng thuộc tính `DataFrame.flags` (không phải cột) → TypeError | Luôn `df["flags"]` |
| Parse `ip -o link` để lấy MAC | Dòng có thêm `permaddr` khi MAC đã đổi → lệch vị trí trường | Giữ raw output; parse theo nhãn, không theo vị trí |
| Retry phía client với manager không idempotent | Retry tái dùng tên/port của boot đang chạy, phá overlay | Chỉ bật retry cùng op_id + admission full |

