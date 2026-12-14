# Lượt chạy thử (không phải kết quả chính thức)

[Danh mục trial](../results/trial/README.md) ghi từng đợt.
[Cấu trúc lượt chạy](../results/README.md) dẫn tới raw, chứng từ loại và registry.

## Exp4 envelope Pi 500 MHz, baseline và Full — 2026-12-15

10 khối, 240 ICMP request/s, 40/40 hợp lệ. Baseline RTT 161,9→171,5 ms, CPU Ryu
7,6→96,7%; Full RTT 157,5→157,2 ms, CPU 4,7→4,8% nhờ ICMP flow cache. Đủ chức
năng 40/40. [Bảng và cohort](../results/trial/exp4/pi500_baseline_full_20261215.md).

## Exp4 envelope Pi khóa, 500/600 MHz — 2026-12-14

6 cặp mỗi mức, 24/24 hợp lệ. RTT normal 161,8/160,6 ms, sat 176,4/172,4 ms;
CPU Ryu sat 92,6/95,7% một core; RAM envelope ~112–114 MiB. Tải 220/280 request/s
chọn bằng pilot. [Bảng và cohort](../results/trial/exp4/pi_locked_20261214.md).

## Exp4 envelope Pi 500 MHz — 2026-12-14

3 cặp ở 220 ICMP request/s, Ryu+Snort chung CPU2–5 trần 500 MHz/4 GiB, không quota.
RTT normal 161,9 ± 0,1 ms, sat 177,0 ± 4,8 ms; CPU Ryu 7,5% và 91,4% một core;
RAM envelope ~110 MiB. Đủ chức năng 6/6. RTT normal và CPU sat gần Fig. 8;
RTT sat chưa tới >500 ms, RAM vẫn thiếu phạm vi OS. [README và raw](../results/trial/exp4/pi_envelope_500mhz_pairs_20261214_203148/README.md).

## H2 B1 socket probe — 2026-11-12

2/2rawaudit43PASS,76artifactSHA/72frozenSHA;actualMSS1448→524giữ451sample,
Th25,138so49,733Mbit/s(−49,453%),session/RSTPASS;kernelretrans1.645.258byte
trongkhitapoverlap0,queue drop3734so235. Khôngđồngnhất0tạitapvới0upstream.
Netfilterruleschỉcònvictim/counter0. KS D0,212/pSciPy3,00e−10,empiricalpN/A/N1,
khôngKSgate. [Report/PNG/PDF/raw](../results/trial/exp1_spe/baseline_diagnosis_20261112/REPORT.md).
Khôngimportprobevàobaseline20/cell;observeroverheadkhôngđủcôlậpcausalđịnhlượng.

## B1 baseline Exp1 mã hóa — 2026-11-12

Fresh6/6run=N1baseline+control/SSH,H2,MQTT;CRIU/session3/3,RST0.
SSH ΔTh+0,067%/ΔRTT−0,094ms;MQTT−0,0019%/+0,206ms.
H2−2,104%/−0,226ms;retransoverlapđãsửa0/0control,
chỉtrượt2%throughput. Sốhighwater0,931%/0,035%cũ làout-of-order,đãđínhchính. Segment524thoángqua0,1–0,5s sauhandover,
modeposttoàncửa1448. KS D0,076/0,282/0,072;empiricalp/detection=N/A,
N1khôngSD/CI. [Đínhchính/report/raw](../results/trial/exp1_spe/baseline_smoke_kernel43_3600_20261112/CORRECTION.md).
UserđãchốtKSdescriptive,khônglàngưỡngđạt.
Khôngimportpilotcũ/official;methodsource/config/metric giữnguyên.

## Pipeline tiếp theo 27/10 — cohort riêng, không gộp official

- MQTT thread/single-loop đủ3rep:0/3→1/3primary, repeat cũngchỉ0/3→1/3;
  [nguồn](../results/trial/exp1_tls/mqtt_single_loop_20261027/README.md).
