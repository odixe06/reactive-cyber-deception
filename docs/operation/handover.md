# Bàn giao — 2026-11-08T00:43:26+07:00

**Baseline dừng: kernel43 cap3400 đủ24 nhưng hai CI p99 không đạt. OfficialN0.**
User cho chẩn đoán/thử một khóa khác; trial đã xong, không tự retry/đổi cap tiếp.

## Trạng thái dừng

- Job `rcd-exp1-kernel43-cap3400-20261107`: failed exit1 lúc
  2026-11-08 00:39:34 UTC+7, assertion CI sau24/24 attempt exit0.
- State `/home/odixe/.codex/long-jobs/jobs/rcd-exp1-kernel43-cap3400-20261107/state.json`.
- [Raw/audit/CI/log](../../results/trial/exp1/isolation_kernel43_cap3400_20261107/README.md):
  recompute24raw/metrics/checks/6CI và62SHA/profile/allocations/infra khớp.
  Mọi blocking runtime check PASS;4/6 timing endpoint PASS, hai p99 FAIL.
- 3container dừng, không còn measurement/challenge process; không job đo đang chạy.
  Cap3600 trước cũng đã dừng, [audit](../../results/trial/exp1/isolation_kernel43_20261107/README.md).

## Profile hiện tại

Actual capCPU2–7=3400MHz, canonical `host_policy.json` vẫn3600; chưa chọn
profile baseline. User đã retargetsudo, snapshot root gốc giữ; không apply chồng
hoặc tự restore. CPU/RAM9noswap/IRQ/partition/budget/images/host policy khác giữ.
Source thử3400 đã push `4bf7c56` trước đo;272tests PASS.
[Thiết kế và kết luận chẩn đoán](../analysis/exp1-kernel43-cap3400-20261107.md).

## Việc tiếp / tiêu chí

1. Báo blocker: cả hai cap chưa đạt gate kernel43. Cần chốt thiết kế chẩn đoán
   tiếp với user; không tự hạ xung, lặp tới pass, loại outlier hoặc nới±1%.
   Controller gần100%CPU là dấu hiệu, chưa chứng minh nguyên nhân p99.
2. Chỉ sau profile đạt isolation24: đồng nhất actual/canonical, freeze/push,
   validation14→audit→fresh official280. Không nhập trial/historical cohort.
   Baseline→full trước ablation; noH/noL+Clock còn chờ. Methodfailures giữ outcome;
   lỗi vận hành/harness dừng ngay, không retry theo yêu cầu user.

## Phạm vi / việc tay

Hiện không cần lệnh tay; baseline chưa được mở. Sau reboot phải đọc actual và
snapshot mới trước hướng dẫn apply. Không tự khôi phục3600 khi chưa chốt profile.
Raw baseline kernel42 đã xóa đúng phạm vi; [receipt](baseline-reset-20261107/README.md).
Exp1SPE dừng sauF/D,A→P chờ: [state](../../experiments/exp1_spe/README.md).
Exp2–4 không chạy mới. Không đọc archive; env/credentials/cache/rawbulk ngoài Git.
