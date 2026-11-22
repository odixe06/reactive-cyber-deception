# Tiến độ Exp1 khi tạm dừng — 2026-11-05

User yêu cầu tạm dừng để tắt máy. Chỉ tiếp tục khi user yêu cầu; không chọn full/
ablation trước khi đủ dữ liệu. Tất cả dữ liệu dưới đây là **trial**.

## Cấu hình và source

Baseline nhập TCP core tác giả nguyên SHA256, adapter theo paper; paper ưu tiên
khi thông số xung đột. Rule riêng attacker/SID vẫn by_dst/count100/seconds60;
hiệu chuẩn20/arm chọn lịch sát paper (separate20/20, shared0/20). Payload gốc,
250request/client, request kế ngay sau reply, cùng workload/rule/metric ở các nhánh.
6tình huống vẫn là đích official cuối, chưa mở campaign đó.

Ngân sách cố định: controllerCPU2/2GiB; labCPU4–7/6GiB; IDSCPU4–7/1GiB,
CPU3 không cấp thành phần khác; không đổi governor/C-state/NTP. ICMP30nguồn,
2000request/s,56byte, absolute deadline; image IDs giữ nguyên calibration.

Source/config/Compose đã gom experiments/exp1 và exp1_spe. Script/config đã
thay thế vào archive; AGENTS/CLAUDE không đọc archive mặc định. Context/index
rút gọn.130tests đã qua trước khi mở screening.

## Đã chạy/đã kiểm

- Pilot module23 và TSclock6 đã audit source/image/resource/raw/coverage riêng.
- Screening20block×26run=520: **105run finalize**,45source snapshot hashes khớp;
  recompute integrity và allocation/image khớp cho105run. Bốn block đầy đủr1–r4
  gồm104run, dùng làm bảng cân bằng **N=4 mỗi cell** bên dưới. Một baseline/two_sat_r5
  đã hoàn tất, lưu ngoài bảng cân bằng; không loại vì outcome.
- baseline/seq_nosat_r5 có meta/250RTT rows nhưng runner chưa finalize lúc dừng;
  giữ raw và pause_runtime/logs riêng, không tính vào105. Đây là dừng theo user,
  không gán lỗi phương pháp. Chưa đủ20lượt/cell.
-105run: không exception controller, DAQ counters known/drop0, PCAP/IDS không
  thiếu protected request; actualICMP≥99.9986% nominal; clock-step max0.084ms.
  Lịchalert baseline/two_sat_r2 không khớp các logical requestID100/200: giữ trong
  cohort, chưa quy nguyên nhân/không sửa rule để cứu điểm.

## Kết quả cân bằng hiện tại (mean ± sample SD)

| Vấn đề | Không có kỹ thuật/ứng viên đối chiếu | Có kỹ thuật/ứng viên đối chiếu | Giới hạn |
|---|---|---|---|
| T: fingerprint TCP | Bỏ T: đổi ở mọi run đã đo | Giữ T: không đổi trên metric đang đo | Chưa chứng minh che mọi fingerprint |
| H: execution trùng, seq/nosat | Bỏ H: 2.00 ± 0.00/run | Có H: 0.00 ± 0.00/run | Echo-ID các engine cải tiến đều đúng; không suy rare-error bằng0 |
| L: CPU controller, two/sat | 53.23 ± 2.84% | 3.02 ± 0.34% | Tiết kiệm CPU; chưa thấy cải thiện RTT |
| L: RTTp99 worst-client, two/sat | 153.57 ± 1.45ms | 157.34 ± 0.35ms | L hiện RTT cao hơn; báo nguyên trạng |
| Clock: TS residual, seq/nosat | 4.07 ± 1.86ms | 1.86 ± 0.72ms | N4, chưa chọn module |
| Clock: TS residual, two/sat | 4.34 ± 0.54ms | 0.74 ± 0.69ms | N4, cần đo đủ |

Baseline echo-ID: 3.00 ± 2.00 reply sai/250; các ứng
viên cải tiến chưa thấy sai ID trong4lượt/cell. Reply cố định ở primary không
đủ xác nhận tính đúng ứng dụng. Không gọi N4 là bằng chứng cuối hoặc chọn riêng
cell đẹp. CI/so sánh cuối theo protocol sau đủ dữ liệu; bảng này mô tả tạm.

## Dữ liệu và tiếp tục

[Raw/README](../../results/trial/exp1/module_screening_20261105/README.md),
[pause verification](../../results/trial/exp1/module_screening_20261105/pause_verification.json),
[105run metrics](../../results/trial/exp1/module_screening_20261105/pause_run_metrics.csv),
[mean/SD/N4](../../results/trial/exp1/module_screening_20261105/pause_balanced_aggregate.csv),
[receipt dừng](../operation/receipts/sessions/session-pause-20261105.json).

Job cancelled16:30:10UTC+7 theo user; controller/IDS/lab stopped, Mininet clean.
Không tự chạy lại. Sau reboot, manifest cũ khóa boot_id: dùng root mới, kiểm
cùng hardware/image/profile/source trước đo, không âm thầm nối/gộp cohort.
Bốn block cũ bảo toàn để tham khảo/đối chiếu; cách dùng pre/postboot cần xác
định trước mở phiên đo tiếp. Ưu tiên đủ20/cell cùng boot nếu cần tính đồng nhất.

Thứ tự vẫn: thực nghiệm module đủ lặp → chọn tổ hợp đầy đủ → chốt ablation →
chạy official mới độc lập đủ6ca/probe/control. Phạm vi đang chờ user resume ở
[bàn giao](../operation/handover.md). Source/docs lưu local, chưa commit/push.
