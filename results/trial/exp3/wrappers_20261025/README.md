# Exp3: bỏ wrapper lồng nhau

**Trial; chưa chọn chính thức.** Theo user 2026-10-25: chạy trước trên model tự host,
không đợi Gemini baseline. Đã dẫn xuất đủ Llama-3 và gpt-oss 2 × 1000/model.

- Input: toàn bộ 1000 output/model/run, lấy lần thành công cuối của từng `doc_id`.
- Thay đổi ngoài bài: lặp `clean_output` đến ổn định để bỏ câu dẫn rồi `<document>`
  hoặc code fence còn lại. Bài không công bố cleaner hay quy trình hậu xử lý này.
- Không điền placeholder, không sửa nội dung thân. Dùng `raw` làm nguồn để tránh
  bỏ mất wrapper đã được cleaner baseline xử lý một phần.
- Cùng corpus v2, model, output gốc, công thức FC/CC/SS. Chấm riêng và so paired
  từng tài liệu với baseline; giữ cả lượt không cải thiện.
- Có nguy cơ cleaner nhầm câu dẫn hợp lệ ở đầu tài liệu; kiểm output đã thay.
- Mỗi record dẫn xuất giữ SHA-256 và đường dẫn file gốc; không ghi đè baseline.

```bash
PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python
$PY -m rcd.honeydata.ablation --mode wrappers --source <baseline.jsonl> --out <trial/run1/generations/model.jsonl>
```

## Kết quả 2026-10-25

`retired-account-redacted/rcd-eval-wrappers-20261025-scoring` COMPLETE, đã import đủ 2 × 1000/model.
Trung bình hai run, cùng metric baseline (`CC_bert_text_idx`, `SS_doc`):

| Model | FC gốc → trial | CC gốc → trial | SS gốc → trial | Residue run 1 / 2 |
|---|---|---|---|---|
| Llama-3-8B | 0.8230 → 0.8134 | 0.8181 → 0.8179 | 0.9195 → 0.9195 | 530 / 504 |
| gpt-oss-20b | 0.9059 → 0.9059 | 0.7473 → 0.7473 | 0.9249 → 0.9249 | 59 / 63 |

Llama đổi 338/350 tài liệu; gpt-oss không đổi. **Không chọn chính thức:** không
giúp tiến gần bộ điểm bài báo. Bỏ wrapper làm FC giảm cho thấy metric tổng số dấu
câu/độ dài có thể bù trừ giữa các lỗi; không coi việc thêm lại wrapper là sửa format.
Nguồn từng run: `run{1,2}/summary.json`, `metrics/`; SHA nguồn ở `manifest.json`.
