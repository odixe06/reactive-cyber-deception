# Kết quả chính thức

Kết quả chính thức gồm baseline đã rà soát độ trung thành với bài
([fidelity-audit.md](fidelity-audit.md)) và phương án cải tiến được chọn theo yêu
cầu 25/10. Mỗi phương án có cohort/root riêng, ghi rõ kỹ thuật ngoài bài; không
trộn điểm với baseline. Toàn bộ thử nghiệm và cách chọn tại
[results-trial.md](results-trial.md) (dữ liệu `results/trial/`).

Phiên27/10 hoàn tất thêm các cohorttrial nhưng không chọnofficial mới; [kết quả và Notion](results-trial.md). Các module an toàn bổ sung mới chỉ là đềxuất/kếhoạch.

**Chưa tái lập đầy đủ mọi experiment.** Exp2 có phương án startup gần/tốt hơn
mốc hình; Gemini có bộ điểm gần bài. TLS còn trượt KS; CPU/RAM tuyệt đối của
Exp1/Exp4 chưa đối chiếu tương đương, Exp4 là cgroup thay Pi thật. Exp1 không mã
hóa/Exp4 vẫn dùng snapshot WSL cũ; chưa hoàn tất đích100 lượt/cấu hình.

Mỗi bảng báo **giá trị trung bình** qua các lần thử, kèm độ lệch chuẩn và tỉ lệ lần thử đạt từng tiêu chí của bài; số liệu từng lần nằm cạnh dữ liệu thô (`results/official/exp*/rounds.csv`). Cách chạy lại: [runbook.md](runbook.md).

## Dữ liệu

Mọi kết quả chính thức nằm trong **`results/official/`** (bản đồ thư mục: [results/official/README.md](../results/official/README.md)); lượt thử và lần chạy sai kỹ thuật: `results/trial/` ([README](../results/trial/README.md), [results-trial.md](results-trial.md)).

| Thực nghiệm | Dữ liệu | Đối chứng |
|---|---|---|
| Exp1 không mã hóa (Fig. 4) | `results/official/exp1/` | — (ca `_hscut`: bắt tay lúc cắt, so sánh nội bộ) |
| Exp1 mã hóa (Table 2) | `results/official/exp1_tls/` (redirect, live migration VM) | `results/official/exp1_tls_ctrl/` (alert chỉ ghi): "pre" của Table 2, ghép theo `<proto>_r<k>` |
| Exp2 (Fig. 5), cải tiến chính 2026-10-26 | `results/official/exp2/ack_during_clone/` | ba control cùng phiên tại `results/trial/exp2/ack_during_clone_20261026/control/`; mask/repack cũ và WSL giữ riêng |
| Exp3 (Fig. 6) | `results/official/exp3/v2/run{1,2}/` | `baseline__faker` (không LLM) |
| Exp4 (Fig. 8) | `results/official/exp4/` | — |

## Tiến độ

| Thực nghiệm | Cấu hình chính thức | Đích | Trạng thái |
|---|---|---|---|
| Exp1 không mã hóa (Fig. 4) | 3 ca × 2 môi trường, 250 gói, bắt tay honey lúc alert | 100 / cấu hình | **7 lượt / cấu hình** khi dừng 2026-10-24 02:15; 13–14 lượt cũ → `results/trial/exp1/pre_clockfix/` |
| Exp1 mã hóa (Table 2) | SSH-in-TLS, HTTP/2, MQTT; phiên chuyển bằng **live migration VM**; mỗi lượt 1 redirect + 1 đối chứng; RTT trung vị, cửa sổ [r, r+20 s] | 100 / giao thức | **6 lượt / giao thức** (bảng dưới). KS theo bài (mọi cửa sổ 500 IPI p > 0.10); ssh/h2 trượt cả giữa 2 lần đối chứng (trial `t2_clean`) |
| Exp2 (Fig. 5) | KVM cold boot + mask/repack + ACK splitting, blocking 125, 2048MiB/1vCPU | 100 | **3 lượt ACK mới**; cohort mask/repack trước và WSL không gộp |
| Exp3 (Fig. 6) | corpus v2 (PII ≈ 8.5 % số từ), 2 lần sinh × 1000 tài liệu / model | 2 / model | **Đủ sinh/chấm Faker, Llama-3, gpt-oss, Gemini 2 × 1000**. Gemini hoàn tất 2026-10-25; chấm/import và cập nhật Fig. 6 xong 2026-10-26. Trial cải tiến báo riêng |
| Exp4 (Fig. 8) | cgroup kiểu Pi 4, 120 gói, 10 host bão hòa | 100 / môi trường | **6 lượt / môi trường** |

