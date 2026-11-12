# Exp1 plaintext — ablation chính thức N20/cell

840 lượt/20 matched blocks, 6 segment qua 4 boot; 420 ablation +140 fresh full reference +280 controls. Không nhập pilot hoặc full280 cũ. 105 raw partial ngoài N được giữ ở trial.

[Raw re-audit PASS](completion_audit.json), [lineage](continuation_receipt.json), [metric từng lượt](campaign_run_metrics.csv), [PNG](ablation.png), [PDF](ablation.pdf).

Mean±sampleSD theo lượt; two-attacker vẫn N=1. CI95% Student-t paired của ablation−full cùng rep/case/env/probe. Boolean dùng Wilson theo cell và paired discordance; không dùng Wilson biên làm CI hiệu ứng. N/A giữ unknown; CI suy biến được đánh dấu trong CSV. Nhiều endpoint/tham chiếu chung: phân tích exploratory, không tuyên bố kiểm định confirmatory.

Boot N4/N7/N5/N4; segment N4/N5/N2/N3/N2/N4. IRQ crossboot theo policy đã chốt; guard trong boot exact. 59 source chung giữ nguyên; scheduler root1 chỉ khác allowlist continuation ablation, đã kiểm exact diff. T* gồm T+Clock, không suy ra đóng góp Clock riêng.

## Correctness và transport

| Nhánh | Route /140 | Alert /140 | Echo-ID /20 | Header đổi /140 | Backend thiếu | Nhận dư | Reply-ID sai | RST |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Full | 140 | 140 | 20 | 0 | 0 | 0 | 0 | 0 |
| No T* | 140 | 140 | 20 | 140 | 0 | 0 | 0 | 0 |
| No H | 140 | 140 | 20 | 0 | 0 | 240 | 0 | 0 |
| No L | 140 | 140 | 20 | 0 | 0 | 0 | 0 | 0 |

Tổng140 gồm6 primary cells và echo probe; là số đếm mô tả. Wilson tính riêng N20/cell, không giả định140 lượt độc lập qua case trong cùng block.

## Timing và tài nguyên

| Case | Nhánh | p99 ms mean±SD | Δp99 với own control ms mean±SD | CPU% mean±SD | RSS MiB mean±SD |
|---|---|---:|---:|---:|---:|
| one/nosat | Full | 157.129±0.451 | 0.514±0.278 | 2.842±0.591 | 49.955±0.150 |
| one/nosat | No T* | 157.065±0.538 | 0.450±0.370 | 2.847±0.587 | 49.990±0.112 |
| one/nosat | No H | 156.970±0.563 | 0.355±0.469 | 2.820±0.602 | 50.000±0.112 |
| one/nosat | No L | 157.137±0.488 | 0.792±0.517 | 2.935±0.545 | 49.960±0.131 |
| one/sat | Full | 155.594±0.238 | 0.551±0.205 | 2.708±0.210 | 50.110±0.152 |
| one/sat | No T* | 155.402±0.739 | 0.358±0.735 | 2.585±0.450 | 50.045±0.136 |
| one/sat | No H | 155.421±0.307 | 0.377±0.236 | 2.526±0.403 | 50.060±0.135 |
| one/sat | No L | 151.991±0.284 | 0.308±0.353 | 61.955±1.955 | 50.390±0.102 |
| two/nosat | Full | 158.533±0.503 | 1.051±0.521 | 3.670±0.636 | 50.040±0.157 |
| two/nosat | No T* | 158.355±0.472 | 0.873±0.533 | 3.634±0.627 | 49.985±0.157 |
| two/nosat | No H | 158.247±0.711 | 0.766±0.535 | 3.397±0.804 | 50.045±0.157 |
| two/nosat | No L | 158.539±0.525 | 0.990±0.442 | 3.665±0.596 | 50.105±0.154 |
| two/sat | Full | 157.308±0.432 | 1.157±0.513 | 3.311±0.322 | 50.135±0.150 |
| two/sat | No T* | 156.947±0.305 | 0.796±0.323 | 3.229±0.395 | 50.105±0.170 |
| two/sat | No H | 157.108±0.395 | 0.957±0.346 | 3.271±0.356 | 50.105±0.119 |
| two/sat | No L | 153.120±3.141 | 1.011±3.119 | 62.255±1.916 | 50.365±0.142 |
| seq/nosat | Full | 156.937±1.130 | 0.501±1.001 | 2.745±0.678 | 49.980±0.140 |
| seq/nosat | No T* | 156.990±1.275 | 0.554±1.077 | 2.779±0.733 | 49.985±0.157 |
| seq/nosat | No H | 156.752±1.147 | 0.316±0.971 | 2.592±0.774 | 49.925±0.085 |
| seq/nosat | No L | 157.397±0.744 | 0.790±0.518 | 2.965±0.586 | 50.045±0.143 |
| seq/sat | Full | 155.872±0.403 | 0.842±0.398 | 2.659±0.301 | 50.090±0.137 |
| seq/sat | No T* | 155.865±0.472 | 0.836±0.434 | 2.631±0.325 | 50.055±0.132 |
| seq/sat | No H | 155.579±0.204 | 0.550±0.289 | 2.616±0.313 | 50.060±0.173 |
| seq/sat | No L | 152.097±0.225 | 0.325±0.385 | 62.587±1.618 | 50.350±0.089 |

