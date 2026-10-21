# Runbook: chạy lại các thực nghiệm

Mọi lệnh chạy từ thư mục repo `/home/odixe/reactive_cyber_deception`. `PY=/home/odixe/miniforge3/envs/rcd/bin/python` (hoặc `conda activate rcd` rồi dùng `python`).

## 0. Chuẩn bị (một lần)

| Việc | Lệnh | Ghi chú |
|---|---|---|
| Quyền Docker | `sudo setfacl -m u:odixe:rw /var/run/docker.sock` + `sudo usermod -aG docker,kvm odixe` | Thủ công, cần sudo |
| Docker Compose v2 + buildx | đã cài ở `~/.docker/cli-plugins/` | `docker compose version` |
| Env Python | `conda create -n rcd python=3.11` + gói trong [setup.md](setup.md) | |
| Secrets | `.env` (chmod 600) với `GEMINI_API_KEY`, `GROQ_API_KEY` | Mẫu: `.env.example` |
| Image | `docker compose build` (hoặc `docker build -t rcd/<x>:dev <x>` cho `lab`, `ids`, `controller`) | ~10 phút lần đầu |
| Dataset Exp3 | tự tải bởi lệnh ở §3 nếu thiếu `data/raw/mendeley/*.xlsx` | Mendeley `tzrjx692jy` |

**Không chạy thực nghiệm mạng song song với việc nặng CPU khác** (ví dụ đánh giá BERT ở §3): CPU/RAM/latency của controller sẽ bị nhiễu.

## 1. Unit test (không cần Docker)

```bash
$PY -m pytest -q tests
```
Công cụ: **pytest**. Kiểm: sanitize/metric FC-CC-SS (`tests/test_honeydata.py`), logic handover TCP — seq/ack/TSval/SACK/window, replay request, restore, wrap-around (`tests/test_tcpstate.py`).

## 2. Exp1 — Stealth TCP redirection (Mininet)

Công cụ:

| Vai trò | Công cụ |
|---|---|
| Mạng | **Mininet 2.3** + **Open vSwitch 2.17** (kernel datapath) trong container `rcd-lab` |
| Controller / IRS | **Ryu 4.34** (`rcd-controller`) |
| IDS + Post collector | **Snort 2.9.15** (DAQ afpacket, rule Listing 1) + **tcpdump** (`rcd-ids`) |
| Attacker | `rcd/netexp/latency_client.py` (Python socket, đo RTT từng message) |
| Victim / Honey | `rcd/netexp/echo_server.py` |
| Trễ link | **tc netem** delay 150 ms phía switch của link attacker |
| Tải bão hòa | `ping -f -l 25` vòng kín từ 30 host (`--sat-mode closed`); có `hping3` (`--sat-mode flood`) và `ping -i` |
| CPU/RAM controller | `/proc/self` của ryu-manager + cgroup container (sampler trong controller, 0.2 s) |
| CPU/RAM toàn máy | **psutil** (`HostMonitor`, 0.2 s) |
| Kiểm tàng hình | PCAP phía attacker (tcpdump) phân tích bằng **dpkt**: MAC/TTL/kích thước gói/RST/retransmission |

Chạy đủ 6 cấu hình (3 case × 2 môi trường):
```bash
$PY -m rcd.netexp.run_exp1 --cases one two seq --env nosat sat --reps 3 --count 300 --saturators 30
$PY -m rcd.netexp.analyze_exp1 --root results/exp1
```
Kết quả: `results/exp1/<case>_<env>_r<k>/` (rtt_*.csv, victim.csv, honey.csv, controller/events.csv, controller/samples.csv, host_samples.csv, a1.pcap, pcap/post_collector_*.pcap) + `results/exp1/summary.csv`, `fig4_controller.png`, `fig4_host.png`.

Chạy 1 lần thủ công (debug):
```bash
RUN_DIR=./results/exp1/dbg RCD_CONFIG=exp1.yaml docker compose up -d --no-build lab controller ids
docker exec rcd-lab python3 /work/lab/exp1.py --case one --count 150 --out /work/results/exp1/dbg
docker compose stop controller ids
cat results/exp1/dbg/controller/events.csv
```
Đạt khi: `events.csv` có `alert` ở `c2s_pkts=100`, `handover_done`; `honey.csv` nhận message từ #100; `rtt_a1.csv` không có `TIMEOUT`; PCAP attacker: 1 MAC, 1 TTL, 0 RST.

## 3. Exp3 — Honeydata (FC / CC / SS)

Công cụ: Faker + ftfy (corpus), **Gemini API** (`google-genai`), **GroqCloud** (OpenAI-compatible), **sentence-transformers** (`bert-base-uncased`, `all-MiniLM-L6-v2`), numpy/scipy (JSD).

```bash
$PY -m rcd.honeydata.corpus --n 1000 --seed 42                       # data/corpus/docs.jsonl
$PY -m rcd.honeydata.generate --provider baseline:identity --workers 1
$PY -m rcd.honeydata.generate --provider baseline:faker --workers 1
$PY -m rcd.honeydata.generate --provider gemini:gemini-3.5-flash-lite --workers 4
$PY -m rcd.honeydata.generate --provider groq:openai/gpt-oss-20b --workers 2
$PY -m rcd.honeydata.evaluate                                         # results/exp3/summary.json
```
- Free tier: Gemini flash-lite ~500 request/ngày, 15 RPM; Groq 200K token/ngày (~200 tài liệu). Hết quota → runner dừng và in `daily quota exhausted`; **chạy lại đúng lệnh đó hôm sau để resume** (bỏ qua tài liệu đã có).
- `--limit N` để chạy thử N tài liệu đầu.

