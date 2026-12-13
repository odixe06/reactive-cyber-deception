# Demo bằng tay (để quay video)

Lệnh từ repo root; `PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python`.
Mỗi lượt ghi vào một thư mục riêng dưới `submission/demo/runs/`. [Cấu trúc lượt chạy](../../results/README.md).
Đây là hướng dẫn chạy khi user muốn quay; phiên rà tài liệu không chạy thêm traffic.
Không hứa latency phẳng hoặc không mất gói trước khi đọc số đo.

Trước demo: chắc chắn không có campaign đang chạy. Nếu cần dừng job dài, dùng
controller trong [runbook](../../docs/runbook.md#long-jobs-và-dừng), không dùng marker stop cũ.
Docker phải truy cập được; sau reboot làm setup và actualpreflight theo
[runbook](../../docs/runbook.md#khôi-phục-khóa-sau-reboot). Không đổi clocksource/NTP.
Mỗi lần dùng output mới; các ví dụ `take1` chỉ chạy một lần.

## Demo 1 — TCP plaintext, full T*+H+L

[Quay riêng ca hai attacker, Full two/nosat](exp1-two-attackers.md).

Runner validation hiện hành chạy14 lượt (6case primary +6control +2echo-ID).
Quay case cần trình bày trong batch này; không gọi launcher official280 để quay.
Full và baseline khác cơ chế; baseline dùng authorcore/adapter, xem [Exp1](../../experiments/exp1/README.md).

```bash
# A: validation14 vào root demo mới, có guard/profile/source hiện hành
$PY -B -u -m experiments.exp1.run --stage full_runtime_validation \
  --out submission/demo/runs/exp1_full_take1 --stop-on-operational-anomaly
# B: khi thư mục case xuất hiện
tail -F submission/demo/runs/exp1_full_take1/full/one_nosat_r1/controller/events.csv
# C: RTT và request nhận tại honey
tail -F submission/demo/runs/exp1_full_take1/full/one_nosat_r1/rtt_a1.csv
tail -F submission/demo/runs/exp1_full_take1/full/one_nosat_r1/honey.csv
```

Quay alert/handover, RTT thực tế và reply-ID/backend log. Case `two` có hai flow;
case `seq` có redirect rồi restore. Không suy nội dung ứng dụng chỉ từ TCP sống.
Kết quả official và tradeoff L ở [results](../../docs/results.md); demo không thay thế cohort đó.

## Demo 2 — B1 CRIU: phiên SSH-in-TLS tiếp tục

[Kịch bản quay một phiên với bốn terminal](exp1-encrypted.md).

Baseline mã hóa hiện hành chuyển cây dịch vụ bằng CRIU trong netns; VM migration
chỉ còn trial lịch sử. Ví dụ chạy B1 và matched control cùng workload baseline.
Worker demo không thay launcher admission/thermal/campaign audit chính thức.

```bash
# A: hai output mới; mỗi arm chạy60s, không đổi MSS/MTU/queue
$PY -B -u -m experiments.exp1_spe.run --protos ssh --reps 1 --seconds 60 \
  --out submission/demo/runs/b1_take1/redirect \
  --config experiments/exp1_spe/baseline/controller.yaml \
  --h2-streams 16 --duplex-rate --mqtt-criu-compat --h2-max-requests 100000
$PY -B -u -m experiments.exp1_spe.run --protos ssh --reps 1 --seconds 60 \
  --out submission/demo/runs/b1_take1/control \
  --config experiments/exp1_spe/baseline/control.yaml \
  --h2-streams 16 --duplex-rate --mqtt-criu-compat --h2-max-requests 100000
# B: theo dõi trong lượt redirect
tail -F submission/demo/runs/b1_take1/redirect/ssh_r1/controller/events.csv
# C: sau chạy, xem migration và log client
cat submission/demo/runs/b1_take1/redirect/ssh_r1/migrate.json
$PY -B -m rcd.netexp.analyze_exp1_tls \
  --root submission/demo/runs/b1_take1/redirect --ctrl submission/demo/runs/b1_take1/control
```

Thay `--protos ssh` bằng `h2` hoặc `mqtt` trong cả hai arm nếu cần.
MQTT không mặc nhiên mã hóa. SSH client timeout124 có thể là kết thúc60s chủ động;
xem riêng wrapper exit/migration/session/RST, không lọc outcome theo client exit.
N1 không đủ SD/CI hoặc empiricalKS; KS là mô tả, không pass gate.
`session_continues` theoPCAP không chứng minh honey trả nội dung đúng.

## Demo 3 — Chuyển hướng + nhân bản theo yêu cầu (Exp2, Fig. 5, KVM)

[Quay ca Full prepare_70 với PREPARE và handover integrity](exp2-prepare.md).

Arm `blocking_full` minh họa trạng thái chờ clone KVM sau alert. Runner dùng
golden `victim-no-honeydata.qcow2`, VM 2 GiB/1 vCPU và chạy thêm
`rebuild_control` trong cùng khối. Full official `prepare_70` boot clone sớm.
[Các arm và protocol](../../experiments/exp2/README.md).

```bash
OUT=submission/demo/runs/demo_blocking_$(date +%Y%m%d_%H%M%S)
$PY -B -u -m experiments.exp2.run --stage trial --out "$OUT" --reps 1 --arms blocking_full
```

Theo dõi `$OUT/blocking_full/r1/controller/events.csv` và `rtt_a1.csv` trong
cùng lượt. Lấy số liệu sau khi runner viết `metrics_run.json`.

- Tiến trình `qemu-system` xuất hiện sau alert.
- `clone_ready` mang thời gian sẵn sàng.
- RTT attacker có spike lúc giữ flow (Fig. 5).

## Demo 4 — Sinh honeydata bằng LLM (Exp3, Fig. 6)

[Quay bốn terminal, chạy Gemini trực tiếp trên memo d0000](exp3-honeydata.md).

Tài liệu gốc → bản đã che PII → LLM điền dữ liệu giả cùng cấu trúc → chấm FC / CC / SS.

```bash
# một tài liệu corpus v2 với Gemini (cần GEMINI_API_KEY trong .env)
$PY -m rcd.honeydata.generate --provider gemini:gemini-3.5-flash-lite --corpus data/corpus/docs_v2.jsonl \
    --out-dir submission/demo/runs/exp3 --max-tokens 4096 --limit 1 --workers 1
$PY - <<'EOF'
import json
from rcd.honeydata.sanitize import sanitize
doc = json.loads(open("data/corpus/docs_v2.jsonl").readline())
template, _ = sanitize(doc["text"], doc["pii"])
gen = json.loads(open(next(__import__("pathlib").Path("submission/demo/runs/exp3").glob("gemini*.jsonl"))).readline())
for title, text in (("GỐC", doc["text"]), ("ĐÃ CHE PII", template), ("HONEYDATA", gen["output"])):
    print(f"===== {title} =====\n{text[:1200]}\n")
EOF
```
Điểm cần quay:
- Tên, ID, địa chỉ… của bản gốc thành `[[NAME_1]]`… ở bản đã che, rồi thành giá trị giả ở bản honeydata.
- Bố cục tài liệu giữ nguyên.

Tự host Llama-3/gpt-oss trên Kaggle: workflow ở [llm-hosting](../../docs/llm-hosting.md),
kernel/output dự án ở [ledger](../../docs/operation/kaggle-runs.md). Không tự mở phiên GPU
chỉ để quay; có thể dùng output đã sinh để minh họa.

## Demo 5 — CPU quota trial, không thay thế Raspberry Pi4

[Kịch bản Exp4 chạy live một lượt có tải nền với profile baseline PC](exp4-resources.md).

Ví dụ giới hạn controller30% một core/4GiB, chỉ minh họa cgroup. Chưa có calibration
chứng minh tương đương Pi4 ở1,5/1,8GHz; không dùng làm official Fig8.
Không ghép Compose profile Exp1 cố định vào demo quota này.

```bash
export RUN_DIR=./submission/demo/runs/exp4 RCD_CONFIG=experiments/exp1/legacy/exp1.yaml CONTROLLER_CPU_PERIOD=10000 CONTROLLER_CPU_QUOTA=3000 CONTROLLER_MEM=4g
mkdir -p $RUN_DIR/controller $RUN_DIR/pcap
docker compose up -d --no-build lab controller ids
docker stats rcd-controller                            # ô C: CPU % bị chặn ~30 %
docker exec rcd-lab python3 /work/lab/exp1.py --case one --count 120 --out /work/submission/demo/runs/exp4
docker compose stop controller ids lab
```

## Dọn sau demo

```bash
docker compose stop controller ids lab
unset RUN_DIR RCD_CONFIG CONTROLLER_CPU_PERIOD CONTROLLER_CPU_QUOTA CONTROLLER_MEM
```
Campaign đã hoàn tất không tự resume sau demo. Trạng thái và việc tiếp:
[bàn giao](../../docs/operation/handover.md), [restart](../../docs/operation/restart.md).
