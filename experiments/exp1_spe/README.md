# Exp1 mã hóa / adaptive-window

- `baseline/`: B1, redirect + CRIU trực tiếp trong netns; `controller.yaml` và `control.yaml`.
- `trial/proxy_fast/`: F+C+O đang là ứng viên full; `trial/proxy/` là bản không O.
- `run.py`: runner, tự pin orchestration CPU8–15, chặn traffic nếu sai stack hoặc chưa khóa CPU.
- `ks_protocol.json`, `ks.py`: công thức KS chung; `wire.py`: segment, ACK, retrans; `content.py`, `h2_content_client.py`: nội dung nhận được.

Nhóm này gồm SSH-in-TLS, HTTP/2 và MQTT của Table2; MQTT không mặc nhiên mã hóa.
Tên `exp1_spe` theo tổ chức user yêu cầu. Baseline B1 đã hoàn tất120/audit;
raw `exp1_tls*` cũ giữ nguyên vị trí và phân loại trial.

Chạy từ repo root; không dùng output mặc định để sinh official:

```bash
sudo bash scripts/lock_cpus.sh   # stack dừng, một lần sau mỗi reboot
python -m experiments.exp1_spe.run --help
```

Compose ghép trong `run.py`: root + `experiments/exp1/compose.common.yaml` + `experiments/compose.locked.yaml` + `baseline/compose.yaml`.

## Trạng thái hiện hành — 2026-11-15

Baseline B1 hoàn tất120; full/ablation hoàn tất640 lượt/320cặp qua3root.
[Report full/ablation](../../results/official/exp1_spe/full_ablation_resume10_kernel43_3600_20261114/AUDITED_REPORT.md),
[kết quả](../../docs/results.md), [bàn giao](../../docs/operation/handover.md).

Full = B1+F+O+D+A; ablation noO/noD/noA. Bỏ P, không thêm VM.
Primary20/cell, suite5/cell. Không import pilot vào N.
Primary full qua budget SSH20/20,H219/20,MQTT20/20; SSHcontent0/5 dù nội dungđúng5/5.
Không coi campaign hoàn tất là đạt stealth toàn bộ.
Policy khóa khớp, nhưng runtime có package throttle/hostswap; giới hạn tại report/findings.
Root1/2 thiếu digestmanifestcuối gốc do ngắt; inventorySHA mới không chứng minh integrity quá khứ.

## Source và chạy lại

- `full_protocol.json`: thiết kế khóa, metric/guards/giới hạn.
- `full_campaign.py`: fresh root, dừng khi harness/environment anomaly, không retry.
- `full_analysis.py`: chọn nguyên complete_blocks, gộp continuation; rawpartial không vàoN.
- Pilot F/D/SSH/MQTT/A là bằng chứng thiết kế lịch sử, không phải bước tiếp đang chờ.
- KS theo `ks_protocol.json`:500IPI, null cùngnhánh/giao thức; chỉmôtả, không gate.
  Analyzer nhiều root bỏKS; campaign hiện hành có `analysis/ks_combined.json` bổ sung.

Không chạy lại hoặc đổi method tự động. Lệnh tái lập dùng fresh output và cùng profile trong
[runbook](../../docs/runbook.md); không ghi đè các root đã đo.
