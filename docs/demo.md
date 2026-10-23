# Demo bằng tay (để quay video)

Mỗi demo chạy một lần duy nhất, từng bước gõ tay, với các cửa sổ terminal cho thấy điều đang xảy ra. Lệnh chạy từ thư mục repo; `PY=/home/odixe/miniforge3/envs/rcd/bin/python`. Kết quả demo ghi vào `results/demo/` (không commit). Cách chạy hàng loạt để lấy số liệu: [runbook.md](runbook.md).

**Trước khi quay**
- Dừng campaign nếu đang chạy: `touch results/campaign.stop`, chờ `pgrep -f rcd.netexp.campaign` không còn gì.
- `docker ps` chạy được (nếu không: `sudo setfacl -m u:odixe:rw /var/run/docker.sock`).
- Phóng to font terminal; chia màn hình 3 ô: **A** điều khiển, **B** event controller, **C** phía attacker / dịch vụ.
- Mỗi demo bắt đầu bằng stack mới: `docker compose rm -sf controller ids`.

## Demo 1 — Chuyển hướng tàng hình TCP (Exp1, Fig. 4)

Attacker gửi 250 message tới victim 10.0.0.1. Snort báo động ở gói 100; controller chuyển phiên sang honey cùng IP/MAC mà attacker không thấy: không RST, không mất gói, latency không đổi.

```bash
# A: khởi động stack cho demo
export RUN_DIR=./results/demo/one_nosat_r1 RCD_CONFIG=exp1.yaml
mkdir -p $RUN_DIR/controller $RUN_DIR/pcap
docker compose up -d --no-build lab controller ids
# B: theo dõi quyết định của controller (alert -> prehandshake -> handover_start -> handover_done)
tail -F results/demo/one_nosat_r1/controller/events.csv
# C: RTT từng message của attacker (cột rtt_ms) và message tới honey
tail -F results/demo/one_nosat_r1/rtt_a1.csv
tail -F results/demo/one_nosat_r1/honey.csv            # ô khác: trống cho tới message ~100
# A: chạy ca "1 Attacker" (thêm --saturators 30 để có môi trường bão hòa)
docker exec rcd-lab python3 /work/lab/exp1.py --case one --count 250 --out /work/results/demo/one_nosat_r1
docker compose stop controller ids
```
Điểm cần quay:
- Ô B có `alert` với `c2s_pkts=100`, ngay sau đó là `handover_done`.
- Ô C: RTT quanh 150 ms trước và sau gói 100. `honey.csv` bắt đầu nhận từ message 100.

Kiểm tàng hình sau khi chạy:
```bash
$PY -m rcd.netexp.analyze_exp1 --root results/demo      # đọc results/demo/rounds.csv: no_rst, same_ip_mac, latency_dev_le_3ms
```
Ca khác:
- `--case two` (2 attacker cùng bị chuyển).
- `--case seq` với `RCD_CONFIG=exp1_seq.yaml`: chuyển ở gói 100, trả về victim ở gói 200.

## Demo 2 — Phiên mã hóa đi tiếp trên honey (Exp1 mã hóa, Table 2, live migration VM)

Dịch vụ (ssh bọc TLS, nginx h2, mosquitto) chạy trong VM victim. Khi có báo động, QEMU live-migrate cả VM sang QEMU đang chờ trên cổng honey, nên phiên ssh của attacker vẫn chạy tiếp, không đứt. Trước khi quay: đặt clocksource như [operation/restart.md](operation/restart.md).

```bash
# A
export RUN_DIR=./results/demo/ssh_r1 RCD_CONFIG=exp1_tls.yaml
mkdir -p $RUN_DIR/controller $RUN_DIR/pcap
docker compose up -d --no-build lab controller ids
# B
tail -F results/demo/ssh_r1/controller/events.csv     # handover_start reason=criu_migrate (tên cũ) -> handover_done wall_s/downtime_ms
# C: bộ đếm gói cổng victim (1) và honey (2): sau handover_done chỉ cổng 2 tăng
watch -n 0.5 "docker exec rcd-lab sh -c 'ovs-ofctl -O OpenFlow13 dump-ports s1 1; ovs-ofctl -O OpenFlow13 dump-ports s1 2' | grep -E 'port|rx pkts'"
# A: ssh upload 60 s qua stunnel (proto: ssh | h2 | mqtt)
docker exec rcd-lab python3 /work/lab/exp1_tls_vm.py --profile basic --proto ssh --seconds 60 --out /work/results/demo/ssh_r1
docker compose stop controller ids
cat results/demo/ssh_r1/migrate.json                 # ok, wall_s, downtime_ms, ram_mb
```
Điểm cần quay:
- Ô C: `rx pkts` của cổng 1 đứng yên, cổng 2 bắt đầu tăng đúng lúc `handover_done`.
- `client.log` không có lỗi kết nối.
- `$PY -m rcd.netexp.analyze_exp1_tls --root results/demo --ctrl results/demo` → `session_continues=True` (bảng Table 2 cần thêm một lần đối chứng, xem [runbook.md](runbook.md) §4).

