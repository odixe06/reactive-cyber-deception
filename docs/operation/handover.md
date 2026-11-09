# Bàn giao — 2026-11-10T00:30:26+07:00

**User chọn3,6GHz; kiểm lại môi trường trước baseline. OfficialN0.**
Freshisolation24 đang chạy, biênCI95%mean/request/s±1%,p99±3%;±1%thamchiếu.
Source/protocol `3c78c3d` đãpush vàverifyremote trướclaunch.

## Job đang chạy

- Job `rcd-exp1-env3600-p99-3pct-20261110`, supervisorPID13022, statusrunning
  đãverify1lần;log thấyattempt1/24, chưa kếtluậnđạt.
- [Root/log/protocol](../../results/trial/exp1/isolation_kernel43_3600_p99_3pct_20261110/README.md).
- State `/home/odixe/.codex/long-jobs/jobs/rcd-exp1-env3600-p99-3pct-20261110/state.json`.
- codex-long-jobs deliveryqueue vềthread; khôngmodelpoll. Worker đo→report→gate;
  marker `EXP1_ENV3600_24_GATE_COMPLETE` chỉ sauđủ24/6CI. Không tựmởofficial.
- Kiểm khi cần:
  `bash /home/odixe/.codex/skills/codex-long-jobs/scripts/codex-long-jobs status --name rcd-exp1-env3600-p99-3pct-20261110`.
  Dừng chỉ khi useryêu cầu: cùnglệnh thay `status` bằng `cancel`.

## Kiểm phiên hiện tại

- Kernel `7.0.0-43-generic`;3containers dừng trước launch.
- User đãsetupDocker/CPUlock/cap3600/Kagglebudget/rootpartition.
- Readback16policy/resources/images/CPU-RAM9noswap/IRQ/partition/budget PASS;
  receipt `results/trial/exp1/isolation_kernel43_3600_p99_3pct_20261110/preflight.json`.
- 278tests PASS/3,64s; author source và Composeconfig PASS.
- Không xóa raw; thay đổi Git có sẵn ngoài phạm vi giữ nguyên.

## Cohort trước (đãdừng)

- Job `rcd-exp1-kernel43-cap3400-20261107`: failed exit1 lúc
  2026-11-08 00:39:34 UTC+7, assertion CI sau24/24 attempt exit0.
- State `/home/odixe/.codex/long-jobs/jobs/rcd-exp1-kernel43-cap3400-20261107/state.json`.
- [Raw/audit/CI/log](../../results/trial/exp1/isolation_kernel43_cap3400_20261107/README.md):
  recompute24raw/metrics/checks/6CI và62SHA/profile/allocations/infra khớp.
  Mọi blocking runtime check PASS;4/6 timing endpoint PASS, hai p99 FAIL.
- Khi kếtphiên08/11:3container/challenge đãdừng.
  Cap3600 trước cũng đã dừng, [audit](../../results/trial/exp1/isolation_kernel43_20261107/README.md).

## Profile trước reboot (lịch sử)

Trước reboot capCPU2–7=3400MHz, canonical `host_policy.json` vẫn3600.
Snapshot `/run` cũ không còn; không dùng trạng thái này thay readback mới.
Source thử3400 đã push `4bf7c56` trước đo;272tests PASS.
[Thiết kế và kết luận chẩn đoán](../analysis/exp1-kernel43-cap3400-20261107.md).

## Việc tiếp / tiêu chí

1. Đợi completionqueue; xemstate/log, không relaunch hoặc sửa frozensource.
2. Freshisolation24 ở root mới theo yêu cầu user, cùng workload/seed;CImean/request/s±1%,p99±3%,báo±1%thamchiếu.
   Audit raw/6CI/infrastructure; fail thì dừng, không tự retry/đổi cap/loại mẫu.
   Controller gần100%CPU là dấu hiệu, chưa chứng minh nguyên nhân p99.
3. Chỉ sau profile đạt isolation24: đồng nhất actual/canonical, freeze/push,
   validation14→audit→fresh official280. Không nhập trial/historical cohort.
   Baseline→full trước ablation; noH/noL+Clock còn chờ. Methodfailures giữ outcome;
   lỗi vận hành/harness dừng ngay, không retry theo yêu cầu user.

## Phạm vi / việc tay

User đã setup root3,6GHz thành công; hiện không cần lệnh tay. Baseline chưa mở.
Raw baseline kernel42 đã xóa đúng phạm vi; [receipt](baseline-reset-20261107/README.md).
Exp1SPE dừng sauF/D,A→P chờ: [state](../../experiments/exp1_spe/README.md).
Exp2–4 không chạy mới. Không đọc archive; env/credentials/cache/rawbulk ngoài Git.
