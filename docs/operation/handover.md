# Bàn giao — 2026-11-15, full/ablation Exp1 mã hóa hoàn tất audit có giới hạn

## Trạng thái cuối

Đo640run/320pairs xong05:07; analyzer xong06:01; post-audit v2 xong06:26:38.
Supplement A control-null/byboot/pairedCI hoàn tất. Không còn job đang chạy; stack đo đãdừng.
[Report](../../results/official/exp1_spe/full_ablation_resume10_kernel43_3600_20261114/AUDITED_REPORT.md),
[kết quả chính thức và giới hạn](../results.md), [registry](../../results/classification.json).

Ba root dưới results/official/exp1_spe/: prefix `full_ablation_kernel43_3600_20261114`
giữblock1–3/168; `full_ablation_resume4_kernel43_3600_20261114` giữblock4–9/208;
`full_ablation_resume10_kernel43_3600_20261114` giữblock10–20/264.
Partialblock4/root1 vàblock10/root2 ngoàiN,63meta giữtạichỗ.

## Audit và artifact

Root3/AUDITED_REPORT.md và analysis/{analysis.json,REPORT.md,raw_numeric_audit.json,
selected_raw_sha256.json,ks_combined.json,paired_numeric_audit.json,by_boot.json,a_control_null.json}.
Root1/2 không có SHA manifestcuối gốc; kiểm hiệntrạng, không chứng minh integrity trướcaudit.
IRQdistribution khớpba boot, deviceidentity chưa chứngminh. Những giới hạn giữtrongreport/registry.
Audit v1 lỗi đườnginvocation A-suite; v2 sửa đúngrunner rồiPASS, giữhai script/log.
Longjobs cuối `spe-full-postaudit-v2-20261115`: succeeded; state dưới ~/.codex/long-jobs/jobs/.

## Bổ sung hỏi hardware

Đã rà640telemetry; cópackagethrottle/hostswap dùpolicykhớp. Xem findings và operation/full-hardware-audit-20261115.json. Chưa chứngminh causal; khônglọc/rerun; report/receiptđãbổsung giới hạn.

## Việc tiếp

Yêu cầu tiếp tục campaign đã hoàn tất. Không tự mở chiến dịch hoặc sửa method.
Nếu user muốn cải thiện stealth: cần chốt scope riêng cho SSHcontent (functionalPASS nhưngbudget0/5)
và H2/full có1/20throughputfail; giữ nguyên campaign này làm bằngchứng.

## Việc tay

Không cần. User đã yêu cầu commit/push phiên này; kiểm Git để xác nhận commit mới nhất. Máy có thể dùng bình thường.
