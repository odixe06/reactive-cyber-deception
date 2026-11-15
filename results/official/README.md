# Kết quả chiến dịch mới

Các campaign Exp1 plaintext, baseline B1 và full/ablation mã hóa đã hoàn tất audit (giới hạn riêng trong report). [Registry](../classification.json) quyết định
phân loại; không import historicalcohort vào N mới.

| Root | Nội dung |
|---|---|
| [baseline B1 replacement18](exp1_spe/baseline_b1_replace18_kernel43_3600_20261113/README.md) | Hoàn tất120/N20auditPASS;102giữ+18thay;raw2242checks/3100SHA/73source,metric60/wire60/KS3/CI/report;H2thấtbạibudgetgiữ |
| [baseline B1 continuation18 cũ](exp1_spe/baseline_b1_resume18_kernel43_3600_20261112/README.md) | Trial ngoàiN theo user2026-11-13:thay bảo thủ cả18 do final policy rejection;raw giữ nguyên |
| [baseline B1 prefix102](exp1_spe/baseline_b1_kernel43_3600_20261112/README.md) | Giữ102/N17 raw auditPASS;2 H2block18 cũtrial; nối18 tại replacementroot |
| [ablation_tstar_h_l_resume168_20261112](exp1/ablation_tstar_h_l_resume168_20261112/README.md) | Hoàn tất840/N20 qua6root rawauditPASS; pairedCI/Wilson/byboot/report/PNG;105partialtrialngoàiN |
| [ablation_tstar_h_l_resume252_20261112](exp1/ablation_tstar_h_l_resume252_20261112/README.md) | Userpause/shutdown:cancelled;84 mới/block15–16+588 cũ=672/N16 auditPASS;3rawblock17trial,checkpointđãlưu,còn168 |
| [ablation_tstar_h_l_resume378_20261111](exp1/ablation_tstar_h_l_resume378_20261111/README.md) | Dừngpolicy drift/userpause;126 mới/block12–14+462 cũ=588/N14 raw audit PASS;42 block15trial, còn252 |
| [ablation_tstar_h_l_resume462_20261111](exp1/ablation_tstar_h_l_resume462_20261111/README.md) | 84 mới/block10–11 raw audit PASS+378 cũ=462/N11;18 partial block12 trial, đã nối root thứ tư sau reboot |
| [ablation_tstar_h_l_resume_20261111](exp1/ablation_tstar_h_l_resume_20261111/README.md) | Dừngpolicy driftlần2;210new+168parent=378auditPASS,N9;24partialblock10ngoàiN,target840 |
| [ablation_tstar_h_l_kernel43_3600_20261110](exp1/ablation_tstar_h_l_kernel43_3600_20261110/README.md) | DừngpolicyCPUdrift;168lượt/4blockauditPASS,18partialtrial;target840,N4/cellchưađủ20 |
| [full_thl_clock_kernel43_3600_20261110](exp1/full_thl_clock_kernel43_3600_20261110/README.md) | Full280+validation14 reauditPASS;baseline–fullreport/CI/plot,khôngimporttrial |
| [paper_baseline_kernel43_3600_resume_20261110](exp1/paper_baseline_kernel43_3600_resume_20261110/README.md) | Hoàn tất audit280=28new/block19–20+252parent;report/controls cùngroot |
| [paper_baseline_kernel43_3600_20261110](exp1/paper_baseline_kernel43_3600_20261110/README.md) | Fresh280 sauauditkernel43 isolation24+validation14;controls trongcùngroot,khôngimporttrial |
| [paper_baseline_3600_20261107](exp1/paper_baseline_3600_20261107/README.md) | Kernel42/rawđãxóa theo user; giữprovenance, khôngresume |
| [paper_baseline_fixed_20261106](exp1/paper_baseline_fixed_20261106/README.md) | Rawgiữ,tấtcảtrial/profilecũ |
| `paper_baseline_locked_20261106` | DừngN0,khôngresume |

Baseline kernel43 hoàn tất;chi tiết280 trongreportcontinuation; [trạng thái](../../docs/operation/handover.md),
[kết quả](../../docs/results.md), [resetreceipt](../../docs/operation/baseline-reset-20261107/README.md).
Rawtrial khác và những cohortcũ dưới prefixofficial giữnguyên,khôngpromote.


Full/ablation mã hóa:640lượt/320cặp, block1–20, audit raw/numeric/KS PASS với giới hạnSHAroot1–2.

| Root | Nội dung |
|---|---|
| [full_ablation prefix](exp1_spe/full_ablation_kernel43_3600_20261114/README.md) | Block1–3/168lượt; block4dởtrialtạichỗ, ENOSPC |
| [resume4](exp1_spe/full_ablation_resume4_kernel43_3600_20261114/README.md) | Block4–9/208lượt; block10dởtrialtạichỗ, user shutdown |
| [resume10/report](exp1_spe/full_ablation_resume10_kernel43_3600_20261114/AUDITED_REPORT.md) | Block10–20/264lượt; combined640, full/noO/noD/noA; controlsghépcặp cùngworkload/nhánh/block, trongcùngroot |
