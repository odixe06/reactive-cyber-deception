# Runbook: chạy lại các thực nghiệm

Mọi lệnh chạy từ thư mục repo `/home/odixe/project/reactive-cyber-deception`. `PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python` (hoặc `conda activate rcd` rồi dùng `python`).

## 0. Chuẩn bị (một lần)

| Việc | Lệnh | Ghi chú |
|---|---|---|
| Quyền Docker | `sudo setfacl -m u:odixe:rw /var/run/docker.sock` + `sudo usermod -aG docker,kvm odixe` | Thủ công, cần sudo |
| Docker Compose v2 + buildx | đã cài ở `~/.docker/cli-plugins/` | `docker compose version` |
| Env Python | `conda create -n rcd python=3.11` + gói trong [setup.md](setup.md) | |
| Secrets | `.env` (chmod 600) với `GEMINI_API_KEY`, `GROQ_API_KEY` | Mẫu: `.env.example` |
| Image | `docker compose build` (hoặc `docker build -t rcd/<x>:dev <x>` cho `lab`, `ids`, `controller`) | ~10 phút lần đầu |
| Dataset Exp3 | tự tải bởi lệnh ở §3 nếu thiếu `data/raw/mendeley/*.xlsx` | Mendeley `tzrjx692jy` |

**Không chạy thực nghiệm mạng song song với việc nặng CPU khác** (đánh giá BERT, build image, container thử, phân tích): CPU/RAM/latency của controller sẽ bị nhiễu. Lượt bị nhiễu giữ riêng trong `results/trial/` kèm lý do, chạy lại trong thư mục mới.

## Campaign chính thức (mọi thực nghiệm mạng)

**Host native 25/10:** chưa resume campaign chung; các root Exp1/Exp4/TLS cũ là
cohort WSL. Không chạy lệnh dưới rồi gộp host mới vào cùng cohort. Trial native
chạy riêng như §7, trạng thái thực tế tại [operation/handover.md](operation/handover.md).

Chạy **xen kẽ**: lượt k chạy mỗi cấu hình một lần, đích 100 lượt (user, 2026-10-22). Mỗi lượt: Exp1 3 ca × 2 môi trường (250 gói), Exp4 2 môi trường (120 gói), Exp2 blocking_ack (125 gói; cải tiến ACK ngoài bài), 10 lượt đầu thêm Exp1 "1 Attacker" bắt tay lúc cắt (`_hscut`, `RCD_HANDSHAKE_AT_ALERT=0`) để so, `--tls` thêm 3 giao thức mã hóa. Một lượt ~20 phút. Lần đã có `meta.json` được bỏ qua → chạy lại lệnh là chạy tiếp; lần lỗi để lại `error.txt`, campaign đi tiếp.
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
$PY -m rcd.netexp.analyze_exp1 --root results/official/exp1
```
Kết quả: `results/official/exp1/<case>_<env>_r<k>/` (rtt_*.csv, victim.csv, honey.csv, controller/events.csv, controller/samples.csv, host_samples.csv, a1.pcap, pcap/post_collector_*.pcap) + `results/official/exp1/rounds.csv`, `aggregate.csv`, `fig4_controller.png`, `fig4_host.png`. Controller bắt tay với honey ngay lúc alert (mặc định); `RCD_HANDSHAKE_AT_ALERT=0` = bắt tay lúc cắt (cách cũ, để so).

Chạy 1 lần thủ công (debug):
```bash
RUN_DIR=./results/trial/exp1/dbg RCD_CONFIG=exp1.yaml docker compose up -d --no-build lab controller ids
docker exec rcd-lab python3 /work/lab/exp1.py --case one --count 150 --out /work/results/official/exp1/dbg
docker compose stop controller ids
cat results/official/exp1/dbg/controller/events.csv
```
Đạt khi: `events.csv` có `alert` ở `c2s_pkts=100`, `handover_done`; `honey.csv` nhận message từ #100; `rtt_a1.csv` không có `TIMEOUT`; PCAP attacker: 1 MAC, 1 TTL, 0 RST.

## 3. Exp3 — Honeydata (FC / CC / SS)

Công cụ: Faker + ftfy (corpus), **Gemini API** (`google-genai`), **GroqCloud** (OpenAI-compatible), **sentence-transformers** (`bert-base-uncased`, `all-MiniLM-L6-v2`), numpy/scipy (JSD).

Chính thức: corpus **v2** (EDGAR-diluted), 2 lần sinh × 1000 tài liệu / model, kết quả `results/official/exp3/v2/run<k>/`.
```bash
$PY -m rcd.honeydata.corpus --n 1000 --seed 42 --version v2           # data/corpus/docs_v2.jsonl (v1: docs.jsonl)
for r in 1 2; do G=results/official/exp3/v2/run$r/generations
  $PY -m rcd.honeydata.generate --provider baseline:faker --corpus data/corpus/docs_v2.jsonl --out-dir $G --workers 1
  $PY -m rcd.honeydata.generate --provider gemini:gemini-3.5-flash-lite --corpus data/corpus/docs_v2.jsonl --out-dir $G --max-tokens 4096 --workers 4 --wait-on-quota
