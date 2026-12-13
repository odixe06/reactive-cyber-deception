# Index tải lại PCAP Exp1 SPE — 2026-12-12

Đã dừng job chuyển sang ORICO `rcd-orico-pcaps-20261212-v2`. Theo yêu cầu,
đã đối chiếu từng PCAP với manifest Release rồi xóa ngay. Đã dọn 1.860 đường dẫn
trong repo, gồm file local và symlink, cùng 93 file PCAP ở đích ORICO.
Giải phóng 107,10 GiB qua lượt xóa trực tiếp trên ổ trong và 4,68 GiB trên
ORICO. Đã kiểm SHA-256 và kích thước GitHub của 57 phần archive theo receipt.
Bản chép dở ở ORICO được dọn sau khi bản nguồn tương ứng khớp SHA-256.

[GitHub Release](https://github.com/odixe06/reactive-cyber-deception/releases/tag/backup-2026-11-15-spe-full) · [Hướng dẫn khôi phục đầy đủ](backup-20261115-full/RESTORE.md)

## Tra theo đường dẫn cũ

Mọi đường dẫn bên dưới bắt đầu bằng `results/official/exp1_spe/`.
Manifest chứa đường dẫn đầy đủ và SHA-256 theo file. Tên campaign cũng là
tiền tố các asset `.tar.zst.NNN`.

| Campaign | Số phần | Dung lượng tải | Index SHA-256 | SHA-256 từng phần |
|---|---:|---:|---|---|
| `full_ablation_kernel43_3600_20261114` | 18 | 31,72 GiB | [Manifest](backup-20261115-full/full_ablation_kernel43_3600_20261114.files.json) | [Receipt](backup-20261115-full/full_ablation_kernel43_3600_20261114.receipt.json) |
| `full_ablation_resume4_kernel43_3600_20261114` | 18 | 31,79 GiB | [Manifest](backup-20261115-full/full_ablation_resume4_kernel43_3600_20261114.files.json) | [Receipt](backup-20261115-full/full_ablation_resume4_kernel43_3600_20261114.receipt.json) |
| `full_ablation_resume10_kernel43_3600_20261114` | 21 | 38,16 GiB | [Manifest](backup-20261115-full/full_ablation_resume10_kernel43_3600_20261114.files.json) | [Receipt](backup-20261115-full/full_ablation_resume10_kernel43_3600_20261114.receipt.json) |

## Tải một campaign và giải nén một PCAP

Chạy từ repo root bằng Bash. Điền `file` bằng đường dẫn đầy đủ trong manifest
và chọn `campaign` tương ứng. Cần `gh` đã đăng nhập, `jq`, `zstd` và đủ chỗ
cho các phần tải. File giải nén nằm trong thư mục tạm được in ở cuối.

```bash
(
  set -euo pipefail
  campaign=full_ablation_kernel43_3600_20261114
  file='results/official/exp1_spe/<campaign>/<đường-dẫn-file>.pcap'
  backup_dir="$PWD/docs/operation/backup-20261115-full"
  expected=$(jq -er --arg file "$file" '.[$file]' "$backup_dir/$campaign.files.json")
  download_dir=$(mktemp -d "$PWD/rcd-restore.XXXXXXXX")
  cd "$download_dir"
  gh release download backup-2026-11-15-spe-full \
    --repo odixe06/reactive-cyber-deception --pattern "$campaign.tar.zst.*"
  jq -er '.assets[] | "\(.sha256)  \(.name)"' "$backup_dir/$campaign.receipt.json" |
    sha256sum --check
  mkdir extracted
  cat -- "$campaign".tar.zst.[0-9][0-9][0-9] |
    zstd -dc | tar -xf - -C extracted -- "$file"
  printf '%s  %s\n' "$expected" "extracted/$file" | sha256sum --check
  printf '%s\n' "$download_dir/extracted/$file"
)
```
