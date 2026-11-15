# Bàn giao — 2026-11-15 20:30, tiếp tục backup

## Trạng thái

User yêu cầu kiểm tra treo, xóa backup xong nhưng giữ official.
Job cũ `spe-full-backup-resume-20261115-2030` cancelled21:18:50 để ngăn prune official.
20/21part root3 verified, `.001` thiếu remote sau40phút upload không timeout.
Job mới `spe-full-backup-retain-official-20261115`, PID29432, queue delivery,
systemd-inhibit sleep; timeout900s x3 cho upload, reuse SHA remote.
User chốt chỉ giữ run chính thức. Dùng analysis/selected_raw_sha256.json xác định640run và admission tương ứng; giữ source/shared metadata/báo cáo tracked. Script scripts/prune_backed_up_excluded_full.py --apply chỉ xóa excluded theo inventory sau remoteSHA + localSHA.
Chưa xóa raw. Các part staging đã verified được uploader xóa ngay.

[Restore/receipts/log](backup-20261115-full/RESTORE.md).
Log `docs/operation/backup-20261115-full/retain-official.log`.
State `/home/odixe/.codex/long-jobs/jobs/spe-full-backup-retain-official-20261115/state.json`.

Cleanup lượt đầu đã verify: watcher succeeded, xóa2643file excluded root1/root2,
12.156.006.446bytes (~11,32GiB); receipt `backup-20261115-full/excluded-prune.json`.
18600selectedfiles của640run vẫn đủ local. RemoteSHA root1/root2 kiểm lại PASS.
Root3backup vẫn running, chưa completion; không xóa excluded root3 trước receipt.
Ổ còn72GiB lúc kiểm. Không còn cleanup process chạy.

## Bước tiếp

1. Khi completion đến kiểm state/log, completion.json, remote SHA/size; official raw vẫn local.
2. Nếu lỗi sửa đúng bước, giữ raw và staging chưa backup đầy đủ.
3. Cập nhật registry backup location và push receipts/docs khi hoàn tất.
4. Chạy scripts/prune_backed_up_excluded_full.py --apply sau receipt root3; kiểm đủ18600 selectedfiles còn local, push deletion receipt. Không mở archive/.

## Ngữ cảnh nghiên cứu

Campaign640run/320pairs hoàn tất. [Results](../results.md), [findings](../findings.md).
Policy khớp nhưng có package throttle/host swap; chưa chứng minh causal.
Không đổi N/method hoặc tự chạy campaign mới.

## Việc tay

Giữ máy bật, mạng ổn định trong lúc backup. Chưa cần thao tác khác.
