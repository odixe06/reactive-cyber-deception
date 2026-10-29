# Exp3 detectability và format fidelity — offline 2026-10-30

Metric **ngoài bài**, chỉ trên output đã sinh (không gọi LLM). Lý do: FC/CC/SS đã bão hòa
(Faker-style control ngang/hơn LLM), nên không còn phân biệt được phương án.

## 1. Classifier thật-vs-giả (dừng sớm, metric bão hòa)

`scripts/eval_detectability_20261030.py`: TF-IDF ký tự 3–5 + logistic regression, CV 5 fold nhóm
theo doc ID. Đã chấm 3 nguồn trước khi dừng: Faker .998, Gemini 1.000, gpt-oss 1.000 AUC. Mọi
nguồn đều tách được hoàn toàn nên metric **không phân biệt được pipeline**; dừng để tiết kiệm.
Không có `auc.json` (script chỉ ghi khi chạy hết). Đặc trưng nặng nhất cho thấy *giá trị trường*
làm lộ bản giả: Faker có `@example.*`, bản gốc có `+91`, `.com/.biz`; Llama hybrid có `555-`,
`123`, `1234`, `2345`, `Evelyn` và mất định dạng `EMP-`/`DOC-20…`.

## 2. Format fidelity (metric dùng tiếp)

`scripts/eval_format_fidelity_20261030.py` → `format_fidelity.json`. Theo từng loại span (regex):
JSD chữ ký định dạng gốc‖giả (0 = cùng định dạng), tỉ lệ giá trị khuôn mẫu
(555/1234/2345/0000/lặp 4 chữ số), tỉ lệ SĐT khác nhau. Bản gốc: khuôn mẫu 1.6%, SĐT khác 95.8%.

| Nguồn (run1; run2 tương tự) | JSD phone | JSD email | Khuôn mẫu | SĐT khác |
|---|---|---|---|---|
| Faker | .145 | .398 | 1.4% | 95.9% |
| Faithful Llama / gpt-oss / Gemini | .41 / .50 / .56 | .95 / .90 / .98 | 47 / 36 / 37% | 9 / 20 / 25% |
| Faithful Qwen | .46 | .80 | 29% | 21% |
| Hybrid official Llama / gpt-oss / Qwen | .30 / .46 / .47 | .88 / .92 / .96 | 39 / 41 / 40% | 30 / 16 / 17% |
| Canonical entity Llama / gpt-oss / Qwen | .18 / .24 / .21 | .73 / .78 / .72 | 13 / 19 / 13% | 72 / 53 / 73% |

Kết luận: hybrid official **không** cải thiện độ thật của giá trị so với faithful. Canonical entity
cải thiện rõ nhưng vẫn xa Faker/bản gốc. Regex span là xấp xỉ (có thể bắt nhầm số không phải SĐT);
dùng để so tương đối giữa pipeline trên cùng corpus, không phải tỉ lệ tuyệt đối.
