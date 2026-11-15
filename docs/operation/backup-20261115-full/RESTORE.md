# Backup full mã hóa — 2026-11-15

Release private: https://github.com/odixe06/reactive-cyber-deception/releases/tag/backup-2026-11-15-spe-full

## Trạng thái

**Hoàn tất 2026-11-15 21:29.**
Job `spe-full-backup-retain-official-20261115` succeeded0; `completion.json` ghi backup đủ3root.
Remote57part (18+18+21), manifests SHA/size kiểm lại PASS.
Staging `.backup-full-20261115/` đã xóa sau hoàn tất. Không backup archive/ hoặc credentials.

User chốt chỉ giữ run chính thức:640run/18600selectedfiles vẫn đủ local, kèm admission,
source/shared metadata và báo cáo tracked. Giữ cả kết quả fail thuộc mẫu chính thức.
Cleanup root1/root2 xóa2643file excluded,12156006446bytes (~11,32GiB), sau remoteSHA
và localSHA khớp; inventory `excluded-prune.json`. Root3 không có excluded run files
cần xóa; kiểm cuối `excluded-prune-20261115-212913.json`.
Receipts root ghi local_deleted=false vì officialraw vẫn local; deletion chi tiết theo
excluded-prune*.json, không suy toàn root còn nguyên từ flag này.

Mỗi root có manifest SHA từng file và receipt SHA archive/parts.
Archive đã đọc lại so SHA từng member trước upload; GitHub digest/size xác minh assets.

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

## Dọn file tạm sau backup

Theo yêu cầu user: xóa staging rỗng đợt15/11, cache Python helper backup và
`/home/odixe/rcd-backup-work-20261114` (~15MB). Trước xóa workdir14/11,
SHA/size `manifests.tar.gz` và `SHA256SUMS` khớp Release `backup-2026-11-14-trial`;
mọi file meta (trừ marker.done) khớp member trong archive manifest.
Giữ manifest/receipt/log versioned làm bằng chứng phục hồi; không xóa raw chính thức.
