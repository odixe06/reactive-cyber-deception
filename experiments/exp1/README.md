# Exp1 plaintext

Baseline tái dựng paper, import nguyên TCPcore tác giả quaSHA256; adapter giải
phần paper/code xung đột theo ưu tiênpaper. [Reconstruction](../../docs/analysis/exp1-baseline-reconstruction-20261105.md).
Trạng thái/N/job ở [bàn giao](../../docs/operation/handover.md), lệnh ở
[runbook](../../docs/runbook.md), yêu cầu ở [quyếtđịnh](../../docs/decisions.md).

## Source/config

| Thư mục/file | Vai trò |
|---|---|
| `baseline/` | Authorcore/adapter, rule, configs, Compose, sourceprepare/manifest |
| `full/` | Full đãchốtT*+H+L;T*=T+Clock |
| `ablation_no_transport/` | BỏT+Clock,cònH+L |
| `ablation_no_handover/` | BỏH,cònT+Clock+L |
| `ablation_no_isolation/` | BỏL,cònT+Clock+H |
| `candidates/timestamp_clock/` | Alias screening cũ, khôngcohortfullmới |
| `legacy/` | Config còn đượcExp4/thưviệnthamchiếu |
| `run.py`, `study.py` | Seededplan, configmapping, artifact/source/profileguards |
| `resources.py`, `host_policy.py`, `image_manifest.json` | Actualallocation/CLI/policy vàimagepin |
| `baseline_campaign.py`, `baseline_protocol.json` | Baseline validation/officiallauncher, audit280, protocol |
| `full_campaign.py`, `full_protocol.json` | Full validation14→audit→fresh280; riêng full/control, không chạy ablation cùng phase |
| `ablation_campaign.py`, `ablation_protocol.json` | Sau so baseline–full:840fresh/20block,3ablation+freshfullreference+2controls đểpairedCI |

Compose ghép root `compose.yaml` trước, rồi `compose.common.yaml`,
`../compose.locked.yaml`, Compose của nhánh. Cùng CPU/RAM/images/WARNING30/rule/
load/metric cho mọi nhánh/control. Không rebuildimage hoặc thay workload giữa lượt.
[Côngthứcmetric](../../docs/analysis/exp1-metrics-20261105.md).

## Thiết kế và thứ tự

Baseline280/full280/ablation840 đãrawauditPASS; [báo cáoablation](../../results/official/exp1/ablation_tstar_h_l_resume168_20261112/REPORT.md).

- Baseline6cases/probes,20/cell=280 gồmcontrols; chỉ freshadmittedoutcomes vàoN.
- Screening8/cell đãchọnfull; noH/noL+Clock đãpilot23/auditPASS2026-11-10; N1 không kết luận hiệu quả.
  [Moduleprotocol](../../docs/analysis/exp1-ablation-protocol-20261105.md), [evidence](../../docs/analysis/exp1-module-selection-20261105.md).
- CPUlab2–7 cap3,6GHz/rootexclusive,RAM9GiBmin=max/noswap,WARNING30: kernel43 đã qua isolation24/validation14 và baseline280auditPASS.
- Dừngngayoperational/harness,khôngretry; giữmethod/detector/appfailures.
  Không coi missingredirect là stealthsuccess; khôngimporttrial/cohortcũ.
- Lịch sửcap/logging/isolation ở [docsindex](../../docs/README.md); không đọc
  `archive/` hoặc dùng trialscript cũ để đo campaignmới.
