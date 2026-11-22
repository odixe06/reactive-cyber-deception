# Lựa chọn của bản rebuild và chỗ lệch so với bài

Mỗi dòng: chỗ bài bỏ ngỏ hoặc không làm được → lựa chọn → lý do. Cập nhật khi quyết định thay đổi.

## Mạng / redirection

RuntimeExp1chuẩn2026-11-06: userchốtRyuCLI`--default-log-level30`(WARNING)
chungbaseline/full/3ablation/control sauINFOloggingtrial vàvalidation14run.
SourceauthorTCPgiữSHA;khácdefaultINFOrepo,bàikhôngnêuverbosity. Khôngthêm
modulephươngpháp/khôngnhậncônglogfixchoT*/H/L. [Bằngchứng](analysis/exp1-timeout-diagnosis-20261106.md).

| # | Bài | Rebuild | Lý do |
|---|---|---|---|
| N1 | "OpenFlow rule áp seq offset" | Dịch seq/ack/TSval/SACK/window **trong controller** (packet-in/out) | OF1.3/OVS không có set_field cho tcp_seq/ack; code tác giả cũng làm vậy |
| N2 | Code tác giả dựng lại gói bằng scapy, bỏ TCP options | Giữ options, dịch TSval/TSecr và SACK, rescale window | Tránh PAWS drop / lệch window (bài khẳng định "no window-size mismatches") |
| N3 | Code tác giả luôn phát lại gói data cuối | Phát lại **byte request chưa được trả lời**; handover chỉ khi client đã ACK hết data của server (quiescent, timeout 2 s) | Tránh honey trả lời trùng hoặc client chờ data mà honey không có |
| N4 | Listing 1: `track by_dst, count 100` | `track by_src, count 100, seconds 60` | Ca "2 Attackers, cả hai ở gói 100" cần đếm theo nguồn; code tác giả cũng dùng by_src |
| N5 | KVM qua libvirt `createXML` | QEMU-KVM gọi trực tiếp (`-enable-kvm`), overlay qcow2 từ image vàng | libvirtd trong container trên WSL2/cgroup v2 kém ổn định; vẫn là KVM |
| N6 | RAM/CPU "tại SDN Controller" (không rõ phạm vi) | Ghi cả process `ryu-manager` (RSS, CPU%) và cgroup container controller | Bài không nói; 660 MB gợi ý đo toàn máy/VM |
| N7 | Hai Raspberry Pi 4 thật | Baseline PC khóa quota Ryu 0,13 core Intel và RAM 4 GiB. Lab và IDS dùng budget riêng. | Thiếu thiết bị. Quota theo tham chiếu Geekbench, tải theo pilot. [Phần cứng](paper/pi4-hardware-profile.md) |
| N8 | Mininet trực tiếp trên host | Mininet + OVS trong container `lab` privileged | User yêu cầu dựng mọi module bằng Docker |
| N9 | "Nhiều kết nối ICMP song song" làm bão hòa (không nêu cường độ) | 30 host `ping -f -l 25` (vòng kín) → RTT attacker ~300 ms, CPU Ryu ~100 % 1 core | Hiệu chỉnh 2026-10-21: `ping -i` (≤40 host) chỉ +9 ms; tải mở `hping3` ở/qua ngưỡng (~8–10k packet-in/s) cho kết quả hai trạng thái hoặc làm OVS mất kết nối controller. Vòng kín giữ hàng đợi cố định → nằm trong dải 200–500 ms của bài |
| N10 | Analyzer phân loại CIA (không nói cách) | Theo **message** của rule (`MIGRATE`→C, tiền tố `RCD-C/I/A`) | `ryu.lib.snortlib` giải mã struct Alertpkt sai endian/padding → `sig_id` không dùng được |
| N11 | Snort trên traffic mirror | Snort `--daq afpacket` | DAQ pcap (TPACKET_V3) gom gói theo block → alert trễ ~0.8 s (gói 105 thay vì 100) |
| N12 | Case "1 Attacker – 2 Attacks": attack ở gói 100 và 200 | Alert thứ 2 → **restore** về victim (`exp1_seq.yaml`); case one/two: bỏ qua alert lặp (`exp1.yaml`) | Code Mininet của tác giả đảo chiều ở alert thứ 2; §4.2.1 "controller can revert the connection if the IDS reissues an alert" |
| N13 | §4.2.3 thông lượng ~9.9 / 51 / 1.2 Mbit/s (không nói cách đạt) | Giới hạn link attacker bằng `tbf` 10 / 52 / 10 Mbit/s; MQTT feed 150 msg/s × 1000 B; SSH: upload qua stunnel; HTTP/2: `h2load` tải lặp trên 1 kết nối | Workload phải có gói PSH/ACK client→server để rule "gói thứ 100" kích hoạt |
| N14 | "pre/post" và KS "mỗi 500 inter-packet interval" không nói lấy mẫu nào | **pre = lần đối chứng** (alert chỉ ghi, không redirect), post = lần redirect, cùng cửa sổ [r, r+20 s] tính từ gói đầu của flow; RTT = trung vị TS-echo; KS: cửa sổ 500 IPI thứ i của hai lần | So trước/sau trong một lần chạy trượt cả khi không redirect (ssh +210 % Th vì cửa sổ trước còn slow-start; h2/mqtt ±32 ms) và trung bình RTT bị ACK trễ kéo ±30 ms (2026-10-23, findings) |
| N15 | Số gói mỗi lần chạy không nêu trong chữ | Theo trục x của hình: Exp1 250 (Fig. 4), Exp2 125 (Fig. 5), Exp4 120 (Fig. 8) | Hình là nguồn duy nhất của bài cho thông số này |
| N16 | Bước 3–4 §3.2 không nói lúc nào bắt tay với honey | Bắt tay với honey **ngay lúc alert** (`PreHandshake`), dùng lại lúc cắt; `RCD_HANDSHAKE_AT_ALERT=0` = bắt tay lúc cắt để so | Code tác giả gửi SYN lúc alert; bắt tay lúc cắt cộng ~4 ms vào gói 101 (lệch tiêu chí ≤ 3 ms) |
| N17 | Phiên ứng dụng mã hóa tiếp tục trên honey (§4.2.3) nhưng không mô tả cơ chế | **Live migration VM** (QEMU/KVM): dịch vụ trong VM Debian 12 (1 vCPU, 1 GiB) trên cổng victim; QEMU đích `-incoming` trên cổng honey, cùng MAC/đĩa; controller giữ gói client trong lúc migrate (~0.25 s) rồi trỏ flow sang honey, không dịch seq | Honey là instance khác thì không có khóa phiên. CRIU (dùng 2026-10-21/22) khôi phục socket nhưng không mang trạng thái TCP động (ACK từng gói, h2 −27 % throughput); VM mang nguyên kernel khách (user chốt 2026-10-23) |
| N18 | Số lần chạy không nêu | 100 lần / cấu hình, chạy xen kẽ (`rcd.netexp.campaign`), báo trung bình ± SD và tỉ lệ đạt | User 2026-10-21/22 |
| N19 | Guest image/boot chain Exp2 không công bố, Exp2 không LLM | **Chính từ 2026-10-25:** Debian golden mask `rcd-honeydata.service`, sửa offline qua raw rồi repack qcow2; vẫn cold boot KVM/CoW, 2048 MiB/1 vCPU, probe hai port, blocking | Dịch vụ rebuild chờ ISO 2.040 s. Cả phương án giảm KPI#2 33.8% qua 3 cặp full; base image tăng ~351 MiB→1.1 GiB. Có control repack riêng, không quy hết tác dụng cho mask; [trial](../results/trial/exp2/no_honeydata_wait_20261025/README.md), [kết quả](results.md). Không gộp WSL |
| N20 | §4.2.3 chỉ nói rewrite L3/L4, không mô tả chuyển trạng thái mã hóa | **Trial:** TCP relay `socat` cố định + private TCP/OVS switch `s2`; CRIU chuyển backend dịch vụ/khóa/TLS, socket TCP public giữ nguyên; controller không giữ gói public | Tách kernel TCP mà attacker nhìn thấy khỏi fingerprint TCP_REPAIR. Đây là kiến trúc proxy thêm ngoài bài; TLS không giải mã tại relay. [Trial và kiểm honey thực sự nhận traffic](../results/trial/exp1_tls/tcp_proxy_20261025/README.md) |
| N21 | Table 2 không công bố HTTP/2 concurrency/object size/shaper | **Trial:** `h2load -c 1 -m 4`, response 256 KiB, TBF return path giữ netem 150 ms; tách khỏi proxy `m=1` | `m=1` có giới hạn response/RTT ~14 Mbit/s, TBF attacker cũ không shape trực tiếp download. [Trial](../results/trial/exp1_tls/duplex_multiplex_20261025/README.md); giữ nguyên phép đo KS/throughput |
| N22 | Rule forwarding cụ thể và cấu hình host không công bố | **Trial riêng:** OVS public flow + IDS mirror trên frontend cố định; thêm nhánh 16 stream, fq pacing hoặc CPU affinity; MQTT dùng binary copy cùng phiên bản dưới profile container tương thích CRIU | Tách bottleneck packet-in, BDP, burst, scheduler và AppArmor. Mỗi nhánh giữ matched/repeat control; không đổi ngưỡng/KS. [Tổng hợp và giới hạn](../results/trial/exp1_tls/comparison_20261026/README.md); chưa promote TLS |
| N23 | §4.2.3 mô tả seq offset L3/L4, không mô tả chuyển trạng thái ứng dụng/khóa | **B1 (`exp1_spe`):** Snort MIGRATE gói 100 → controller giữ gói → CRIU dump/restore cây dịch vụ trong netns qua đường `migrate` của engine rebuild; không dùng author TCP core, thay VM N17 | Redirect literal làm gãy tầng ứng dụng nên không đo được hậu handover; user chốt B1 2026-11-06. Chung tài nguyên `experiments/exp1/compose.common.yaml`, WARNING30 |

