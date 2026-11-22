# Rà soát độ trung thành với bài báo

Thiết kế baseline Exp1 không mã hóa mới 2026-11-05 ưu tiên bài khi xung đột:
[nguồn từng cấu hình và lớp bao source tác giả](analysis/exp1-baseline-reconstruction-20261105.md).
Chọn rule separate sau20/arm. Baseline plaintext280, full280, ablation840 và
baseline mã hóaB1/120 đã audit; số liệu và giới hạn ở [results](results.md).
Bảng dưới cập nhật các điểm có bằng chứng hiện hành; ghi chú WSL vẫn là lịch sử.

RuntimeExp1đãchốt2026-11-06: **⚙️RyuWARNING30** thaydefaultINFOcủarepo,
theouserchọnsaucontrolledloggingtrial+14runđủ6ca/probe. Cùngbaseline/full/
3ablation/control; TCPcoreauthornguyênSHA,khôngthayrule/load/hardware/metric.
Đâylàsettingngoàithôngsốbàicôngbố,khônggọilàdefaultinvocationnguyênrepo.
[Evidence/quyếtđịnh](analysis/exp1-timeout-diagnosis-20261106.md).

Phạm vi: bảng gốc ghi baseline và các việc sửa tại thời điểm rà soát. Từ
2026-10-25, user cho phép thử kỹ thuật ngoài bài; [quyết định hiện hành](decisions.md)
và [bản đồ trial](results-trial.md) phân biệt baseline, cải tiến và official.
Các nhãn “bỏ/dừng” lịch sử không cấm phương án được user cho phép sau đó.

Nguyên tắc (user, 2026-10-21): **chỉ build theo bài báo**. Thứ tự ưu tiên khi quyết định: (1) chữ trong bài, (2) hình/bảng trong bài, (3) code của tác giả [12] khi bài không nói, (4) lựa chọn của rebuild chỉ khi cả ba im lặng hoặc không chạy được trong môi trường này — và phải ghi lý do. Yêu cầu N hiện hành: Exp1 plaintext/mã hóa20lượt/ô; các yêu cầu lịch sử100lượt/ô đã được thay thế. Exp3 giữ2 lần sinh/model trong các cohort tương ứng.

Ký hiệu cột **Trạng thái**: ✅ giống bài · ⚙️ lệch bắt buộc (bài/code không chạy được hoặc không có tài nguyên) · 🔧 lệch do lựa chọn → **sửa về bài** · ➖ ngoài bài → **bỏ khỏi đánh giá** · ❓ bài mơ hồ, cần user chốt.

## Kiến trúc và redirection (§3, Fig. 1–3, Algorithm 1)

| Mục | Bài | Rebuild | Trạng thái → hành động |
|---|---|---|---|
| IDS Snort + Analyzer CIA + Post collector | §3.1; Fig. 3 ghi Snort + scikit-learn, không mô tả mô hình | Snort 2.9 + phân loại theo message rule + PCAP | ⚙️ bài không mô tả bộ phân loại sklearn → giữ |
| Ryu IRS: Decision / Clone generator / Redirection | §3.1 | `controller/rcd_controller/app.py` | ✅ |
| "OpenFlow rule áp sequence offset" | §3.2 bước 4, Alg. 1 dòng 19–20 | dịch seq/ack trong controller (packet-in/out) | ⚙️ OpenFlow/OVS không set được tcp_seq; code tác giả cũng làm trong controller |
| Thời điểm bắt tay với honey | bài: controller "đóng kết nối victim" khi alert rồi lập kết nối honey (bước 3–4); code tác giả gửi SYN tới honey **ngay khi alert** | SYN chỉ gửi khi gói client kế tiếp tới (cắt lúc quiescent) → +~4 ms trên gói 101 | 🔧 → ✅ **đã sửa** (2026-10-21): bắt tay ngay lúc alert (mặc định); chế độ cũ chạy 10 lượt `_hscut` để so |
| Honey trả lời "message cuối" của attacker | §3.2 bước 5 | phát lại byte request chưa được trả lời | ✅ cùng ý (message chưa được victim trả lời) |
| Giữ TCP options, dịch TSval/SACK, window | bài khẳng định không RST, không lệch window (§4.2.3) | giữ options + dịch | ✅ theo kết quả bài (code tác giả bỏ options) |
| Restore về victim khi IDS báo lại | §4.2.1, §5 | `exp1_seq.yaml` revert ở alert 2 | ✅ (code Mininet tác giả cũng revert) |
| Honey cùng IP/MAC victim | Fig. 3 | 10.0.0.1 / :01 | ✅ |
| Snort rule | Listing 1: `track by_dst, count 100, seconds 60`, `flags: PA` | Rule riêng attacker/SID, giữ `track by_dst, count 100, seconds 60`, `flags: PA` | ⚙️ chọn separate sau20/arm, đạt trigger100/200 cả hai flow; rule shared không đạt. [Nguồn](analysis/exp1-baseline-reconstruction-20261105.md) |
| Topo | Fig. 3: s1-eth1 victim, eth2 honey, eth4 IDS, eth5 controller, attacker 10.0.0.XXX | như Fig. 3; attacker 10.0.0.3; controller qua mạng Docker | ✅ (khác IP attacker không ảnh hưởng) |
| Trễ link attacker | không nói; code tác giả netem 150 ms | netem 150 ms | ✅ |

