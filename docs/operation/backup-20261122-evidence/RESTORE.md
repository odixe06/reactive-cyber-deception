# Backup evidence Exp2–4 — 2026-11-22

[GitHub Release private](https://github.com/odixe06/reactive-cyber-deception/releases/tag/backup-2026-11-22-ignored-evidence)

Archive chứa 1.626 file thuộc diện Git ignore của các campaign Exp2–4 được
đồng bộ, gồm 1.102 PCAP, 522 log controller và 2 file generation Exp3.
`manifest.json` ghi đường dẫn repo, kích thước và SHA-256 từng file.
Đã kiểm nội dung archive và đối chiếu digest/kích thước GitHub.

| Asset | Kích thước | SHA-256 |
|---|---:|---|
| `ignored-evidence-20261122.tar.zst` | 7.500.664 byte | `9528d7553acfcd70f8b48f042b52399d33e99959f80b887cae3d38be2ccacdf6` |

## Khôi phục

Tải và giải nén trong thư mục trống. Cần quyền repo private và `zstd`.

```bash
mkdir -p ./rcd-evidence-restore
cd ./rcd-evidence-restore
gh release download backup-2026-11-22-ignored-evidence --repo odixe06/reactive-cyber-deception
printf '%s  %s\n' 9528d7553acfcd70f8b48f042b52399d33e99959f80b887cae3d38be2ccacdf6 ignored-evidence-20261122.tar.zst | sha256sum --check
zstd -dc ignored-evidence-20261122.tar.zst | tar -xf -
python3 - <<'PY'
from hashlib import sha256
import json
from pathlib import Path
manifest = json.loads(Path('manifest.json').read_text())
for name, expected in manifest['files'].items():
    data = Path(name).read_bytes()
    if len(data) != expected['bytes'] or sha256(data).hexdigest() != expected['sha256']:
        raise SystemExit(f'SHA-256 mismatch: {name}')
print(f"Verified {len(manifest['files'])} files")
PY
```

Sau kiểm SHA, chép file theo đường dẫn gốc từ manifest. Dùng
[registry](../../../results/classification.json) để chọn các lượt thuộc cohort.
