# Sàng lọc module Exp1 — 20 block, trial

Chọn tổ hợp đầy đủ trước khi chốt ablation. Chưa phải official.
Baseline, T+H+L, H+L, T+L, T+H, T+H+L+clock là các ứng viên; tên folder
ablation/full chỉ là nhãn tạm, chưa chốt phương pháp cuối.

20 lần/cell;26 run/block=520 run. Mỗi ứng viên: seq/nosat paper, two/sat paper,
echo-ID seq/nosat; controls theo cùng engine/load/probe. Seed20261105, thứ tự
xen kẽ ngẫu nhiên trong mỗi block. Một run hai attacker vẫn N=1.

Giữ cùng host/image/CPU/RAM, rule và250request/attacker. Tải sat cố định30nguồn,
2000ICMP request/s,56byte, pacing absolute deadline. Không đổi governor/C-state/NTP.
Source/config/protocol/plan frozen trong manifest/source, allocation kiểm mỗi run;
không sửa source trong manifest khi job chạy. Completed raw được giữ nguyên
nếu resume; incomplete run cần audit, không tự xóa/ghi đè.

Mục đích/endpoint/quy tắc báo cáo khóa ở
experiments/exp1/screening_protocol.json (có trong frozen source). Mean±SD/Nvalid/
Nplanned/failure, paired Student-t95%CI cho continuous/count candidate−reference theo rep/case/env/probe;
boolean dùng Wilson95%CI từng nhánh và discordant pairs, không dùng tCI suy certainty;
đây là exploratory, không khẳng định confirmatory significance trên nhiều metric.
Không dùng CPU savings thay chứng cứ deception; báo mọi latency regression/neutral.

Toàn bộ failure dưới cấu hình khóa vẫn giữ; không lọc điểm đẹp hoặc tăng load
để chứng minh L. Không nhập pilot cũ vào20lượt này. Chỉ sau audit20/cell mới chọn
full rồi thiết kế ablation cuối; official cần lượt mới độc lập.

Runner: python -m experiments.exp1.run --stage screening --out results/trial/exp1/module_screening_20261105
Log: screening.log. Marker chỉ runner hoàn tất; cần audit artefact trước kết luận.

## Đã tạm dừng theo user — 2026-11-05

Job cancelled16:30:10UTC+7 để tắt máy.105run finalize;4block đầy đủ104run là
bảng cân bằngN4,1completed ởblock5 giữ riêng;1run meta chưa finalize giữ raw
và pause_* logs/runtime. Không tính interruption là methodfailure. Không tự
resume từ notification. pause_run_metrics.csv và pause_balanced_aggregate.csv,
pause_verification.json lưu checkpoint; chưa đủ20/cell/chưa chốt full.
Sau reboot dùng root mới do boot_id guard, không tự gộp pre/postboot.

User sau reboot đổi mục tiêu screening còn8/cell;4block đầy đủ ở đây giữ nguyên, thêm4block ở module_screening_20261105_boot2. Manifest520plan cũ là lịch sử, không sửa thành208; phân tích tách boot.