## Demo 3 — Chuyển hướng + nhân bản theo yêu cầu (Exp2, Fig. 5, KVM)

Báo động kích hoạt clone KVM từ image vàng (copy-on-write). Flow được giữ tới khi clone sẵn sàng (KPI#2), rồi chuyển sang clone.

```bash
# A (một lần: image vàng)
docker exec rcd-lab bash /work/lab/vm/build_golden.sh
export RUN_DIR=./results/demo/exp2 RCD_CONFIG=exp2_blocking.yaml
mkdir -p $RUN_DIR/controller $RUN_DIR/pcap
docker compose up -d --no-build lab controller ids
# B
tail -F results/demo/exp2/controller/events.csv       # clone_requested -> clone_ready (KPI#2) -> handover_done
# C: máy ảo clone xuất hiện
watch -n 1 "docker exec rcd-lab sh -c 'pgrep -af qemu-system | cut -c1-150'"
# A
docker exec rcd-lab python3 /work/lab/exp2.py --count 125 --out /work/results/demo/exp2
docker compose stop controller ids
```
Điểm cần quay:
- Tiến trình `qemu-system` xuất hiện sau alert.
- `clone_ready` mang thời gian sẵn sàng.
- RTT attacker có spike lúc giữ flow (Fig. 5).

## Demo 4 — Sinh honeydata bằng LLM (Exp3, Fig. 6)

Tài liệu gốc → bản đã che PII → LLM điền dữ liệu giả cùng cấu trúc → chấm FC / CC / SS.

```bash
# một tài liệu corpus v2 với Gemini (cần GEMINI_API_KEY trong .env)
$PY -m rcd.honeydata.generate --provider gemini:gemini-3.5-flash-lite --corpus data/corpus/docs_v2.jsonl \
    --out-dir results/demo/exp3 --max-tokens 4096 --limit 1 --workers 1
$PY - <<'EOF'
import json
from rcd.honeydata.sanitize import sanitize
doc = json.loads(open("data/corpus/docs_v2.jsonl").readline())
template, _ = sanitize(doc["text"], doc["pii"])
gen = json.loads(open(next(__import__("pathlib").Path("results/demo/exp3").glob("gemini*.jsonl"))).readline())
for title, text in (("GỐC", doc["text"]), ("ĐÃ CHE PII", template), ("HONEYDATA", gen["output"])):
    print(f"===== {title} =====\n{text[:1200]}\n")
EOF
```
Điểm cần quay:
- Tên, ID, địa chỉ… của bản gốc thành `[[NAME_1]]`… ở bản đã che, rồi thành giá trị giả ở bản honeydata.
- Bố cục tài liệu giữ nguyên.

Tự host Llama-3 / gpt-oss trên Kaggle: mở `https://www.kaggle.com/code/odixeuit/rcd-exp3-selfhosted` (log vLLM, 2 × T4).

## Demo 5 — Raspberry Pi 4 giả lập (Exp4, Fig. 8)

Controller chạy với 30 % một core và 4 GB, kiểu Pi 4.

```bash
export RUN_DIR=./results/demo/exp4 RCD_CONFIG=exp1.yaml CONTROLLER_CPU_PERIOD=10000 CONTROLLER_CPU_QUOTA=3000 CONTROLLER_MEM=4g
mkdir -p $RUN_DIR/controller $RUN_DIR/pcap
docker compose up -d --no-build lab controller ids
docker stats rcd-controller                            # ô C: CPU % bị chặn ~30 %
docker exec rcd-lab python3 /work/lab/exp1.py --case one --count 120 --out /work/results/demo/exp4
docker compose stop controller ids
```

## Dọn sau demo

```bash
docker compose stop controller ids
unset RUN_DIR RCD_CONFIG CONTROLLER_CPU_PERIOD CONTROLLER_CPU_QUOTA CONTROLLER_MEM
```
Muốn tiếp tục campaign: lệnh trong [operation/restart.md](operation/restart.md).
