# Tổng hợp phiên — 2026-11-17 07:10 UTC+7

Đã chốt job theo giờ; lab/container dừng, raw lưu và SHA kiểm lại PASS. Có thể tắt máy.

## Exp2

182/280 lượt hợp lệ, N13/arm; thêm154 lượt phiên này, còn98 (khối14–20). 50 lượt loại do môi trường giữ ngoàiN. Kết thúc theo lịch, chưa hoàn thànhcampaign.

Pause mean ± sampleSD, N13, ms:

| Arm | Pause |
|---|---:|
| Baseline | 4431.123 ± 16.920 |
| Full prepare_70 | 3.089 ± 1.151 |
| Blocking full | 4113.305 ± 18.230 |

Số liệu tạm; chưa kết luận cuối. [Aggregate](../../../../results/official/exp2/partial_combined182_20261117/aggregate.csv), [audit](../exp2/exp2-window-20261117-audit.json); phân tích theo boot tại cùngroot.

## Exp3

Bộ tái sử dụng baseline/full/without_format3model đã audit: [report](../../../../results/official/exp3/baseline_full_ablation_reused_20261117/REPORT.md).
Gemini bổ sung1412/2000raw,706/run; còn588, chưa chấm. Ba project hết quota500/ngày, key còn lại403; reset≈15:01. Cancel07:10 đúng kế hoạch, rawSHAgiữ nguyên; không cần sinh lại1412 lượt.

[Receipt cuối phiên](session-window-20261117-close.json); [bàn giao và bước nối](../../handover.md). Không tự tắt máy, không mở thêm job.