## 4. Exp1 §4.2.3 — Giao thức mã hóa / adaptive-window (Table 2)

| Vai trò | Công cụ |
|---|---|
| SSH bọc TLS | **OpenSSH** (sshd trên victim/honey, cùng host key) + **stunnel** (server 10.0.0.1:4433, client trên attacker), workload upload `cat /dev/urandom \| ssh ... 'cat > /dev/null'` |
| HTTP/2 | **nginx** (`listen 8443 ssl http2`, cùng cert) + **h2load** (tải lặp trên 1 kết nối) |
| MQTT | **mosquitto** 2.0 + publisher `rcd/netexp/mqtt_feed.py` (**paho-mqtt**, 150 msg/s × 1000 B) |
| Giới hạn băng thông | **tc tbf** trên link attacker (10 / 52 / 10 Mbit/s) |
| Đo | **tcpdump** phía attacker → **dpkt**: RTT (TSval/TSecr), throughput, retransmission; **scipy** `ks_2samp` cửa sổ 500 IPI |

```bash
$PY -m rcd.netexp.run_exp1_tls --protos ssh h2 mqtt --reps 3 --seconds 60
$PY -m rcd.netexp.analyze_exp1_tls --root results/exp1_tls      # -> results/exp1_tls/table2.csv
```
Đọc thêm cột `rst_seen_by_attacker`, `session_after_redirect_s`, `client_log_tail`: cho biết phiên tầng ứng dụng có sống sót sau redirect không (xem docs/deviations.md và docs/improvements.md mục C).

## 5. Exp2 — Redirection + copy on-demand (KVM)

| Vai trò | Công cụ |
|---|---|
| Image vàng ("victim machine image") | Debian 12 genericcloud + **cloud-init** NoCloud (`lab/vm/build_golden.sh`) |
| Clone | **qemu-img** overlay copy-on-write + **QEMU-KVM** (`/dev/kvm`) qua `lab/clone_manager.py` (**FastAPI**/uvicorn) |
| Readiness (KPI#2) | probe TCP :11111 và :22 qua mạng mgmt `mgmt0` (10.99.0.0/24) |
| Tài nguyên (KPI#1) | **psutil**: RSS tiến trình QEMU, kích thước overlay, CPU host lúc boot |
| Còn lại | như Exp1 (Mininet attacker + netem, Snort, Ryu) |

```bash
docker exec rcd-lab bash /work/lab/vm/build_golden.sh                  # một lần, ~2–3 phút
$PY -m rcd.netexp.run_exp2 --modes async blocking --reps 3 --count 400
$PY -m rcd.netexp.analyze_exp2 --root results/exp2                    # summary.csv, fig5.png
```
`async`: victim tiếp tục phục vụ trong lúc clone boot, redirect khi clone sẵn sàng. `blocking`: như code tác giả — flow bị giữ tới khi clone sẵn sàng (attacker thấy spike).

**Pipeline đầy đủ Fig. 1 (clone + honeydata LLM, pillar C/I):** service `rcd-honeydata` (**FastAPI** + `rcd.honeydata`, key từ `.env`) sinh bản giả cho các file nhạy cảm trong manifest `lab/images/assets/victim1.json`; clone-manager đóng gói thành ISO `HONEYDATA`, unit `rcd-honeydata.service` trong VM thay `/srv/corp` trước khi dịch vụ chạy.
```bash
docker build -f services/honeydata/Dockerfile -t rcd/honeydata:dev .
HONEYDATA_PROVIDER=gemini:gemini-3.5-flash-lite $PY -m rcd.netexp.run_exp2 --modes honeydata --reps 1
$PY -m rcd.netexp.analyze_exp2 --root results/exp2     # cột hd_*: số file, trùng gốc, rò PII, FC, SS, llm_s
```

## 6. Exp4 — Raspberry Pi 4 giả lập

Không có Pi thật → controller chạy trong **cgroup** kiểu Pi 4: RAM 4 GB, CPU = 30 % một core host (CFS period 10 ms, quota 3 ms) ≈ một core Cortex-A72 1.5 GHz cho vòng lặp đơn luồng của Ryu (giả định, xem docs/deviations.md N7). Bão hòa với tải nhẹ hơn Exp1 (10 host thay vì 30), đúng nhận xét của bài.

| Vai trò | Công cụ |
|---|---|
| Giới hạn tài nguyên | Docker `cpu_period` / `cpu_quota` / `mem_limit` (biến môi trường `CONTROLLER_CPU_PERIOD`, `CONTROLLER_CPU_QUOTA`, `CONTROLLER_MEM` trong `compose.yaml`) |
| Còn lại | như Exp1 case "1 Attacker" |

```bash
$PY -m rcd.netexp.run_exp4 --reps 3
$PY -m rcd.netexp.analyze_exp1 --root results/exp4 --cpu-fraction 0.30   # CPU báo theo % core Pi giả lập
```