done
# Llama-3-8B (vLLM) và gpt-oss-20b (llama.cpp) tự host trên Kaggle 2×T4: docs/llm-hosting.md, skill kaggle-llm-hosting
$PY kaggle/gen_batch_notebook.py --owner <acct> --runs 1 2                                     # Llama
$PY kaggle/gen_batch_notebook.py --owner <acct> --models gpt-oss-20b --runs 1 2 --shard K 2   # gpt-oss, K = 0, 1
$PY kaggle/gen_batch_notebook.py --import-dir kaggle/out/<slug> [...]                          # -> generations/kaggle-*.jsonl
$PY -m rcd.honeydata.evaluate --corpus data/corpus/docs_v2.jsonl --gen-dir results/official/exp3/v2/run1/generations --out-dir results/official/exp3/v2/run1   # CPU: ~2 h/file
# chấm trên Kaggle GPU (~7 phút cho 2 run × 2 file; tự dừng sau --budget-min, mặc định 20):
$PY kaggle/eval_notebook.py --owner <acct> --runs 1 2 --models <stem> [...]   # stem = tên file generations không .jsonl
#   datasets create (lần đầu) / datasets version -m ... -p kaggle/build/exp3-eval/dataset; kernels push -p kaggle/build/exp3-eval/kernel
$PY kaggle/eval_notebook.py --import-dir kaggle/out/rcd-exp3-eval              # gộp models vào results/official/exp3/v2/run<k>/summary.json
```
- Free tier: Gemini flash-lite ~500 request/ngày, 15 RPM; Groq 200K token/ngày (~200 tài liệu). Hết quota → runner dừng và in `daily quota exhausted`; **chạy lại đúng lệnh đó hôm sau để resume** (bỏ qua tài liệu đã có).
- `--limit N` để chạy thử N tài liệu đầu.

## 4. Exp1 §4.2.3 — Giao thức mã hóa / adaptive-window (Table 2)

| Vai trò | Công cụ |
|---|---|
| Phiên tiếp tục trên honey | **QEMU live migration** (`lab/exp1_tls_vm.py`, profile `basic`): dịch vụ dưới đây chạy trong VM Debian 12 (image `lab/images/tls-golden-v1.qcow2`, dựng bằng `lab/vm/build_tls_golden.sh`), data NIC = cổng OVS 1; QEMU đích `-incoming` trên cổng 2, cùng MAC/đĩa. Agent `POST lab:8082/migrate` gọi QMP `migrate` (unix socket, downtime-limit 30 ms) và chờ khách chạy trên đích; controller (`exp1_tls.yaml`, `migrate`) giữ gói client trong lúc đó rồi trỏ flow sang cổng honey. Bản CRIU cũ: `lab/exp1_tls.py` |
| Đối chứng | cùng VM/workload, controller `exp1_tls_ctrl.yaml` (`react: false`: alert chỉ ghi) → `results/official/exp1_tls_ctrl/` |
| SSH bọc TLS | **OpenSSH** (`sshd -D`) + **stunnel** (server 10.0.0.1:4433 → sshd, client trên attacker) dưới một supervisor trên victim, workload upload `cat /dev/urandom \| ssh ... 'cat > /dev/null'` |
| HTTP/2 | **nginx** (`listen 8443 ssl http2`, cùng cert) + **h2load** (tải lặp trên 1 kết nối) |
| MQTT | **mosquitto** 2.0 + publisher `rcd/netexp/mqtt_feed.py` (**paho-mqtt**, 150 msg/s × 1000 B) |
| Giới hạn băng thông | **tc tbf** trên link attacker (10 / 52 / 10 Mbit/s) |
| Đo | **tcpdump** phía attacker → **dpkt**: RTT (TSval/TSecr), throughput, retransmission; **scipy** `ks_2samp` cửa sổ 500 IPI |

```bash
docker exec rcd-lab bash /work/lab/vm/build_tls_golden.sh        # image VM (một lần; bản v1 = không idle=poll)
S='exp1_tls_vm.py --profile basic'
$PY -m rcd.netexp.run_exp1_tls --reps 100 --script "$S" --out results/official/exp1_tls
$PY -m rcd.netexp.run_exp1_tls --reps 100 --script "$S" --config exp1_tls_ctrl.yaml --out results/official/exp1_tls_ctrl
$PY -m rcd.netexp.analyze_exp1_tls --root results/official/exp1_tls --ctrl results/official/exp1_tls_ctrl   # rounds.csv, aggregate.csv
```
(campaign `--tls` chạy cả hai mỗi lượt.) Mỗi lần redirect có `migrate.json` (ok, wall_s, downtime_ms, ram_mb). Lần k so với đối chứng k trên [r, r+20 s] (deviations N14). Cột `session_continues`, `rst_seen_by_attacker`, `session_after_redirect_s` cho biết phiên tầng ứng dụng có tiếp tục sau redirect không. So sánh thử (CRIU, VM, đối chứng–đối chứng): `python -m rcd.netexp.compare_exp1_tls_control --red <dir> --ctrl <dir>`.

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
docker exec rcd-lab bash /work/lab/vm/build_exp2_no_honeydata.sh        # image riêng Exp2 không LLM; giữ golden gốc
$PY -m rcd.netexp.run_exp2 --reps 100                                # blocking_ack, 125 gói, VM 2048 MiB / 1 vCPU
$PY -m rcd.netexp.analyze_exp2                                      # results/official/exp2/ack_during_clone/
```
Cải tiến chính dùng `blocking_ack`: request chờ clone, ACK thật vẫn được forward/tách khỏi payload. Kỹ thuật ngoài bài; ba cặp đã kiểm4→0retrans. Mode `blocking` giữ buffering gốc, `async` chỉ để so; chỉ định root trial riêng khi dùng đối chứng.

