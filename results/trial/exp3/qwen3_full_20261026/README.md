# Exp3 Qwen3-8B: faithful và fields/sentence-style

**Checkpoint 2026-10-26 13:45 UTC+7: đã push4 kernel, lần kiểm gần nhất cả4 RUNNING.**
DatasetREADY, guards/metadata kiểm trước push; owner/thời gian/log trong
`experiment.json`, ledger và `watch.log`. User cho phép cloud tiếp tục sau khi
máy local tắt, pull khi xong. Chưa có kết quả full Qwen để kết luận.

## Phạm vi / khác bài

Qwen3-8B là model bổ sung ngoài bài. Hai nhánh riêng, mỗi nhánh hai run trên đủ
1000 ID corpusv2, cùng sanitizer/corpus với các model khác:

- Faithful: prompt/template baseline hiện hành, sinh toàn văn. Tên faithful nói
  về pipeline; không biến Qwen thành model được đánh giá trong bài.
- Cải tiến: model sinh JSON giá trị field, parser sửa/khôi phục key, renderer chèn
  vào template nguyên bản. Field không hợp lệ dùng typed Faker fallback; bước
  sentence-style bỏ dấu kết câu mới ở field vốn không có dấu đó, giữ dấu nội bộ
  email. Đây là kỹ thuật thêm ngoài bài, không phải output LLM thuần. Ghi tỷ lệ
  field lấy từ model/fallback, residue, literal overlap và giới hạn đa dạng.

Dùng nguyên `rcd/honeydata/{processing,ablation}.py` đã khóa hash trong
`experiment.json`; không chỉnh quy tắc sau xem điểm Qwen. Giữ control hybrid
Llama/gpt và Faker-style, faithful Qwen chấm cùng runtime. Không thay metric,
ngưỡng hay chọn subset đẹp để promote. Probe Qwen v1 cũ không thay full cohort.

## Runtime / sharding / guards

Qwen/Qwen3-8B fp16, vLLM TP2 trên2×T4, thinking=false, context8192,
temperature0.7/top_p0.95/max_tokens4096; seed run*100000+docnumber.
Hai shard disjoint500 ID/run, mỗi kernel xử lý cảhai run,1000 inference.
Chunk50 thay100 để append/progress thường hơn; sampling seed vẫn theo ID.
Guard faithful180phút/fields140phút, stall20phút. Budget là ước lượng bảo thủ
cho promptv2, không phải thông lượng Qwenv2 đã đo; phải ghi throughput sau chạy.

| Owner | Kernel | Build dir | Guard |
|---|---|---|---|
| odixe0502 | rcd-qwen3-faithful-s0-20261026 | kaggle/build/qwen3-faithful-20261026/kernel-s0 |180phút|
| odixe0502 | rcd-qwen3-faithful-s1-20261026 | kaggle/build/qwen3-faithful-20261026/kernel-s1 |180phút|
| minhtran0601 | rcd-qwen3-fields-s0-20261026 | kaggle/build/qwen3-fields-20261026/kernel-s0 |140phút|
| minhtran0601 | rcd-qwen3-fields-s1-20261026 | kaggle/build/qwen3-fields-20261026/kernel-s1 |140phút|

`build.py` tái dựng, `experiment.json` giữ corpus/code hashes, params, ID,
output dirs và budget. `launch_quota.json` là quota **trước build**, cần kiểm
lại trước launch. Log upload: `dataset_{faithful,fields}.log`; cảhai upload
thành công nhưng READY chưa kiểm. Không đổi global login; process-scoped helper.

## Tiếp tục / tiêu chí hoàn tất

1. Kiểm READY hai dataset trong manifest, quota/slot tối đa2/account; kiểm guard
   và metadata private/2×T4. Push đúng builddir, ghi ledger ngay từng push.
2. Watch/pull chỉ4kernel trên; watcher local dừng không hủy cloud. Pull bằng
   helper có kiểm exit0; nếu ERROR đọc log trước sửa, giữ output partial.
3. Kiểm mỗi shard đúng500ID/run, giao rỗng, union1000 mỗi nhánh/run. Import
   vào trial, không dùng default import destination official.
4. Render fields với processing cố định; copy faithful/control nguyên byte,
   hash provenance. Chấm require1000 trên Kaggle cùng runtime, có guard/ledger.
5. Báo đủ FC/CC/SSdoc/SScorpus, coverage/errors/finish, field-source/fallback,
   residue/leakage và qualitative limitations. Chỉ promote khi đủ kiểm/chất
   lượng; còn thiếu giữtrial, không gọi partial là full.

Bài học từ lần gpt-oss trước: budget phải tính startup, work×1.3 và drain;
không chấm thiếu ID. Chưa có thành công/thất bại Qwenfull để kết luận.
Trạng thái vận hành cập nhật tại [handover](../../../../docs/operation/handover.md),
sổ push tại [ledger](../../../../docs/operation/kaggle-runs.md).

## Kết quả lúc đóng phiên

Cả4kernel COMPLETE;4pull đều exit0; chi tiết đúng tại
pull_status.json/coverage_audit.json. Mỗi nhánh faithful/fields đủ2×1000,
shard500/run, giao rỗng/union1000, đã import raw và render hybrid.
Faithful raw/import tại raw/faithful; fields tại raw/fields-json;
run1/run2/generations chứa faithful và fields-sentence-style.
Fields strict lỗi8/1000(run1),3/1000(run2); hybrid lấy model94.38%/94.26%field,
phần còn lại typedFaker. Không đồng nhất lỗi strict với mất inference.

**CHƯA CHẤM FC/CC/SS, khôngpromote.** User yêu cầu dừng nên không mở scorer
kernel mới. Phiên sau chỉ cần chấm dữ liệu đã pull, không sinh lại.
Watcher trước đó gặp DNS và bỏjob unknown/pullfailed; đã sửa terminal-state/
retry, regression đỏ→xanh. Không có cloudkernel/watcher dự án còn chạy khi đóng.
Source/log/hash/processing_manifest đủ tái lập; import bằng
`PYTHONPATH=. python scripts/import_qwen_close_20261026.py` (khônglaunchGPU).