A2026-11-13, **N24**: bài không công bố selective migration cho attacker/legit
cùng dịch vụ. Trial tách hai tree/private service IP trước alert; relay opaque
chọn theo IP, A chuyển attacker/noA chuyển cả hai. Bốn SSH-in-TLS clients dùng
OpenSSL source-port cố định và endpoint namespace/PID trong response để đo.
Giữ ngân sách baseline/Exp1, báo overhead; chưa chứng minh H2/MQTT/account
identity. [Protocol/phạm vi](analysis/exp1-spe-a-isolation-20261113.md).

Các trial tiếp26/10: [KS definition/precision audit](../results/trial/exp1_tls/ks_definition_audit_20261026/README.md),
[netem serialization](../results/trial/exp1_tls/netem_serialization_20261026/README.md),
[FQ một bottleneck](../results/trial/exp1_tls/fq_source_only_20261026/README.md),
[CAKE tại nguồn](../results/trial/exp1_tls/cake_source_only_20261026/README.md).
Mỗi README ghi chính xác qdisc/rate/queue/GSO/AQM, topology và cơ chế; không có
các kỹ thuật này trong benchmark công bố. Công thức KS không đổi; decoder sửa
tick timestamp gốc để tránh mất độ chính xác epoch-float. Chọn mẫu/aggregate vẫn
là quy ước N14 chưa được tác giả xác nhận, xem [đối chiếu PDF](paper/measurement-clarifications.md).

