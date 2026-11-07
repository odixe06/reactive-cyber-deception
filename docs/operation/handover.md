# Bàn giao — 2026-11-07T22:19:03.460606+07:00

**Raw đã reset, context/docs đã gọn và checkpoint đã push GitHub. Chưa chạy lại baseline.**
Không có job Exp1 chạy; controller/IDS/lab đều dừng. Kernel hiện tại
`7.0.0-43-generic`, boot `910a6078-571f-4c29-b797-7c875e3e6fc6`.

## Exp1 plaintext

- User đã cho xóa raw campaign `paper_baseline_3600_20261107` và chạy fresh N0
  trên kernel hiện tại; **không còn continuation từ 182 lượt kernel42**.
- [Receipt reset](baseline-reset-20261107/README.md): xóa đúng raw baseline/controls;
  giữ manifest/source/log, inventory SHA và metric tham khảo. Trial khác giữ nguyên.
- CPU/RAM/rootpartition/IRQ/budget/images/source/Python/packages/clocksource đã
  verify sau reboot; chỉ kernel42→43 khác. Không bỏ kernel guard để ghép cohort.
- Locks đã apply trong boot hiện tại; không apply chồng snapshot `/run`.
  Governor/EPP/C-state/NTP, rule/load/metric/images giữ nguyên. Profile và phương
  pháp ở [quyết định](../decisions.md), lệnh ở [runbook](../runbook.md).
- Evidence kernel42: isolation24 đạt6CI±1%, runtimevalidation14 đủ artifact.
  Đây là bằng chứng lịch sử, chưa chứng minh runtime kernel43; không nhập N mới.
- Job cũ `rcd-exp1-baseline3600-official-20261107-1539` cancelled20:04:04.
  State ở `/home/odixe/.codex/long-jobs/jobs/rcd-exp1-baseline3600-official-20261107-1539/state.json`.
  Queue notification cũ không phải yêu cầu relaunch.

## Việc tiếp, theo thứ tự

1. Checkpoint `main` đãpush vàremoteSHAđãverify; [checks](baseline-reset-20261107/checks.json)
   lưucommit.268tests/24Composeconfigs/currentlinksPASS,secretpatternscan0match.
   Sau bất kỳ source/configchange mới, kiểm/push lại trước phép đo official.
2. Sau push mới chuẩn bị kiểm nghiệm/validation kernel43 với cùng profile đã chọn,
   root trial mới, giữ stopfirstoperational/harness; audit trước freshbaseline280.
   Không sửa ngưỡng/metric để đạt hoặc xem validation42 là validation43.
3. Fresh official N0: 120primary+120matchedcontrols+40echo-ID, không import raw cũ.
   Dùng long-jobs/taskset8–15/inhibit; stop/cleanup khi bất thường, không retry.
4. Sau baseline: pilot noH/noL cóClock trước officialfull/ablation; so baseline–full
   trước ablation. Full đã chốt, không cần hỏi chọn module lại.

## Phần việc khác

Exp1 mã hóa đang dừng sau pilotF/D; A rồiP chưa chạy. Trạng thái, giới hạn và
việc tiếp ở [exp1_spe](../../experiments/exp1_spe/README.md).
Exp2–4 chưa có yêu cầu chạy mới; historicalcohort giữ trial theo registry.

## Việc tay / phạm vi phiên

Hiện không cần user thao tác tay. Sau reboot mới cần 5lệnh ở runbook;
không đổi bootdefault hay quay kernel42 nữa. Không đọc/đụng `archive/`.
Push chỉ source/config/tests/docs/instructions và provenance/summaries cần thiết;
không `.env`, credentials thật, cache, VM hoặc rawbulk. Dữ liệu local khác giữ nguyên.
