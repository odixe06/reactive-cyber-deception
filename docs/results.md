# Kết quả — campaign mới

**Chưa có baseline official hoàn tất cho chiến dịch mới.** Kernel43 sẽ bắt đầuN0
sau validation14 và checkpointGitHub; isolation24kernel43/3,6GHz đãauditPASS
ngày2026-11-10,mọi6CI đạt±1% kểcảp99(userchốtgatep99±3%).
[Evidence](../results/trial/exp1/isolation_kernel43_3600_p99_3pct_20261110/README.md);tiến độ ở [bàn giao](operation/handover.md).
Mục tiêu20block×14=280, không nhập rawtrial/cohortcũ.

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