Trạng thái chi tiết, việc đang chạy: [operation/handover.md](operation/handover.md).

2026-10-24: đã thay đúng **5 lượt user chỉ định** sau khi xử lý đồng hồ; bản cũ giữ trong `results/trial/<exp>/host_load_20261024/`. Xem bảng bên dưới. Phép thử ban đầu trượt đồng hồ vẫn chỉ ở trial. Trạng thái campaign tiếp: [operation/handover.md](operation/handover.md).

## Exp2 — cohort mask/repack đã chọn 2026-10-25

3 cặp full Exp2 chạy xen kẽ trên cùng host Linux native, cùng controller/workload,
KVM 2048 MiB/1 vCPU, cold boot qcow2 CoW và probe cả hai dịch vụ. Phương án mới
mask `rcd-honeydata.service` trong image dành riêng Exp2 **không LLM**, loại
bước chờ ISO không tồn tại. Đây là chi tiết guest/systemd ngoài bài; không dùng
prewarm/suspended snapshot. [Trial và lệnh tái lập](../results/trial/exp2/no_honeydata_wait_20261025/README.md).

Quy trình sửa offline convert qua raw rồi repack qcow2, làm base image tăng từ
351 MiB lên khoảng 1.1 GiB; đây là chi phí lưu trữ ngoài bảng overlay/RSS dưới đây.
Ba cặp full đo hiệu quả cả phương án; control boot-only tách bổ sung bên dưới.

Đối chứng bổ sung 2026-10-26: guest bytes giữ nguyên qua `qemu-img compare`, chỉ
repack; sau đó 3 cặp boot-only cùng phiên cho **5.291 ±0.036 s** (repack, còn chờ)
vs **3.581 ±0.558 s** (repack, bỏ chờ). Đây là đối chứng boot-only, không cộng vào
N=3 full Exp2. [Dữ liệu kiểm yếu tố repack](../results/trial/exp2/repack_control_20261026/README.md).

| Chỉ tiêu | Golden gốc, native (N=3) | Không chờ honeydata (N=3) |
|---|---|---|
| KPI#2, TB ± SD | 5.859 ± 0.094 s | **3.877 ± 0.575 s** |
| RSS đỉnh TB | 336.8 MiB | 329.3 MiB |
| Đủ gói / không loss / không RST | 3/3 | 3/3 |
| Alert / handover | 100 / 101, 3/3 | 100 / 101, 3/3 |

Giảm readiness **33.8%**, cả 3 lượt mới dưới khoảng 4.8 s của Fig. 5.
Clock monitor toàn lô: 0 bước nhảy, lệch monotonic/raw −0.00150%, CPU host TB 3.90%;
Gemini tạm dừng khi đo rồi tự tiếp tục. Giữ mọi lượt, không lọc lượt 3.213 s nhanh nhất.
Số đo WSL trước đây không được dùng tính hiệu quả tối ưu.

Image này tiếp tục dùng cho runner/campaign Exp2; cả 3 lượt chuyển vào
`results/official/exp2/no_honeydata_wait/`, có manifest hash nguồn trial. **N mới 3/100**,
chưa hoàn tất campaign. Blocking vẫn khiến gói attacker chờ boot (rtt_max TB ~3.991 s);
không tuyên bố tái lập đường latency phẳng của Fig. 5.

## Exp2 — cải tiến chính 2026-10-26: ACK khi chờ clone

[Official/manifest](../results/official/exp2/ack_during_clone/README.md),
[ba cặp control/treatment và cơ chế ngoài bài](../results/trial/exp2/ack_during_clone_20261026/README.md).
Chỉ đổi xử lý ACK: payload vẫn chờ clone cold boot, ACK thật được chuyển tới
victim; nếu piggyback, tách segment ACK-only, giữ request trong buffer. Không
ACK hộ byte chưa được client xác nhận, không prewarm, không LLM. Giữ image
mask/repack, CoW, 2048MiB/1vCPU, hai probe, 125request.

| Chỉ tiêu, N=3/nhánh | Blocking gốc, cùng phiên | ACK splitting |
|---|---:|---:|
| Readiness, TB±SD (s) |3.902±0.576|3.906±0.581|
| Server payload retransmission/lượt |4/4/4|**0/0/0**|
| RTTmax TB (ms) |3938.20|3933.00|
| RSSpeak TB (MiB) |333.73|326.23|
| Đủ125reply/alert100/cut101/noRST/IP-MAC-TTL-header giữ |3/3|3/3|

