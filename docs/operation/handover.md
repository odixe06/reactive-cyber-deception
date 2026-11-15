# Bàn giao — 2026-11-15 21:29, backup hoàn tất

## Trạng thái

Backup3root full/ablation hoàn tất. Uploader `spe-full-backup-retain-official-20261115`
succeeded0; watcher cleanup succeeded0. Không còn job backup/cleanup đang chạy.
Remote57part và3manifest SHA/size kiểm lại PASS; completion.json có đủ3root.
Staging và workdir tạm14/11 đã xóa sau verify manifest remote; diskfree109.61GiB.

User chốt chỉ giữ run chính thức:640run/18600selectedfiles còn đủ local; admission,
source và báo cáo giữ. Xóa2643file excluded root1/root2 (~11,32GiB), SHA verified;
root3 không có excluded run files cần xóa. [Restore/receipts](backup-20261115-full/RESTORE.md).
Registry có link backup và policy localraw. Raw official vẫn untracked có chủ đích;
không gitadd raw, không mở archive/ mặc định.

## Bước tiếp

Task backup/dọn excluded hoàn tất; chờ yêu cầu mới. Không tự chạy campaign.
Khi cần khôi phục excluded: dùng Release và manifestSHA theo RESTORE.md vào thư mục trống.

## Ngữ cảnh nghiên cứu

Campaign640run/320pairs hoàn tất. [Results](../results.md), [findings](../findings.md).
Policy khớp nhưng có package throttle/host swap; chưa chứng minh causal.
Không đổi N/method hoặc tự chạy campaign mới.

## Việc tay

Không cần. Có thể tắt máy.
