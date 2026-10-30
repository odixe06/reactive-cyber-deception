# Trạng thái backup v2 — checkpoint 2026-10-30

**ĐANG CHẠY, chưa hoàn tất.** User đã yêu cầu tạo Release thứ hai; tiếp tục đến khi verified/published,
không xin phép lại. Official/campaign giữ nguyên. Notion đợt 2 đã cập nhật, xem
[publication](../notion-publication-20261030-round2/README.md).

## Nguồn và phạm vi đã khóa

- Snapshot source `9aa130d3f67f96b73e50198b49cb2f27d255da29`; bundle cùng checkpoint.
  Docs tạo sau snapshot nằm trên main/Release.
- 19.184 file / 63.917.367.952 byte, 2 symlink boot nội bộ; chỉ `.env` bị loại. Danh mục cuối ở assets.
- Có image P4c `victim-golden-restore-id.qcow2` và `golden-wiped-id-v1/{state.bin,disk.qcow2}`.
- 9/9 runtime assets đã upload/tải ngược kiểm SHA256: conda, Docker images, 4 filesystem,
  snortsock volume, HF hub cache, runtime metadata. Conda restore prefix mới: 95 tests PASS,
  pip check PASS; Git bundle verify PASS. Không claim đã boot lại VM từ backup này.
- Hướng dẫn/manifests/bundle đã upload. Project tar.gz đóng gói lại với Docker `--log-driver none` đã hoàn tất: 89 phần,
  47.475.761.276 byte nén; đang upload/tải ngược. Kiểm toàn bộ nội dung tar đã PASS,
  [report](archive-verification.json).
  Release `backup-2026-10-30-v2` vẫn draft, chưa có VERIFIED.json.

## Tiếp tục / kiểm tiến trình

Workspace ngoài repo: `/home/odixe/rcd-backup-20261030-v2/`.

```bash
pgrep -af '/home/odixe/rcd-backup-20261030-v2/work/'
tail -n 3 /home/odixe/rcd-backup-20261030-v2/work/project.log
tail -n 3 /home/odixe/rcd-backup-20261030-v2/work/upload-parts.log
tail -n 3 /home/odixe/rcd-backup-20261030-v2/work/verify-project.log
gh release view backup-2026-10-30-v2 --repo odixe06/reactive-cyber-deception --json isDraft,assets
```

- `build_project.py`: archive từ final-inventory, tạo `work/project-complete.json` khi thành công.
- `upload_parts.py`: 6 worker; chỉ upload phần đã đóng; tải ngược kiểm hash rồi ghi
  `work/downloaded-parts.json` và `uploaded-parts.json`. Không coi upload đơn thuần là verified.
- `verify_project_archive.py`: launcher chờ project-complete rồi đọc toàn bộ tar/gzip, đối chiếu
  file hash/size/mode, directory modes và 2 symlink; report `work/project-archive-verification.json`.
- `work/downloaded-runtime.json` có proof 9 runtime assets.
- `finalize_release.py` đang chờ mọi part tải ngược đạt rồi tự tạo bằng chứng + ASSETS/VERIFIED/SHA256SUMS,
  tải ngược kiểm metadata và publish draft; không dừng worker khi thấy upload đủ mà chưa verified.
- Còn cần sau published:
  bổ sung link/proof lên Notion; cập nhật bàn giao/session-log và push docs.

Không sửa/ghi lại archive part đã upload. Nếu worker bị gián đoạn, kiểm asset remote và receipts trước retry.
Không xóa bản Release 24/10. Tài liệu bàn giao/checksum tạo sau snapshot chỉ nằm ở Git/Release;
RESTORE hướng dẫn lấy lại docs mới sau kiểm manifest snapshot.

## Hai vướng mắc đã xử lý

Helper cũ dừng ở 2 symlink raw/boot: đã kiểm cả hai trỏ kernel/initrd trong project, giữ nguyên liên kết
và thêm manifest. Scanner JWT nhận nhầm README example của PyJWT trong 6 QCOW2; đã xác minh context
`jwt.encode({"some":"payload"}, "secret", ...)`, chỉ cho phép đúng SHA256 mẫu
`bf145d9380bbe05bdc1a72525796b224f8a8c93ae0e9e102eafbc255ac1af9e8`.
Scanner tạm 4 worker có checkpoint nằm trong workspace; không sửa helper source của repo.
Chi tiết reviewed fixture ở asset `credential-review.json`.

## Sự cố đóng gói đã khắc phục

Docker logging driver mặc định ghi luồng tar nhị phân thành JSON log (~132 GB), làm đầy đĩa.
Đã xóa đúng container backup sinh log, thu hồi dung lượng; dữ liệu project gốc không xóa.
Archive dở và các part remote của lần lỗi đã gỡ, runtime verified giữ nguyên. Lần đóng gói lại
bắt buộc `--log-driver none`, kiểm free space trước nén. Chưa publish Release trong sự cố.

## Cleanup đã được user yêu cầu

User: "up lên xong rồi xóa trong file tạm". Sau khi mọi payload đã tải ngược hash đạt,
Release published, proof đã lưu docs/Git và Notion cập nhật link: xóa toàn bộ
`/home/odixe/rcd-backup-20261030-v2/` (archive, bản restore conda, helpers/cache/log tạm).
Một số thư mục inventory do Docker root tạo; xóa qua container chỉ mount đúng workspace này.
Giữ proof trong docs và Release trước xóa. Không cần xin phép lại.

## Cleanup đã hoàn tất

User yêu cầu: "up lên xong rồi xóa trong file tạm".
Release đã publish public: `https://github.com/odixe06/reactive-cyber-deception/releases/tag/backup-2026-10-30-v2`.
- Toàn bộ 89 parts + runtime payloads + metadata (111 assets / 49,678,628,281 bytes) đã tải ngược và đối soát SHA-256 PASS.
- Proof đã lưu đầy đủ trong git repo: [VERIFIED.json](VERIFIED.json), [ASSETS.json](ASSETS.json), [SHA256SUMS](SHA256SUMS), [RESTORE.md](RESTORE.md).
- Workspace tạm `/home/odixe/rcd-backup-20261030-v2/` (49 GB) đã được dọn sạch an toàn sau publish.