- H2headroom đủ36run:0/5/10%margin so nguồn52 cốđịnh. Marginloạiqueue dư
  nhưng4armđều0/3KS; [D/p từngrun](../results/trial/exp1_tls/headroom_control_20261027/README.md).
- MQTTpollafter/slack vàquietboot: kết quả/status cuối xem[handover](operation/handover.md).
- Exp3[typed](../results/trial/exp3/typed_repair_20261027/README.md)/
  [entity](../results/trial/exp3/entity_repair_20261027/README.md) đủ2×1000×3model;
  chấm cùnghybridcontrol/Faker, khôngtuneevaluator; chờaudit đầyđủ trướckếtluận chọn.
- Chưa chạy: [Exp4loadcurve](../results/trial/exp4/loadcurve_deadline_20261027/README.md),
  [H2native-ns](../results/trial/exp1_tls/timestamp_ns_20261027/README.md).
  Source/plan đã chuẩn bị; không dùng làm bằng chứng thành công.


## KS sampling — audit hoàn tất 2026-10-27

[Phân tích năm câu hỏi](analysis/ks-sampling-audit-20261027.md),
[từng phương án và raw/source](../results/trial/exp1_tls/ks_sampling_20261027/README.md).
Không lỗi D được xác nhận; không đủ đặc tả để chọn duy nhất cách lấy mẫu tác giả.
Giữ primary/official; mọi sensitivity là trial. MQTT NODELAY đã đủ3rep, không chọn;
[cơ chế/kết quả](../results/trial/exp1_tls/mqtt_nodelay_20261027/README.md).

> Bản đồ thư mục (đợt nào thuộc thí nghiệm nào, sai/thử gì): [results/trial/README.md](../results/trial/README.md).

## Trial packet pacing 27/10/2026

Factorial GSO1/TBF; [thiết kế và cơ chế](../results/trial/exp1_tls/single_segment_return_20261027/README.md),
trạng thái hiện hành ở [handover](operation/handover.md). Bốn arm root riêng; chưa chọn official.

## Trial tối ưu 25–26/10/2026

Checkpoint trước compact: trạng thái chạy/Git và thứ tự tiếp tục tại
[handover](operation/handover.md). Các trial mới:

- [Qwen3 full](../results/trial/exp3/qwen3_full_20261026/README.md): faithful và cải tiến2×1000/nhánh đã chấm; chọn hybridQwen làm cohort bổ sung, đầy đủ giới hạn trong README.
- [KS sampling/precision audit](../results/trial/exp1_tls/ks_definition_audit_20261026/): công thức đúng, đã sửa epochfloat; chưa làm TLS đạt KS tổng thể.
- [Exp2 async](../results/trial/exp2/async_no_honeydata_20261026/README.md): giảm pause nhưng handover122–128; giữtrial.
- [Exp4 calibration](../results/trial/exp4/native_calibration_20261026/README.md): đổi CFSperiod/kết hợp tải, sat còn mấtgói/khôngcut; giữtrial.


Mỗi phương án có README ghi kỹ thuật ngoài bài, cấu hình, dữ liệu, lệnh, kết quả,
quyết định. Chỉ phương án được kiểm và lựa chọn mới đưa vào official.

- **Exp2:** [phân rã boot](../results/trial/exp2/boot_profile_20261025/README.md),
  [mask chờ ISO + repack](../results/trial/exp2/no_honeydata_wait_20261025/README.md),
  [control repack](../results/trial/exp2/repack_control_20261026/README.md).
  Phương án thứ hai đã chọn sau 3 cặp full; số liệu tại [results.md](results.md).
