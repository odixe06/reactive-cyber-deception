# Bàn giao — 2026-11-15 20:30, tiếp tục backup

## Trạng thái

User yêu cầu kiểm tra treo, xóa backup xong nhưng giữ official.
Job cũ `spe-full-backup-resume-20261115-2030` cancelled21:18:50 để ngăn prune official.
20/21part root3 verified, `.001` thiếu remote sau40phút upload không timeout.
Job mới `spe-full-backup-retain-official-20261115`, PID29432, queue delivery,
systemd-inhibit sleep; timeout900s x3 cho upload, reuse SHA remote.
Giữ toàn bộ results/official/, kể cả partial; đã hỏi user phạm vi partial/excluded.
Chưa xóa raw. Các part staging đã verified được uploader xóa ngay.

[Restore/receipts/log](backup-20261115-full/RESTORE.md).
Log `docs/operation/backup-20261115-full/retain-official.log`.
State `/home/odixe/.codex/long-jobs/jobs/spe-full-backup-retain-official-20261115/state.json`.

## Bước tiếp

1. Khi completion đến kiểm state/log, completion.json, remote SHA/size; official raw vẫn local.
2. Nếu lỗi sửa đúng bước, giữ raw và staging chưa backup đầy đủ.
3. Cập nhật registry backup location và push receipts/docs khi hoàn tất.
4. Chỉ xóa partial trong official nếu user xác nhận phạm vi; không mở archive/.

## Ngữ cảnh nghiên cứu

Campaign640run/320pairs hoàn tất. [Results](../results.md), [findings](../findings.md).
Policy khớp nhưng có package throttle/host swap; chưa chứng minh causal.
Không đổi N/method hoặc tự chạy campaign mới.

## Việc tay

Giữ máy bật, mạng ổn định trong lúc backup. Chưa cần thao tác khác.
