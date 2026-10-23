# Kết quả chính thức

Chỉ các lần chạy theo cấu hình chính thức, chạy sau khi sửa đồng hồ WSL (từ 2026-10-23 13:03). Bảng kết quả, tiến độ và so sánh với bài: [docs/results.md](../../docs/results.md). Cách chạy lại: [docs/runbook.md](../../docs/runbook.md). Lượt thử, sai kỹ thuật: [../trial/](../trial/README.md).

2026-10-24 đã thay 5 phép đo CPU cao, giữ tên lượt/cách ghép đối chứng; bản cũ ở `results/trial/<exp>/host_load_20261024/`. Thay đổi vận hành NTP đã được duyệt và probe từng lượt: [bảng chạy thay](../../docs/results.md#lô-chạy-thay-2026-10-24), audit/provenance tại `results/logs/measurement_20261024/`.

| Thư mục | Thí nghiệm | Ghép với | Phân tích |
|---|---|---|---|
| `exp1/` | Exp1 không mã hóa (Fig. 4): `<one\|two\|seq>_<nosat\|sat>_r<k>`, `one_*_hscut_r<k>` (bắt tay lúc cắt, 10 lượt đầu) | — | `python -m rcd.netexp.analyze_exp1 --root results/official/exp1` |
| `exp1_tls/` | Exp1 mã hóa (Table 2), lần **redirect** (live migration VM): `<ssh\|h2\|mqtt>_r<k>` | **đối chứng** `exp1_tls_ctrl/<proto>_r<k>` | `python -m rcd.netexp.analyze_exp1_tls --root results/official/exp1_tls --ctrl results/official/exp1_tls_ctrl` |
| `exp1_tls_ctrl/` | Exp1 mã hóa, lần **đối chứng** (alert chỉ ghi, không redirect), cùng VM và workload | là "pre" của Table 2 cho lần redirect cùng `<proto>_r<k>` | như trên |
| `exp2/` | Exp2 (Fig. 5, KVM blocking): `blocking_r<k>` | — | `python -m rcd.netexp.analyze_exp2 --root results/official/exp2` |
| `exp3/v2/` | Exp3 (Fig. 6): `run<1\|2>/generations/*.jsonl`, `run<k>/summary.json`, `metrics/` | Faker = đối chứng không LLM | `python -m rcd.honeydata.evaluate` hoặc `kaggle/eval_notebook.py` |
| `exp4/` | Exp4 (Fig. 8, kiểu Pi 4): `one_<nosat\|sat>_r<k>` | — | `python -m rcd.netexp.analyze_exp1 --root results/official/exp4 --cpu-fraction 0.30` |
