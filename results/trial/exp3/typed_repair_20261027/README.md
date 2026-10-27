# Exp3: typed repair — thiết kế trước chạy

## Nguyên nhân và giả thuyết

Hybrid đã đạt macroFC/CC nhưng PHONE lặp mạnh (distinct~5–16%), card/email có
field sai/unchecked. JSON/parser đúng không bảo đảm kiểu dữ liệu, entropy hoặc
nhất quán thực thể. Chưa có bằng chứng LLM tốt hơn Faker cùng renderer.

## Kỹ thuật ngoài bài, cách hoạt động

Typed: lấy field từ exact template bằng regex/backreference, giữ nguyên field
hợp lệ; kiểm EMAIL cấu trúc, PHONE7..15digits sau extension, CARD Luhn khi nhận
được candidate. Format card không nhận diện ghi unchecked, không tự gọi valid.
Chỉ field bị xác nhận sai được thay Faker seeded theo hash type+sourceentity.
Giữ linecount/sentence-style, no literal overlap, không đổi evaluator/encoder.

Entity: typed như trên, thêm registry chỉ PHONE/EMAIL. Cùng sourceentity (hash,
không export giá trị nhạy cảm làm key) tái dùng replacement; hai sourceentity
khác nhau không dùng chung giá trị giả. Xử lý theo doc_id cố định, model/run
riêng, seed độc lập model cho fairness. Va chạm dùng Faker có type/no-overlap,
tối đa100attempt rồi fail rõ; không bỏ doc. Không registry toàn bộ NAME/COMPANY
hoặc tuyên bố quan hệ nghiệp vụ khi corpus thiếu entity graph.

Arm thư mục này: **typed**. Phần registry chỉ bật ở entity, typed giữ lặp hợp lệ.
Đây là hậu xử lý software ngoài bài, không gọi là khả năng LLM thuần. Không sinh
lại model hoặc thay hết bằng Faker. Báo unchanged-from-hybrid, Faker replacements,
registry reuse và tỉ lệ field model gốc có thể giữ được; không đồng nhất hai tỉ lệ.

## Dữ liệu, kiểm định và điều kiện chọn

Llama/gpt-oss/Qwen hybrid đã frozen,2run×1000/model. So cùng hybrid-control và
Faker cùng style, cùng runtimeCC/BERT/FC/SS_doc, báo cả900ID ngoài pilot cũ.
Quy tắc không tune theo metric. Qwen/gpt-oss là model thay/bổ sung, corpus riêng;
không nhận giống hoàn toàn paper. Không gộp deterministicFaker thành2rep độc lập.

Dự đoán typed tăng validity nhưng có thể không đổi diversity. Entity phải tăng
PHONE/EMAIL distinct theo nguồn và giữ repeatedentity nhất quán, nhưng có thể
đổi FC/CC/SS hoặc tăng fallback. Chỉ chọn sau đủ coverage/macro/quality/cost, không
chỉ vì một chỉ số tăng; mọi thất bại và unchecked đều báo.

```bash
PYTHONPATH=. /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/process_entity_trials_20261027.py --mode typed
```

## Kết quả đã kiểm — 2026-10-27

Đủ2×1000 tài liệu/model,3models; chấm cùng evaluator/runtimeGPU và controls,
import đủ20CSV×1000ID. [Audit quality/paired](../quality_eval_20261027/quality_audit.json),
[processing/provenance](processing_manifest.json), [source hashes](source_manifest.json).
Bảng PHONE tính distinct **sau chuẩn hóa digits+extension**, không chỉ surface:

| Model | Run | PHONE distinct/2000 | Nhóm PHONE chung nhiều entity | EMAIL chung nhiều entity | FC / CC / SS |
|---|---:|---:|---:|---:|---|
| llama-3-8b-instruct | 1 | 110 | 23 | 152 | 0.987424 / 0.950581 / 0.925118 |
| gpt-oss-20b | 1 | 218 | 68 | 114 | 0.986719 / 0.950995 / 0.921820 |
| qwen3-8b | 1 | 134 | 59 | 199 | 0.986882 / 0.945991 / 0.925776 |
| llama-3-8b-instruct | 2 | 84 | 21 | 129 | 0.987632 / 0.949964 / 0.925154 |
| gpt-oss-20b | 2 | 258 | 75 | 117 | 0.986493 / 0.949806 / 0.921947 |
| qwen3-8b | 2 | 134 | 55 | 195 | 0.986811 / 0.946449 / 0.925806 |

EMAIL/PHONE đều đạt **validator tối thiểu** sau repair; không là số điện thoại
có thật/email có thể nhận thư. Các loại khác có unchecked, không tính là hợp lệ.
900ID ngoài pilot báo riêng trong audit; registry vẫn mang state từ100ID đầu,
không gọi holdout entity-disjoint. CI paired theo document chỉ mô tả có điều kiện,
không coi nhiều template/entities lặp là mẫu độc lập. Faker deterministic không
là2rep độc lập. Literal overlap/template/coverage kiểm bằng extraction/renderer;
không chứng minh toàn bộ quan hệ nghiệp vụ đúng.

## Bài học và lựa chọn

Chỉ validity chưa đủ: PHONE giữ nhiều giá trị hợp lệ nhưng lặp, distinct84–258/2000.
Qwen macro tăng nhỏ, gpt FC giảm nhẹ; không suy validator làm mọi metric tăng.
Giữ trial vì không xử lý diversity/entity consistency; không thay official.