- **Exp1 mã hóa dựng lại (2026-11-06):** [F vs B1](../results/trial/exp1_spe/f_pilot_20261106/README.md), [chẩn đoán 524](../results/trial/exp1_spe/mss_diag_20261106/README.md), [Pilot D](../results/trial/exp1_spe/d_pilot_20261106/README.md). N=2, chưa official.
- **TLS:** [bảng tổng hợp mọi phương án](../results/trial/exp1_tls/comparison_20261026/README.md)
  gồm VM, proxy/CRIU, multiplex/duplex, OVS 4/16 stream, MQTT compatibility,
  FQ pacing, CPU affinity. Đã đo 1 redirect + 2 control/cấu hình; tốt nhất H2
  ~49.733 Mbit/s, ΔTh 0%, nhưng KS trượt cả control–control. Chưa promote.
- **Exp3 hậu xử lý:** [wrappers](../results/trial/exp3/wrappers_20261025/README.md),
  [residue + Faker](../results/trial/exp3/residue_20261025/README.md) đủ 2 × 1000/model,
  không chọn do CC không cải thiện.
- **Exp3 prompt/renderer:** [JSON-fields](../results/trial/exp3/fields_json_20261025/README.md),
  [parser + typed fallback](../results/trial/exp3/fields_repaired_20261025/README.md),
  [sentence-style](../results/trial/exp3/fields_sentence_style_20261026/README.md).
  Pilot đủ 2 × 100/model; parser strict Llama lỗi, repair tăng FC nhưng giảm CC;
  style giữ căn câu giúp CC ~0.95. Không dùng pilot thay corpus chính.
- **Exp3 full:** [2 × 1000/model + Faker-style control](../results/trial/exp3/fields_full_20261026/README.md),
  giữ quy tắc pilot, báo tỉ lệ model/fallback và 900 ID ngoài tập thiết kế.
  Trạng thái vận hành tại [handover](operation/handover.md), kết luận trong README.

## Lượt trước rà soát 2026-10-21

> **Chỉ để kiểm tra hệ thống hoạt động** (user, 2026-10-21). Các số dưới đây chạy với cấu hình *trước* khi rà soát độ trung thành ([fidelity-audit.md](fidelity-audit.md)): 3 lần/cấu hình, 300/400/299 gói, bắt tay honey lúc cắt, VM 512 MiB, Exp2 async + blocking, Exp3 trên corpus v1 với model ngoài bài. **Không dùng để so sánh với bài.** Kết quả chính thức: [results.md](results.md). Dữ liệu: `results/trial/`.

Cập nhật 2026-10-21. Số liệu gốc: `results/trial/exp*/pre_audit/summary.csv|txt|json`; hình: `results/trial/exp1/pre_audit/fig4_controller.png`, `fig4_host.png`, `results/trial/exp2/pre_audit/fig5.png`, `results/trial/exp3/pre_audit/fig6.png`, `results/trial/exp4/pre_audit/fig4_controller.png`. Đánh giá lại Exp3 v1: `python -m rcd.honeydata.evaluate --gen-dir results/trial/exp3/pre_audit/generations --out-dir results/trial/exp3`. Lựa chọn khi bài bỏ ngỏ: [deviations.md](deviations.md).

Môi trường: WSL2 (16 CPU, 9 GB RAM), Docker; bài dùng i7-6700, 16 GB. Mỗi cấu hình mạng chạy 3 lần.

## Exp1 — Stealth TCP redirection, không mã hóa (§4.2.2, Fig. 4)

| | Rebuild (TB 3 lần) | Bài |
|---|---|---|
| Latency không bão hòa | 152.6–153.1 ms (min 151.5, max 165.5) | 154–157 ms |
| Lệch latency tại attack | 3.6–5.3 ms (max 7.5) | ≤ 3 ms |
| Latency bão hòa | ~315 ms (295–830), spike +175–185 ms đúng lúc attack | 200–500 ms, spike quanh attack |
| RAM (process Ryu) | ~50 MB cả hai môi trường | 660–760 / 2200–3000 MB |
| RAM (toàn máy WSL) | 4.4–4.7 GB / 4.4–8.6 GB | — |
| CPU (process Ryu) | ~1 % / ~100 % (1 core) | 11.6–12.6 % / 69–75 % |
| Mất gói, RST tới attacker, đổi MAC, thêm hop (TTL) | 0, 0, không, không (18/18 lần) | không |
| Alert tại | đúng gói 100 (và 200) | gói 100 (và 200) |
| Restore về victim (case 2 attack) | thành công 6/6 | có |

