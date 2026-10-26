# Kiểm tra / khởi động lại — host native

Trạng thái lúc dừng và việc còn mở: [handover.md](handover.md). Kết quả và quyết
định tập trung tại [../results.md](../results.md), [../results-trial.md](../results-trial.md),
[../decisions.md](../decisions.md); cách chạy lại tại [../runbook.md](../runbook.md).

```bash
cd /home/odixe/project/reactive-cyber-deception
PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python
export PATH=/home/odixe/Tools/miniconda3/envs/rcd/bin:$PATH
docker ps
pgrep -af 'rcd.netexp.campaign|rcd.honeydata.generate|kaggle_watch.py|isolated_trial.py'
cat /sys/devices/system/clocksource/clocksource0/current_clocksource
$PY scripts/clock_probe.py 120
$PY -m pytest -q tests scripts/kaggle
```

Native Linux dùng `tsc`, các lô 25–26/10 đã đo không có bước nhảy đồng hồ. Không
áp lệnh đổi sang Hyper-V hay dừng NTP của WSL cũ. Nếu probe lỗi: giữ lượt chẩn đoán
trong trial, xử lý trước khi nhận số liệu. Không chạy việc nặng cùng phép đo mạng.

Docker chưa chạy → user cần `sudo systemctl start docker` nếu sudo hỏi mật khẩu.
Lab cần dùng tiếp: `docker compose up -d --no-build lab`. Không tự resume campaign
WSL trên host native: Exp1/Exp4/TLS cần cohort/root mới, không trộn môi trường.
Exp2 cải tiến chính native: `results/official/exp2/ack_during_clone/`; cohortmask/repack trước ở `no_honeydata_wait/`, không gộp.

## Exp3 / Kaggle

Gemini baseline đã đủ 2 × 1000, đã chấm; không cần khởi động lại generator.
Chỉ xem/pull kernel dự án trong [kaggle-runs.md](kaggle-runs.md). Mỗi lệnh account
scoped, không đổi đăng nhập global; quota/slot phải đủ trước launch, kernel phải có guard.

```bash
$PY scripts/kaggle/kaggle_account.py quota
$PY scripts/kaggle/kaggle_as.py <owner> -- kaggle kernels status <owner>/<slug>
$PY scripts/kaggle_watch.py <owner>/<slug>
$PY kaggle/eval_notebook.py --import-dir kaggle/out/<slug> --results <thu-muc-trial>
```

Không chạy lại generation đã đủ. Với full fields, import/process theo manifest và
lệnh ở runbook §7; kiểm coverage 1000 ID/run trước chấm, báo riêng kỹ thuật ngoài
bài và Faker control. Trạng thái hoàn tất của từng lô nằm ở README tương ứng.

## Backup / môi trường WSL cũ

Hướng dẫn restore: [backup-20261024/RESTORE.md](backup-20261024/RESTORE.md). Cache
local `~/rcd-backup-20261024` đã xóa theo phép user; Release private còn nguyên.
Workaround đồng hồ/NTP và service `rcd-network-campaign-20261024` chỉ thuộc host
WSL trước đây; chứng cứ và lịch sử tại [../findings.md](../findings.md),
[session-log.md](session-log.md). Không dùng launcher 24/10 để tiếp cohort native.
