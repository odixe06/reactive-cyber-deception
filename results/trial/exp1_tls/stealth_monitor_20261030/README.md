# P6b — stealth monitor, đánh giá offline — 2026-10-30

Nhóm **đổi pipeline** (module đề xuất cho IDS mirror/controller, ngoài bài). Chỉ đánh giá offline trên 18
PCAP của [H2 calibration](../h2_loadcalibration_20261027/README.md); chưa nối vào controller.
`PYTHONPATH=. $PY scripts/eval_stealth_monitor_20261030.py` → `monitor.json`.

**Lý do:** [nguyên nhân KS](../../../../docs/analysis/ks-root-cause-20261030.md): cùng flow, cửa sổ gần nhau
gần như dừng; frontend dừng hơn Attacker. Một monitor so *cùng flow* trước/sau sự kiện, hiệu chỉnh bằng
placebo, có thể nhận ra dấu vết timing mà tiêu chí cross-run không tách được khỏi nền.

**Thống kê:** r = tỉ lệ cửa sổ 500 IPI trong [handover, +20 s] có KS p≤.10 so với 500 IPI ngay trước alert.
Ngưỡng = max r của các flow placebo khác (leave-one-out, 12 control). Positive control: cộng U(0,J) µs
i.i.d. vào timestamp sau sự kiện của control (J=5/10/20/50), và dịch hằng số 2 ms.

| | Attacker | Frontend |
|---|---|---|
| False alarm trên placebo | 1/12 | 1/12 |
| Phát hiện jitter 5 / 10 / 20 / 50 µs | 11/12, 12/12, 12/12, 12/12 | 12/12 ×4 |
| Dịch hằng số 2 ms | 1/12 (KS mù với dịch hằng số) | 1/12 |
| Cờ trên redirect thật | **0/6** (r .09–.46, nằm trong dải placebo .10–.67) | **2/6** (r .79, .21 > dải placebo .02–.15) |

Monitor nhạy tới jitter thêm 5 µs. Redirect thật không bị cờ ở phía attacker; frontend thấy dấu ở 2/6 lượt.
**Giới hạn:** jitter tổng hợp i.i.d. đơn giản hơn chế độ jitter thật; 12 placebo nên ngưỡng thô; dịch
hằng số (RTT) cần metric RTT riêng, không phải KS. Chưa đo độ trễ phát hiện/online cost hay rollback.
