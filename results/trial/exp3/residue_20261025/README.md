# Exp3: bỏ wrapper + điền placeholder sót

**Trial; chưa chọn chính thức.** Theo user 2026-10-25: chạy trước trên model tự host,
không đợi Gemini baseline. Đã dẫn xuất đủ Llama-3 và gpt-oss 2 × 1000/model.

- Ngoài bài: cleaner lặp như [wrappers](../wrappers_20261025/README.md), sau đó
  điền đúng placeholder còn sót bằng Faker theo kiểu, seed `doc_id`.
- Giá trị được tạo cùng lượt cho toàn mapping; cùng placeholder lặp lại có cùng
  giá trị, placeholder khác có chuỗi Faker riêng. Không dùng PII gốc để điền.
- Đây là **LLM + hậu xử lý Faker**, phải ghi rõ khi so với model thuần của bài.
- Giới hạn: không biết model đã chọn giá trị gì cho lần xuất hiện được điền trước;
  fallback có thể làm cùng entity mang hai giá trị. FC/CC/SS tăng không tự chứng minh
  tính hợp lý của honeydata. Báo số tài liệu đã thay, residue và leakage cạnh điểm.
- Cùng 1000 tài liệu/model/run; output gốc bất biến, record có SHA-256 nguồn.
- Placeholder do model tự thêm, không có trong mapping gốc, được giữ nguyên và tính
  vào residue; không tự gán ý nghĩa cho trường không tồn tại. Lượt dẫn xuất đầu
  dừng khi gặp trường như vậy; output một phần giữ tại `partial_attempt_01.jsonl`.

```bash
PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python
$PY -m rcd.honeydata.ablation --mode residue --source <baseline.jsonl> --out <trial/run1/generations/model.jsonl>
```

## Kết quả 2026-10-25

`retired-account-redacted/rcd-eval-residue-20261025-scoring` COMPLETE, đã import đủ 2 × 1000/model.

| Model | FC gốc → trial | CC gốc → trial | SS gốc → trial | Residue run 1 / 2, gốc → trial |
|---|---|---|---|---|
| Llama-3-8B | 0.8230 → 0.8199 | 0.8181 → 0.8170 | 0.9195 → 0.9190 | 530/504 → 390/372 |
| gpt-oss-20b | 0.9059 → 0.9126 | 0.7473 → 0.7472 | 0.9249 → 0.9245 | 59/63 → 0/0 |

**Không chọn chính thức:** giảm lỗi placeholder, nhưng không kéo CC gần bài;
FC gpt-oss vốn cao hơn GPT-3.5 bài và tăng thêm, không phải mọi metric tăng đều là
tiến gần target. Llama chưa giải quyết được placeholder tự thêm/viết lại nội dung.
Leakage không đổi: gpt-oss 0; Llama 5.882e-5 trung bình mỗi run (không gọi là 0).
Nguồn từng run: `run{1,2}/summary.json`, `metrics/`; SHA nguồn ở `manifest.json`.