## Hiệu ứng paired chính

| Nhóm bỏ | Case | Metric | N pairs | Ablation−full | CI95% |
|---|---|---|---:|---:|---|
| without_transport | one/nosat | post_missing_timestamp_fraction | 20 | 1.000 | [1.000, 1.000] (suy biến) |
| without_handover | one/nosat | backend_duplicate_executions | 20 | 1.000 | [1.000, 1.000] (suy biến) |
| without_isolation | one/nosat | rtt_p99_worst_client | 20 | 0.009 | [-0.139, 0.157] |
| without_isolation | one/nosat | ctrl_cpu_mean | 20 | 0.093 | [-0.065, 0.251] |
| without_isolation | one/nosat | p99_minus_control_ms | 20 | 0.278 | [-0.020, 0.577] |
| without_transport | one/sat | post_missing_timestamp_fraction | 20 | 1.000 | [1.000, 1.000] (suy biến) |
| without_handover | one/sat | backend_duplicate_executions | 20 | 1.000 | [1.000, 1.000] (suy biến) |
| without_isolation | one/sat | rtt_p99_worst_client | 20 | -3.603 | [-3.753, -3.454] |
| without_isolation | one/sat | ctrl_cpu_mean | 20 | 59.247 | [58.316, 60.177] |
| without_isolation | one/sat | p99_minus_control_ms | 20 | -0.243 | [-0.431, -0.054] |
| without_transport | seq/nosat | post_missing_timestamp_fraction | 20 | 1.000 | [1.000, 1.000] (suy biến) |
| without_handover | seq/nosat | backend_duplicate_executions | 20 | 2.000 | [2.000, 2.000] (suy biến) |
| without_isolation | seq/nosat | rtt_p99_worst_client | 20 | 0.461 | [-0.029, 0.950] |
| without_isolation | seq/nosat | ctrl_cpu_mean | 20 | 0.220 | [0.050, 0.391] |
| without_isolation | seq/nosat | p99_minus_control_ms | 20 | 0.289 | [-0.215, 0.793] |
| without_transport | seq/sat | post_missing_timestamp_fraction | 20 | 1.000 | [1.000, 1.000] (suy biến) |
| without_handover | seq/sat | backend_duplicate_executions | 20 | 2.000 | [2.000, 2.000] (suy biến) |
| without_isolation | seq/sat | rtt_p99_worst_client | 20 | -3.775 | [-3.948, -3.601] |
| without_isolation | seq/sat | ctrl_cpu_mean | 20 | 59.928 | [59.224, 60.631] |
| without_isolation | seq/sat | p99_minus_control_ms | 20 | -0.518 | [-0.789, -0.247] |
| without_transport | two/nosat | post_missing_timestamp_fraction | 20 | 1.000 | [1.000, 1.000] (suy biến) |
| without_handover | two/nosat | backend_duplicate_executions | 20 | 2.000 | [2.000, 2.000] (suy biến) |
| without_isolation | two/nosat | rtt_p99_worst_client | 20 | 0.005 | [-0.158, 0.169] |
| without_isolation | two/nosat | ctrl_cpu_mean | 20 | -0.005 | [-0.117, 0.108] |
| without_isolation | two/nosat | p99_minus_control_ms | 20 | -0.062 | [-0.307, 0.184] |
| without_transport | two/sat | post_missing_timestamp_fraction | 20 | 1.000 | [1.000, 1.000] (suy biến) |
| without_handover | two/sat | backend_duplicate_executions | 20 | 2.000 | [2.000, 2.000] (suy biến) |
| without_isolation | two/sat | rtt_p99_worst_client | 20 | -4.188 | [-5.579, -2.797] |
| without_isolation | two/sat | ctrl_cpu_mean | 20 | 58.943 | [57.976, 59.911] |
| without_isolation | two/sat | p99_minus_control_ms | 20 | -0.145 | [-1.514, 1.223] |