Chọn cả ba treatment; không quy chênh boot/RSS cho ACK vớiN3. Cải thiện xác
nhận là retransmission, không xóa blockingpause. `no_server_retrans` là chẩn
đoán bổ sung ngoài paper. Runner/campaign dùngmode `blocking_ack`, mode
`blocking` giữ buffering gốc; mỗi cohort/root/N riêng, chưa đủ100.

## Mạng: snapshot khi dừng 2026-10-24 02:15

4 analyzer đã chạy lại tuần tự sau khi campaign dừng. Exp1 đủ 7 lượt/cấu hình; Exp2, Exp4 và TLS/đối chứng đủ 6 lượt. Ca two có 2 attacker/lượt nên `aggregate.csv` ghi 14 dòng quan sát. Kết quả chưa đạt đích 100 lượt/cấu hình. Dữ liệu `results/official/exp*/{rounds,aggregate}.csv`, log `results/logs/paused_20261024/analyze_*.log`.

**Table 2** (redirect so với đối chứng cùng `<proto>_r<k>`, trung bình 6 lượt; tỉ lệ đạt trong ngoặc):

| Giao thức | RTT đối chứng → redirect (ms) | ΔRTT (ms) | ΔTh | Retrans | KS p > 0.10 | Không RST, phiên tiếp tục | Migrate (s) |
|---|---|---|---|---|---|---|---|
| SSH-in-TLS | 152.3 → 152.0 | -0.3 (1.00) | -1.1 % (0.83) | 0.000 % (1.00) | 0.00 | 1.00 | 0.39 |
| HTTP/2 | 158.4 → 158.7 | +0.3 (1.00) | -0.1 % (0.33) | 0.001 % (1.00) | 0.00 | 1.00 | 0.43 |
| MQTT | 159.4 → 159.1 | -0.2 (1.00) | +3.2 % (0.67) | 0.000 % (1.00) | 0.67 | 1.00 | 0.72 |

ΔTh dương nghĩa là redirect nhanh hơn đối chứng. Nhiễu giữa hai lần đối chứng khoảng ±10 % (trial `t2_clean`); đây là chẩn đoán, không đổi ngưỡng đạt của bài. SD của ΔRTT ssh/h2/mqtt: 0.12 / 1.71 / 0.52 ms; SD ΔTh: 1.37 / 4.65 / 4.99 điểm phần trăm.

**Exp1 không mã hóa (Fig. 4):** ΔRTT tại attack ≤3 ms ở one/two/seq không bão hòa: 0.86 / 1.00 / 1.00; bão hòa: 0.00 / 0.00 / 0.00. TB ΔRTT bão hòa one/two/seq: 37.16 / 42.43 / 53.52 ms; SD: 29.69 / 24.31 / 48.98 ms. Tiêu chí từng lượt trong `rounds.csv`.

**Exp2 (Fig. 5):** KPI#2 (VM sẵn sàng) 8.826 ± 1.459 s qua 6 lượt; RSS đỉnh TB 336.4 MB. `rtt_max` gồm gói chờ VM boot theo chế độ blocking.

**Exp4 (Fig. 8):** ΔRTT ≤3 ms không bão hòa / bão hòa: 1.00 / 0.00. ΔRTT TB ± SD: 1.314 ± 0.403 / 99.813 ± 142.041 ms, N=6 mỗi môi trường.

Ngưỡng3 ms ở cột analyzer của **Exp1 không mã hóa/Exp4 bão hòa** chỉ là chỉ số
chẩn đoán: bài mô tả spike/dao động khi bão hòa, không yêu cầu đường này phẳng
≤3 ms. Không lấy riêng cột đó để kết luận bão hòa thất bại; phải so cả latency,
CPU/RAM và tải. Table2 mã hóa vẫn giữ đầy đủ tiêu chí đã nêu, gồm mọi KS p>0.10.

### Lô chạy thay 2026-10-24

Giữ code/config workload, số gói, quota giả lập Pi, VM profile basic; không build/pull image, không pin CPU, không dừng task nền dự án khác. Thay đổi vận hành đã được user duyệt: NTP guest dừng trong phiên đo, giữ Hyper-V + `hyperv_clocksource_tsc_page`, chờ ổn định 60 s và kiểm 120 s trước đo. Cả 5 lượt mới có probe đồng hồ suốt lượt: 0 bước nhảy, tốc độ đạt gate vận hành ([findings.md](findings.md)). NTP tự bật lại khi lô kết thúc.

