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

## Trạng thái pilot và việc tiếp

Baseline120/N20 auditPASS: [report](../../results/official/exp1_spe/baseline_b1_replace18_kernel43_3600_20261113/AUDITED_REPORT.md),
[raw/source/verification](../../results/official/exp1_spe/baseline_b1_replace18_kernel43_3600_20261113/README.md). Kết quả H2 không đạt budget hiệu năng; giữ mọi failure.

- [Baseline B1 smoke mới](../../results/trial/exp1_spe/baseline_smoke_kernel43_3600_20261112/REPORT.md):
  6run/N1pair/giao thức,kiểm raw hoàn tất;chưa official. Trạng thái vận hành ở
  [bàn giao](../../docs/operation/handover.md).

Baseline hoàn tất; full/ablation chưa mở. User chọn thứ tựF→D→A→P; không thêmV(VM).
F vàD làứngviên, chưađủchốtfull. Cùnghardware/workload/metric củaB1,full,ablation.

- [F+C+O](../../results/trial/exp1_spe/f_pilot_20261106/README.md): đạt4/4 tiêu chí mọi rep;B1trượtH2.
- [D](../../results/trial/exp1_spe/d_pilot_20261106/README.md): H2N2 đạt5/5;
  sauhandover0response thật/885–891honey. KS-D cao hơnnhánhkhôngD,cầnN lớn;
  SSHchưalàm,MQTTN/A.
- A kếtiếp: kết nối mới attacker→honey,clienthợp lệ→victim; kèmTLS ticketkey
  chung. Fhiệntạiđổi privatepath cho cảrelay nênchưatáchclienthợp lệ.
- P sauA: soCRIUpre-dumpvớiF về khoảngdừngattacker; hiệnpause≈0,07–0,13s.
- M(épMSSsaurestore) chưađượcuserchốt. Segment524 doMSSsocketrestore;
  MTUchỉlàdiagnostic,khôngtựđưavàofull. [Findings](../../docs/findings.md).

KS khóa ở `ks_protocol.json`: D trên500IPI sauhandover; nullcontrol-vs-control
cùngô/offset,p=(b+1)/(m+1),detectionrateởFPR0,10+Wilson95%;control<6/ô=N/A.
User2026-11-12:KS chỉmô tảbaseline,**khônglàngưỡngđạt**,khôngéppkhớpTable2.
[Chẩnđoán/đínhchínhwire](../../docs/analysis/exp1-spe-baseline-diagnosis-20261112.md).
Baseline20/cell theo `baseline_protocol.json`; chốtfull/ablation trước campaign riêng; không tối ưu để bám sốTable2.
