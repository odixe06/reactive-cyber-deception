# Kết quả — campaign mới

**Baseline Exp1 plaintext hoàn tất280 sau audit — 2026-11-10.**
20lượt/cell:120primary+120matchedcontrols+40echo-ID;252parent/boot1+28new/boot2.
[Báo cáo mean±SD/N,giới hạn và raw](../results/official/exp1/paper_baseline_kernel43_3600_resume_20261110/REPORT.md).

- Raw280/57SHA mỗi root/CLI/images/resources/hostpolicy/IRQwithinboot/budget
  khớp;0operationalexclusion,DAQknown/drop0,ICMPPPSđạt. Mọioutcomeexit0.
- Baseline gồmprimary+echo:route140/140,alert140/140,RST0. Echo-ID5/20
  (25%,control20/20);78backendIDthiếu,240requestnhậndư,60replyIDmismatch.
- RTTp99seq/nosat290,807±70,255ms;seq/sat202,306±72,334ms. Khônggiấu tail/lỗimethod.
- IRQdistributioncrossboot đượcuserchấpnhận;legacydeviceidentitykhôngbiết.
  Báo combinedvàby_bootN18/N2;mỗi lượt là đơnvịphântích,khônggộpflowthànhN.
- Partial19cũ8finalized+1pendingkhôngvàoN280;khôngimporttrial/historicalcampaign.

Tiến độ/job vàviệctiếp ở [bàn giao](operation/handover.md).

## Baseline trước reset

| Cohort | Trạng thái | Dùng cho N mới |
|---|---|---|
| `paper_baseline_3600_20261107` / kernel42 | Rawđãxóa theo user;193finalized,182balanced,1pending; giữprovenance+metricsreference | Không |
| `paper_baseline_fixed_20261106` | Giữraw30finalized/28balanced,1pending; profile cũ, chỉtrial | Không |
| Hai baseline reset20261106 | Rawđãxóa; giữreceipt | Không |

[Resetkernel42](operation/baseline-reset-20261107/README.md),
[resettrước](operation/baseline-reset-20261106/README.md),
[registry](../results/classification.json). Thư mục mang tênofficialkhôngtựchứngminh
cohortđượcdùng; registry quyết định phân loại.

## Bằng chứng chọn thiết kế

- [Screening8/cell](analysis/exp1-module-selection-20261105.md) làtrial; fullđãchốt
  T*+H+L, T*=T+Clock;3ablation bỏT*/H/L. NoH/noL+Clock cầnpilottrướcfreeze.
- [Isolationkernel42](../results/trial/exp1/isolation_pilot_20261107/scheduler_budget_cap3600_restart_20261107/README.md):24run/12pairs,
  6CI95% trong±1%,worst0,559%. Runtimevalidation14 đủartifact; không thayvalidation43.
- WARNING30làsettingruntimechung,khôngđónggópmethod. Tấtcảmethodfailures trong
  lượt admitted giữoutcome; missingredirect khôngđượccoi stealthsuccess.

Dữ liệu trước campaign mới và experimentkhác giữtrial; [results-trial](results-trial.md).
Côngthức/đơnvị/gộp ở [metrics](analysis/exp1-metrics-20261105.md).