Exp2 [async + image tối ưu](../results/trial/exp2/async_no_honeydata_20261026/README.md)
là trial riêng: victim tiếp tục phục vụ khi cold clone boot, handover sau readiness,
175packet để đủ hậu boot; không mặc định thay official blocking/125packet.
Exp4 [calibration native](../results/trial/exp4/native_calibration_20261026/README.md)
thử CFS3334/1000 thay10000/3000 và nhánh thêm ICMPpreload40, đo scope từng cgroup;
không chứng minh Pi thật hay thêm padding CPU/RAM.

## Honeydata (Exp3)

Tái sử dụng official2026-11-17: chọn baseline/fullP5/without_format từ cohort đã sinh/chấm, không tạo campaign fresh;
ladder khác ghi đúng phạm vi, pilot100 không thay1000. Raw giữ tại nguồn, official views dùng hardlink+SHA.
Đây là lựa chọn retrospective theo user, có regression EMAIL được giữ nguyên; [protocol/report](../experiments/exp3/README.md).

| # | Bài | Rebuild | Lý do |
|---|---|---|---|
| H1 | Llama3 8B, GPT-3.5 Turbo 0613, Gemini 1.5 Pro | Llama-3-8B-Instruct (`NousResearch/Meta-Llama-3-8B-Instruct`, file trùng bản Meta) tự host Kaggle vLLM fp16; `openai/gpt-oss-20b` tự host Kaggle llama.cpp (GGUF MXFP4 gốc, `reasoning_effort=low`); `gemini-3.5-flash-lite` qua API | GPT-3.5 0613 và Gemini 1.5 Pro đã ngừng; không có key OpenAI; dòng Gemini Pro free trả 429; chỉ dùng model của bài (user 2026-10-21) |
| H2 | 1000 tài liệu kiểu doanh nghiệp, mô phỏng theo [38] | Thân = văn bản Mendeley [38] (sửa mojibake); header/footer doanh nghiệp (tên nhân viên, ID, dự án, địa chỉ) sinh bằng Faker; seed cố định | Bài không công bố corpus |
| H3 | "Section" | Khối không rỗng ngăn bởi dòng trống | Định nghĩa khách quan, tái lập được |
| H4 | P = dấu câu | Số ký tự thuộc `string.punctuation` | — |
| H5 | L = độ dài dòng trung bình | Ký tự / dòng không rỗng | Bài cho phép ký tự hoặc từ |
| H6 | CC: câu i ↔ câu i, embedding BERT [43] | **Chính:** `bert-base-uncased` mean pooling, tách câu trên toàn văn (bỏ xuống dòng), căn i↔i, n = min(n_o, n_f) (`CC_bert_text_idx`). Báo thêm 7 biến thể: {BERT, MiniLM} × {tách theo dòng, toàn văn} × {i↔i, câu khớp nhất} | Bài không nêu model/cách tách/căn. Ma trận 2026-10-21: biến thể chính cho Faker 0.878, Gemini 0.856 (bài 0.86–0.89); MiniLM theo dòng chỉ 0.36–0.60 vì LLM đổi bố cục dòng làm trượt căn câu |
| H7 | SS = 1 − JSD(P_o, P_f) | **Chính:** JSD divergence cơ số 2 trên tần suất từ (lowercase `\w+`) **từng tài liệu** (`SS_doc`, đúng chữ "the original and false document"); báo thêm mức **corpus** (`SS_corpus`) và biến thể distance | Tài liệu ngắn, nhiều PII → `SS_doc` ≈ 0.61–0.64 kể cả Faker; `SS_corpus` Faker 0.90 (gần bài 0.90–0.93) nhưng LLM chỉ 0.68 — LLM lặp giá trị giả khuôn mẫu (John Smith, 4111…, 555-…) |
| H8 | Input LLM = "sanitized sample" | PII thay bằng placeholder có kiểu `[[NAME_1]]`, cùng giá trị → cùng placeholder | Theo §3.3; không gửi PII thật ra API |
| H9 | Prompt / tham số sinh không công bố | temperature 0.7, top_p 0.95, prompt trong `rcd/honeydata/prompts.py` | — |
| H11 | Corpus 1000 tài liệu doanh nghiệp theo [38] | **v2**: v1 + đoạn văn 10-K thật từ EDGAR-CORPUS (không PII) tới khi PII ≈ 8.5 % số từ; v1 giữ làm tham chiếu | v1 có 43 % số từ là PII → SS tối đa ~0.64 kể cả Faker; SS 0.90–0.93 của bài ngụ ý 7–10 % (user chốt 2026-10-21) |
| H10 | — | Thêm metric phụ (không có trong bài): tỉ lệ rò PII gốc, tỉ lệ placeholder sót | Bộ ba FC/CC/SS cho điểm tối đa khi chép nguyên bản gốc; cần kiểm tra honeydata có thật sự thay dữ liệu nhạy cảm |
| H12 | Bài không công bố cleaner/hậu xử lý | **Trial:** cleaner lặp bỏ wrapper, nhánh khác thêm fallback Faker cho placeholder có trong mapping | Cùng output gốc, cùng corpus/metric; đã chấm 2 × 1000 trên Llama/gpt-oss, chưa chọn chính vì CC không cải thiện. [Wrappers](../results/trial/exp3/wrappers_20261025/README.md), [residue](../results/trial/exp3/residue_20261025/README.md) |
| H13 | Reference-based generation không quy định output protocol | **Trial:** model trả JSON giá trị giả, phần mềm render template; prompt thêm kiểu/độ dài/số dòng, không PII | Giảm việc model chép/viết lại toàn tài liệu. Phải ghi là LLM + renderer; kiểm đủ key/khác giá trị/no leakage, báo coverage/error. [Pilot](../results/trial/exp3/fields_json_20261025/README.md) |
| H14 | Parser/fallback/phong cách giá trị không công bố | **Đã chọn cohort cải tiến riêng:** lấy JSON object, chuẩn hóa key, typed Faker fallback, renderer và bỏ kết câu giả thêm khi trường gốc không có; giữ nguyên metric. Báo tỉ lệ trường model/fallback, lỗi nguồn, control Faker cùng định dạng và 900 ID ngoài pilot | CC index nhạy việc dấu chấm trong tên/công ty làm lệch căn câu; đây là phần mềm xử lý ngoài bài, không quy mọi tăng điểm cho LLM. [Thiết kế full](../results/trial/exp3/fields_full_20261026/README.md) |

