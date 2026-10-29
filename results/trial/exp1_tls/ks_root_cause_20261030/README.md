# KS root cause — phân tích offline 2026-10-30

Nhóm **giữ pipeline / chỉ phép đo**. Không chạy mạng mới; đầu vào là 12 flow control (không sự kiện)
của [H2 calibration](../h2_loadcalibration_20261027/README.md), hai tap `a1`/`front`, bulk s2c,
cửa sổ [5 s, 40 s] để bỏ slow-start và RST request-budget ~42 s. SHA-256 PCAP: `input_manifest.json`.

Lệnh (từ repo root, env `rcd`):

```bash
PYTHONPATH=. $PY scripts/audit_ks_root_cause_20261030.py      # lag_tests.csv, cross_run_tests.csv, path_jitter.csv, summary.json
PYTHONPATH=. $PY scripts/audit_ks_jitter_mechanism_20261030.py  # jitter_mechanism.json
```

Kết quả và diễn giải: [ks-root-cause-20261030](../../../../docs/analysis/ks-root-cause-20261030.md).
Giới hạn: một host, một cohort H2 native; SSH/MQTT chỉ kiểm qua dự báo đa kiểm định trên số
official. Cột `p_scaled` của `lag_tests.csv` là chẩn đoán **không hợp lệ** (ties µs), giữ để minh bạch.
