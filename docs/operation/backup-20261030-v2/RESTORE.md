# Backup thứ hai — 2026-10-30

Đích private: [backup-2026-10-30-v2](https://github.com/odixe06/reactive-cyber-deception/releases/tag/backup-2026-10-30-v2).
Snapshot độc lập bản 24/10: đủ project ngoài `.git` và credentials thật; gồm source/docs,
agent files local, kết quả/raw/PCAP, khóa SSH/TLS lab, image/snapshot P4c, môi trường conda,
Hugging Face hub cache, các image Docker `rcd/*`, filesystem 4 container và volume snortsock.
Không cần tải Release cũ. Chỉ coi hoàn tất khi `VERIFIED.json` trên Release báo verified.

`.env` và API/account credentials thật không nằm trong backup. Danh mục loại cụ thể ở
`excluded-sensitive.json` và runtime metadata. User tự giữ/khôi phục `.env` hoặc điền `.env.example`.
Khóa lab và snapshot có dữ liệu phục vụ thử nghiệm được user cho phép trong repo/Release private.

## Tải và kiểm

Máy Linux x86_64, Docker+Compose, Git, gh, Python3, tar, gzip; cần KVM để chạy VM.
Host snapshot hiện tại là Linux native; không dùng hướng dẫn WSL2 của backup cũ để suy timing tương đương.

```bash
gh auth login
RCD_ROOT="$HOME/project/reactive-cyber-deception"
RCD_BACKUP="$HOME/rcd-restore-20261030-v2"
mkdir -p "$RCD_BACKUP"
gh repo clone odixe06/reactive-cyber-deception "$RCD_ROOT"
gh release download backup-2026-10-30-v2 \
  --repo odixe06/reactive-cyber-deception --dir "$RCD_BACKUP"
cd "$RCD_BACKUP"
sha256sum -c SHA256SUMS
```

Thiếu phần hoặc hash sai: tải lại, chưa giải nén. `ASSETS.json` ghi size/SHA256 mọi payload.
`SNAPSHOT.json` ghi commit nguồn và phạm vi; `project-files.jsonl` ghi từng file.
`project-symlinks.json` ghi 2 symlink kernel/initrd nội bộ, giữ liên kết khi giải nén;
`project-directories.json`/archive thư mục giữ quyền, gồm thư mục kết quả chỉ đọc.
`SHA256SUMS` không tự checksum chính nó.

## Project và quyền thư mục

Ghép theo thứ tự tên, giải nén trực tiếp để tránh thêm bản archive lớn trên đĩa:

```bash
cat "$RCD_BACKUP"/project-full.tar.gz.part-* | \
  tar --sparse --no-same-owner --same-permissions -xzf - -C "$RCD_ROOT"
tar --no-same-owner --same-permissions -xzf \
  "$RCD_BACKUP/project-directories.tar.gz" -C "$RCD_ROOT"
python3 "$RCD_ROOT/scripts/verify_project_backup.py" \
  --root "$RCD_ROOT" --manifest "$RCD_BACKUP/project-files.jsonl"
```

Giải nén đè source tại commit snapshot để kiểm manifest. Tài liệu xác minh tạo sau snapshot có thể
chỉ nằm ở Git/Release. Khôi phục vào checkout sạch, tránh đè sửa đổi riêng.
Restore test của bản backup này kiểm hash file trong luồng tar; không suy đã boot lại toàn bộ VM
hay chạy benchmark trên máy mới. Phạm vi kiểm thực tế ghi trong `VERIFIED.json`.

## Python và Docker

```bash
RCD_ENV="$HOME/Tools/miniconda3/envs/rcd"
mkdir -p "$RCD_ENV"
tar -xzf "$RCD_BACKUP/conda-rcd.tar.gz" -C "$RCD_ENV"
export PATH="$RCD_ENV/bin:$PATH"
"$RCD_ENV/bin/python" "$RCD_ENV/bin/conda-unpack"
gzip -dc "$RCD_BACKUP/docker-images.tar.gz" | docker load
mkdir -p "$HOME/.cache/huggingface"
tar -xzf "$RCD_BACKUP/huggingface-cache.tar.gz" -C "$HOME/.cache/huggingface"
cd "$RCD_ROOT"
python -m pytest -q tests/
docker compose up -d --no-build lab
test -c /dev/kvm
```

Container exports dùng cứu filesystem/đối chiếu; không giữ RAM tiến trình, Docker config hay bind mount.
Compose + image mới là đường chạy chính. `runtime-metadata.tar.gz` có image IDs, trạng thái container,
package versions, log đã lọc; không lưu giá trị Env container. Volume snortsock là trạng thái tạm;
để Compose tạo sạch khi chạy mới. Nếu cần đối chiếu volume cũ, chỉ khôi phục khi container RCD đã dừng.

Sau khi kiểm manifest, lấy lại tài liệu vận hành mới nhất (bằng chứng được tạo sau snapshot):

```bash
git fetch origin
git restore --source=origin/main --worktree -- docs/
```

Không tự mở campaign/Gemini sau restore. Official không đổi; Exp2 async+restore N=8 và P5 giữ trial,
chờ user chốt. Đọc [handover](../handover.md), [restart](../restart.md),
[Notion đợt 2](../notion-publication-20261030-round2/README.md) trước tiếp việc.
