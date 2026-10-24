# Tải backup, setup và build lại dự án

Snapshot dừng ngày **2026-10-24 02:15 UTC+7**: Exp1 đủ 7 lượt/cấu hình; Exp2, Exp4 và TLS/đối chứng đủ 6. Điểm resume: lượt 7, trước `exp4 one_nosat`. Campaign và Gemini giữ dừng đến khi user yêu cầu tiếp.

Repo private: <https://github.com/odixe06/reactive-cyber-deception>. Backup lớn: [Release backup-2026-10-24](https://github.com/odixe06/reactive-cyber-deception/releases/tag/backup-2026-10-24). Kết quả kiểm tải ngược: `VERIFIED.json` trong thư mục tài liệu này và trên Release; chỉ coi backup hoàn tất khi tệp đó báo verified.

## 1. Chuẩn bị máy mới

Để giữ tương đương máy đã đo: **Ubuntu 24.04 x86_64 trong WSL2**, Docker Engine + Compose v2, Git, GitHub CLI (`gh`), Python 3, `tar`, `gzip`, `sha256sum`. Exp2/TLS cần KVM: `test -c /dev/kvm` phải thành công; nếu không, cần bật hỗ trợ ảo hóa/nested virtualization trên máy chủ trước khi đo. Cài công cụ theo [setup.md](../../setup.md).

Đăng nhập GitHub bằng tài khoản có quyền repo private, hoặc khôi phục credential riêng của bạn:

```bash
gh auth login
RCD_ROOT="$HOME/reactive_cyber_deception"
RCD_DOWNLOAD="$HOME/rcd-backup-20261024"
RCD_ENV="$HOME/miniforge3/envs/rcd"
mkdir -p "$RCD_DOWNLOAD"
gh repo clone odixe06/reactive-cyber-deception "$RCD_ROOT"
gh release download backup-2026-10-24 \
  --repo odixe06/reactive-cyber-deception --dir "$RCD_DOWNLOAD"
cd "$RCD_DOWNLOAD"
sha256sum -c SHA256SUMS
```

`gh release download` cần đăng nhập vì repo/Release private. Không tiếp tục giải nén nếu checksum sai hoặc còn thiếu asset. File lớn có thể chia `.part-00000`, `.part-00001`…; gh tải toàn bộ phần, ghép **đúng thứ tự tên**:

```bash
if compgen -G "$RCD_DOWNLOAD/project-full.tar.gz.part-*" > /dev/null; then
  cat "$RCD_DOWNLOAD"/project-full.tar.gz.part-* > "$RCD_DOWNLOAD/project-full.tar.gz"
fi
```

Danh mục asset, dung lượng và SHA-256 nằm ở `ASSETS.json`; danh mục từng file dự án ở `project-files.jsonl`. Git clone có source/tài liệu/log nhỏ; archive mới có **toàn bộ** dữ liệu bị Git bỏ qua: PCAP, raw data, VM, các lượt trial, khóa lab, notebook build/output và cache trong dự án.

## 2. Khôi phục đầy đủ dự án

```bash
tar -xzf "$RCD_DOWNLOAD/project-full.tar.gz" -C "$RCD_ROOT" --skip-old-files
cd "$RCD_ROOT"
python3 scripts/verify_project_backup.py \
  --root "$RCD_ROOT" --manifest "$RCD_DOWNLOAD/project-files.jsonl"
```

`--skip-old-files` giữ source/tài liệu mới nhất đã clone, bổ sung dữ liệu/agent files/cache còn thiếu. Manifest kiểm trạng thái snapshot; các tệp bằng chứng backup được thêm sau snapshot không thuộc danh mục này. Không dùng một checkout đã tự sửa để kiểm manifest.

**Bạn tự khôi phục `.env`** từ bản đã giữ riêng, hoặc tạo từ `.env.example` rồi điền API key. Credential GitHub/Kaggle/Hugging Face thật không nằm trong backup; đăng nhập lại khi cần. Khóa SSH/TLS **của lab** được lưu theo phép của user, không phải credential tài khoản thật.

## 3. Cách A — dùng lại runtime đã đo

Conda archive dành cho Linux x86_64, giữ package/binary của môi trường `rcd`; không cần tải lại các package:

```bash
mkdir -p "$RCD_ENV"
tar -xzf "$RCD_DOWNLOAD/conda-rcd.tar.gz" -C "$RCD_ENV"
export PATH="$RCD_ENV/bin:$PATH"
"$RCD_ENV/bin/python" "$RCD_ENV/bin/conda-unpack"
PY="$RCD_ENV/bin/python"

gzip -dc "$RCD_DOWNLOAD/docker-images.tar.gz" | docker load
mkdir -p "$HOME/.cache/huggingface"
tar -xzf "$RCD_DOWNLOAD/huggingface-cache.tar.gz" -C "$HOME/.cache/huggingface"
```

