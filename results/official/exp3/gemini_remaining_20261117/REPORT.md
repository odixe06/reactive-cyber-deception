> SUPERSEDED 2026-11-18: full chính = canonical không format. P5 là trial; xem [report hiện hành](../canonical_full_20261118/REPORT.md). Historical audit giữ nguyên; đường dẫn P5 đã chuyển theo relocation receipt.

# Exp3 Gemini — baseline, full, ablation và cumulative

Audit PASS: 14ô×1000ID, coverage100%, finite metric/meanCSV khớp summary; cùng Kaggle2T4 runtime/encoder.
2000 lần sinh fields dùng chung5nhánh; baseline faithful và Faker tái sử dụng. 16strictschemafail giữ raw, frozenrepair xử lý; không resample.

Bảng: mean ± sampleSD giữa2generation-run means; không coi2000doc là2000replicate. Faker N độc lập1.

| Nhánh | FC | CC BERT | SS_doc |
|---|---:|---:|---:|
| baseline | 0.954593 ± 0.000702 | 0.883322 ± 0.001951 | 0.922327 ± 0.000044 |
| full | 0.994245 ± 0.000178 | 0.944771 ± 0.000775 | 0.935365 ± 0.000052 |
| without_format | 0.990382 ± 0.000266 | 0.943121 ± 0.000690 | 0.926876 ± 0.000056 |
| hybrid | 0.986565 ± 0.000266 | 0.942469 ± 0.000664 | 0.924152 ± 0.000093 |
| typed | 0.986697 ± 0.000169 | 0.942795 ± 0.000681 | 0.925588 ± 0.000060 |
| entity_surface | 0.990297 ± 0.000207 | 0.943115 ± 0.000687 | 0.926872 ± 0.000047 |
| control | 0.990568 | 0.950698 | 0.929181 |

## Lỗi output baseline và các nhánh xử lý

| Nhánh/run | Tài liệu còn placeholder | Tài liệu trùng literal nhạy cảm gốc | Raw error lịch sử |
|---|---:|---:|---:|
| baseline/r1 | 16 | 2 | 1 |
| full/r1 | 0 | 0 | 0 |
| without_format/r1 | 0 | 0 | 0 |
| hybrid/r1 | 0 | 0 | 0 |
| typed/r1 | 0 | 0 | 0 |
| entity_surface/r1 | 0 | 0 | 0 |
| control/r1 | 0 | 0 | 0 |
| baseline/r2 | 11 | 1 | 0 |
| full/r2 | 0 | 0 | 0 |
| without_format/r2 | 0 | 0 | 0 |
| hybrid/r2 | 0 | 0 | 0 |
| typed/r2 | 0 | 0 | 0 |
| entity_surface/r2 | 0 | 0 | 0 |
| control/r2 | 0 | 0 | 0 |

Literal overlap là phép kiểm chuỗi, không tự chứng minh tiết lộ PII có chủ đích. Baseline r1 giữ một RemoteProtocolError lịch sử và output thành công thay thế; coverage chấm vẫn1000/run.
PHONE/EMAIL entity registry audit dưới đây áp dụng nhánh giữ exact template; chưa có phép so sánh tương đương cho baseline faithful được viết lại tự do. Không suy baseline không collision từ việc không audit được theo template.
Collision/inconsistency full xuất hiện sau format trên canonical parent sạch: regression phương pháp. Chạy lại sampling cùng pipeline không bảo đảm hết; không retry chọn output đẹp, không tự sửa method.

## Quality PHONE/EMAIL

| Nhánh/run | Loại | Số entity nguồn | Distinct normalized | Collision groups | Inconsistent entities | Invalid fields |
|---|---|---:|---:|---:|---:|---:|
| full/r1 | PHONE | 2000 | 2000 | 0 | 0 | 0 |
| full/r1 | EMAIL | 2245 | 1939 | 51 | 3 | 0 |
| without_format/r1 | PHONE | 2000 | 2000 | 0 | 0 | 0 |
| without_format/r1 | EMAIL | 2245 | 2245 | 0 | 0 | 0 |
| full/r2 | PHONE | 2000 | 2000 | 0 | 0 | 0 |
| full/r2 | EMAIL | 2245 | 1934 | 57 | 3 | 0 |
| without_format/r2 | PHONE | 2000 | 2000 | 0 | 0 | 0 |
| without_format/r2 | EMAIL | 2245 | 2245 | 0 | 0 | 0 |

Full/without_format là phép bỏformat khỏifull; hybrid/typed/entity_surface chỉ là cumulative ladder, không full leave-one-out mọi module.
Giữ mọi regressionquality/outcome; không chỉnh method để tăng điểm. Retrospective method: rule đã nhìn corpus trước, không freshholdout; Gemini là model thay thế.
Generation qua nhiều phiên/boot/APIquota, cùng manifest/model/prompt/params; không claim model snapshot bất biến bên phía dịch vụ.
Nguồn/SHA: [audit.json](audit.json), [selection.json](selection.json), [derivation_audit.json](derivation_audit.json), [paired_ablation.csv](paired_ablation.csv).
