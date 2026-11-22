# Exp1 — TCP plaintext

## Phạm vi

Baseline dùng TCP core tác giả đã pin SHA qua adapter. Full dùng T* + H + L,
trong đó T* gồm transport và Clock. Ba ablation bỏ lần lượt T*, H hoặc L.
[Đối chiếu paper/code](../../docs/analysis/exp1-baseline-reconstruction-20261105.md).

## Source và cấu hình

| Mục | Vị trí |
|---|---|
| Runner, arm và guard | [run.py](run.py), [study.py](study.py), [resources.py](resources.py), [host policy](host_policy.json), [image IDs](image_manifest.json) |
| Baseline | [Cấu hình và adapter](baseline/), [launcher](baseline_campaign.py), [protocol](baseline_protocol.json) |
| Full | [Cấu hình](full/), [launcher](full_campaign.py), [protocol](full_protocol.json) |
| Ablation | [Bỏ T*](ablation_no_transport/), [bỏ H](ablation_no_handover/), [bỏ L](ablation_no_isolation/), [launcher](ablation_campaign.py), [protocol](ablation_protocol.json) |
| Trial và tương thích | [Candidate Clock](candidates/timestamp_clock/), [cấu hình legacy](legacy/) |

## Chạy lại

Dùng profile khóa, image pin, rule và đối chứng theo [runbook](../../docs/runbook.md).
[Định nghĩa metric](../../docs/analysis/exp1-metrics-20261105.md).

## Kết quả và lượt chạy

Baseline 280, full 280 và ablation 840 đã audit. Tra báo cáo và nguồn đối chứng
ở [danh mục official](../../results/official/README.md#exp1-plaintext). Một
lượt nằm ở `<arm>/<case>_rN/`. Manifest và `control_map.json` ghi các cặp.
[Cấu trúc results](../../results/README.md).