## Exp1 — Stealth redirection, không mã hóa (§4.2.1–4.2.2, Fig. 4)

| Mục | Bài | Rebuild | Trạng thái → hành động |
|---|---|---|---|
| Số gói mỗi lần | Fig. 4 trục x **0–250** | 250 | ✅ workload hiện hành |
| 3 ca × 2 môi trường | §4.2.2 | one / two / seq × nosat / sat | ✅ |
| Bão hòa | "nhiều kết nối ICMP song song" | 30 nguồn,2000ICMPrequest/s,56byte,absolute-deadline pacing | ⚙️ khóa theo controlqualification trước đọc redirectionoutcome; [quyết định](decisions.md) |
| RAM/CPU "tại SDN controller" | chữ: 660–760 MB / 11.6–12.6 %; **hình**: ~1000–1500 MB / 15–25 % (bài tự mâu thuẫn) | ghi process Ryu + cgroup + toàn máy | ⚙️ phạm vi đo không rõ → báo cả ba |
| Tiêu chí lệch latency ≤ 3 ms tại attack | §4.2.2 | chạy thử 4.75 ms (do thời điểm bắt tay); lượt 1 chính thức 1.1–2.8 ms | ✅ sau khi sửa bắt tay |
| Số lần chạy | không nêu | 20/cell, mỗi lượt là đơn vị phân tích | ⚙️ user2026-11-07; bài không nêu N |

## Exp1 — Giao thức mã hóa (§4.2.3, Table 2)

| Mục | Bài | Rebuild | Trạng thái → hành động |
|---|---|---|---|
| SSH-in-TLS (stunnel), HTTP/2 (nginx), MQTT; alert gói 100 | §4.2.3 | đúng các công cụ này | ✅ |
| RTT, throughput, retrans, KS mỗi 500 IPI | §4.2.3 | có, so với lần đối chứng | ⚙️ bài không nói mẫu pre/post và cặp KS → deviations N14 |
| Phiên ứng dụng tiếp tục trên honey | bài mô tả seq offset L3/L4, **không mô tả chuyển trạng thái ứng dụng/khóa** (honey là instance khác thì không có khóa phiên) | B1 (`exp1_spe`, 2026-11-06): redirect + CRIU trực tiếp trong netns qua đường `migrate` của engine rebuild; VM N17 chỉ còn là trial cũ | ⚙️ cơ chế ngoài bài, báo cáo ghi rõ; B1 không dùng author TCP core. CRIU làm segment H2 tụt 1448→524 ([findings](findings.md)) |
| Băng thông ~9.9 / 51 / 1.2 Mbit/s | Table 2, không nói cách đạt | tbf 10 / 52 / 10 Mbit/s | ⚙️ |

## Exp2 — Redirection + copy on-demand (§4.3, Fig. 5)

[Báo cáo official 280 lượt](../results/official/exp2/full_ablation_combined280_20261122/REPORT.md)
ghi kết quả baseline, full và ablation. PREPARE chạy trước alert trong full,
với workload 125 request này. Báo cáo có số gộp và theo boot/kernel.