Từ 2026-10-25: runner/campaign blocking dùng image `victim-no-honeydata.qcow2`,
mask bước chờ honeydata 2 s ngoài bài, đồng thời repack image (~351 MiB→1.1 GiB);
giữ cold boot, CoW và cả hai readiness probe. Hiệu quả cả phương án và control
repack-only được báo riêng; không quy toàn bộ mức giảm cho mask unit.
[Bằng chứng chọn phương án](../results/trial/exp2/no_honeydata_wait_20261025/README.md).
Muốn tái lập baseline, dùng `--modes blocking --golden-image /work/lab/images/victim-golden.qcow2`
và `--out results/trial/exp2/<thu-muc-moi>`; không trộn với kết quả chính.

**Pipeline đầy đủ Fig. 1 (clone + honeydata LLM, pillar C/I):** service `rcd-honeydata` (**FastAPI** + `rcd.honeydata`, key từ `.env`) sinh bản giả cho các file nhạy cảm trong manifest `lab/images/assets/victim1.json`; clone-manager đóng gói thành ISO `HONEYDATA`, unit `rcd-honeydata.service` trong VM thay `/srv/corp` trước khi dịch vụ chạy.
```bash
docker build -f services/honeydata/Dockerfile -t rcd/honeydata:dev .
HONEYDATA_PROVIDER=gemini:gemini-3.5-flash-lite $PY -m rcd.netexp.run_exp2 --modes honeydata --reps 1 --out results/trial/exp2/honeydata_demo
$PY -m rcd.netexp.analyze_exp2 --root results/trial/exp2/honeydata_demo  # cột hd_*: số file, trùng gốc, rò PII, FC, SS, llm_s
```

