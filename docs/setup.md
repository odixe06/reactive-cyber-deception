# Cài đặt môi trường

## Host
- WSL2 Ubuntu 24.04, kernel 6.18 (có module `openvswitch.ko`, `/dev/kvm`), 16 CPU, 9 GB RAM, RTX 3050 4 GB (không dùng cho LLM 8B).
- Docker Engine 29 (systemd). Compose v2 và buildx cài dạng **user plugin** (không cần sudo):
  ```bash
  mkdir -p ~/.docker/cli-plugins && cd ~/.docker/cli-plugins
  curl -sSLo docker-compose https://github.com/docker/compose/releases/latest/download/docker-compose-linux-x86_64
  curl -sSLo docker-compose.sha256 https://github.com/docker/compose/releases/latest/download/docker-compose-linux-x86_64.sha256
  sha256sum docker-compose && cat docker-compose.sha256 && chmod +x docker-compose
  ```
- Quyền: `sudo setfacl -m u:odixe:rw /var/run/docker.sock`, `sudo usermod -aG docker,kvm odixe` (thủ công).

## Conda env `rcd`
```bash
conda env create -f environment.yml      # hoặc: conda create -n rcd python=3.11 && pip install ... (xem file)
```
Chứa: LLM client (google-genai, groq, openai), metric (sentence-transformers, scipy), phân tích (pandas, matplotlib, dpkt, scapy), Kaggle CLI, pytest. **Ryu không nằm trong env** (cần Python 3.9 + eventlet 0.30.2) — chạy trong image `rcd/controller`.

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
