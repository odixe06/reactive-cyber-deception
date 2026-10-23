# Kết quả chính thức

Chỉ các lượt chạy theo cấu hình đã rà soát độ trung thành với bài ([fidelity-audit.md](fidelity-audit.md), chốt 2026-10-21) là kết quả chính thức. Các lượt trước đó chỉ kiểm tra hệ thống hoạt động: [results-trial.md](results-trial.md) (dữ liệu `results/trial/`).

Mỗi bảng báo **giá trị trung bình** qua các lần thử, kèm độ lệch chuẩn và tỉ lệ lần thử đạt từng tiêu chí của bài; số liệu từng lần nằm cạnh dữ liệu thô (`results/official/exp*/rounds.csv`). Cách chạy lại: [runbook.md](runbook.md).

## Dữ liệu

Mọi kết quả chính thức nằm trong **`results/official/`** (bản đồ thư mục: [results/official/README.md](../results/official/README.md)); lượt thử và lần chạy sai kỹ thuật: `results/trial/` ([README](../results/trial/README.md), [results-trial.md](results-trial.md)).

| Thực nghiệm | Dữ liệu | Đối chứng |
|---|---|---|
| Exp1 không mã hóa (Fig. 4) | `results/official/exp1/` | — (ca `_hscut`: bắt tay lúc cắt, so sánh nội bộ) |
| Exp1 mã hóa (Table 2) | `results/official/exp1_tls/` (redirect, live migration VM) | `results/official/exp1_tls_ctrl/` (alert chỉ ghi): "pre" của Table 2, ghép theo `<proto>_r<k>` |
| Exp2 (Fig. 5) | `results/official/exp2/` | — |
| Exp3 (Fig. 6) | `results/official/exp3/v2/run{1,2}/` | `baseline__faker` (không LLM) |
| Exp4 (Fig. 8) | `results/official/exp4/` | — |

## Tiến độ