## 6. Exp4 — Raspberry Pi 4 giả lập

Không có Pi thật → controller chạy trong **cgroup** kiểu Pi 4: RAM 4 GB, CPU = 30 % một core host (CFS period 10 ms, quota 3 ms) ≈ một core Cortex-A72 1.5 GHz cho vòng lặp đơn luồng của Ryu (giả định, xem docs/deviations.md N7). Bão hòa với tải nhẹ hơn Exp1 (10 host thay vì 30), đúng nhận xét của bài.

| Vai trò | Công cụ |
|---|---|
| Giới hạn tài nguyên | Docker `cpu_period` / `cpu_quota` / `mem_limit` (biến môi trường `CONTROLLER_CPU_PERIOD`, `CONTROLLER_CPU_QUOTA`, `CONTROLLER_MEM` trong `compose.yaml`) |
| Còn lại | như Exp1 case "1 Attacker" |

```bash
$PY -m rcd.netexp.run_exp4 --reps 100                                # 120 gói, 10 host bão hòa
$PY -m rcd.netexp.analyze_exp1 --root results/official/exp4 --cpu-fraction 0.30   # CPU báo theo % core Pi giả lập
```


## 7. Trial native 25–26/10/2026

Mỗi kỹ thuật có folder mới và README ghi phần ngoài bài; bảng kết quả/chọn phương
án tại [results-trial.md](results-trial.md). Không build/chấm BERT/phân tích PCAP
trong khi đo mạng. `isolated_trial.py` tạm pause generator/watcher của checkout,
resume khi kết thúc; remote GPU vẫn chạy. Không đổi NTP/clocksource native.

```bash
PYTHONPATH=. $PY scripts/isolated_trial.py --out results/trial/exp1_tls/dataplane_proxy16_20261025/session -- $PY scripts/run_tls_comparison_20261025.py --branches dataplane_proxy16
$PY -m rcd.netexp.analyze_exp1_tls --root results/trial/exp1_tls/dataplane_proxy16_20261025/redirect --ctrl results/trial/exp1_tls/dataplane_proxy16_20261025/control
PYTHONPATH=. $PY scripts/isolated_trial.py --out results/trial/exp2/no_honeydata_wait_20261025/full_session -- $PY scripts/run_boot_comparison_20261025.py
```

Các lệnh trên resume/bỏ lượt đã có; giữ output lô cũ, sửa tên root trong helper
khi tạo lô mới. Không dùng lại cùng folder để ghi đè phép đo.

Exp3 full fields/sentence-style: thiết kế, hash, kernel và lệnh push trong
`results/trial/exp3/fields_full_20261026/experiment.json`. Khi 4 shard đã pull đủ:

```bash
$PY scripts/process_fields_full_20261026.py
$PY scripts/kaggle/kaggle_as.py accanniez -- kaggle datasets create -p kaggle/build/eval-fields-full-20261026/dataset
$PY scripts/kaggle/kaggle_as.py accanniez -- kaggle kernels push -p kaggle/build/eval-fields-full-20261026/kernel
$PY scripts/kaggle_watch.py accanniez/rcd-fields-full-sentence-style-eval
$PY kaggle/eval_notebook.py --import-dir kaggle/out/rcd-fields-full-sentence-style-eval --results results/trial/exp3/fields_full_20261026
$PY scripts/summarize_fields_full_20261026.py
```

Kiểm quota/slot trước push, guard 45 phút. Giữ baseline faithful độc lập; báo thêm
Faker cùng renderer/style và 900 ID ngoài pilot, không đổi metric sau khi xem điểm.

## Tiếp kết quả đã pull sau phiên26/10

