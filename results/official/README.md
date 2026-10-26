# Kết quả chính thức

Gồm cấu hình chính thức sau sửa đồng hồ WSL và phương án mới được chọn từ trial
trên Linux native; tách thư mục theo phương pháp/host, không gộp lô. Bảng kết quả:
[docs/results.md](../../docs/results.md). Cách chạy lại: [docs/runbook.md](../../docs/runbook.md).
Mọi kỹ thuật ngoài bài được ghi trong README phương án. Lượt thử: [../trial/](../trial/README.md).

2026-10-24 đã thay 5 phép đo CPU cao, giữ tên lượt/cách ghép đối chứng; bản cũ ở `results/trial/<exp>/host_load_20261024/`. Thay đổi vận hành NTP đã được duyệt và probe từng lượt: [bảng chạy thay](../../docs/results.md#lô-chạy-thay-2026-10-24), audit/provenance tại `results/logs/measurement_20261024/`.

| Thư mục | Thí nghiệm | Ghép với | Phân tích |
|---|---|---|---|
| `exp1/` | Exp1 không mã hóa (Fig. 4): `<one\|two\|seq>_<nosat\|sat>_r<k>`, `one_*_hscut_r<k>` (bắt tay lúc cắt, 10 lượt đầu) | — | `python -m rcd.netexp.analyze_exp1 --root results/official/exp1` |
| `exp1_tls/` | Exp1 mã hóa (Table 2), lần **redirect** (live migration VM): `<ssh\|h2\|mqtt>_r<k>` | **đối chứng** `exp1_tls_ctrl/<proto>_r<k>` | `python -m rcd.netexp.analyze_exp1_tls --root results/official/exp1_tls --ctrl results/official/exp1_tls_ctrl` |
| `exp1_tls_ctrl/` | Exp1 mã hóa, lần **đối chứng** (alert chỉ ghi, không redirect), cùng VM và workload | là "pre" của Table 2 cho lần redirect cùng `<proto>_r<k>` | như trên |
| `exp2/ack_during_clone/` | **Exp2 cải tiến chính 26/10**: mask/repack + ACK splitting khi chờ coldclone;N3 | `results/trial/exp2/ack_during_clone_20261026/control/`, ba control cùng phiên | `python -m rcd.netexp.analyze_exp2` |
| `exp2/no_honeydata_wait/` | Exp2 cohort mask/repack 2026-10-25 (giữ riêng): KVM cold boot, không chờ ISO honeydata không dùng, blocking 125 gói; N=3 | trial baseline native `results/trial/exp2/boot_profile_20261025/full/` | `python -m rcd.netexp.analyze_exp2 --root results/official/exp2/no_honeydata_wait` |
| `exp2/` (các `blocking_r<k>` trực tiếp) | Snapshot WSL cũ, image có chờ ISO, N=6; giữ riêng | — | `python -m rcd.netexp.analyze_exp2 --root results/official/exp2` |
| `exp3/v2/` | Exp3 (Fig. 6): `run<1\|2>/generations/*.jsonl`, `run<k>/summary.json`, `metrics/` | Faker = đối chứng không LLM | `python -m rcd.honeydata.evaluate` hoặc `kaggle/eval_notebook.py` |
| `exp3/fields_sentence_style/` | Cohort cải tiến2×1000/model; JSON fields + renderer + typed fallback + sentence style, khác bài | Faithful chấm lại cùng runtime và Faker cùng định dạng;900 ID ngoài pilot | README/promotion.json/comparison.csv/fig6.png; baseline v2 giữ riêng |
| `exp3/qwen3_fields_sentence_style/` | Qwenhybrid2×1000, model bổ sung ngoài paper; chọn pipeline, không chọn faithful | FaithfulQwen và controlFaker/Llama/gpt cùng runtime;900ID ngoài thiết kế | README/promotion.json/field_audit/comparison/fig6 |
| `exp4/` | Exp4 (Fig. 8, kiểu Pi 4): `one_<nosat\|sat>_r<k>` | — | `python -m rcd.netexp.analyze_exp1 --root results/official/exp4 --cpu-fraction 0.30` |