| Thực nghiệm | Cấu hình chính thức | Số lần | Trạng thái |
|---|---|---|---|
| Exp1 không mã hóa (Fig. 4) | 3 ca × 2 môi trường, 250 gói, bắt tay honey lúc alert | 100 / cấu hình | **5 lượt** (13:03 → 15:20 ngày 2026-10-23, sau khi sửa đồng hồ); 13–14 lượt cũ → `results/trial/exp1/pre_clockfix/` |
| Exp1 mã hóa (Table 2) | SSH-in-TLS, HTTP/2, MQTT; phiên chuyển bằng **live migration VM**; mỗi lượt 1 redirect + 1 đối chứng; RTT trung vị, cửa sổ [r, r+20 s] | 100 / giao thức | **5 lượt / giao thức** (bảng dưới). KS theo bài (mọi cửa sổ 500 IPI p > 0.10); ssh/h2 trượt cả giữa 2 lần đối chứng (trial `t2_clean`) |
| Exp2 (Fig. 5) | KVM, blocking, VM 2048 MiB / 1 vCPU, 125 gói | 100 | **5 lượt** (13 lượt cũ: KPI#2 7.31 s → `results/trial/exp2/pre_clockfix/`) |
| Exp3 (Fig. 6) | corpus v2 (PII ≈ 8.5 % số từ), 2 lần sinh × 1000 tài liệu / model | 2 / model | sinh: Llama-3-8B, gpt-oss-20b xong 2 × 1000; Gemini run 1 1000 (1 lỗi), run 2 500 / 1000 (hết quota ngày 2026-10-23, chạy tiếp sau 14:00 VN). Chấm: Faker, Llama-3, gpt-oss xong (bảng dưới) |
| Exp4 (Fig. 8) | cgroup kiểu Pi 4, 120 gói, 10 host bão hòa | 100 / môi trường | **5 lượt / môi trường** |

Trạng thái chi tiết, việc đang chạy: [operation/handover.md](operation/handover.md).

## Mạng: số tạm sau 5 lượt (cập nhật 2026-10-23 21:0x)

Analyzer chạy lại 21:0x (sau khi bỏ lượt bị tải nền); số đầy đủ trong `results/official/exp*/aggregate.csv`, log `results/logs/analyze_*.log`. Mới 5 lượt, chưa phải số cuối.

**Table 2** (redirect so với đối chứng cùng `<proto>_r<k>`, trung bình 5 lượt; tỉ lệ đạt trong ngoặc):

| Giao thức | RTT đối chứng → redirect (ms) | ΔRTT (ms) | ΔTh | Retrans | KS p > 0.10 | Không RST, phiên tiếp tục | Migrate (s) |
|---|---|---|---|---|---|---|---|
| SSH-in-TLS | 152.1 → 151.8 | −0.3 (1.0) | −1.2 % (0.8) | 0.000 % (1.0) | 0.0 | 1.0 | 0.30 |
| HTTP/2 | 159.7 → 158.7 | −1.0 (1.0) | +2.3 % (0.4) | 0.001 % (1.0) | 0.0 | 1.0 | 0.31 |
| MQTT | 159.3 → 159.5 | +0.2 (1.0) | +1.9 % (0.8) | 0.000 % (1.0) | 0.8 | 1.0 | 0.95 |

ΔTh dương nghĩa là redirect nhanh hơn đối chứng: chênh nằm trong nhiễu ±10 % giữa hai lần đối chứng (trial `t2_clean`).

**Exp1 không mã hóa (Fig. 4):** mọi ca đạt alert/redirect đúng gói, không mất gói, không RST, cùng IP/MAC. ΔRTT tại attack ≤ 3 ms: one/two/seq không bão hòa 0.83 / 1.0 / 1.0 (TB 2.4 / 1.9 / 1.3 ms); bão hòa 0 (TB 31–802 ms, nhiễu đối chứng 38–45 ms).

**Exp2 (Fig. 5):** KPI#2 (VM sẵn sàng) 8.3 s (5 lượt: 8.1 / 8.3 / 8.2 / 9.7 / 7.2), RSS đỉnh 337 MB; mọi tiêu chí đạt. r1–r2 đã chạy lại vì lần đầu bị tải nền (findings). `rtt_max` = KPI#2 (gói chờ VM boot, đúng chế độ blocking).

**Exp4 (Fig. 8):** đạt mọi tiêu chí redirect; ΔRTT ≤ 3 ms: không bão hòa 0.8, bão hòa 0.

## Exp3 — Honeydata

Đối chứng trên corpus v2 (không phải LLM): baseline Faker FC 0.990, SS_doc 0.929 — nằm trong dải SS 0.90–0.93 của bài (trên corpus v1 chỉ 0.64, xem fidelity-audit).

Trung bình 2 lần sinh × 1000 tài liệu (`results/official/exp3/v2/run{1,2}/summary.json`; CC = BERT, câu thứ i, tách theo dấu câu; giá trị từng run trong ngoặc):

| Model | FC | CC | SS_doc | SS_corpus | Rò PII | Tài liệu còn placeholder |
|---|---|---|---|---|---|---|
| Llama3 8B (bài) | 0.905 | 0.891 | 0.933 | | | |
| Llama-3-8B-Instruct (Kaggle vLLM) | 0.823 | 0.818 (0.820/0.817) | 0.919 | 0.944 | 0.000 | 530 / 504 |
| GPT-3.5 (bài) | 0.881 | 0.859 | 0.897 | | | |
| gpt-oss-20b (Kaggle llama.cpp, thay GPT-3.5) | 0.906 | 0.747 (0.751/0.744) | 0.925 | 0.946 | 0.000 | 59 / 63 |
| Faker (đối chứng) | 0.990 | 0.915 | 0.929 | 0.980 | 0.000 | 0 |

Fig. 6 (trung bình 2 run): `results/official/exp3/v2/fig6.png`. Llama-3 thấp hơn bài ~0.08 FC / ~0.07 CC: hơn nửa tài liệu model chép nguyên một phần template ([findings.md](findings.md)). gpt-oss: FC và SS cao hơn GPT-3.5 của bài, CC thấp hơn ~0.11. Gemini chưa đủ 2 × 1000.
