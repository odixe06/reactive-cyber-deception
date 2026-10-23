# Lệnh khởi động lại nhanh

Chạy từ thư mục repo. Việc nào đang chạy / cần chạy: [handover.md](handover.md).

```bash
cd /home/odixe/reactive_cyber_deception
PY=/home/odixe/miniforge3/envs/rcd/bin/python; export PATH=/home/odixe/miniforge3/envs/rcd/bin:$PATH
docker ps                                   # permission denied -> sudo setfacl -m u:odixe:rw /var/run/docker.sock
docker compose up -d --no-build lab          # rcd-lab sau reboot
# BẮT BUỘC trước khi đo mạng (mất khi reboot; với tsc giờ hệ thống nhảy +2-4 s mỗi ~35 s, findings):
docker exec rcd-lab sh -c 'echo hyperv_clocksource_tsc_page > /sys/devices/system/clocksource/clocksource0/current_clocksource'
cat /sys/devices/system/clocksource/clocksource0/current_clocksource   # = hyperv_clocksource_tsc_page
$PY scripts/clock_probe.py 120              # BẮT BUỘC: phải in steps []; đúng tên clocksource chưa đủ (findings 2026-10-24)
$PY -m pytest -q tests                      # 21 pass
pgrep -af "rcd.netexp.campaign|rcd.honeydata.generate"
tail -n 3 results/logs/campaign.log results/official/exp3/v2/logs/*.log
$PY scripts/kaggle/kaggle_account.py quota  # giờ GPU từng account
```

Nếu probe có bước nhảy: dừng đo chính thức, giữ lượt chẩn đoán trong `results/trial/`; xem [../findings.md](../findings.md). Chưa chạy campaign chỉ vì tên clocksource đã đúng.

**Phiên được user duyệt 2026-10-24:** dừng NTP trong lúc đo, giữ Hyper-V; chờ ổn định 60 s rồi probe 120 s. Service tạm tự bật lại NTP khi kết thúc/lỗi; không đổi auto-start. Helper local cũng probe suốt từng lượt, lỗi đồng hồ → lượt đó vào trial và service dừng. Chạy từ repo với Python ở trên; chỉ khởi động khi không có job đo khác:

```bash
$PY scripts/start_measurement_20261024.py campaign  # tiếp tới 100 lượt/cấu hình, kèm TLS và đối chứng
systemctl status rcd-network-campaign-20261024 --no-pager
tail -n 5 results/logs/campaign_session_20261024.log
touch results/campaign.stop                       # dừng sau lượt đang chạy; service tự bật NTP lại
systemctl is-active systemd-timesyncd              # inactive lúc đo; active sau khi service dừng
```

Chưa dùng lệnh campaign trực tiếp bên dưới khi NTP còn gây nhảy giờ. Helper và source/probe/manifest của phiên: `scripts/{start_measurement,measurement_session}_20261024.py`, `results/logs/measurement_20261024/`.

**Kaggle** — chỉ kernel trong [kaggle-runs.md](kaggle-runs.md):
```bash
$PY scripts/kaggle_watch.py takids1909/rcd-exp3-eval     # poll 120 s, kéo về kaggle/out/<slug>/, thoát khi xong
$PY kaggle/eval_notebook.py --import-dir kaggle/out/rcd-exp3-eval
```

**Campaign mạng** (nền, **chạy một mình** — RAM hạn chế; tự bỏ qua lần đã có `meta.json`; dừng sau lần đang chạy: `touch results/campaign.stop`):
```bash
setsid nohup $PY -m rcd.netexp.campaign --reps 100 --tls >> results/logs/campaign.log 2>&1 < /dev/null &
$PY -m rcd.netexp.analyze_exp1 --root results/official/exp1          # rounds.csv + aggregate.csv + Fig. 4 (khi campaign dừng)
$PY -m rcd.netexp.analyze_exp1 --root results/official/exp4 --cpu-fraction 0.30
$PY -m rcd.netexp.analyze_exp2 --root results/official/exp2
$PY -m rcd.netexp.analyze_exp1_tls --root results/official/exp1_tls
```

**Exp3 Gemini** (nền; tự resume, ngủ 30 phút khi hết quota ngày — reset 14:00 giờ VN):
```bash
setsid nohup bash -c "for r in 1 2; do $PY -m rcd.honeydata.generate --provider gemini:gemini-3.5-flash-lite --corpus data/corpus/docs_v2.jsonl --out-dir results/official/exp3/v2/run\$r/generations --max-tokens 4096 --workers 4 --wait-on-quota; done" >> results/official/exp3/v2/logs/gemini.log 2>&1 < /dev/null &
```
Quota free: Gemini flash-lite 15 RPM ~500 RPD; Groq 8K TPM, 200K TPD. Một tài liệu v2 ≈ 3.2k token.
