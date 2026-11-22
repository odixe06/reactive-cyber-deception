# Exp1 SPE — mã hóa và adaptive-window

## Phạm vi

SSH-in-TLS, HTTP/2 và MQTT theo Table 2. B1 dùng CRIU trong netns. Full
gồm B1 + F + O + D + A. Ba ablation bỏ O, D hoặc A.
[Thiết kế suite ứng dụng](../../docs/analysis/exp1-spe-application-suite-20261113.md).

## Source và cấu hình

| Mục | Vị trí |
|---|---|
| Runtime | [run.py](run.py), [B1 và control](baseline/) |
| Baseline | [Launcher](baseline_campaign.py), [protocol](baseline_protocol.json) |
| Full và ablation | [Launcher](full_campaign.py), [protocol](full_protocol.json), [analyzer](full_analysis.py) |
| Phép đo | [KS](ks_protocol.json), [wire](wire.py), [nội dung](content.py) |
| Pilot | [Proxy](trial/), [F](pilot_f_protocol.json), [D-H2](pilot_d_h2_protocol.json), [SSH](ssh_content_protocol.json), [MQTT](mqtt_witness_protocol.json), [A](a_isolation_protocol.json) |

## Chạy lại

Dùng root mới, khóa host và image theo [runbook](../../docs/runbook.md).
Analyzer giữ khối đầy đủ và ghép đối chứng cùng root. KS dùng cửa sổ 500 IPI
và báo mô tả theo protocol.

## Kết quả và lượt chạy

B1 đã audit 120 lượt. Full và ablation đã audit 640 lượt qua ba root.
[Danh mục official và giới hạn](../../results/official/README.md#exp1-mã-hóa).

B1 dùng `<redirect|control>/<protocol>_rN/`. Full và ablation thêm
`<arm>/<workload>/`. `combined_run_map.json` và audit giữ vị trí raw từng lượt.
Các cohort tên `exp1_tls*` thuộc trial theo registry. [Cấu trúc results](../../results/README.md).
