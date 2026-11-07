# Trial module pilot Exp1 — 2026-11-05

Mục đích: kiểm ứng viên T/H/L và phép đo trước thực nghiệm lặp/chọn full cuối.
23 run, mỗi ứng viên seq/nosat + two/sat + echo-ID seq/nosat; controls tương ứng.
N=1 chỉ smoke/instrumentation; không chọn full/ablation cuối từ pilot này.
Thư mục mang tên ablation hiện chỉ là ứng viên bỏ một nhóm, chưa chốt thiết kế
ablation chính thức. Giữ mọi failure/hồi quy.

Cùng baseline paper+code/rule/pacing/topology, CPU/RAM/image cố định;30 ICMP
sources,56 byte,2000 request/s ở sat. Primary250 request/client; probe echo-ID
bổ sung giống nhau cho mọi ứng viên. Seed20261105.

Runner: python -m experiments.exp1.run --stage pilot --out results/trial/exp1/module_pilot_20261105_v2
manifest/source lưu source/config/images/host boot; allocation.json từng run.
Control mapping riêng; mean±SD/N tại đơn vị run. Success marker chỉ runner
hoàn tất, cần audit artefact trước kết luận module.

Root trước dừng trước workload do nested mountpoint thiếu trong readonly config.
V2 tạo mountpoint trước; đã chạy container thực kiểm mount baseline/full PASS.
Giữ root lỗi và snapshot, không gọi đây là resume/không trộn raw.

## Audit completion

23/23 run,39 source snapshot hashes khớp, allocation/image đúng mọi run;
không exception controller/lab; IDS thấy đủ protected request. Receipt:
verification.json. Các giá trị dưới đây N=1/case; chưa đủ chọn full cuối.

| Ứng viên | Fingerprint TCP | Replay execution trùng seq/nosat | Echo đúng/250 | CPU two/sat | RTTp99 two/sat ms |
|---|---|---:|---:|---:|---:|
| Baseline | đổi, window×128 | 2 | 246 | 99.99% | 501.53 |
| T+H+L | giữ | 0 | 250 | 3.46% | 157.52 |
| H+L (bỏ T) | đổi, window~×1001 | 0 | 250 | 3.37% | 157.74 |
| T+L (bỏ H) | giữ | 2 | 250 | 3.44% | 157.08 |
| T+H (bỏ L) | giữ | 0 | 250 | 55.61% | 153.16 |

H chưa tạo khác biệt reply-ID giữa các engine cải tiến, nhưng bỏ H xuất hiện2
execution trùng và2 server repeated-start-seq, so0 ở T+H+L. Không gộp replay
backend với lỗi reply trùng ở client. Baseline primary seq nhận đủ250 reply
cố định dù backend thiếu203/231; echo xác nhận4 reply sai ID.

L giảm CPU/PacketIn rõ; **chưa thấy cải thiện RTT** so T+H dưới cùng load.
Control reactive/full CPU54.26%/3.13%, RTTp99152.22/156.26ms; không dùng CPU
để thay thế chứng cứ deception bên attacker, không tăng load để tạo lợi ích.

Đồng hồ timestamp ở T+H+L còn residual khoảng−3..−5.5ms sau cut; control full
khoảng0..−0.34ms. Diagnostic dùng clock slope học từ pre, modulo32-bit và loại1s
quanh cut; timestamp_clock_audit.json. Đây là dấu vết cần kiểm thêm; thử ứng
viên ts_wallclock sẵn có trước khi chọn. Không tự thêm vào full cuối.

IDS DAQ counters **không biết** ở23/23 dù bật env: image cũ không chứa nhánh
instrumentation trong run.sh. Không coi unknown là0drop. Cohort kế mount
ids/run.sh hiện hành vào cùng image để lưu final counters, áp như nhau mọi nhánh.
Primary/rule/CPU/RAM và imageIDs giữ nguyên, pilot cũ giữ nguyên snapshot.
