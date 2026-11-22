# Cấu trúc kết quả và lượt chạy

| Vị trí | Nội dung |
|---|---|
| [official/](official/README.md) | Danh mục theo experiment, report hiện hành và controls |
| [trial/](trial/README.md) | Preflight, pilot, chẩn đoán, loại vận hành và kết quả lịch sử |
| [classification.json](classification.json) | Phân loại, trạng thái và provenance của từng root |
| `live/` | Output tạm của stack |
| `demo/` | Output minh họa theo [hướng dẫn quay](../docs/demo.md). Demo chạy bằng trial runner nằm dưới `trial/` |
| [kaggle/out/](../kaggle/out/) | Output kéo từ Kaggle. [Ledger](../docs/operation/kaggle-runs.md) ghi slug/version và campaign nhận dữ liệu |

## Campaign và lượt đo

Root mới dùng `results/<official|trial>/<experiment>/<campaign>_<YYYYMMDD>/`.
Dùng mã `exp1`, `exp1_spe`, `exp2`, `exp3`, `exp4`. Nếu nối campaign, đặt root mới
khi boot hoặc manifest đổi. Tên root nên ghi suffix hoặc khối bắt đầu, ngữ cảnh
phần cứng nếu liên quan. Dùng đúng tên output mà runner yêu cầu.

Các đường dẫn dưới đây tính từ root campaign.

| Experiment | Đường dẫn lượt | Nguồn để chọn lượt và control |
|---|---|---|
| Exp1 plaintext | `<arm>/<case>_rN/`, control và probe theo plan | `manifest.json`, `control_map.json`, `campaign_run_metrics.csv` |
| Exp1 mã hóa B1 | `<redirect\|control>/<protocol>_rN/` | `manifest.json`, `combined_run_map.json` trong root hợp nhất |
| Exp1 mã hóa full/ablation | `<arm>/<workload>/<redirect\|control>/<protocol>_rN/` | `manifest.json`, checkpoint, audit coverage và `analysis/` |
| Exp2 | `<arm>/rN/` | `manifest.json`, `control_map.json`, `continuation.json`, `selection.json` ở root hợp nhất |
| Exp3 | `<nhánh>/<model>/rN/{generations.jsonl,metrics.csv,selection.json}` | `protocol.json`, `selection.json`, `runs.csv`, `publication.json`. Ablation giữ nguồn generation và metric theo `run1/`, `run2/` |
| Exp4 | `one_<nosat\|sat>_rN/` | `manifest.json`, `admitted.json` mỗi lượt. Pilot ở [danh mục trial](trial/README.md) |

## Bằng chứng và báo cáo

- **Cấu hình** nằm trong manifest hoặc protocol. Runner mạng lưu `source/`,
  profile, image IDs, kernel, boot và khai báo tài nguyên theo protocol.
- **Raw và guard** nằm cạnh lượt. Giữ PCAP/CSV/log, outcome, mẫu tải/nhiệt và
  receipt mà runner tạo. Lượt bị loại vận hành vào
  `trial/<experiment>/runtime_exclusions/<campaign>/` khi runner hỗ trợ.
- **Tiếp nối** lưu parent root, boot, lượt được chọn, xác minh SHA và phần còn
  thiếu trong receipt/checkpoint. Báo cáo hợp nhất tham chiếu raw theo nguồn gốc
  và ghép control trong cùng root, khối và workload theo protocol.
- **Kết quả** gồm bảng theo lượt, aggregate, audit và report nếu có. Danh mục
  official dẫn tới report hiện hành. Registry ghi root và disposition, kể cả
  evidence lịch sử còn nằm dưới tên thư mục official cũ.
- **Tính toàn vẹn** dựa trên đường dẫn đã lưu trong manifest, selection, job và
  backup. Chuẩn hóa đường dẫn cho lượt mới. Tra lượt đã đo tại root gốc và
  phân loại theo registry. Các alias lịch sử `exp1_tls*` xuất hiện trong danh mục trial.

[Chỉ mục dự án](../CONTEXT.md) dẫn tới quyết định, runbook và bàn giao. Nếu bản
checkout thiếu raw, tra [backup/restore](../docs/README.md) và kiểm SHA trước phân tích.