| Mục | Bài | Rebuild | Trạng thái → hành động |
|---|---|---|---|
| KVM, "victim machine image", CoW | §3.3, §4.3.1 | qcow2 overlay + QEMU-KVM | ✅ (QEMU trực tiếp thay libvirt: ⚙️ libvirtd không ổn định trong container WSL2) |
| Cấu hình VM | không nói; code tác giả **2048 MiB, 1 vCPU** | 2048 MiB, 1 vCPU (`lab/clone_manager.py`) | ✅ default hiện hành; cohort cũ giữ trial theo reset |
| Sẵn sàng của clone | code tác giả `sleep(15)` cố định; bài đo KPI#2 | probe TCP → KPI#2 đo được | ✅ (bài định nghĩa KPI#2 là thời gian tới khi hoạt động) |
| Boot chain guest | Không công bố image/systemd; Exp2 không LLM | Từ 2026-10-25 mask chờ ISO honeydata không dùng trong **image riêng Exp2**, giữ cold boot/CoW và hai probe | ⚙️ chi tiết ngoài bài được công khai; đã chọn sau 3 cặp native, [N19](deviations.md), [kết quả](results.md) |
| Số gói | Fig. 5 trục x **~125** | 125 request/lượt | ✅ protocol official |
| Chế độ giữ flow | chữ: "redirect ở gói 100", "spike khi tạo honeypot"; Fig. 5: latency attacker phẳng 154–156 ms, thời gian dựng honey ~4.8 s vẽ trên trục phụ; code tác giả **giữ flow (blocking)** | Baseline blocking. Full thêm PREPARE, ACK splitting, Clock, Transport và Handover | ⚙️ Hai nhóm ablation theo clone đã sẵn sàng hoặc còn chờ. Direct boot là arm mở rộng. [Protocol](../experiments/exp2/protocol.json) |
| Exp2 "không LLM" | §4.3 | chế độ `honeydata` là smoke riêng | ➖ không đưa vào đánh giá Exp2 |

## Exp3 — Honeydata (§3.3, §4.4, Fig. 6)

User chốt canonical full ngày 18/11 từ output đã đo, gồm hybrid, typed validation
và canonical entity repair. Bảng có 4 model và 2×1.000 mỗi model/nhánh.
Full có xử lý bổ sung ngoài LLM. Định nghĩa được chọn sau khi xem kết quả.
FormatP5 và EMAIL regression thuộc provenance trial. [Report hiện hành](../results/official/exp3/canonical_full_20261118/REPORT.md).

4 LOO gồm sentence-style, typed validation, entity registry và PHONE normalization,
56 ô × 1.000 trên runtime chấm ghép. Fixed JSON scaffold chưa ablate.
[Report ablation](../results/official/exp3/canonical_ablation_20261118/REPORT.md).

| Mục | Bài | Rebuild | Trạng thái → hành động |
|---|---|---|---|
| Llama3 8B | §4.4 | Llama-3-8B-Instruct, trọng số trùng 100 % bản Meta (NousResearch), tự host Kaggle | ✅ |
| GPT-3.5 Turbo 0613 | §4.4 | `openai/gpt-oss-20b` tự host Kaggle (llama.cpp, GGUF MXFP4 gốc) | ⚙️ 0613 đã ngừng; OpenAI cần key trả phí; Groq free quá chậm |
| Gemini 1.5 Pro | §4.4 | `gemini-3.5-flash-lite` | ⚙️ 1.5 Pro đã ngừng; dòng Pro free tier trả 429 |
| Qwen3-8B, Mistral-7B | không có | Qwen đã sinh/chấm đủ baseline và hybrid theo yêu cầu 26/10; Mistral mới probe | ➖ không đưa vào bảng model gốc; Qwen báo riêng như model bổ sung, [trial](results-trial.md) |
| Corpus 1000 tài liệu kiểu doanh nghiệp, template + trường nhạy cảm theo [38] | §4.4 | v1: thân = văn bản Mendeley [38] + header Faker; **43 % số từ là PII** | ⚙️ **user chốt corpus v2** (2026-10-21): thêm đoạn văn 10-K thật từ EDGAR-CORPUS (không PII) để PII ≈ 8–10 % số từ như SS của bài ngụ ý; v1 giữ làm tham chiếu |
| Reference-based generation, sanitized sample | §3.3 | placeholder `[[TYPE_n]]`, prompt `v1-faithful` | ✅ (prompt/tham số bài không công bố) |
| Sinh tăng dần suốt vòng đời decoy | §3.3 (mô tả, **không đánh giá**) | chỉ bộ dữ liệu ban đầu | ➖ ngoài phạm vi thí nghiệm của bài |
| FC (1), CC (2) BERT [43], SS (3) JSD | §4.4 | đúng công thức; biến thể chính `CC_bert_text_idx`, `SS_doc` | ✅ |
| Metric phụ rò PII / placeholder sót | không có | có | ➖ chỉ để kiểm tra, không đưa vào bảng so với bài |
| Trial prompt/renderer/fallback/sentence style | không công bố | phương án bổ sung theo yêu cầu 25/10, so riêng baseline faithful; không đổi metric | ⚙️ ngoài bài, báo coverage/tỉ lệ model/control Faker; [H12–H14](deviations.md) và [trial](results-trial.md) |
| Cải tiến A1–A9 | không có | đã lên kế hoạch | ➖ **dừng** |

