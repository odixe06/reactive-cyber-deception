# Lệnh khởi động lại nhanh

Chạy từ thư mục repo. Việc nào đang chạy / cần chạy: [handover.md](handover.md).

```bash
cd /home/odixe/reactive_cyber_deception
PY=/home/odixe/miniforge3/envs/rcd/bin/python; export PATH=/home/odixe/miniforge3/envs/rcd/bin:$PATH
docker ps                                   # permission denied -> sudo setfacl -m u:odixe:rw /var/run/docker.sock
$PY -m pytest -q tests                      # 21 pass
pgrep -af "rcd.netexp.campaign|rcd.honeydata.generate"
tail -n 3 results/logs/campaign.log results/exp3/v2/logs/*.log
$PY scripts/kaggle/kaggle_account.py quota  # giờ GPU từng account
```

**Kaggle** — chỉ kernel trong [kaggle-runs.md](kaggle-runs.md):
```bash
$PY scripts/kaggle_watch.py odixeuit/rcd-exp3-gptoss-s0 odixeuit/rcd-exp3-gptoss-s1 minhtrit06/rcd-llamacpp-bench   # poll 120 s, kéo về kaggle/out/<slug>/
$PY kaggle/gen_batch_notebook.py --import-dir kaggle/out/rcd-exp3-gptoss-s0 kaggle/out/rcd-exp3-gptoss-s1
```

**Campaign mạng** (nền; tự bỏ qua lần đã có `meta.json`; dừng sau lần đang chạy: `touch results/campaign.stop`):
```bash
setsid nohup $PY -m rcd.netexp.campaign --reps 100 --tls >> results/logs/campaign.log 2>&1 < /dev/null &
$PY -m rcd.netexp.analyze_exp1 --root results/exp1          # rounds.csv + aggregate.csv + Fig. 4 (khi campaign dừng)
$PY -m rcd.netexp.analyze_exp1 --root results/exp4 --cpu-fraction 0.30
$PY -m rcd.netexp.analyze_exp2 --root results/exp2
$PY -m rcd.netexp.analyze_exp1_tls --root results/exp1_tls
```

**Exp3 Gemini** (nền; tự resume, ngủ 30 phút khi hết quota ngày — reset 14:00 giờ VN):
```bash
setsid nohup bash -c "for r in 1 2; do $PY -m rcd.honeydata.generate --provider gemini:gemini-3.5-flash-lite --corpus data/corpus/docs_v2.jsonl --out-dir results/exp3/v2/run\$r/generations --max-tokens 4096 --workers 4 --wait-on-quota; done" >> results/exp3/v2/logs/gemini.log 2>&1 < /dev/null &
```
Quota free: Gemini flash-lite 15 RPM ~500 RPD; Groq 8K TPM, 200K TPD. Một tài liệu v2 ≈ 3.2k token.