## Bổ sung trial 2026-10-26, không thay baseline

- ICMP proactiveOVS+IDS và fixednominalinterval5ms: [cơ chế/phạmvi/cost](../results/trial/exp4/icmp_offload_20261026/README.md).
- BBR+FQ trên permanentrelay/privateCRIU: [thấtbại restore và giới hạn](../results/trial/exp1_tls/bbr_fq_20261026/README.md).
- QEMU -kernel/-initrd/-append từkernelimagecũ: [coldboot/footprint](../results/trial/exp2/direct_kernel_20261026/README.md).
- Qwen thêm ngoài paper, faithful/hybrid đủ2×1000 đãchấm, chọncohort hybrid: [trial](../results/trial/exp3/qwen3_full_20261026/README.md).
- Schema-constraineddecoding và fielddiversity là kỹ thuật/đánhgiá bổ sung, khôngmetricpaper: [pilot](../results/trial/exp3/constrained_json_20261026/README.md), [audit](../results/trial/exp3/field_validity_audit_20261026/README.md).
- ReactiveICMPcache đã apply/chạy ba nhánh×3run, chưa chọn vì lab/hostcost: [cơ chế/kết quả](../results/trial/exp4/reactive_icmp_cache_20261026/README.md).

- ACKsplitting trong lúc chờ clone: ACK thật chuyển về victim, payload giữ đến
  handover; noLLM/coldboot/blocking giữ nguyên. Chọn ba treatment riêng,
  [cơ chế/giới hạn](../results/trial/exp2/ack_during_clone_20261026/README.md).
  Runner/campaign modeblocking_ack là nhánh cải tiến chính, modeblocking giữ
  bufferinggốc. Thêm retrans diagnostic trong analyzer, không thay metric paper.

