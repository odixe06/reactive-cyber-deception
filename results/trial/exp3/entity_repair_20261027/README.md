# Exp3: entity repair — thiết kế trước chạy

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

Arm thư mục này: **entity**. Phần registry chỉ bật ở entity, typed giữ lặp hợp lệ.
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
PYTHONPATH=. /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/process_entity_trials_20261027.py --mode entity
```

## Kết quả đã kiểm — 2026-10-27

Đủ2×1000 tài liệu/model,3models; chấm cùng evaluator/runtimeGPU và controls,
import đủ20CSV×1000ID. [Audit quality/paired](../quality_eval_20261027/quality_audit.json),
[processing/provenance](processing_manifest.json), [source hashes](source_manifest.json).
Bảng PHONE tính distinct **sau chuẩn hóa digits+extension**, không chỉ surface:

| Model | Run | PHONE distinct/2000 | Nhóm PHONE chung nhiều entity | EMAIL chung nhiều entity | FC / CC / SS |
|---|---:|---:|---:|---:|---|
| llama-3-8b-instruct | 1 | 1991 | 9 | 0 | 0.987770 / 0.951075 / 0.925329 |
| gpt-oss-20b | 1 | 1921 | 40 | 0 | 0.988890 / 0.951266 / 0.922443 |
| qwen3-8b | 1 | 1943 | 33 | 0 | 0.988456 / 0.946267 / 0.926763 |
| llama-3-8b-instruct | 2 | 1992 | 8 | 0 | 0.987524 / 0.950490 / 0.925394 |
| gpt-oss-20b | 2 | 1932 | 44 | 0 | 0.988858 / 0.950068 / 0.922580 |
| qwen3-8b | 2 | 1949 | 29 | 0 | 0.988233 / 0.946742 / 0.926737 |

EMAIL/PHONE đều đạt **validator tối thiểu** sau repair; không là số điện thoại
có thật/email có thể nhận thư. Các loại khác có unchecked, không tính là hợp lệ.
900ID ngoài pilot báo riêng trong audit; registry vẫn mang state từ100ID đầu,
không gọi holdout entity-disjoint. CI paired theo document chỉ mô tả có điều kiện,
không coi nhiều template/entities lặp là mẫu độc lập. Faker deterministic không
là2rep độc lập. Literal overlap/template/coverage kiểm bằng extraction/renderer;
không chứng minh toàn bộ quan hệ nghiệp vụ đúng.

## Bài học và lựa chọn

EMAIL đạt2245 entity/2245 distinct,0collision/0inconsistency; PHONE
1991/1992 (Llama),1921/1932(gpt),1943/1949(Qwen) trên2000. Registry surface
không bắt số giống digits nhưng khác dấu/cách viết: còn8–44nhóm collision/run.
Đây là lỗi thiết kế so khóa, đã có bằng chứng audit, không đổ cho LLM hay evaluator.
Cải thiện diversity rất lớn nhưng chưa đạt điều kiện unique đã mô tả, giữtrial.
Llama FC run2 giảm nhỏ; gpt/Qwen tăng FC/CC/SS nhưng không chứng minh vượt Faker
hoặc giống corpus/model paper. Model retention chỉ có bounds vì hybrid cũ thiếu
per-field provenance; xem processing_manifest, không gọi unchanged là rawLLM.
Sửa tiếp phải dùng canonical PHONE keys cho mọi lookup/reserve/candidate; giữ
extension, không tự đoán countrycode. Phương án mới cần root riêng và chấm lại.