Đánh giá: **tái lập về hành vi** (redirect tàng hình, restore, không mất gói/RST/đổi địa chỉ, spike khi bão hòa). Lệch latency lúc cắt 3.6–5 ms, nhỉnh hơn ngưỡng 3 ms của bài (một bắt tay với honey qua controller Python). Số RAM/CPU tuyệt đối không so trực tiếp được: bài không nói phạm vi đo; 660 MB vượt xa RSS điển hình của Ryu.

## Exp1 — Giao thức mã hóa / adaptive-window (§4.2.3, Table 2)

Smoke 1 lần/giao thức (`results/trial/exp1_tls/pre_audit/smoke`, `table2.csv`):

| | SSH/TLS (stunnel) | HTTP/2 (nginx) | MQTT (mosquitto) |
|---|---|---|---|
| Redirect | có | có, ở gói 100 | có |
| Phiên sau redirect | gãy ngay (client "Broken pipe") | 0.3 s, 3 RST từ nginx honey | broker honey từ chối, client kết nối lại |
| Bài | ΔRTT +1.4 ms, ΔTh −1.2 %, p = 0.11 | +1.6 ms, −1.8 %, p = 0.14 | +0.9 ms, −1.7 %, p = 0.18 |

Đánh giá của trial: tiến trình dịch vụ mới trên honey thiếu trạng thái phiên của victim (khóa TLS/SSH, preface HTTP/2, phiên MQTT) nên đóng kết nối. Phương án CRIU, proxy và kết quả đo mới nằm ở [Exp1 mã hóa](../experiments/exp1_spe/README.md).

## Exp2 — Redirection + copy on-demand, KVM (§4.3, Fig. 5)

| | async (victim phục vụ tới khi clone sẵn sàng) | blocking (như code tác giả) | Bài |
|---|---|---|---|
| KPI#2 thời gian sẵn sàng | 7.0–8.4 s | 7.1–7.3 s | code tác giả `sleep(15)` |
| Điểm redirect | gói ~147–155 | gói 101 | gói 100 |
| Latency attacker lúc clone | không treo; vài spike ≤ 240 ms do tải host khi QEMU boot | **treo 7.2–7.4 s** tại gói 100 | "spike khi tạo honeypot, attacker không nhận ra" |
| KPI#1 | RSS QEMU ~290–302 MB, overlay CoW ~1.2 MB, CPU host khi boot 4–23 % | như trái | không có số |
| Mất gói / RST / đổi MAC, TTL | 0 / 0 / không | 0 / 0 / không | không |

Đánh giá: **tái lập** (clone KVM từ image vàng, redirect sau khi clone sẵn sàng, tàng hình). Cách đọc Fig. 5 của bài phụ thuộc chế độ: giữ flow như code tác giả làm attacker treo đúng bằng thời gian tạo clone.

**Pipeline đầy đủ (clone + honeydata LLM, smoke 1 lần, Groq gpt-oss-20b):** alert C → LLM sinh 5 file trong 1.8 s → clone KVM sẵn sàng sau tổng ~7.1 s → redirect ở gói 150. Trên clone: 5/5 file là honeydata, 0 file trùng bản gốc, rò PII 0, placeholder sót 0, FC 0.86, SS 0.63 so với file thật của victim.

## Exp3 — Honeydata (§4.4, Fig. 6)

Một phần: Gemini 475/1000, Groq 196/1000 tài liệu (quota free/ngày); model tự host chưa chạy.

