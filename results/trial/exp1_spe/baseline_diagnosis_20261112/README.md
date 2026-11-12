# Chẩn đoán B1 H2 — 2026-11-12

User giữ B1 CRIU làm baseline tái dựng; KS đo thực tế, không làngưỡngđạt.
[Phân tích/nguồn/đính chính](../../../../docs/analysis/exp1-spe-baseline-diagnosis-20261112.md).

- `offline_diagnosis.json`, `smoke_wire_corrected.json`: tínhlại smoke6,
  không thêmreplicate. Highwater796/30H2 làout-of-order;overlapthật0/0.
- `upstream_tree_receipt.json`: repo tácgiả khôngcóTLS/KSbenchmark.
- `protocol.json`, `pipeline.py`: freshH2B1+control60s,2run,observerởcảhai.
  B1/method/workload/profile giữ;khôngretry/khôngKSgate.
- `lab/exp1_spe_tcp_diagnostic.py`: táidùngmain/workload/migrateB1,
  chỉquan sát `ss`100ms,tcmỗi10sample,route/sysctl/iptablespre-post.
- Rootchỉchạy1lần,khôngresume rootđãcómanifest. Khôngimportofficial.
- Đãhoàn tất2/2rawaudit43PASS,76artifactSHA/72frozenSHA; [report/PNG/PDF](REPORT.md).
  Kếtthúc chỉmarker `EXP1_SPE_BASELINE_DIAGNOSTIC_2_COMPLETE` sauaudit2/cleanup;
  socket/queueđãphântích,giớihạnN1giữ.

PreflightactualPASS/317testsPASS. Job/state/log vàviệctay ở
[handover](../../../../docs/operation/handover.md).