- Profile/nguồn phát ICMP: ba nhánh mới giữcache/hardware, đổi ping→hping3
  open-loop5ms,payload56B; đo processCPU/cgroup, actualrate/collectorpcap.
  Là cải tiến công cụ tạo tải ngoài paper, không chỉ thuậttoán phòngthủ.
  Defaultpayload hping cũ0B giữ, trial inject56B; [cơ chế/giới hạn](../results/trial/exp4/icmp_process_profile_20261026/README.md).
- BBRendpoint cốđịnh: giữ CCvictim/honey, chỉ front/a1BBR; frontprivate cũng
  chịuCCnamespace. Nhằm tách backendrestore khỏi pacing, chưa quy lỗi bindcũ
  choBBR. [Trial và tiêu chí](../results/trial/exp1_tls/public_bbr_20261026/README.md).

- Pi4publicbenchmark CPUbudget (2026-10-27) **bịbácbỏ** vì actualworkers4vs1;
  4networkrun chỉ quan sátquotaIntel0.46/0.50, khôngPi1.5/1.8GHz. CPUaffinity,
  quotaCFS/4GiB/no-swap/IDSoutsidebudget là kỹthuậtngoàibài. Không chọn4hostcore
  hayquota0.30/.36làhiệuchuẩnPi. [Nguồn và guard](../results/trial/exp4/pi4_indirect_calibration_20261026/README.md).

