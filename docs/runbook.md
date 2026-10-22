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

**Không chạy thực nghiệm mạng song song với việc nặng CPU khác** (đánh giá BERT, build image, container thử, phân tích): CPU/RAM/latency của controller sẽ bị nhiễu. Lần chạy bị trùng thì xóa thư mục của nó để campaign chạy lại.

## Campaign chính thức (mọi thực nghiệm mạng)

Chạy **xen kẽ**: lượt k chạy mỗi cấu hình một lần, đích 100 lượt (user, 2026-10-22). Mỗi lượt: Exp1 3 ca × 2 môi trường (250 gói), Exp4 2 môi trường (120 gói), Exp2 blocking (125 gói), 10 lượt đầu thêm Exp1 "1 Attacker" bắt tay lúc cắt (`_hscut`, `RCD_HANDSHAKE_AT_ALERT=0`) để so, `--tls` thêm 3 giao thức mã hóa. Một lượt ~20 phút. Lần đã có `meta.json` được bỏ qua → chạy lại lệnh là chạy tiếp; lần lỗi để lại `error.txt`, campaign đi tiếp.
```bash
setsid nohup $PY -m rcd.netexp.campaign --reps 100 --tls >> results/logs/campaign.log 2>&1 < /dev/null &
touch results/campaign.stop        # dừng sau lần đang chạy
```
Phân tích (khi campaign dừng): mỗi `analyze_*` ghi `rounds.csv` (mọi số liệu + tiêu chí của bài từng lần) và `aggregate.csv` (trung bình / SD / min / max, tỉ lệ đạt từng tiêu chí) cạnh dữ liệu thô.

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

Chỉ Exp1 (6 cấu hình; campaign ở trên đã gồm):
```bash
$PY -m rcd.netexp.run_exp1 --cases one two seq --env nosat sat --reps 100     # 250 gói, 30 host bão hòa (mặc định)
$PY -m rcd.netexp.analyze_exp1 --root results/exp1
```
Kết quả: `results/exp1/<case>_<env>_r<k>/` (rtt_*.csv, victim.csv, honey.csv, controller/events.csv, controller/samples.csv, host_samples.csv, a1.pcap, pcap/post_collector_*.pcap) + `results/exp1/rounds.csv`, `aggregate.csv`, `fig4_controller.png`, `fig4_host.png`. Controller bắt tay với honey ngay lúc alert (mặc định); `RCD_HANDSHAKE_AT_ALERT=0` = bắt tay lúc cắt (cách cũ, để so).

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

Chính thức: corpus **v2** (EDGAR-diluted), 2 lần sinh × 1000 tài liệu / model, kết quả `results/exp3/v2/run<k>/`.
```bash
$PY -m rcd.honeydata.corpus --n 1000 --seed 42 --version v2           # data/corpus/docs_v2.jsonl (v1: docs.jsonl)
for r in 1 2; do G=results/exp3/v2/run$r/generations
  $PY -m rcd.honeydata.generate --provider baseline:faker --corpus data/corpus/docs_v2.jsonl --out-dir $G --workers 1
  $PY -m rcd.honeydata.generate --provider gemini:gemini-3.5-flash-lite --corpus data/corpus/docs_v2.jsonl --out-dir $G --max-tokens 4096 --workers 4 --wait-on-quota
done
# Llama-3-8B (vLLM) và gpt-oss-20b (llama.cpp) tự host trên Kaggle 2×T4: docs/llm-hosting.md, skill kaggle-llm-hosting
$PY kaggle/gen_batch_notebook.py --owner <acct> --runs 1 2                                     # Llama
$PY kaggle/gen_batch_notebook.py --owner <acct> --models gpt-oss-20b --runs 1 2 --shard K 2   # gpt-oss, K = 0, 1
$PY kaggle/gen_batch_notebook.py --import-dir kaggle/out/<slug> [...]                          # -> generations/kaggle-*.jsonl
$PY -m rcd.honeydata.evaluate --corpus data/corpus/docs_v2.jsonl --gen-dir results/exp3/v2/run1/generations --out-dir results/exp3/v2/run1   # CPU: ~2 h/file
# chấm trên Kaggle GPU (~7 phút cho 2 run × 2 file; tự dừng sau --budget-min, mặc định 20):
$PY kaggle/eval_notebook.py --owner <acct> --runs 1 2 --models <stem> [...]   # stem = tên file generations không .jsonl
#   datasets create (lần đầu) / datasets version -m ... -p kaggle/build/exp3-eval/dataset; kernels push -p kaggle/build/exp3-eval/kernel
$PY kaggle/eval_notebook.py --import-dir kaggle/out/rcd-exp3-eval              # gộp models vào results/exp3/v2/run<k>/summary.json
```
- Free tier: Gemini flash-lite ~500 request/ngày, 15 RPM; Groq 200K token/ngày (~200 tài liệu). Hết quota → runner dừng và in `daily quota exhausted`; **chạy lại đúng lệnh đó hôm sau để resume** (bỏ qua tài liệu đã có).
- `--limit N` để chạy thử N tài liệu đầu.

