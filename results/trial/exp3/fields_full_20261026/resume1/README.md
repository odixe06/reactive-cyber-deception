# Bù 401 ID gpt-oss run 2

Đây là hoàn tất lô full cùng phương pháp, **không phải thử kỹ thuật mới**. Giữ
nguyên 1599 output đã sinh, không dùng điểm metric để chọn ID. Nguyên nhân dừng
sớm và cách tránh: [bài học](../../../../../docs/lessons-learned.md#vận-hành--lưu-bằng-chứng).

`manifest.json` ghi ID thiếu, phân chia201/200, seed/model/params giữ nguyên,
code commit, budget70 phút có drain15 phút, push time và build/output path.
`corpus_missing_run2.jsonl` giữ đúng401 tài liệu; prompts đã so bằng từng JSON với
bundle full ban đầu. Kỹ thuật ngoài bài vẫn là fields/renderer/Faker/style như
[trial cha](../README.md); sửa budget không đổi model/precision/metric.

```bash
PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python
$PY results/trial/exp3/fields_full_20261026/resume1/rebuild.py
# Chỉ khi cần chạy lại; kiểm quota/slot trước push, không đè output đã đo.
$PY scripts/kaggle/kaggle_as.py minhtran0601 -- kaggle datasets create -p kaggle/build/fields-resume1-20261026/dataset
$PY scripts/kaggle/kaggle_as.py minhtran0601 -- kaggle datasets status minhtran0601/rcd-fields-missing-r2-20261026
$PY scripts/kaggle/kaggle_as.py minhtran0601 -- kaggle kernels push -p kaggle/build/fields-resume1-20261026/kernel-gptoss-s0
$PY scripts/kaggle/kaggle_as.py minhtran0601 -- kaggle kernels push -p kaggle/build/fields-resume1-20261026/kernel-gptoss-s1
$PY scripts/kaggle_watch.py minhtran0601/rcd-exp3-gptoss-s0-fields-resume1 minhtran0601/rcd-exp3-gptoss-s1-fields-resume1
```

Dataset đã tồn tại thì dùng phiên bản mới qua `datasets version`; không lặp
`create`. Notebook guard vẫn70 phút, mỗi account tối đa2 GPU session. Chỉ import
khi hai output run2 đủ đúng201/200 ID, union với source ban đầu đủ1000, giao rỗng.