Docker archive giữ 5 tag dự án: `rcd/lab:dev`, `rcd/controller:dev`, `rcd/ids:dev`, `rcd/honeydata:dev`, `rcd/lab:pre-criu`. Base layers nằm trong archive. Các archive `container-rcd-*.tar.gz` giữ root filesystem của container lúc dừng để đối chiếu/cứu dữ liệu; cách chạy chính vẫn là **Docker images + Compose**, vì `docker export` không giữ image configuration, env hay volume.

Volume `docker-volume-snortsock.tar.gz` cũng được lưu. Đây là dữ liệu `/tmp` chia sẻ của lab/IDS/controller, gồm trạng thái tạm và chứng cứ chẩn đoán. Khi chạy lại nên để Compose tạo volume sạch; nếu cần phục hồi volume cũ để kiểm tra, thực hiện khi mọi container RCD đều dừng:

```bash
docker volume create rcd_snortsock
docker run --rm --network=none \
  -v rcd_snortsock:/restore -v "$RCD_DOWNLOAD:/backup:ro" \
  --entrypoint sh rcd/lab:dev \
  -c 'cd /restore && tar -xzf /backup/docker-volume-snortsock.tar.gz'
```

`runtime-metadata.tar.gz` chứa phiên bản package, image IDs, trạng thái container đã lọc env nhạy cảm và log Docker. `git-history.bundle` là bản dự phòng lịch sử Git tại checkpoint snapshot; khi GitHub vẫn truy cập được, dùng `gh repo clone` để có cả bằng chứng xác minh bổ sung sau snapshot.

## 4. Cách B — pull source và build lại

Sau khi clone và khôi phục dữ liệu/VM ở mục 2, có thể dựng package/container thay vì dùng archive runtime:

```bash
cd "$RCD_ROOT"
conda env create -f environment.yml
conda activate rcd
PY="$(command -v python)"
docker compose build lab controller ids honeydata
```

Cách B cần mạng và có thể nhận phiên bản apt/base image khác thời điểm đo. Muốn so kết quả sát snapshot, ưu tiên cách A và đối chiếu image IDs trong runtime metadata. **Giữ các golden VM từ backup**, đặc biệt `lab/images/tls-golden-v1.qcow2` của profile `basic`; script build TLS hiện có còn tạo biến thể `idle=poll`, không được thay nhầm vào profile đã đo. Công thức tạo lại VM và dữ liệu: [runbook.md](../../runbook.md).

## 5. Kiểm trước khi tiếp tục experiment

```bash
cd "$RCD_ROOT"
$PY -m pytest -q tests
docker images --format '{{.Repository}}:{{.Tag}} {{.ID}}'
test -c /dev/kvm
test -f lab/images/tls-golden-v1.qcow2
test -f lab/images/victim-golden.qcow2
docker compose up -d --no-build lab
docker exec rcd-lab sh -c \
  'echo hyperv_clocksource_tsc_page > /sys/devices/system/clocksource/clocksource0/current_clocksource'
cat /sys/devices/system/clocksource/clocksource0/current_clocksource
```

Nếu Docker permission denied, cấp quyền Docker cho user rồi mở phiên đăng nhập mới; xem [restart.md](../restart.md). Với máy ngoài WSL2, clocksource khác snapshot: phải xác minh điều kiện đo trước, không tự thay clocksource để vượt gate.

**Chỉ khi user muốn resume**, khởi động campaign:

```bash
$PY scripts/start_measurement_20261024.py campaign
systemctl status rcd-network-campaign-20261024 --no-pager
tail -n 5 results/logs/campaign_session_20261024.log
```

Helper dùng user, đường dẫn repo và Python hiện tại; không yêu cầu username `odixe` hay vị trí env cũ. Nó dừng NTP trong phiên đo, chờ 60 s rồi probe 120 s, kiểm đồng hồ suốt từng phép đo, tự bật NTP lại khi dừng/lỗi. Quyền thay đổi NTP đã được duyệt cho phiên cũ; trên máy mới, người vận hành cần chấp nhận tác động đến đồng hồ WSL dùng chung trước khi chạy.

Đã có `meta.json` thì bỏ qua, nên tiếp từ cấu hình còn thiếu của lượt 7; đích vẫn 100 lượt/cấu hình. Dừng an toàn bằng `touch results/campaign.stop`. Không chạy analyzer/build/backup song song với đo. Khi dừng mới chạy 4 analyzer ở [restart.md](../restart.md), cập nhật N/kết quả rồi commit/push.

Gemini vẫn dừng. Khi user muốn tiếp: đọc [handover.md](../handover.md) trước, khôi phục `.env`/credential riêng, sinh nốt run 2 rồi chấm/import; không tự khởi động generator chỉ vì đã restore máy.