| Phép đo | CPU host cũ → mới (%, mọi mẫu) | Kết quả cũ → mới |
|---|---|---|
| Exp4 `one_nosat_r2` | 22.09 → 3.09 | ΔRTT tại attack 4.748 → 1.847 ms; đạt ≤3 ms |
| Exp4 `one_sat_r2` | 25.76 → 5.95 | ΔRTT tại attack 499.421 → 27.546 ms; vẫn trượt ≤3 ms |
| Exp1 `seq_sat_r2` | 35.18 → 15.35 | ΔRTT tại attack 3748.380 → 23.335 ms; vẫn trượt ≤3 ms |
| Exp1 TLS `mqtt_r3` redirect | 21.01 → 4.24 | dRTT +0.924 → −0.885 ms; ΔTh +9.45 → +9.17 %; throughput/KS vẫn trượt |
| Exp1 TLS control `h2_r3` | 24.60 → 4.05 | Cặp với redirect `h2_r3` không đổi: dRTT −7.594 → +1.214 ms; ΔTh +15.38 → −4.54 %; throughput/KS vẫn trượt |

Các lượt thay giữ alert/redirect đúng, không mất gói/RST; phiên MQTT tiếp tục. H2 control vẫn chỉ ghi alert. Kiểm 97 file bản cũ khớp SHA-256; metadata tham số workload cũ/mới khớp. Chênh lệch này chưa tách riêng tác động CPU với thay đổi vận hành đồng hồ, chưa chứng minh cô lập hoàn toàn khi có task nền.

Bằng chứng: `results/logs/measurement_20261024/{rerun_manifest,rerun_audit,rerun_conditions}.json`, `rerun_comparison.csv`, `rerun_*_clock.jsonl`. Bản cũ: `results/trial/<exp>/host_load_20261024/`; ghép TLS vẫn theo cùng `<proto>_r<k>`.

## Exp3 — Honeydata

Đối chứng trên corpus v2 (không phải LLM): baseline Faker FC 0.990, SS_doc 0.929 — nằm trong dải SS 0.90–0.93 của bài (trên corpus v1 chỉ 0.64, xem fidelity-audit).

Trung bình 2 lần sinh × 1000 tài liệu (`results/official/exp3/v2/run{1,2}/summary.json`; CC = BERT, câu thứ i, tách theo dấu câu; giá trị từng run trong ngoặc):

| Model | FC | CC | SS_doc | SS_corpus | Rò PII | Tài liệu còn placeholder |
|---|---|---|---|---|---|---|
| Llama3 8B (bài) | 0.905 | 0.891 | 0.933 | | | |
| Llama-3-8B-Instruct (Kaggle vLLM) | 0.823 | 0.818 (0.820/0.817) | 0.919 | 0.944 | 5.88e-5 | 530 / 504 |
| GPT-3.5 (bài) | 0.881 | 0.859 | 0.897 | | | |
| gpt-oss-20b (Kaggle llama.cpp, thay GPT-3.5) | 0.906 | 0.747 (0.751/0.744) | 0.925 | 0.946 | 0.000 | 59 / 63 |
| Gemini 1.5 Pro (bài) | 0.897 | 0.881 | 0.921 | | | |
| Gemini 3.5 Flash-Lite (thay Gemini 1.5 Pro) | 0.955 | 0.883 (0.882/0.885) | 0.922 | 0.942 | 9.38e-5 | 16 / 11 |
| Faker (đối chứng) | 0.990 | 0.915 | 0.929 | 0.980 | 0.000 | 0 |

Fig. 6 đã cập nhật đủ model (trung bình 2 run); không vẽ SS_doc bài thành SS_corpus: `results/official/exp3/v2/fig6.png`.
Llama-3 thấp hơn bài ~0.08 FC / ~0.07 CC; gpt-oss CC thấp hơn ~0.11. Gemini thay thế
có CC/SS gần bài và FC cao hơn; không coi là tái chạy cùng model Gemini 1.5 Pro.
Run 1 Gemini giữ nguyên 1001 dòng gồm lỗi cũ, builder/evaluator lấy thành công cuối
cho đủ 1000 ID; run 2 có 1000/1000, không lỗi. Không xóa dữ liệu gốc để qua assert.
Trial hậu xử lý/prompt mới: [results-trial.md](results-trial.md), không trộn điểm trial
với bảng baseline này.