- TLS packet pacing (2026-10-27): factorial frontend gso_max_segs1 và returnTBF
  burst1540B trên child netem150ms, giữ FQ52Mbit/s/relayCRIU/16stream.
  Hai điểm capture áp cùng mọiarm; đây là conditioning/thí nghiệm ngoài bài,
  không chuyển sang official hoặc thay primaryKS. [Cơ chế và khóa thiết kế](../results/trial/exp1_tls/single_segment_return_20261027/README.md).

- MQTT TCP_NODELAY ở publisher, socket/capture/PID instrumentation: kỹ thuật ngoài
  bài, default giữ nguyên; [cơ chế và kết quả](../results/trial/exp1_tls/mqtt_nodelay_20261027/README.md).
- Audit KS sampling/null/timestamp: diễn giải bổ sung cho phần bài không đặc tả,
  không thay primary/official; [từng biến thể và cơ chế](../results/trial/exp1_tls/ks_sampling_20261027/README.md).

## Bổ sung pipeline 27/10 (tách trial, không đổi baseline)

- MQTT một event loop, network polling trước/sau publish, PR_SET_TIMERSLACK1ns,
  buffered publish/socket probes: cơ chế và giới hạn tại
  [MQTT trial](../results/trial/exp1_tls/mqtt_poll_after_slack_20261027/README.md).
- H2 output headroom0/5/10% so FQsource52Mbit/GSO1, fixedworkload: loạiqueue dư
  nhưng không đạt KS; [headroom](../results/trial/exp1_tls/headroom_control_20261027/README.md).
- Exp2 directkernel + quiet boot console bundle, không sửa dịch vụ/rootfs/honeydata;
  screen trước full, [kỹ thuật](../results/trial/exp2/quiet_console_20261027/README.md).
- Exp3 minimal typed validators và seededFaker repair; PHONE/EMAIL entity registry
  chống va chạm, model/run state riêng. Đều hậu xử lý ngoài bài, không gọi LLMthuần;
  [typed](../results/trial/exp3/typed_repair_20261027/README.md),
  [entity](../results/trial/exp3/entity_repair_20261027/README.md).
- **Đã chạy, giữtrial:** absolute-deadline ICMP source/realDAQ instrumentation/loadcurve
  ([Exp4](../results/trial/exp4/loadcurve_deadline_20261027/README.md));
  native-ns capture và cùngpacketquantization
  ([H2measurement](../results/trial/exp1_tls/timestamp_ns_20261027/README.md)).
  Đủcohort/audit ởREADME liên kết; số đo chưa hỗ trợ chọnofficial mới.

- Exp3 canonicalPHONEregistry: bỏformat ởownerkey, giữextension, áp cùng lookup/
  candidate/reserve; sửacollision do surfacekeys, không thay chuỗi hợp lệ hoặc
  suy countrycode. [Cơ chế/thiết kế](../results/trial/exp3/entity_normalized_repair_20261027/README.md).
- Exp2 quiet full sau gián đoạn dùng cohort3cặp mới, không trộn control qua reboot;
  cùng kỹ thuật predecessor, [readiness/RAM tradeoff](../results/trial/exp2/quiet_console_resumed_20261027/README.md).