| | FC | CC (BERT, i-th) | SS (từng tài liệu) | SS (corpus) | Placeholder sót |
|---|---|---|---|---|---|
| Gemini 3.5 Flash-Lite | 0.838 | 0.856 | 0.609 | 0.682 | 59/475 |
| gpt-oss-20b (Groq) | 0.861 | 0.722 | 0.610 | 0.690 | 20/196 |
| Faker baseline | 0.967 | 0.878 | 0.637 | 0.899 | 0 |
| Bài: Llama3 / GPT-3.5 / Gemini 1.5 Pro | 0.905 / 0.881 / 0.897 | 0.891 / 0.859 / 0.881 | 0.933 / 0.897 / 0.921 | | |

Đánh giá: **một phần**. CC (biến thể BERT) gần bài; FC thấp hơn ~0.04–0.06; SS thấp xa. Bộ metric rất nhạy cách hiểu (xem deviations H6/H7). Rò dữ liệu gốc = 0 với mọi model.

## Exp4 — Raspberry Pi 4 (giả lập cgroup, §4.5, Fig. 8)

CPU báo theo % một core Pi giả lập (30 % core host).

| | Rebuild | Bài |
|---|---|---|
| Latency bình thường | 152.7 ms, lệch tại attack ~4 ms | ~150 ms ổn định |
| Latency bão hòa (10 host) | TB 327 ms, max 579 ms, spike +242 ms | > 500 ms, dao động mạnh |
| CPU | 3.4 % / 100 % | ~20 % / > 90 %, đỉnh 100 % |
| RAM (process Ryu) | ~50 MB | ~1300 / > 2800 MB |
| Mất gói | 0 | — |

Đánh giá: **tái lập định tính** (bão hòa với tải thấp hơn Exp1, CPU chạm trần, latency > 500 ms). Giới hạn: không phải phần cứng ARM thật.

## 2026-10-22 – 2026-10-23: lượt trước khi sửa đồng hồ, thử Table 2

**`results/trial/<exp>/pre_clockfix/`**: 13–14 lượt campaign (Exp1, Exp2, Exp4, Exp1 mã hóa bằng CRIU), chạy 2026-10-22 02:xx → 07:14 với cấu hình chính thức. Mọi lần chạy đều dính bước nhảy giờ WSL (+1.7 → 4 s mỗi ~35 s, findings). Không bão hòa: tiêu chí cấu trúc đạt 100 %, ΔRTT ≤ 3 ms 68–86 %. Exp2 KPI#2 7.31 ± 0.58 s.

**Table 2 thử** (`results/trial/exp1_tls/t2_clean/`, đồng hồ đã sửa, 5 lượt; lần k so với đối chứng k trên [r, r+20 s], RTT trung vị; `python -m rcd.netexp.compare_exp1_tls_control`):

| Trung bình 5 lần | ssh ΔRTT / ΔTh | h2 ΔRTT / ΔTh | mqtt ΔRTT / ΔTh |
|---|---|---|---|
| Bài | +1.4 ms / −1.2 % | +1.6 / −1.8 % | +0.9 / −1.7 % |
| CRIU (Mininet host) | 0.0 / −3.5 % | +0.1 / **−27 %** (5/5 lần −21 → −30 %) | −0.6 / 0.0 % |
| VM live migration, profile `lowjitter` (migrate 0.5–1.5 s) | +0.9 / −1.6 % | +5.9 / −6.5 % | +1.2 / +0.9 % |
| VM live migration, profile `basic` (migrate 0.23–0.4 s, 2 lần 0.7/1.0 s) | −0.5 / −2.1 % | +1.1 / −3.6 % | +0.2 / 0.0 % |
| 2 lần đối chứng lệch nhau | ±0.3 / 0–10 % | ±1 / ±4 % | ±0 / ±0 % |

KS p > 0.10 trượt cả giữa 2 lần đối chứng với luồng bulk (ssh, h2; p trung vị 0.003–0.13); mqtt p trung vị 0.6–0.8. Các thử trước khi sửa đồng hồ (`results/trial/exp1_tls/ctrl_pre_clockfix`, `exp1_tls_vm*`, `freeze_test`) chỉ còn giá trị chẩn đoán.

