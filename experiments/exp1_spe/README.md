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

Baseline hoàn tất; user2026-11-13 mở giai đoạn pilotF→D→A→P rồi chọnfull;
full/ablationofficial chưa chạy. Không thêmV(VM).
F vàD làứngviên, chưađủchốtfull. Cùnghardware/workload/metric củaB1,full,ablation.

[Rà module/metric](../../docs/analysis/exp1-spe-full-review-20261113.md): giữB1/120,
thêm suiteứngdụng riêng cùngcase choB1/full/ablation. PilotFhiệnhành:
`pilot_f_campaign.py`/`pilot_f_protocol.json`,24freshtrial kèmB1/controlcùngđợt;
không dùngpilotcũlàmN hoặc dùnghighwaterretranscũchưareplay.

[PilotF đãaudit](../../results/trial/exp1_spe/f_pilot_kernel43_3600_20261113/AUDITED_REPORT.md):
Fscreening6/6,N2chưaofficial. Kếtiếp `pilot_d_h2_campaign.py`/
`pilot_d_h2_protocol.json`:12freshH2suite B1/F/F+D+owncontrols, cùngclientđọc/hash,
attemptledger/pendingcoverage; [suite/giớihạn/bướcSSH-MQTT](../../docs/analysis/exp1-spe-application-suite-20261113.md).

[D-H2 đãaudit](../../results/trial/exp1_spe/d_h2_kernel43_3600_20261113/AUDITED_REPORT.md):
gate2/2/ledger15752đủ, giữứngviênH2/N2. SSHsuite:
`ssh_content_campaign.py`/`ssh_content_protocol.json`, preflight2rồi pilot12
riêng,downstreambulk/ID-nonce-counter; [cơchế/giớihạn](../../docs/analysis/exp1-spe-ssh-suite-20261113.md).

[SSH pilot12 đã audit](../../results/trial/exp1_spe/ssh_content_pilot_kernel43_3600_20261113/AUDITED_REPORT.md):
functional6/6, D nội dung đúng2/2 nhưng candidate0/2 do absolute RTT; chưa chọn
D-SSH vào full. MQTT kế tiếp: `mqtt_witness_campaign.py`/`mqtt_witness_protocol.json`,
preflight2 trước pilot8/B1-F; [same-connection receiver witness/giới hạn](../../docs/analysis/exp1-spe-mqtt-witness-20261113.md).

[MQTT pilot8 đã audit](../../results/trial/exp1_spe/mqtt_witness_pilot_kernel43_3600_20261113/AUDITED_REPORT.md):
candidate4/4, đủ69600message ở B1/F; giữ witness cho suite, không claim F tăng
delivery hoặc MQTT-TLS. A đã chốt IP nguồn lab cố định;
[suite/protocol](../../docs/analysis/exp1-spe-a-isolation-20261113.md):
`a_isolation_campaign.py`/`a_isolation_protocol.json`, preflight4 trước pilot8,
bốn nhóm SSH-in-TLS và noA positive control, cùng profile baseline/Exp1.

- A preflight4 đã audit1497checksPASS/2048attempts=terminal; endpoint/state
  từngrole đúng và noA divertedlegit nhạy, nhưng globalrelaygate/performance
  fail. [Report/giới hạn](../../results/trial/exp1_spe/a_isolation_preflight_kernel43_3600_20261113/AUDITED_REPORT.md).
  Phiên đã khóa, chưa mở pilot8/full; chưa chứng minh TLS resumption.
- Trial06/11 F/D chỉ làm tiền lệ, không nhập N hoặc dùng gate cũ thay hiện hành;
  xem [bài học cũ](../../docs/analysis/exp1-spe-prior-runs-review-20261113.md).
- P sauA: so CRIU pre-dump với F về app gap/phase cùng scope; chưa có pilot P,
  không đồng nhất agent wall/dump+restore/completion gap với downtime thuần.
- M(épMSSsaurestore) chưađượcuserchốt. Segment524 doMSSsocketrestore;
  MTUchỉlàdiagnostic,khôngtựđưavàofull. [Findings](../../docs/findings.md).

KS khóa ở `ks_protocol.json`: D trên500IPI sauhandover; nullcontrol-vs-control
cùngô/offset,p=(b+1)/(m+1),detectionrateởFPR0,10+Wilson95%;control<6/ô=N/A.
User2026-11-12:KS chỉmô tảbaseline,**khônglàngưỡngđạt**,khôngéppkhớpTable2.
[Chẩnđoán/đínhchínhwire](../../docs/analysis/exp1-spe-baseline-diagnosis-20261112.md).
Baseline20/cell theo `baseline_protocol.json`; chốtfull/ablation trước campaign riêng; không tối ưu để bám sốTable2.