- MQTTinterval decomposition: ordinalmapping cóCONNECT/seq/len/coveragegates,
  tách Δscheduler/Δpublish→write/Δkernel/Δpath; khônggiảabsoluteclockanchor,
  khôngthayrawbulkprimary. [Thiết kế trước audit](../results/trial/exp1_tls/mqtt_interval_decomposition_20261027/README.md).

- Ba module an toàn/hiệu quả mới chỉ là **đề xuất, chưa thực nghiệm**: atomic admission/idempotency, manifest-aware artifact gate, management/egress containment. Căn cứ và kế hoạch đối chứng/fault injection ở [research](analysis/pipeline-safety-references-20261027.md); không gán nguy cơ đọc source thành exploit đã xác minh.

## Measurement/configuration trials tiếp phiên tối27/10

- [MQTT byte-offset](../results/trial/exp1_tls/mqtt_byte_offsets_20261027/README.md):
  ghép theo TCPbyte ranges gồmcontrolwrites; timestamp bytecuốiPUBLISH, diagnostic
  riêngrawIPI. Kiểmseq/coverage/partial; không thay pipeline hoặcmetricchính.
- [H2 calibration](../results/trial/exp1_tls/h2_loadcalibration_20261027/README.md):
  frontendFQ52→53.64 theo giả địnhframe/payloadoverhead. GiữACK/returnrate và
  các khâu; thêm freshsampling/ECDF/actualmethod/ACF/blockperm, không đổi primary.
- [Nginxcap](../results/trial/exp1_tls/h2_request_cap_20261027/README.md): envprocess
  RCD_H2_MAX_REQUESTS thêm directive choNginx1.18, default cũ.4control cơchế;
  chưa chọnofficial/fullhandover. ModuleP1/P2/P3 vẫn chỉ kếhoạch.

## Exp2 official 2026-11-16 (chi tiết đo: [findings](findings.md); quyết định: [decisions](decisions.md))

- **Adapter baseline** (code tác giả commit `e4e3eb16…` như công bố không chạy đủ trong lab): clone manager thay libvirt rỗng +
  `sleep(15)`; `esperar()` không tồn tại → no-op; ARP request của honey → client; ACK thuần đưa qua code tác giả trước PSH/ACK sau
  handover. Logic seq/ack của tác giả giữ nguyên. File: `experiments/exp2/baseline/author_kvm_baseline.py`.
- **Rule `PREPARE`** (ngoài bài, chỉ ở arm `prepare_70*`): cùng match với Listing 1, ngưỡng 70 gói, chỉ khởi động clone; cắt vẫn ở
  alert MIGRATE gói 100 của Listing 1. Ngưỡng suy từ boot clone ≈ 4,2 s và nhịp request ≈ 0,155 s (≈ 27 request) của workload này;
  mới thử 70 và 80. Chi phí clone boot thừa khi flow không tới gói 100: chưa đo.
- **Clone ở OVS port 2** (`RCD_CLONE_PORTS=2`) cho mọi arm vì code tác giả cố định honey ở port 2.
- **Tiêu chí thêm ngoài bài**: `no_server_retrans`, `no_client_retrans`, `header_unchanged`, `exactly_once`, `victim_unexposed`, bước
  TSval, pause, số request Victim phục vụ sau alert. Lý do: tiêu chí bài không phân biệt được tác dụng từng module.
- **Arm `direct_boot`** (mở rộng ngoài full): cùng image, QEMU boot kernel trực tiếp; khác cách boot của bài.
- **Guard tải housekeeping** (official): chờ CPU 0–1, 8–15 ≤ 10 % trước mỗi run; run trung bình > 10 % → loại cả khối lặp, chạy lại
  (tối đa 3 lần). Guard vận hành, không phải metric; lý do: tải nền làm lệch RTT median ([findings](findings.md)).
- **Capture**: tcpdump dừng 2 s sau khi client xong để giữ đủ đuôi flow (không đổi workload).
- **Profile phần cứng**: dùng lại profile khóa Exp1 cho mọi arm (bài không nêu cấp phát từng thành phần).
