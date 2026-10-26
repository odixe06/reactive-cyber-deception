# Exp3 Qwen3-8B: faithful và fields/sentence-style

Sinh/pull/import đã đủ cả hai nhánh, mỗi nhánh2×1000. Phiên tiếp tục chỉ
chấm output hiện có cùng faithful/control; không sinh lại. Trạng thái scorer
hiện hành tại [ledger](../../../../docs/operation/kaggle-runs.md) và
[handover](../../../../docs/operation/handover.md); manifest `scoring_build.json`.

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
thành công và READY đã kiểm trước push (lịch sử tại ledger). Không đổi global login; process-scoped helper.

## Tiếp tục / tiêu chí hoàn tất

1. Sinh/pull/coverage/import đã hoàn tất; không push lại bốn generator.
2. Kiểm `scoring_build.json`: source/hash/IDs/control, fullrequire1000.
3. Watch/pull hai scorer theo ledger bằng helper kiểm exit0; ERROR đọc log trước sửa.
4. Render fields với processing cố định; copy faithful/control nguyên byte,
   hash provenance. Chấm require1000 trên Kaggle cùng runtime, có guard/ledger.
5. Báo đủ FC/CC/SSdoc/SScorpus, coverage/errors/finish, field-source/fallback,
   residue/leakage và qualitative limitations. Chỉ promote khi đủ kiểm/chất
   lượng; còn thiếu giữtrial, không gọi partial là full.

Bài học từ lần gpt-oss trước: budget phải tính startup, work×1.3 và drain;
không chấm thiếu ID. Generation và scoring đều đủ coverage; kết quả ở phần chấm bên dưới.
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

Phiên trước dừng khi đã đủ sinh/import; phiên tiếp tục đã chấm output có sẵn, không sinh lại. Kết quả bên dưới.
Watcher trước đó bỏjob unknown/pullfailed; đã sửa terminal-state/
retry, regression đỏ→xanh. Không có cloudkernel/watcher dự án còn chạy khi đóng.
Source/log/hash/processing_manifest đủ tái lập; import bằng
`PYTHONPATH=. python scripts/import_qwen_close_20261026.py` (khônglaunchGPU).

## Chấm tiếp sau bàn giao

Builder `scripts/build_pending_exp3_scoring_20261026.py` thêm năm control frozen
của full trước (Llama/gpt hybrid/faithful, Faker-style) và Qwenhai nhánh: bảy
phương án/run, hai run, matched1000ID, không sửa output/rule/metric. Scorer guard35phút,
encoder/runtime cùng notebook; báo thêm900ID ngoài pilot thiết kế cũ. Các nguồn
và SHA từng file trong `scoring_build.json`, validation/import/pairedsummary bằng
`scripts/summarize_pending_exp3_scoring_20261026.py`. Không tựpromote từ statusCOMPLETE.

## Kết quả chấm đủ2×1000

Hai scorer COMPLETE/pull exit0; summaries/CSV đủID và codehashđạt. Kết quả ở
`scoring/run{1,2}/`, có generations đúng nhãn cạnh summary/metrics, tách khỏi
file generationgốc. `comparison_mean.csv` là trung bình hai run, không gộp
Fakerdeterministic thành hai replicate độc lập.

| Qwen3-8B | FC | CC | SS_doc | Còn placeholder, TB/run |
|---|---:|---:|---:|---:|
| Faithful |0.733350|0.914873|0.942107|853.5|
| Fields + pipeline |0.986380|0.945884|0.925162|0|

Delta hybrid−faithful: FC+0.253030, CC+0.031011, **SS−0.016945**.
Ngoài100ID thiết kế: hybridFC0.986306/CC0.945536/SS0.925203; khônglọcID.
Hybrid0literaloverlap; faithfulkhôngthayhếtplaceholder nên SScao khôngđủ nói
honeydatađạt. Tỷ lệ fieldmodel94.38/94.26%, còn lại typedfallback.
Faker-style cùngruntimeFC0.990568/CC0.950698/SS0.929181, ngang/hơnhybrid;
không chứng minh ưu thế LLM. PHONEunique chỉ9.55/9.25% trên2000field/run;
không gọi macro cao là đa dạng/thực tế. `field_audit.json` dùng heuristic giữnguyên,
không phải validatorcountry hay đánhgiá attacker. Chọn cohort/mứcgiớihạn tại docs/results.