`PYTHONPATH=. python scripts/import_qwen_close_20261026.py` kiểmshard/ID/hash,
import/render hai trialQwen/constrained; **khônglaunchGPU/khôngpromote**.
`PYTHONPATH=. python scripts/audit_honeydata_fields_20261026.py` audit typedfield/
diversity trên hybrid đã chọn, không sửaoutput/metric.

Scorer tiếp output có sẵn: `scripts/build_pending_exp3_scoring_20261026.py`
kiểm ID/hash và build fullrequire1000, pilotrequire100. Manifest nằm trong mỗi
trial; `scripts/launch_pending_exp3_scoring_20261026.py` pushonce/ledger, cần
quota/slot/datasetREADY. Không chạy lại builder trên manifest đã tồn tại.
Sau watcherpull exit0, chạy:

```bash
$PY scripts/summarize_pending_exp3_scoring_20261026.py
```

Script kiểm cả hai run/model/ID/summary/CSV và codehash trước import trial,
viết comparison/paired_deltas, không promote. Không dùng import defaultofficial.
Exp2fullpaired tiếp ở `results/trial/exp2/direct_kernel_resumed_20261026/README.md`.
Mọi đo mạng kiểm điều kiện vận hành; hồ sơ gián đoạn tại
[incidents](operation/incidents.md). Trạng thái runtime theo handover.

Phương án ACK và phép thử: `scripts/run_clone_ack_trial_20261026.py`,
`scripts/summarize_clone_ack_20261026.py`; rerun phải dùng thư mục trial mới,
không overwrite lô đã khóa. Runner mặcđịnh modeblocking_ack/rootofficialmới;
không tự khởi động toàn campaignWSL trên native. Các hàm helper trial cũ gọi
modeblocking vẫn giữ cấu hìnhcũ, không biến đổi số liệu đã đo.

## Trial chẩn đoán bổ sung 2026-10-26 sau22:45

Không chạy lại khi chỉ cần đọc kếtquả. Hai root đã đủ run, runner skipmeta;
phép đo mới phải dùng root mới, không ghép N. Lệnh tái lập, cơ chế ngoài bài,
source/manifest tại README từngtrial:

| Công cụ | Đích / bằng chứng |
|---|---|
| scripts/run_icmp_process_profile_20261026.py | [3arm×3/PIDCPU/cgroup](../results/trial/exp4/icmp_process_profile_20261026/README.md); analyze_exp1 mỗiarm rồi scripts/summarize_icmp_process_profile_20261026.py |
| scripts/run_public_bbr_trial_20261026.py | [CUBIC/BBRfixedendpoint,1redirect+2control](../results/trial/exp1_tls/public_bbr_20261026/README.md); scripts/summarize_public_bbr_20261026.py giữprimary và repeatcontrol/D/timing |

Scripts cần `PYTHONPATH=.` và conda rcd. Đo mạng tuần tự với isolated_trial+
systemd-inhibit; không đổiNTP/clocksource. Mặcđịnh hpingpayload0B giữ cho lệnhcũ,
trialprofile inject56B; BBRnamespacefront cũng đổi socketprivatephíafront.

## Guard Pi4 reference (2026-10-27)

Hai script `scripts/calibrate_pi4_cpu_20261026.py` và
`scripts/run_pi4_indirect_trials_20261026.py` **cố ý từchối referencehiệntại**.
Không bỏguard/resume campaign12lượt cũ. Chạy kiểm tra thamchiếu:
```bash
PYTHONPATH=. /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/validate_pi4_references_20261026.py
```
Exit1/reference_validation.valid=false làkếtquảđúng: workers4vs1. Summarychỉđọcraw
bằng `scripts/summarize_pi4_indirect_20261026.py`, khônglaunchstack.
[Nguồn/phạmvi/hướnghiệuchuẩn](paper/pi4-hardware-profile.md).

## Packetization và KS sampling — 2026-10-27

Đã chạy đủ, không cần phát lại traffic để xem kết quả. Lượt mới dùng root/cohort
mới; đo mạng tuần tự với isolated_trial/systemd-inhibit, không chạy phân tích nặng
cùng lúc. Profile tùy chọn `--profile-processes` ghi PID/name/CPU, không arguments.