Cột rò PII đo **trùng nguyên văn** với giá trị nhạy cảm gốc. Audit 5 lần trùng NAME
của Gemini/Llama cho thấy chuỗi đó không nằm trong sanitized template; chưa rõ
nguồn trùng, không tự xem đây là bằng chứng PII gốc đã được gửi vào model.
[Audit](../results/trial/exp3/fields_full_20261026/baseline_literal_overlap_audit.json).

## Exp3 — cohort cải tiến được chọn 2026-10-26

Nguồn chính: [README và cơ chế ngoài bài](../results/official/exp3/fields_sentence_style/README.md),
[trial đầy đủ](../results/trial/exp3/fields_full_20261026/README.md).
Chọn JSON-fields + parser + exact template renderer + typed Faker fallback +
quy tắc kết câu theo trường gốc; **không phải điểm LLM thuần**, không trộn với
bảng faithful phía trên. Hai model đều2×1000, không bỏ ID; đủ kiểm900 ID ngoài pilot.

| Phương án | FC | CC | SS_doc | CC trên900 ID ngoài pilot |
|---|---:|---:|---:|---:|
| Llama faithful, chấm lại | 0.823 | 0.818 | 0.919 | 0.819 |
| Llama + pipeline | **0.988** | **0.950** | **0.925** | **0.950** |
| gpt-oss faithful, chấm lại | 0.906 | 0.747 | 0.925 | 0.747 |
| gpt-oss + pipeline | **0.987** | **0.950** | 0.922 | **0.950** |
| Faker + cùng renderer/style | 0.991 | 0.951 | 0.929 | 0.951 |

Hybrid không còn placeholder/literal PII overlap. Model fields Llama85.83/86.04%,
gpt-oss99.07/99.19%; còn lại fallback công khai. GPT SS giảm0.003208 so faithful.
Faker-style control ngang/hơn, nên không có bằng chứng LLM tốt hơn control trên
bộ metric này. Thân/template/căn câu là đóng góp quan trọng của phần mềm.
Faker là một control deterministic lặp hai file, không phải hai replicate độc lập.
Giới hạn đa dạng trường giả/quan hệ nghiệp vụ không được bộ điểm này chứng minh.

## Exp3 — Qwen3-8B bổ sung, cohort cải tiến được chọn

[Official](../results/official/exp3/qwen3_fields_sentence_style/README.md),
[trial/raw/paired audit](../results/trial/exp3/qwen3_full_20261026/README.md).
Qwen là model thêm ngoài paper, đủ hai run×1000 cho cả faithful và hybrid;
chỉ chọn hybrid làm cohort cải tiến Qwen, faithful là đối chứng. Cùng frozen
processing/parser/typedfallback/sentence-style, metric/encoder không đổi,
faithful và năm control chấm cùng runtime.

| Qwen3-8B, TB hai run | FC | CC | SS_doc | Placeholder còn, run1/run2 |
|---|---:|---:|---:|---:|
| Faithful (đối chứng) |0.733350|0.914873|0.942107|845/862|
| Pipeline hybrid được chọn |**0.986380**|**0.945884**|**0.925162**|0/0|

Ngoài100ID thiết kế: hybrid0.986306/0.945536/0.925203. Tỷ lệ model94.38/94.26%,
còn lại typedFaker;0literaloverlap. SSgiảm0.016945, không che tradeoff;
faithful còn nhiều placeholder nên SS cao không đủ chứng minh thay PII đạt.
Faker-style cùngruntime0.990568/0.950698/0.929181 ngang/hơn, chưa có ưu thếLLM.
PHONEunique9.55/9.25% trên2000field/run; không coi macro cao là realism/diversity.
Không có mốc Qwen trong bài để gọi tái lập cùng model.

Constrainedpilot2×100/model đã chấm, **không chọn**: LlamaCC giảm0.007595;
QwenCC tăng0.000841 nhưng fallback tăng, diversityPHONE giảm. Chi tiết ở
[trial](../results/trial/exp3/constrained_json_20261026/README.md).
Directbootfull mới vẫntrial (RSS tăng, mộtcặp khôngnhanhhơn, TCP retranscòn);
ICMPcache mới vẫntrial vì CPUlab/host tăng và chưa cóDAQdrop. [Bản đồ](results-trial.md).

Cập nhật tối27/10:22lượt cấu hình/phépđo mới và45lượtMQTT tái phân tích giữtrial;
[KSfresh](analysis/ks-fresh-confirmation-20261027.md) xác nhận khácsampledefinition
đổi kết luận, chưa đủ chọn metric/official khác. Bộ kết quả chính thức không đổi.
