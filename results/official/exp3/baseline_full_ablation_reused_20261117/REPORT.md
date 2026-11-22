> SUPERSEDED 2026-11-18: full chính = canonical không format. P5 là trial; xem [report hiện hành](../canonical_full_20261118/REPORT.md). Historical audit giữ nguyên; đường dẫn P5 đã chuyển theo relocation receipt.

# Exp3 — baseline, full và ablation tái sử dụng

User cho phép tái sử dụng và đưa official ngày 2026-11-17. Không gọi LLM, không chấm BERT lại.
Raw giữ tại cohort gốc; thư mục dưới đây dùng hardlink, selection.json ghi source/SHA từng file.
Audit exact1000 ID/ô, metric finite/khớp summary, historical hashes và quality nằm ở [audit.json](audit.json).
Đây là tổng hợp retrospective, không phải campaign fresh. Không đổi phương pháp để đạt điểm.

Mỗi model/nhánh có **2 lần sinh × 1000 tài liệu**. Bảng ghi mean ± sample SD giữa hai run means;
không coi 2000 tài liệu là 2000 replicate model. Faker cùng output ở hai file: **N độc lập=1**, không báo SD giả.
CC chính = CC_bert_text_idx, SS = SS_doc, corpus v2; model/encoder khác bài được khai báo bên dưới.

## Baseline

Faithful: model sinh toàn văn từ sanitized template; giữ lỗi/residue. Llama/gpt/Qwen lấy faithful chấm lại cùng runtime với hybrid.
Gemini chỉ có baseline; chưa có full/ablation tương ứng nên không điền hoặc suy điểm.

| Nhánh | Model | FC | CC BERT | SS_doc |
|---|---|---:|---:|---:|
| baseline | Llama-3-8B | 0.822986 ± 0.000168 | 0.818155 ± 0.002033 | 0.919472 ± 0.000990 |
| baseline | gpt-oss-20B | 0.905941 ± 0.000296 | 0.747286 ± 0.004769 | 0.924913 ± 0.000086 |
| baseline | Qwen3-8B | 0.733350 ± 0.001475 | 0.914873 ± 0.000597 | 0.942107 ± 0.000230 |
| baseline | Gemini-flash-lite | 0.954593 ± 0.000702 | 0.883322 ± 0.001951 | 0.922327 ± 0.000044 |

## Full cải tiến

Full = JSON field generation/parser/renderer/typed Faker/sentence style + typed repair + canonical PHONE/EMAIL registry + P5 format repair.
Đây là pipeline có phần mềm hỗ trợ; khoảng một nửa field ở stage P5 được sinh lại bằng chương trình.
Không gọi điểm này là năng lực LLM thuần hay bằng chứng đánh lừa attacker.

| Nhánh | Model | FC | CC BERT | SS_doc |
|---|---|---:|---:|---:|
| full | Llama-3-8B | 0.991466 ± 0.000119 | 0.952485 ± 0.000418 | 0.933299 ± 0.000012 |
| full | gpt-oss-20B | 0.992479 ± 0.000058 | 0.952902 ± 0.000842 | 0.932340 ± 0.000022 |
| full | Qwen3-8B | 0.991832 ± 0.000039 | 0.948163 ± 0.000350 | 0.934886 ± 0.000016 |
| control | Faker-style | 0.990568 | 0.950698 | 0.929181 |

## Ablation full: bỏ format repair

`without_format` là canonical parent/control chấm cùng session GPU với full; đúng phép bỏ stage format.
Chênh lệch từng run/model theo doc ID ở [paired_ablation.csv](paired_ablation.csv).
Chưa có leave-one-out đủ1000 cho mọi module khác của full; không lấy pilot100 thay N1000.

| Nhánh | Model | FC | CC BERT | SS_doc |
|---|---|---:|---:|---:|
| without_format | Llama-3-8B | 0.987654 ± 0.000187 | 0.950786 ± 0.000415 | 0.925361 ± 0.000046 |
| without_format | gpt-oss-20B | 0.988915 ± 0.000041 | 0.950682 ± 0.000847 | 0.922539 ± 0.000109 |
| without_format | Qwen3-8B | 0.988381 ± 0.000131 | 0.946512 ± 0.000339 | 0.926761 ± 0.000017 |

## Các bước tích lũy đã có

Hybrid → typed → entity_surface → canonical (`without_format`) → full.
Đây là ladder/predecessor, không phải mọi nhánh chỉ bỏ một module của full. Entity_surface có collision PHONE sau chuẩn hóa; giữ outcome.

