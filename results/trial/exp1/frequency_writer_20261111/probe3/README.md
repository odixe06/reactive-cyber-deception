# Probe3 frequency writer — 2026-11-11

Hoàn thành 13:10:05, exit0; [audit](audit.json): **3/3 runtime PASS, nguyên nhân chưa xác định**.
Raw/profile/CLI/source58/DAQ/PPS và policy trước/sau khớp;
[metrics tính lại](audit_metrics.json), [so sánh môi trường](environment_comparison.json).
Không nhập N official; tracer overhead chỉ phục vụ chẩn đoán.

[Trace](trace_after_probe.log) chỉ có 12 write của python3 restore/apply tại13:04:09,
trước workload. Positive selftest CPU2–7 đủ6/6; không có write trong3 lượt.
Nhiệt package tối đa63–66°C, lượt lỗi07:48 đạt90°C. Khác biệt này chưa chứng minh
nguyên nhân; 3 lượt ngắn không loại trừ trigger hiếm/chậm hoặc tải ngoài khác.

[Plan](plan.json), [launcher](run.sh), [prelaunch](prelaunch_receipt.json),
[state](operation_state.json), [log](pipeline.log), raw trong `workload/`.
Stage baseline_diagnosis có sẵn: baseline one/nosat, control one/sat và two/sat;
250 request/attacker,30 sources,2000 ICMP PPS,56B,WARNING30, profile/guards giữ nguyên.
3 containers đã dừng; root tracer user PID332918 giữ mở.
Quan sát tiếp [watch1h](../watch1h/README.md); chưa resume official.
