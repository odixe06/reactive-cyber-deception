# Cài đặt môi trường

## Host native — profile tham chiếu

Host kiểm ngày 22/11/2026 dùng Ubuntu 26.04.1 LTS native, i5-12500H,
16 luồng, RAM 15,34 GiB và swap host 8 GiB. Kernel lúc kiểm là
`7.0.0-44-generic`. Đọc kernel từng lượt từ manifest. Mô hình và workload
Kaggle theo [LLM hosting](llm-hosting.md).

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

Chạy `python -m pytest -q` trong env `rcd`. Đọc image IDs và cấu hình
tài nguyên cần thiết trong protocol từng experiment.
[Snapshot kiểm image tháng 10](operation/receipts/host/host-setup-2026-10-25.json).

Khóa chung dùng CPU2–7, trần 3,6 GHz và cgroup 9 GiB. Chi tiết RAM, swap
và quota từng container theo overlay. [Runbook](runbook.md#khôi-phục-khóa-sau-reboot),
[bàn giao](operation/handover.md), [khôi phục máy mới](operation/backup-20261030-v2/RESTORE.md).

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
