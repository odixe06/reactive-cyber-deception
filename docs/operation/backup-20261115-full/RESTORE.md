# Backup full mã hóa — 2026-11-15

Release private: https://github.com/odixe06/reactive-cyber-deception/releases/tag/backup-2026-11-15-spe-full

## Trạng thái

**Đã pause theo yêu cầu user lúc17:41:54 ngày2026-11-15.**
Root1 vàroot2 upload/verifySHA xong; root3 chưabackup. Chưa xóa rawlocal.
`pause-after-root2.json` xácnhận mốcdừng; không có `completion.json` toàn3root.
Uploadercancelled cóchủđích; watcher succeeded. Không tựresume.
Sau user yêu cầu tiếp tục: script parallel kiểmremote2receipt, bỏqua2rootđãbackup,
rồi xửlýroot3; chỉsauđủ3rootverify mớiprunelocaluntracked.

Phạm vi: ba root full/ablation ngày2026-11-14, gồm partial ngoàiN, source snapshot,
PCAP, telemetry, application ledgers. Không backup archive/ hoặc credentials.
Báo cáo/audit/manifest đang Git-track giữ local; chỉ raw untracked trong inventory mới bị xóa.

## Kiểm tra

Mỗi root có `<root>.files.json` (SHA từng file), `<root>.receipt.json` (SHA archive,
SHA/size từng part và trạng thái xóa). Archive đọc lại từng member, so SHA với file
nguồn; upload so SHA256/size do GitHub trả về. Tất cả root phải upload/verify xong
mới kiểm lại SHA local và xóa file untracked. Không xóa theo glob hoặc theo outcome.

## Khôi phục

Cần `gh` đăng nhập repo private, `zstd`, đủ dung lượng. Tải vào thư mục riêng:

```bash
mkdir -p /path/to/restore-download
cd /path/to/restore-download
gh release download backup-2026-11-15-spe-full --repo odixe06/reactive-cyber-deception
```

Với từng root, đọc receipt; kiểm SHA256 từng part bằng trường `assets[].sha256`.
Ghép part theo tên số `.000`, `.001`, ...; kiểm SHA256 file ghép bằng
`archive_sha256` trước giải nén. Archive chứa đường dẫn `results/official/exp1_spe/<root>`.
Không giải nén đè file hiện có chưa kiểm tra; dùng thư mục restore trống trước.

```bash
cat <root>.tar.zst.[0-9][0-9][0-9] > <root>.tar.zst
sha256sum <root>.tar.zst
zstd -dc <root>.tar.zst | tar -xf - -C /path/to/empty-restore
```

Cuối cùng kiểm từng file giải nén với `<root>.files.json` (key tương đối repo root).
Giữ partial ngoài N; classification/checkpoint quyết định mẫu, không rglob nhập tất cả raw.

## Khôi phục lỗi lượt đầu

Job đầu lỗi đọc27entryroot-owned trong partialblock. Đã đổiowner vềUID/GID1000,
SHAtrước/saukhớp; ownership-repair.json ghi chi tiết. Không bỏ file unreadable.
Đã probe mọi file đọc được trước relaunch; chưauploadasset/chưaxóaraw ởlượt lỗi.

Upload chuyển song song17:07 theo yêu cầu user; v2cancelled cóchủđích. Script parallel táisửdụngarchive/assetSHAkhớp, maxworker=min(sốpart,diskfree dành staging/1900MiB), dựphòng8GiB. Không chạyhaiuploadercùnglúc.
