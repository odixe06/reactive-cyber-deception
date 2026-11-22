# Danh mục chiến dịch official

Tra từng lượt theo [cấu trúc kết quả](../README.md). [Registry](../classification.json)
ghi phân loại và trạng thái của từng root, gồm các checkpoint và root lịch sử.
[Kết quả tổng hợp](../../docs/results.md) ghi N, metric và giới hạn.

## Exp1 plaintext

| Campaign | Báo cáo | Control và provenance |
|---|---|---|
| Baseline | [280 lượt](exp1/paper_baseline_kernel43_3600_resume_20261110/REPORT.md) | 252 parent + 28 nối. Cặp theo cell và lặp từ `control_map.json` |
| Full | [280 lượt](exp1/full_thl_clock_kernel43_3600_20261110/REPORT.md) | Full T*+H+L, cặp cùng root. Validation14 thuộc trial |
| Ablation | [840 lượt](exp1/ablation_tstar_h_l_resume168_20261112/REPORT.md) | 20 khối qua 6 root. Mỗi khối có fresh full reference và controls. 105 lượt partial ngoài N |

[Source và protocol](../../experiments/exp1/README.md). Baseline trước reset và
các root phụ xem registry hoặc [danh mục trial](../trial/README.md).

## Exp1 mã hóa

| Campaign | Báo cáo | Control và provenance |
|---|---|---|
| Baseline B1 | [120 lượt](exp1_spe/baseline_b1_replace18_kernel43_3600_20261113/AUDITED_REPORT.md) | 102 prefix + 18 replacement. Ghép redirect/control cùng giao thức, khối và root. Continuation18 cũ thuộc trial |
| Full/ablation | [640 lượt, 320 cặp](exp1_spe/full_ablation_resume10_kernel43_3600_20261114/AUDITED_REPORT.md) | [Prefix](exp1_spe/full_ablation_kernel43_3600_20261114/README.md) khối 1–3, [resume4](exp1_spe/full_ablation_resume4_kernel43_3600_20261114/README.md) khối 4–9, resume10 khối 10–20. Ghép cùng arm, workload, khối và root |

[Source và protocol](../../experiments/exp1_spe/README.md).

## Exp2 KVM

[Protocol và runner](../../experiments/exp2/README.md). Ghép baseline với
`baseline_control`; ghép các arm rebuild với `rebuild_control`. Control phải
cùng khối và root.

| Root | Khối hoặc vai trò |
|---|---|
| [Kết quả gộp 280 lượt](exp2/full_ablation_combined280_20261122/REPORT.md) | 20 khối đã audit. 252 kernel 43 + 28 kernel 44. [Selection](exp2/full_ablation_combined280_20261122/selection.json) |
| [Initial](exp2/full_ablation_kernel43_3600_20261116/) | Khối 1 |
| [Resume266](exp2/full_ablation_resume266_kernel43_3600_20261117/) | Khối 2 |
| [Resume252](exp2/full_ablation_resume252_window_20261117/) | Khối 3–13 |
| [Resume98](exp2/full_ablation_resume98_kernel43_20261117/) | Khối 14–17 |
| [Round2](exp2/full_ablation_resume42_round2_20261117/) | Attempt loại vận hành ở khối 18 |
| [Round3](exp2/full_ablation_resume42_round3_20261118/) | Khối 18 |
| [Round4](exp2/full_ablation_resume28_round4_20261118/) | Khối 19 bị gián đoạn khi tắt máy. [Audit](../../docs/operation/receipts/exp2/exp2-round4-interrupted-20261122-audit.json) |
| [Partial 182](exp2/partial_combined182_20261117/), [238](exp2/partial_combined238_20261117/), [252](exp2/partial_combined252_20261118/) | Snapshot đã audit trước khi nối |
| [Kernel 44](exp2/full_ablation_resume28_kernel44_3600_20261122/README.md) | 28 lượt hợp lệ khối 19–20. 5 lượt loại vận hành ở attempt đầu khối 20 |

## Exp3 honeydata

| Campaign | Báo cáo | Control và provenance |
|---|---|---|
| Canonical full | [Baseline, full, cumulative](exp3/canonical_full_20261118/REPORT.md) | 4 model, 2 lượt/model, 1.000 tài liệu/lượt. Faker N độc lập 1 |
| Canonical ablation | [4 LOO, 56 ô](exp3/canonical_ablation_20261118/REPORT.md) | Ghép baseline/full/ablation theo model và lượt, dùng cùng runtime chấm. Faker N độc lập 1 |

[Source, publisher và protocol](../../experiments/exp3/README.md).
[Reused 2026-11-17](exp3/baseline_full_ablation_reused_20261117/REPORT.md) và
[Gemini theo định nghĩa P5](exp3/gemini_remaining_20261117/) là provenance lịch sử.
P5 thuộc [trial](../trial/exp3/format_p5_demoted_20261118/relocation.json).

## Exp4 Pi 4

Baseline PC hoàn tất 20 cặp và audit PASS ngày 2026-11-22.
[Báo cáo](exp4/baseline_pc_q013_kernel44_20261122/REPORT.md),
[biểu đồ](exp4/baseline_pc_q013_kernel44_20261122/fig8_pc_baseline.png),
[manifest](exp4/baseline_pc_q013_kernel44_20261122/manifest.json),
[phạm vi phần cứng](../../experiments/exp4/README.md).