## Kết luận phiên13:33 → dừng theo yêu cầu user

- [ICMP offload](../results/trial/exp4/icmp_offload_20261026/README.md):3cặp, treatment3/3đạt, control3/3connectfail; giữtrial vì costscope/rate.
- [CUBIC/FQ](../results/trial/exp1_tls/cubic_fq_20261026/README.md):functional/Thđạt, KSfail; [BBR/FQ](../results/trial/exp1_tls/bbr_fq_20261026/README.md):restorebindfail, chưađủnhânquảBBR.
- [Directkernel](../results/trial/exp2/direct_kernel_20261026/README.md):boot-only5cặp nhanh20.83%, full3cặp không đủ điều kiện vận hành, khôngpromote; [hồ sơ](operation/incidents.md).
- [Qwenfull](../results/trial/exp3/qwen3_full_20261026/README.md):đủ2×1000 mỗi nhánh, đãchấm; hybridđãchọn, faithful làđốichứng.
- [ConstrainedJSON](../results/trial/exp3/constrained_json_20261026/README.md):đủ2×100/model, đãchấm; LlamaCCgiảm/Qwentăngnhỏ, giữtrial.
- [Fieldvalidity/diversity](../results/trial/exp3/field_validity_audit_20261026/README.md):auditfullcũ, khôngsinh/chấmmacro mới.
- [ReactiveICMPcache](../results/trial/exp4/reactive_icmp_cache_20261026/README.md):ba nhánh×3lượt đãchạy; giảmqueueRyu/RTT nhưnglabCPUtăng, giữtrial.

## Phiên tiếp tục: đối chứng hoàn tất và lựa chọn

- [Directboot fullpaired](../results/trial/exp2/direct_kernel_resumed_20261026/README.md):
  lô hợp lệ; readiness giảm nhưng mộtcặp bằngnhau, RSStăng,4retrans cảcontrol/treatment; giữtrial.
- [ACK trong lúc clone](../results/trial/exp2/ack_during_clone_20261026/README.md):
  codebufferACK là nguyênnhân táihiện; ba cặp4→0retrans, đủ chức năng. Chọn
  [official](../results/official/exp2/ack_during_clone/README.md), không đổi coldboot/blocking/noLLM.
- Qwenhybrid chọncohort riêng; constrainedkhôngchọn; mọi macro/coverage/source và
  kỹ thuật ngoài paper ởREADME liên kết, không dùng pilot thayfull.
- Sự cố vận hành chỉ ghi tại [incidents](operation/incidents.md), không gán thành
  thấtbại kỹthuật. Lô bịloại vẫn giữraw nhưng không gộp cohort mới.

## Profile ICMP và pacing TLS — 2026-10-26, phiên sau22:45

- [ICMP process profile](../results/trial/exp4/icmp_process_profile_20261026/README.md):
  đủ3nhánh×3, clockOK. Thấy processping chi phốiCPUlab khi cache; đổi hping3
  giảm lab527.15→15.66%mộtcore, rate2000→1968echo/s/cùngIP84B, TCPcache6/6đạt.
  Jitter không cải thiện đồng đều/IDSCPUtăng/scopePC, giữtrial. Control0/3giữ đủloss.
- [BBR endpoint cố định](../results/trial/exp1_tls/public_bbr_20261026/README.md):
  đủCUBIC/publicBBR, mỗi1redirect+2control; KSvẫnfail, BBRThgiảm, giữtrial. Không đổi CCbackend
  đượcrestore, nhưng socketprivate phíafront cũng chịuBBRnamespace. Toàn cơchế
  ngoài paper được ghi trongREADME; không gọi đây là BBRchỉpublicsocket.

## Pi4 hardware / indirect CPU reference — 2026-10-27, dừng phiên