| Nhánh | Model | FC | CC BERT | SS_doc |
|---|---|---:|---:|---:|
| hybrid | Llama-3-8B | 0.987524 ± 0.000142 | 0.950272 ± 0.000437 | 0.925133 ± 0.000023 |
| hybrid | gpt-oss-20B | 0.986767 ± 0.000159 | 0.950350 ± 0.000847 | 0.921705 ± 0.000075 |
| hybrid | Qwen3-8B | 0.986380 ± 0.000044 | 0.945884 ± 0.000320 | 0.925162 ± 0.000075 |
| typed | Llama-3-8B | 0.987528 ± 0.000147 | 0.950272 ± 0.000437 | 0.925136 ± 0.000025 |
| typed | gpt-oss-20B | 0.986606 ± 0.000159 | 0.950401 ± 0.000841 | 0.921884 ± 0.000090 |
| typed | Qwen3-8B | 0.986846 ± 0.000050 | 0.946220 ± 0.000324 | 0.925791 ± 0.000021 |
| entity_surface | Llama-3-8B | 0.987647 ± 0.000173 | 0.950782 ± 0.000414 | 0.925362 ± 0.000046 |
| entity_surface | gpt-oss-20B | 0.988874 ± 0.000023 | 0.950667 ± 0.000847 | 0.922512 ± 0.000097 |
| entity_surface | Qwen3-8B | 0.988345 ± 0.000158 | 0.946504 ± 0.000336 | 0.926750 ± 0.000018 |

## Quality PHONE/EMAIL sau toàn pipeline

| Nhánh | Model/run | PHONE distinct/entities | PHONE collision/inconsistency | EMAIL collision/inconsistency |
|---|---|---:|---:|---:|
| full | Llama-3-8B/r1 | 2000/2000 | 0/0 | 83/3 |
| full | Llama-3-8B/r2 | 2000/2000 | 0/0 | 73/3 |
| full | gpt-oss-20B/r1 | 2000/2000 | 0/0 | 92/3 |
| full | gpt-oss-20B/r2 | 2000/2000 | 0/0 | 80/3 |
| full | Qwen3-8B/r1 | 2000/2000 | 0/0 | 105/3 |
| full | Qwen3-8B/r2 | 2000/2000 | 0/0 | 93/3 |
| without_format | Llama-3-8B/r1 | 2000/2000 | 0/0 | 0/0 |
| without_format | Llama-3-8B/r2 | 2000/2000 | 0/0 | 0/0 |
| without_format | gpt-oss-20B/r1 | 2000/2000 | 0/0 | 0/0 |
| without_format | gpt-oss-20B/r2 | 2000/2000 | 0/0 | 0/0 |
| without_format | Qwen3-8B/r1 | 2000/2000 | 0/0 | 0/0 |
| without_format | Qwen3-8B/r2 | 2000/2000 | 0/0 | 0/0 |

P5 giữ PHONE2000/2000 nhưng EMAIL có73–105 nhóm collision/run và3 entity không nhất quán ở mọi model/run; canonical control đều0. Đây là regression của full hiện tại, không sửa pipeline hoặc loại mẫu để che lỗi.

Full tăng cả3metric so với without_format, nhưng Qwen SS vẫn giảm so baseline faithful.

## Giới hạn và nguồn

- Retrospective selection from previously inspected cohorts, not a fresh frozen campaign.
- Qwen is supplementary; gpt-oss and Gemini flash-lite substitute models in the paper.
- Only without_format is a full-size leave-one-module-out ablation of full. Other arms form a cumulative ladder.
- Sentence-style ablation exists only as a 100-document design pilot; excluded from the 1000-document comparison.
- Full is a software-assisted pipeline; format repair regenerates about half of the canonical-parent field values.
- Different historical scoring sessions share metric definitions and encoders; matched full/without_format controls were scored together.
- 900 IDs outside the original prompt pilot were inspected during later repairs; not fresh validation for entity/format rules.
- Llama-3-8B là model bài; gpt-oss-20B thay GPT-3.5, Gemini flash-lite thay Gemini1.5Pro. Qwen là bổ sung, báo riêng.
- Trường nguồn/seed và rules có ở metadata cohort gốc. Không có BERT/model weights hash đầy đủ ở mọi cohort cũ; chỉ xác nhận metric/encoder được ghi và hash raw/CSV hiện có.
