# B1 baseline smoke — 2026-11-12

Trial mới, không nhập raw cũ hoặc official. User yêu cầu chạy thử baseline Exp1
mã hóa sau khi plaintext hoàn tất. N=1 baseline + 1 matched control/giao thức:
SSH-in-TLS, HTTP/2 TLS, MQTT QoS0 (MQTT không mã hóa).

## Protocol khóa trước traffic

- B1: `lab/exp1_tls.py`, redirect + CRIU trực tiếp trong netns;
  `experiments/exp1_spe/baseline/{controller,control}.yaml`.
- Workload như pilot hiện hành:60s, H2 16 streams, duplex shaping,
  `http2_max_requests=100000`, MQTT broker copy tương thích CRIU. Không module F/D/A/P.
- Profile chung Exp1:CPU2–7 exclusive, cap3,6GHz, controllerCPU2/2GiB,
  lab4–7/6GiB, IDS4–7/1GiB,parent9GiB/swap0,WARNING30,images pinned.
- OrchestrationCPU8–15; AC/Performance,16policy/IRQ/RAM/partition/budget được kiểm.
- Seed20261112, đảo thứ tự giao thức và hai nhánh trong từng cặp trước đo;
  plan/source snapshots/SHA/boot/kernel ở `manifest.json`.
- Admission≤80°C ổn định10s,wait≤900s; monitor200ms,abort>98°C.
  Operational anomaly dừng, giữ raw, không tự retry; method failures giữ outcome.
- RTT/Th/RST/session/CRIU theo analyzer hiện hành; retrans bổ sung theo byte-range
  ở `wire.py`, vì analyzer exact-seq bỏ sót resegmentation.
- KS D trên500IPI đầu sau handover,control cùng offset; dưới6control/ô,
  empirical p/detection=N/A. SciPy p/all-window chỉ tham khảo.
- N1 không ước lượng SD/CI hoặc kết luận ổn định; mục tiêu kiểm pipeline và outcome ban đầu.

## Chạy và kiểm

Runner một lần `pipeline.py`, tự freeze/audit/analyze/cleanup, không resume root này.
`manifest.json` có thì từ chối launch lại. Job/log/state ở
[handover](../../../../docs/operation/handover.md).

Preflight thực tế PASS sau user setup5lệnh. Suite316PASS (4,25s), riêng
SPE/timestamp/policy/CPUlock40PASS. Không sửa source method/config/metric.

Hoàn tất6/6; [report](REPORT.md), [kiểm lại raw](post_completion_audit.json).
`metrics.json`, `ks.json`, `wire.json`, `redirect/rounds.csv`,
`completion_audit.json`, `artifact_hashes.json` giữ nguyên output pipeline;
marker `EXP1_SPE_BASELINE_SMOKE_6_COMPLETE` chỉ sau audit6/cleanup3containers.
