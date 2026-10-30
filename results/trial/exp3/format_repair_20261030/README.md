# P5 — giá trị theo chữ ký định dạng (offline) — 2026-10-30

Nhóm **đổi pipeline** (thêm stage xử lý dữ liệu sau canonical entity). Không gọi LLM: đầu vào là output
[canonical entity](../entity_normalized_repair_20261027/README.md) 2 run × 3 model × 1000 tài liệu.
Code `rcd/honeydata/format_repair.py`; lệnh `PYTHONPATH=. $PY scripts/run_format_repair_20261030.py`
→ `run{1,2}/generations/*.jsonl` (có parent SHA/stats từng tài liệu), `comparison.json`.

**Lý do (rút từ đâu):** [detectability](../detectability_20261030/README.md): bộ phân loại tách được
mọi nguồn bằng định dạng giá trị; canonical còn 13–19% giá trị khuôn mẫu.

**Quy tắc:** giữ giá trị model nếu cùng chữ ký định dạng với giá trị gốc và không khuôn mẫu
(555/1234/2345/0000/lặp 4 chữ số/dãy tăng-giảm ≥4/john.doe). Ngược lại sinh lại theo chữ ký gốc:
vẽ lại chữ số; giữ dấu phân cách, mã quốc gia, `001-`, tiền tố `EMP-`/`DOC-`, hãng thẻ; số thẻ hợp
lệ Luhn; CVC/CVV/CID vẽ lại; domain cùng TLD. NAME/ADDRESS/COMPANY giữ chữ của model. Không bao
giờ trả lại giá trị gốc. Seed theo tài liệu và placeholder.

| Model (run1; run2 tương tự) | Khuôn mẫu | SĐT khác | JSD email | FC | SS_doc | CC BERT 200 ID | Giữ giá trị model |
|---|---|---|---|---|---|---|---|
| Llama canonical → +format | 13.2 → **1.4%** | 72 → 89% | .73 → .49 | .988 → .991 | .925 → .933 | .910 → **.917** | 47.8% |
| gpt-oss canonical → +format | 19.0 → **1.0%** | 53 → 86% | .78 → .50 | .989 → .993 | .923 → .932 | — | 49.7% |
| Qwen canonical → +format | 13.2 → **0.9%** | 73 → 91% | .72 → .48 | .989 → .992 | .927 → .935 | — | 48.5% |
| Faker-style control | 1.4% | 96% | .40 | .991 | .929 | — | — |

Gate P2 chấp nhận 100% ở mọi arm. Bảng trên: CC tập 200 ID (CPU, cột `CC_bert_line_idx`).

**Chấm GPU đầy đủ** (`scripts/build_format_repair_eval_20261030.py`, kernel
`nguyenminhtran060113/rcd-format-repair-eval-20261030`, 2×7×1000 cùng runtime, 748 s; P5, canonical
parent và Faker): `gpu_scores_summary.json`, metric từng tài liệu ở `run*/metrics/`.

| Model, run1/run2 | FC | CC primary (`CC_bert_text_idx`) | SS_doc |
|---|---|---|---|
| Llama canonical → P5 | .9878/.9875 → .9914/.9916 | .9511/.9505 → **.9528/.9522** | .9253 → .9333 |
| gpt-oss canonical → P5 | .9889/.9889 → .9925/.9924 | .9513/.9501 → **.9535/.9523** | .9225 → .9323 |
| Qwen canonical → P5 | .9885/.9883 → .9918/.9919 | .9463/.9468 → **.9479/.9484** | .9268 → .9349 |
| Faker-style control | .9906 | .9507 | .9292 |

P5 tăng nhẹ cả ba metric bài trên mọi model, đồng thời giảm mạnh giá trị khuôn mẫu. Llama/gpt-oss P5
ngang hoặc hơn Faker-style control ở FC/CC/SS. Leak 0, residue 0.

**Giới hạn:** JSD phone ≈0 là **do cách xây dựng** (sinh theo chữ ký gốc), không phải bằng chứng độc
lập; chỉ số độc lập hơn là tỉ lệ khuôn mẫu, độ khác nhau, FC/SS/CC. Khoảng một nửa giá trị trường là
do chương trình sinh, nên đóng góp của LLM giảm thêm; không gọi đây là điểm LLM thuần. Chữ ký lấy từ
giá trị gốc, tức lộ *định dạng* (mã quốc gia, hãng thẻ), không lộ giá trị.

Lỗi đã gặp trước khi có kết quả: (1) `PROJECT` chỉ có 90 giá trị, ràng buộc duy nhất bão hòa và rơi vào
giá trị gốc (gate bắt 2 tài liệu). (2) dòng `CID:` Amex không được vẽ lại. (3) dòng tên chủ thẻ chép
nhầm số thẻ của model. Cả ba đã có regression test; các lần chạy hỏng không giữ output.
