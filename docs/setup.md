# Cài đặt môi trường

## Host native — kiểm lại 2026-11-13

Ubuntu 26.04.1 LTS native, kernel 7.0.0-43-generic; i5-12500H, 16 luồng, RAM 15,34 GiB,
swap 512 MiB; RTX 3050 Laptop 4 GiB, driver 595.99.02. GPU local dùng cho task ngắn phù hợp;
LLM 7–8B và task dài dùng Kaggle. Chi tiết đo máy dùng chung ở `/home/odixe/project/mobihet/knowledge/local-env.md`.
Không coi máy hiện tại tương đương số đo môi trường cũ của bài thực nghiệm.

Docker Engine 29.1.3, Compose 2.40.3 đã cài và daemon trả lời. User `odixe` thuộc nhóm `docker`;
nếu shell chưa nhận nhóm mới, đăng nhập lại.
`/dev/kvm` tồn tại và user truy cập được. Clocksource hiện tại `tsc`; không tự đổi clocksource/NTP
hoặc resume campaign khi chỉ thiết lập máy.

## Conda env `rcd`
```bash
source /home/odixe/Tools/miniconda3/etc/profile.d/conda.sh
conda env create -f environment.yml
conda activate rcd
```
Đã cài Python 3.11 và torch 2.14.1+cpu theo environment.yml.

Chứa: LLM client (google-genai, groq, openai), metric (sentence-transformers, scipy), phân tích (pandas, matplotlib, dpkt, scapy), Kaggle CLI, pytest. **Ryu không nằm trong env** (cần Python 3.9 + eventlet 0.30.2) — chạy trong image `rcd/controller`.

Kaggle CLI đã nâng và pin **2.2.5** ngày 27/10, cả `rcd` và `nckh` dùng chung host.
[Bằng chứng và workflow tương thích](operation/kaggle-cli-upgrade-20261027.md).

## Kiểm tra sau cài

Snapshot khi thiết lập 25/10: 49 test (`tests` và `scripts/kaggle`) PASS; import sentence-transformers/transformers và các LLM client thành công.
Bốn image `rcd/lab:dev`, `rcd/controller:dev`, `rcd/ids:dev`, `rcd/honeydata:dev` đã build.
Kiểm trong container tạm không có mạng: Mininet 2.3.0, OVS 2.17.12, QEMU 6.2.0,
CRIU 4.3, Ryu 4.34, Snort 2.9.15.1 và honeydata imports đều PASS.
[Bằng chứng lúc setup](operation/host-setup-2026-10-25.json). Sau đó user đã thêm `.env`,
VM/data cần thiết được restore và các trial native đã chạy. Trạng thái cuối và số
test mới nhất xem [handover](operation/handover.md); cách restore máy mới tại
[restore](operation/backup-20261030-v2/RESTORE.md). Không dùng snapshot setup hoặc Release30/10 làm trạng thái campaign tháng11.

Profile đo hiện hành và5lệnh setup sau reboot: [runbook](runbook.md). CPU2–7
rootexclusive/cap3,6GHz, controller2GiB/lab6GiB/IDS1GiB, RAMparent9GiB/noswap;
không chạy recipe rootCompose đơn lẻ để thu official. Chỉ build khi không có campaign
đang đo; imagepin phải được kiểm trước khi chạy.

## Image Docker
| Image | Base | Nội dung chính |
|---|---|---|
| `rcd/lab` | ubuntu:22.04 | OVS 2.17, Mininet 2.3, tc/netem, tcpdump/tshark, iperf3, hping3, stunnel4, openssh, nginx-light, mosquitto, nghttp2, QEMU-KVM, genisoimage |
| `rcd/ids` | ubuntu:22.04 | Snort 2.9.15.1, tcpdump |
| `rcd/controller` | python:3.9-slim | Ryu 4.34, eventlet 0.30.2, PyYAML |

```bash
docker compose build          # hoặc docker build -t rcd/<lab|ids|controller>:dev <thư mục>
```
`rcd-lab` chạy privileged (cần `modprobe openvswitch`, netns của Mininet, `/dev/kvm`). `rcd-ids` dùng chung network namespace với `rcd-lab` để nghe port mirror `ids0`; alert đi qua Unix socket `/tmp/snort_alert` trên volume `snortsock` dùng chung với `rcd-controller`.