| Công cụ | Phạm vi |
|---|---|
| `scripts/run_packet_pacing_trials_20261027.py` | H2factorial GSO1/returnTBF, [thiết kế](../results/trial/exp1_tls/single_segment_return_20261027/README.md) |
| `scripts/run_mqtt_nodelay_20261027.py` | MQTTbaseline/NODELAY, `--start-rep` tránh ghi đè scout; [thiết kế](../results/trial/exp1_tls/mqtt_nodelay_20261027/README.md) |
| `scripts/diagnose_h2_path_20261027.py`, `scripts/diagnose_mqtt_ack_20261027.py` | Phân rã cùng packet, chỉ offline, không thay primary |
| `scripts/prepare_ks_sampling_20261027.py`, `scripts/audit_ks_*_20261027.py` | Chấm lại raw; [thứ tự chạy, source/hash](../results/trial/exp1_tls/ks_sampling_20261027/README.md) |
| `scripts/summarize_ks_sampling_20261027.py` | Tạo report/matrix/figure/variants và method differences, không gọi mạng |

Dùng `PYTHONPATH=.` và `/home/odixe/Tools/miniconda3/envs/rcd/bin/python`.
Raw PCAP có thể thiếu ở checkout mới; kiểm manifest/receipt trước audit.

## Hồ sơ kiểm nghiệm chốt 2026-10-27

[Trial map](results-trial.md), [Notion/files](operation/notion-publication-20261027/README.md)
và [handover](operation/handover.md) là điểm vào. Các runner cohort mới giữ source
và output cố định; **không chạy lại đè lên raw/partial**. Muốn replicate, tạo
rootcohort mới, ghi source/config/imagehash và giữ cùng đối chứng; không xóa dữ liệu
cũ để chạy tiếp. Dùng `scripts/isolated_trial.py` + systemd-inhibit, không phân tích
PCAP/BERT/build/fulltests cạnh phép đo mạng/boot. Không áp WSLclock/NTP lên native.

Chỉ audit từ dữ liệu đã có (không tạo traffic):

```bash
PYTHONPATH=. /home/odixe/Tools/miniconda3/envs/rcd/bin/python -m pytest -q tests scripts/kaggle
PYTHONPATH=. /home/odixe/Tools/miniconda3/envs/rcd/bin/python scripts/audit_canonical_entity_20261027.py --scores
```

Notion exporter chỉ tạo payload/ZIP, không tự ghi ứng dụng. Khi cập nhật Notion,
dùngmanifestID để fetch/update, giữ childpages và kiểm attachment. Các module
admission/artifactgate/containment mới **chưa thực nghiệm**, kế hoạch riêng ở
[research](analysis/pipeline-safety-references-20261027.md), không gọi proposal là test.

## Ba trial giữ pipeline tiếp phiên tối27/10

Thiết kế/raw ở [MQTT byte-offset](../results/trial/exp1_tls/mqtt_byte_offsets_20261027/README.md),
[H2 calibration](../results/trial/exp1_tls/h2_loadcalibration_20261027/README.md),
[requestcap](../results/trial/exp1_tls/h2_request_cap_20261027/README.md). Các runner
đãhoàn tất; không gọi lại để ghi đè partial/root cũ. Muốn cohort mới phải chọn
root mới và khóa source/images/config. Snapshot lúcđo khác analyzerrevision chỉ
ởwarninglogging; không chạy lại network vì khác hash sau khi cập nhật analysis.

Audit/report từ raw, không tạo traffic:

```bash
export PYTHONPATH=.
RCD_PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python
$RCD_PY scripts/audit_mqtt_byte_offsets_20261027.py
$RCD_PY scripts/audit_fresh_h2_ks_20261027.py
$RCD_PY scripts/report_h2_calibration_20261027.py
$RCD_PY scripts/summarize_h2_request_cap_20261027.py
```

Chỉ chạy analyzer sau đo; các lệnh có thể tốn vài phút. Giữ logfallback vàactual
method, rawPCAP/timestamps không sửa; không dùng per-window count thànhNnetwork.
