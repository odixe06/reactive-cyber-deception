# Backup full mã hóa — 2026-11-15

Release private: https://github.com/odixe06/reactive-cyber-deception/releases/tag/backup-2026-11-15-spe-full

## Trạng thái

**21:19 ngày2026-11-15: đổi policy theo user, giữ raw official local.**
Job cũ cancelled21:18:50 để ngăn prune official. Log cũ xác nhận20/21part;
part `.001` thiếu remote sau hơn40phút, gh upload chưa có timeout.
Job mới `spe-full-backup-retain-official-20261115`, log `retain-official.log`.
Upload timeout900s/lần, tối đa3lần; tái dùng assets khớp SHA/size.
User chốt chỉ giữ640run chính thức và admission tương ứng theo selected_raw_sha256.json.
`prune_backed_up_excluded_full.py --apply` xóa excluded đã remote/local SHA verified;
giữ source/shared metadata và tracked reports. Deletion inventory: `excluded-prune*.json`.
Part staging được xóa ngay sau SHA/size remote khớp; archive staging xóa sau receipt.
Không xóa raw của640run được chọn dù backup xong. Root1/root2 đã verified; root3 đang hoàn tất.
Không backup archive/ hoặc credentials.

Mỗi root có manifest SHA từng file và receipt SHA archive/parts.
Archive được đọc lại so SHA từng member trước upload; GitHub digest/size xác minh assets.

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