## 4. Exp1 §4.2.3 — Giao thức mã hóa / adaptive-window (Table 2)

| Vai trò | Công cụ |
|---|---|
| Phiên tiếp tục trên honey | **CRIU 4.3** (build trong `lab/Dockerfile`): agent `POST lab:8082/migrate` trong `lab/exp1_tls.py` dump cây tiến trình dịch vụ (kèm socket TCP, `--tcp-established`) trong netns + mntns của victim, restore trong netns + mntns của honey (cùng IP/MAC); controller (`exp1_tls.yaml`, `migrate`) giữ gói client trong lúc chuyển rồi trỏ flow sang cổng honey, không dịch seq. Honey ban đầu trống |
| SSH bọc TLS | **OpenSSH** (`sshd -D`) + **stunnel** (server 10.0.0.1:4433 → sshd, client trên attacker) dưới một supervisor trên victim, workload upload `cat /dev/urandom \| ssh ... 'cat > /dev/null'` |
| HTTP/2 | **nginx** (`listen 8443 ssl http2`, cùng cert) + **h2load** (tải lặp trên 1 kết nối) |
| MQTT | **mosquitto** 2.0 + publisher `rcd/netexp/mqtt_feed.py` (**paho-mqtt**, 150 msg/s × 1000 B) |
| Giới hạn băng thông | **tc tbf** trên link attacker (10 / 52 / 10 Mbit/s) |
| Đo | **tcpdump** phía attacker → **dpkt**: RTT (TSval/TSecr), throughput, retransmission; **scipy** `ks_2samp` cửa sổ 500 IPI |

```bash
$PY -m rcd.netexp.run_exp1_tls --protos ssh h2 mqtt --reps 100 --seconds 60
$PY -m rcd.netexp.analyze_exp1_tls --root results/exp1_tls      # rounds.csv, aggregate.csv, table2.csv
```
Mỗi lần chạy có `migrate.json` (ok, dump_s, restore_s, images_mb), `criu_dump.log`, `criu_restore.log`. Cột `session_continues`, `rst_seen_by_attacker`, `session_after_redirect_s` cho biết phiên tầng ứng dụng có tiếp tục sau redirect không.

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
$PY -m rcd.netexp.run_exp2 --reps 100                                # blocking, 125 gói, VM 2048 MiB / 1 vCPU
$PY -m rcd.netexp.analyze_exp2 --root results/exp2                    # rounds.csv, aggregate.csv, fig5.png
```
Chính thức chỉ chạy `blocking` (chữ của bài + code tác giả: flow bị giữ tới khi clone sẵn sàng). `--modes async` (victim phục vụ tiếp trong lúc clone boot) chỉ để so.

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
$PY -m rcd.netexp.run_exp4 --reps 100                                # 120 gói, 10 host bão hòa
$PY -m rcd.netexp.analyze_exp1 --root results/exp4 --cpu-fraction 0.30   # CPU báo theo % core Pi giả lập
```