- [Rolelimitsprobe](../results/trial/exp4/pi4_role_limits_20261026/README.md):
  verifiedCompose+actualcgroup4hostcores/4GiB/no-swap; khôngRyu/khôngfullExp4,
  khônghiệuchuẩnPi, khôngpromote.
- [Indirectreference](../results/trial/exp4/pi4_indirect_calibration_20261026/README.md):
  10CPUbenchmarks (1base+9capped), 4networkrun (mỗiquota1normal+1sat).
  Reference actualworkers4vs1 nênmappingPiGHzbịbácbỏ. Chặncalibrator/runner;
  khôngresumehairoot [1500label](../results/trial/exp4/pi4_1500_indirect_20261026/README.md),
  [1800label](../results/trial/exp4/pi4_1800_indirect_20261026/README.md).
  Đủ120reply/cut101/0loss/RST/retrans cả4 chỉ chứngminh cácbudgetIntelquan sát,
  khôngđủ so haiPi haychọn gầnpaper. Lastsatresourcesampling cógap43s,
  markedirregular; controller/RTTrawcomplete. Giữtrial, khôngcherry-pick/promote.

## Tiếp nối quality / quiet full — 2026-10-27 13:30

- [Typed](../results/trial/exp3/typed_repair_20261027/README.md) và
  [entity](../results/trial/exp3/entity_repair_20261027/README.md): chấm/import/audit
  đủ2×1000×3model; validity không đủ sửaPHONEdiversity; entitysurfacekeys còn
  collisiondigits. Giữtrial, macro/paired900 và modelretentionbounds báo riêng.
- [MQTTdeadline27run](../results/trial/exp1_tls/mqtt_poll_after_slack_20261027/README.md):
  lateness cải thiện, KS vẫn chưa ổn, không chọn.
- [Quietfull mới](../results/trial/exp2/quiet_console_resumed_20261027/README.md):
  source/kỹthuật giữ nguyên, cohort mới không trộn các cặp qua reboot.

## Chốt các cohort hiện tại — 2026-10-27

105tests đạt. Quietfull6run, native-ns9run, loadcurve30run và canonicalExp3
2×1000×3model/scoring/paired đã xong; MQTTordinalaudit45run kết luận không đủ
điều kiện mapping, không quy nguyênnhân tầng jitter. Các phương án mới giữtrial,
không ghi đèofficial. Kết quả từng lần và bài học ởREADME từngroot.

[Notion](operation/notion-publication-20261027/README.md) đã có83hồsơ trial/audit/
đối chứng và3đềxuất kếhoạch, chia2nhóm. Đềxuất mới **NOT RUN**, không trộn vàoN
thực nghiệm. Filecompact và vị tríraw/nguồn bài đều đã liên kết.

## Kiểm chứng KS bằng cohort mới — 2026-10-27 tối

- [MQTT byte-offset](../results/trial/exp1_tls/mqtt_byte_offsets_20261027/README.md):
  mapping45/45 hợp lệ20s, giữ split/coalesce; diagnostic không thay rawpacketKS.
- [H2 calibration/freshKS](../results/trial/exp1_tls/h2_loadcalibration_20261027/README.md):
  18run, Th49.73→51.30Mbit/s nhưng indexedKS0/6; nearestpre/post6/6, fixedpre
  so mọipost0/6. ECDF40872testkhớp; không chứng minh cách tác giả lấy mẫu.
- [Nginxrequestcap](../results/trial/exp1_tls/h2_request_cap_20261027/README.md):
  4control-only, capcao cho>1000request/RST0/2, capthấpRST1/2; không thaystrictgate
  hoặc gọi đãfullstealth. Cả3root thuộc nhómgiữpipeline trong phépso; P1/P2/P3NOTRUN.

[Phân tích và giới hạn](analysis/ks-fresh-confirmation-20261027.md).109testsPASS;
22run mới không gộp45runMQTT tái phân tích thành67run mới. Khôngofficial mới.
