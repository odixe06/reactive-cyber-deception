# Bàn giao — 2026-11-15 17:42, đã pause theo yêu cầu user

## Trạng thái khi tắt máy

Không còn tiến trình backup/upload. Uploader `spe-full-backup-parallel-20261115`
cancelled17:41:54 theo yêu cầu; watcher `spe-backup-pause-root2-20261115` succeeded.
User chốt dừng sau root2, không tự resume.

Root1 (`full_ablation_kernel43_3600_20261114`) và root2
(`full_ablation_resume4_kernel43_3600_20261114`) đã upload privateRelease và verifySHA.
Root3 (`full_ablation_resume10_kernel43_3600_20261114`) chưa backup; raw cả3root vẫn local,
chưa xóa. Staging `.backup-full-20261115/` trống; ổ còn108GiB theo df.
[Restore/receipts/log](backup-20261115-full/RESTORE.md), receipt `pause-after-root2.json`.

## Sau khi user yêu cầu tiếp tục

1. Không chạy lại setup đo: task hiện tại chỉ backup, không campaign.
2. Chạy script `scripts/backup_full_release_parallel.py` qua longjobs/inhibit ở jobname mới.
   Script verifyremote2receipt rồi bỏ qua2root đãbackup, xử lýroot3.
3. Chỉ sau đủ3rootverify mới kiểm lạiSHA và xóa fileuntracked theoinventory;
   giữtrackedreports/audits. Nếu lỗi: giữraw, chẩnđoán bước lỗi, không bỏfile.
4. Kiểm completion/remoteassets/dung lượng; cậpnhậtregistry vịtrírawremote vàpushdocs.

## Ngữ cảnh nghiên cứu

Campaign640run/320pairs hoàn tất. [Results](../results.md), [findings](../findings.md).
Policykhớp nhưngcópackagethrottle/hostswap; chưachứngminh causal.
KhôngđổiN/methodhoặctựchạycampaignmới.

## Việc tay

Có thể tắt máy. Sau bật máy, chỉ yêu cầu tiếp tục backup khi sẵn sàng.
