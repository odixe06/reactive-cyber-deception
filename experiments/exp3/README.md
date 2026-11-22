# Exp3 — sinh và đánh giá honeydata

## Phạm vi

Full canonical gồm hybrid, typed validation và canonical PHONE/EMAIL entity
repair. Kết quả công bố dùng bốn model. Bốn ablation lần lượt bỏ sentence style,
typed validation, entity registry và PHONE canonicalization. FormatRepair P5
thuộc trial. Lựa chọn canonical là hồi cứu sau khi xem outcomes.

## Source và cấu hình

| Mục | Vị trí |
|---|---|
| Full canonical | [Publisher](canonical_publish.py), [protocol công bố](../../results/official/exp3/canonical_full_20261118/protocol.json) |
| Ablation canonical | [Derive](ablation_derive.py), [Kaggle](ablation_kaggle.py), [publisher](ablation_publish.py), [protocol công bố](../../results/official/exp3/canonical_ablation_20261118/protocol.json) |
| Gemini | [Sinh](gemini_generate.py), [derive](gemini_derive.py), [publisher](gemini_publish.py) |
| Workflow P5 lịch sử | [Protocol](protocol.json), [reuse](reuse.py), [publisher](publish.py), [receipt chuyển trial](../../results/trial/exp3/format_p5_demoted_20261118/relocation.json) |

## Chạy lại

Xem [runbook Exp3](../../docs/runbook.md#exp3--công-bố-canonical-từ-output-đã-audit)
để tái công bố từ output đã audit. Ablation dùng lại giá trị đã sinh và
chấm metric theo protocol. [Trạng thái Kaggle](../../docs/operation/kaggle-runs.md).

## Kết quả và lượt chạy

[Danh mục official](../../results/official/README.md#exp3-honeydata) dẫn tới
full và ablation. Lượt ở `<nhánh>/<model>/rN/`. `runs.csv` ghi điểm,
`selection.json` ghi nguồn và SHA. [Cấu trúc results](../../results/README.md).