## Dữ liệu đầy đủ và giới hạn

[Mean±SD/N combined/by boot/by segment](ablation_aggregate.csv); [Wilson rates/unknown](ablation_rates.csv); [paired CI mọi metric](ablation_paired_contrasts.csv); [paired Boolean discordance](ablation_paired_discordance.csv). Bao gồm metric T*/Clock/H/L, controls, raw/own-control timing và CPU/RAM. Control của noL là reactive, các nhánh còn lại dùng full control; own-control-adjusted contrast trừ hai loại control khi so noL với full.

Độ phủ PCAP/IDS và DAQ/PPS đã audit. Không loại admitted method failures. Duplicate execution là proxy số request được backend nhận, không chứng minh side effect nghiệp vụ. Header signature không phải mọi dấu vết fingerprint; một workload không chứng minh mọi ứng dụng. Thời điểm/boot/source scheduler khác được ghi rõ; paired within-block giảm nhiễu, không chứng minh không còn ảnh hưởng tải/nhiệt/LLC/DRAM. Thermal chỉ phục vụ operational audit, không nằm bảng/plot chính thức.

## Diễn giải đóng góp và tradeoff

T*: bỏ nhóm làm header signature đổi ở140/140 lượt, full0/140. Giữ T* để giảm dấu vết transport; contrast gộp T+Clock không xác nhận Clock riêng. Không quy N/A timestamp thành clock residual bằng0.

H: bỏ nhóm tạo240 lần backend nhận request dư, full0; vẫn20/20 echo-ID đúng và không thiếu request. Giữ H vì loại replay dư trong pipeline, không tuyên bố echo-ID fail khi H-off hoặc side effect nghiệp vụ đã xảy ra.

L: có tải, bỏ nhóm tăng CPU từ2.66–3.31% lên61.95–62.59% một logical CPU và thêm≈4000 PacketIn/s. Giữ L vì lợi ích tài nguyên rõ. Tradeoff: full có p99 cao hơn noL≈3.60–4.19ms; own-control-adjusted full cao hơn≈0.15–0.52ms, CI khác0 ởone/seq trong phân tích exploratory. Không kết luận L cải thiện latency hay deception chỉ từ tiết kiệm CPU.

Controller traceback ghi nhận: 0; outcomes complete/exit0: True. Các lựa chọn trên là kết luận từ workload đã đo; không thay source/config hoặc chạy thêm cohort.
