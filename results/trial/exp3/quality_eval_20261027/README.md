# Exp3: chấm chung quality repair, không phải phương án mới

Hai phương án có thư mục riêng: [typed](../typed_repair_20261027/README.md),
[entity](../entity_repair_20261027/README.md). Thư mục này chỉ giữ scorer/controls,
manifest và kết quả chung, không gộp hai thuật toán hoặc đổi evaluator.

3models×2run×1000ID, mỗi model có typed/entity/hybrid-control; Faker-stylecontrol
thêm mộtfile/run. Hai bản Faker deterministic không là2rep độc lập. Scoring dùng
FC/CC_BERT_index/SS_doc hiện hành; không thay bằng metric corpus hoặc model khác.
Holdout900ID và fieldquality báo riêng, không chọn metric sau khi xem số.

Job accountanhtruong1909, private2T4/GUARD45min; [receipt](push.json),
[ledger](../../../../docs/operation/kaggle-runs.md). COMPLETEv1; pull26files/0missing, đãimport20CSV×1000ID và audit exit0; không promote.
Source/config đã review và snapshot, inputhash tronginput_manifest.json.
Scorer nguyên gốc, không sinh LLM mới. Token/filecredentials không nằm trong bundle.

```bash
PYTHONPATH=. /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/build_entity_eval_20261027.py --owner anhtruong1909
```

Lệnh build khôngpush; chỉ pushversion mới khi có mục đích rõ và ghi ledger.
Giữ kernel guard, không chạy BERT local trong lúc đo mạng.

## Audit hoàn tất

[quality_audit.json](quality_audit.json) chứa đủ2run×3model×2mode, full1000 và
holdout900, validity/unchecked/semanticdiversity/consistency, pairedFC/CC/SS so
hybrid cùng model và Faker. Từng phương án có bảng/kết luận riêng trong README.
Lưu ý PHONEregistry surface vẫn còn collision sau normalization; không chọn
entityv1 khi chưa sửa lỗi này. Macro tăng nhỏ không thay bằng chứng chất lượng.
