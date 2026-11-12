> **Đính chính 2026-11-12:** số retrans0,931%/0,035% bên dưới bị analyzerhighwater đếm nhầm out-of-order. Overlapbyte thật0/0; H2 chỉ trượtTh. [Đính chính và số mới](CORRECTION.md). KS hiện chỉ mô tả, không làngưỡngđạt. Nội dung gốc giữ ở [REPORT.pre_correction.md](REPORT.pre_correction.md).

# B1 baseline smoke — 2026-11-12

**6/6 lượt đủ artifact; CRIU thành công và phiên tiếp tục 3/3, RST=0.
H2 trượt throughput/retrans; chưa kết luận stealth.** Trial N1/cell,
không nhập official hoặc cohort cũ. [Protocol](README.md).

Job `rcd-exp1-spe-baseline-smoke-20261112` succeeded16:29:44 UTC+7,
exit0/marker. [Pipeline audit](completion_audit.json),
[kiểm lại raw và tính lại metric](post_completion_audit.json),
[SHA171 artifacts](artifact_hashes.json), [source/plan71SHA](manifest.json).
Ba container đã dừng, OOMfalse; exit137/255 của container sau stop
không phải exit workload: cả6 lab invocation exit0.

## Kết quả từng cặp

Δ = B1 − control; throughputΔ% = 100×(B1/control−1).
RTT là median TCP timestamp echo; Th là payload bulk Mbit/s trên cửa sổ20s
từ handover_done, control cùng offset từ đầu flow. Không phải RTT trước/sau
trong cùng một phiên. N=1 nên SD/CI=N/A.

| Giao thức | RTT control→B1, ms | ΔRTT, ms | Th control→B1, Mbit/s | ΔTh | Retrans control→B1 | KS D |
|---|---:|---:|---:|---:|---:|---:|
| SSH-in-TLS | 152,188→152,094 | −0,094 | 9,563→9,570 | +0,067% | 0→0% | 0,076 |
| H2 TLS | 200,771→200,545 | −0,226 | 49,733→48,687 | **−2,104%** | **0,035→0,931%** | 0,282 |
| MQTT QoS0 | 160,285→160,491 | +0,206 | 1,231538→1,231515 | −0,0019% | 0→0% | 0,072 |

Retrans theo `wire.py`: packet bulk bắt đầu dưới byte cao nhất đã thấy,
cho phép resegmentation/seqwrap; cửa sổ20s từ handover_done−0,3s để tính cả
held packets rời sớm hơn event. Có thể gồm reordered packets; đây không phải
số TCP-retrans được xác nhận bằng trace kernel.
Analyzer exact-seq cũ báo0% cả3; giữ nguyên [metrics](metrics.json) và
[rounds](redirect/rounds.csv), không ghi đè số này bằng cách đếm bổ sung.
Số đối chiếu byte-range ở [wire.json](wire.json): H2 796 packet so control30.

Ngưỡng tham chiếu: |ΔTh|≤2%, |ΔRTT|≤3ms, retrans<0,2%.
H2 trượt throughput và byte-range retrans; SSH/MQTT đạt các ngưỡng hiệu năng
trong duy nhất cặp đã đo. Không có loại mẫu hoặc retry theo outcome.

## CRIU, session và ứng dụng

CRIU dump/restore log xác nhận thành công3/3; mỗi redirect có đúng1
handover_start/1handover_done, control không handover. Alert đầu khớp PSH/ACK
thứ100 tại tap attacker3/3; `c2s_pkts` controller không đồng nghĩa chỉ số này.
Repeated alerts vẫn được log nhưng không kích hoạt migration thêm.

| Giao thức | Dump + restore | Phiên còn sau handover |
|---|---:|---:|
| SSH-in-TLS | 60+40=100ms | 57,47s |
| H2 TLS | 83+34=117ms | 51,75s |
| MQTT | 54+24=78ms | 44,64s |

Thời gian trên cộng checkpoint phases, **không phải toàn bộ khoảng dừng hay
latency handover**. SSH client exit124 do workload `timeout60`, cả control/B1;
không coi là harness timeout. H2 completed1319/1330 request B1/control,failed0,
nhưng started1335/1346:16 request đang dở mỗi nhánh khi hết duration.
MQTT publish8700 message mỗi nhánh; QoS0 không chứng minh broker consume toàn bộ.

Session continuity theo TCP flow tồn tại tới gần cuối workload, RST0;
không phải kiểm tra đầy đủ trạng thái/nội dung ứng dụng. PCAP snaplen96,
không đủ xác minh mọi payload sau handover là honeydata khác nội dung thật.
MQTT ở setup này không mã hóa.

## H2: segment524 thoáng qua, không suy nguyên nhân từ mode

Mode payload server trước/sau handover đều1448, giống control. Chia thời gian
offline, không thay metric primary, thấy:

| Khoảng sau handover_done | Packet payload server | Phổ biến nhất |
|---|---:|---|
| 0–0,1s | 340 | 1448byte:340 |
| 0,1–0,5s | 2155 | **524byte:2155** |
| 0,5–1s | 1887 | 1448byte:1835;524byte:6 |
| 1–5s | 16743 | 1448byte:16649 |
| 5–20s | 64399 | 1448byte:64399 |

Quan sát này khác độ dài524 kéo dài ở pilot cũ. Không có socket `ss` trace trong
lượt hiện tại; chưa chứng minh vì sao tự đổi segment, hoặc toàn bộ ΔTh do MSS.
Không thêm can thiệp MTU/MSS vào B1.

## KS và giới hạn vận hành

[KS](ks.json) khóa500IPI đầu sau handover, control cùng offset. Mỗi protocol
đủ501packet sau handover. Chỉ1control/ô<6 nên empiricalp/detection/Wilson=N/A;
D chỉ mô tả. SciPy p và every-window ở analyzer là tham khảo, không thay verdict
đã khóa: SSH/H2 trượt every-window, MQTT đạt trong cặp này.

Raw audit đối chiếu71SHA source hiện tại/snapshot,171SHA artifact,meta6,
images/allocation/swap/CLI/profile/16hostpolicy/IRQ/budget/admission và logs CRIU.
Tính lại metrics/KS/wire từ PCAP khớp artifact. Không sửa source/config/metric.

Cả6 lab có warning Mininet `Error setting resource limits`; allocation Docker
đúng, chưa đo nguyên nhân warning. Policy kiểm trước/sau, không loại trừ mọi
drift thoáng qua; raw telemetry nhiệt giữ ở operational audit.
N1 chưa chứng minh ổn định hoặc quy kết causal. Không tự mở campaign tiếp.