## Exp4 — Raspberry Pi 4 (§4.5, Fig. 7–8)

| Mục | Bài | Rebuild | Trạng thái → hành động |
|---|---|---|---|
| Phần cứng | Hai Pi 4/4 GB, cùng LAN, xung/revision chưa công bố | PC x86, Ryu CPU2/4 GiB với quota ước lượng, lab CPU4–7/4 GiB, IDS có budget riêng | ⚙️ [Tham chiếu ước lượng và giới hạn](paper/pi4-hardware-profile.md) |
| Số gói | Fig. 8 trục x **0–120** | 120 yêu cầu TCP theo quy ước Exp1 | ✅ chiều dài lượt |
| Ca, rule, mốc 100 | §4.5.1 | Ca một client, Snort Listing 1, TCP core tác giả qua adapter Exp1 | ✅ [Baseline PC](../experiments/exp4/README.md) |
| Bão hòa với tải thấp hơn Exp1 | §4.5.1 | 10 nguồn ICMP, lưới offered rate dưới tải Exp1 | ⚙️ Chọn trước campaign từ pilot vì bài không công bố rate |
| Phép đo | Latency, RAM và CPU tại controller | RTT request/reply, RSS Ryu, CPU theo quota, thêm số cgroup | ⚙️ Bài thiếu định nghĩa scope và mẫu số CPU |

## Tình trạng bổ sung khi dừng 2026-10-26

Đối chiếu [phép đoPDF](paper/measurement-clarifications.md) và
[phân tích nguyênnhân](analysis/performance-root-causes.md) trước kết luận giống bài.
KS integer-tick đã sửa, chưa giải quyết mọi window; thiếu sampledefinition tác giả.
Exp2withoutLLM đúng §4.3; thêm ACKsplitting ngoài paper, payload vẫn blocking.
Ba cặp full4→0retrans/đủ chức năng, chọncohort riêng; không gọi đã tái lập
đường latency phẳng Fig.5. Directbootfull mới hợp lệ nhưng giữtrial vìcost/
độ ổn định và chưa xử lý retrans; không dùng lô cũ thiếu điều kiện vận hành.
Exp4 reactiveOVSICMP ngoài paper, chưa có tiếtkiệmwholehost hoặc Pi thật.
Qwen modelthêm đã sinh/chấm đủ; chọnhybrid, faithful chỉđốichứng. Constrained
pilot không thayfullbaseline và khôngchọn. Campaign100 vẫn chưa hoàn tất.

## Cập nhật khi kết phiên 2026-10-27

- [Exp2 quiet/direct](../results/trial/exp2/quiet_console_resumed_20261027/README.md):
  3 cặp mới giữ 2048MiB/1vCPU/noLLM/coldboot/CoW và payload blocking; readiness
  giảm 24.75%, peak QEMU RSS tăng 10.55%. Đủ functional gates, giữ trial vì tradeoff;
  không dùng nhận xét “chưa xử lý retrans” của cohort lịch sử cho cohort này.
- [H2 timestamp](../results/trial/exp1_tls/timestamp_ns_20261027/README.md): native-ns
  và floor-us cùng packet đều 0/3 primary KS; chưa xác định được duy nhất hai mẫu
  tác giả sử dụng. Không thay ngưỡng hoặc chọn độ phân giải theo p-value.
- [Exp3 canonical](../results/trial/exp3/entity_normalized_repair_20261027/README.md):
  PHONE hết collision theo bộ kiểm tra, macro gần entity-v1; đây là hậu xử lý ngoài
  bài và chưa phải validation trên corpus mới. Giữ trial, không thay official.
- [Exp4 fixed load](../results/trial/exp4/loadcurve_deadline_20261027/README.md):
  30 lượt đủ chức năng/DAQ, đạt rate sát mục tiêu hơn nhưng CPU không giảm đồng đều;
  chỉ controller nằm trong cgroup, không tương đương Pi thật hoặc toàn bộ Pi.
- [P1/P2/P3](analysis/pipeline-safety-references-20261027.md): chỉ đề xuất và kế hoạch,
  chưa triển khai/test. Không thêm bằng chứng thực nghiệm cho phương án chưa chạy.

Các kiểm chứng giữ pipeline tiếp phiên tối27/10 nằm ở
[fresh KS](analysis/ks-fresh-confirmation-20261027.md): hiệu chuẩnFQworkload,
byte-offsetdiagnostic vàHTTP2requestbudget theoNginxversion đều ngoài đặc tả bài.
Không đổi KSprimary, không bổsungP1/P2/P3 và không chọn official mới.
