# Runbook hiện hành

Chạy từ repo root. Python: `/home/odixe/Tools/miniconda3/envs/rcd/bin/python`.
Trạng thái/root/job thật: [bàn giao](operation/handover.md).
Source/config: [experiments](../experiments/README.md); ràng buộc: [quyết định](decisions.md).

## Khôi phục khóa sau reboot

Chỉ khi stack dừng và boot mới chưa có snapshot `/run/rcd-*`:

```bash
sudo systemctl start docker
sudo bash scripts/lock_cpus.sh
sudo python3 scripts/exp1_cpu_frequency.py apply --max-mhz 3600
sudo python3 scripts/exp1_kaggle_budget.py apply
sudo python3 scripts/exp1_scheduler_partition.py apply
```

Lỗi dòng nào dừng dòng đó, giữ output/receipt; không apply chồng hoặc tự nới guard.
`exp1_cpu_frequency.py plan --max-mhz 3600` chỉ đọc. Restore/retarget chỉ khi đã
chốt riêng và stack dừng; recipe4/3,9/3,8GHz cũ là lịch sử trong [analysis](analysis/exp1-runtime-robustness-20261106.md).

Profile: CPUlab2–7 trần3,6GHz/rootexclusive, host0–1,8–15; controllerCPU2/2GiB,
CPU3reserved, lab4–7/6GiB, IDS4–7/1GiB; parentMemoryMin=Max9GiB/SwapMax0,
DockerMemorySwap=Memory. IRQ/workqueue movable tránh2–7. Performance/AC,
powersave/EPPbalance_performance/min400MHz/turbo giữ theo `host_policy.json`.
Kagglelocalslice dùng8–15/quota200%/NVMe16MiB/s mỗi chiều; không chờ cgroup rỗng.
Không coi cpuset là cách ly hoàn toàn LLC/DRAM/power hoặc bằng chứng mọi tải đều an toàn.

## Kiểm trước traffic

```bash
PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python
$PY -B -m pytest -q
$PY -B -m experiments.exp1.baseline.prepare_source
docker compose -f compose.yaml -f experiments/exp1/compose.common.yaml -f experiments/compose.locked.yaml -f experiments/exp1/baseline/compose.yaml config --quiet
```

Runner verify images/actualDockerresources/CPU-RAM-IRQ-partition/backgroundbudget/
16hostpolicy/CLI trước và sau workload; freeze source/config/kernel/boot/packages.
Không build image, chỉnh governor/C-state/NTP hay sửa frozen source khi job chạy.
Image IDs dùng chung ở `experiments/exp1/image_manifest.json`.

## Exp1: recipe tái lập sau khi campaign hiện tại đã hoàn tất

A theo IP nguồn: [scope/protocol](analysis/exp1-spe-a-isolation-20261113.md),
preflight4 rồi reviewraw, pilot8 riêng; giữ common/lockedprofile như baseline.
Không chạy lệnh này khi job đo khác đang hoạt động:

```bash
/home/odixe/Tools/miniconda3/envs/rcd/bin/python -B -m experiments.exp1_spe.a_isolation_campaign --phase preflight --out results/trial/exp1_spe/<fresh-A-root> --plan-only
/home/odixe/Tools/miniconda3/envs/rcd/bin/python -B -u -m experiments.exp1_spe.a_isolation_campaign --phase preflight --out results/trial/exp1_spe/<fresh-A-root>
/home/odixe/Tools/miniconda3/envs/rcd/bin/python -B -m scripts.audits.audit_exp1_spe_a_isolation --phase preflight --root results/trial/exp1_spe/<fresh-A-root>
```

Tools: OpenSSL TLS client/sourceport cốđịnh + OpenSSH authenticatedchannel,
Python ledger/endpointfixture/opaquerelay, CRIU, OVS, Snort, tcpdump; pytest
kiểm collector/EOF/barrier/endpointnegativecontrol và exactflow; auditor replay
SHA/guards/resourceallocation/application/network/KS. Không gọi SSHpilot là
H2/MQTTproof; không thay B1/120 hoặc tựmở full từ workflowexit0.

Baseline280/full280/ablation840 và baseline mã hóa120 đã audit xong; không chạy lại
các lệnh dưới chỉ để tiếp task cũ. Khi được yêu cầu campaign mới: giữ root mới,
kiểm profile và evidence tương thích.

Kernel đổi42→43 nên không continuation/import campaign đã xóa raw. Revalidate
runtime trên kernel hiện tại ở **root mới**; evidence42 chỉ tham khảo.
User2026-11-10:cap3,6GHz,CI95%mean/request/s±1%,p99±3%;báo thêm±1%thamchiếu. Không chạy
recipe lịch sử vào root cũ. [Protocol](../experiments/exp1/baseline_protocol.json),
[isolation](../experiments/exp1/runtime_partition_pilot_protocol.json).

Ví dụ validation14, chưa tự mở official:

```bash
$PY -B -m experiments.exp1.run --stage baseline_runtime_validation --out results/trial/exp1/<fresh-validation-root> --stop-on-operational-anomaly
```

Sau audit profile/isolation/validation, launcher có cleanup+audit280:

```bash
$PY -B -u -m experiments.exp1.baseline_campaign --official-only --official-out results/official/exp1/<fresh-campaign-root> --stop-on-operational-anomaly
```

Hoặc `--validation-out <fresh-trial-root>` thay `--official-only` để chạy14 rồi280;
chỉ dùng khi giai đoạn trước đã được kiểm đúng kernel/profile. Không importtrial.
Mục tiêu20block×14=280:6case×20primary,120matchedcontrols,40echo-ID.
Full chạy riêng sau pilot23/auditPASS, protocol frozen tại
`experiments/exp1/full_protocol.json`. Launcher validation14→audit raw/profile/
DAQ/PPS→freshfull280, không importtrial và không mở ablation trong phase này:

```bash
$PY -B -u -m experiments.exp1.full_campaign --validation-out results/trial/exp1/<fresh-full-validation-root> --official-out results/official/exp1/<fresh-full-root>
```

Dùng longjobs/inhibit/taskset như dưới; mọioperationalanomaly dừng,khôngretry.
Markerfull `EXP1_FRESH_FULL_280_COMPLETE` chỉ sauaudit280 vàcleanup. Stagecũ
`campaign` (gộp baseline/full/ablations) vẫn bị chặn. Chỉ thay scheduler/launcher;
method/workload/metric/profile giữ như baseline.

Guard chung98°C, admission≤80°C liên tục10s, wait≤900s. Phiên hiện tại dùng
`--stop-on-operational-anomaly`: dừng lần rejection đầu, quarantine cả matchedblock
ra trial, **không retry**. Missingartifact/profile/source/CLI drift dừng harness.
Redirect/detector/appfailures là outcomes; không chạy lại tới pass. Nhiệt/throttling
chỉ evidence vận hành, không nằm bảng/plot kết quả chính thức.

## Ablation sau full

Saufull280vàreportbaseline–full,launcher riêng;protocolfreeze ở
`experiments/exp1/ablation_protocol.json`. 20block×42=840fresh:
420ablation+140freshfullreference+280controls. Khônggộpfreshreferencevàofullcũ.

```bash
$PY -B -u -m experiments.exp1.ablation_campaign --out results/official/exp1/<fresh-ablation-root>
```

Chạy qua longjobs/inhibit/taskset8–15. Dừnganomalyđầutiên,khôngretry;
methodfailures giữoutcome;marker`EXP1_GROUPED_ABLATIONS_840_COMPLETE`
chỉsauaudit840vàcleanup3containers. PairedCIcùngrep/case/env/probe,
noL dùngreactivecontrol kểcảecho,full/noT*/noH sharedfullcontrol.

Ablationcontinuation sau reboot dùngrootmới,giữchỉprefixblockđủ:

```bash
$PY -B -u -m experiments.exp1.run --stage ablation_campaign --continue-from results/official/exp1/<parent-root> --out results/official/exp1/<new-root> --stop-on-operational-anomaly
```

Sauactualcompatibility/sourceauditmớilaunch. Khônggọilauncherfresh`ablation_campaign`
đểresumevìsẽchạytừ1. Commandtrêncầnwrappercleanup+verifierartifacts;receipt
markerresumechỉbáoartifactscomplete,notificationphảiauditcombinedraw/bootstrata.
Rootthật/verifierscript/logở[handover](operation/handover.md).

## Long jobs và dừng

PilotF sauB1, user2026-11-13 chọnF→D→A→P rồi chọnfull theo bằngchứng:
[reviewmetric](analysis/exp1-spe-full-review-20261113.md),
[protocol](../experiments/exp1_spe/pilot_f_protocol.json). Fresh24trial/N2cell,
B1/F+O×redirect/control×SSH/H2/MQTT. `--plan-only` không đổi stack/pháttraffic:

```bash
/home/odixe/Tools/miniconda3/envs/rcd/bin/python -B -m experiments.exp1_spe.pilot_f_campaign --out results/trial/exp1_spe/<fresh-pilot-root> --plan-only
/home/odixe/Tools/miniconda3/envs/rcd/bin/python -B -u -m experiments.exp1_spe.pilot_f_campaign --out results/trial/exp1_spe/<fresh-pilot-root>
```

Qua longjobs/inhibit/taskset8–15, marker`EXP1_SPE_F_PILOT_24_COMPLETE`.
Anomaly đầu dừng, raw tại chỗ; currentrep không admitted, khôngretry/importofficial.
Completion chỉ workflow, cần review outcome/raw trước điD; không mặc định F đạt.

SuiteD-H2 sauFauditPASS: [metric/collector](analysis/exp1-spe-application-suite-20261113.md),
[protocol](../experiments/exp1_spe/pilot_d_h2_protocol.json). Fresh12trial/N2cell,
B1/F/F+D×redirect/control, cùngclientđọc/hash. Không nhập vàoB1/120.

```bash
/home/odixe/Tools/miniconda3/envs/rcd/bin/python -B -m experiments.exp1_spe.pilot_d_h2_campaign --out results/trial/exp1_spe/<fresh-D-H2-root> --plan-only
/home/odixe/Tools/miniconda3/envs/rcd/bin/python -B -u -m experiments.exp1_spe.pilot_d_h2_campaign --out results/trial/exp1_spe/<fresh-D-H2-root>
```

Qua longjobs/inhibit/taskset8–15, marker`EXP1_SPE_D_H2_PILOT_12_COMPLETE`.
Control/Appfailuresgiữoutcome; emptyclientlogđượctínhkhicófile, attemptledger
quyếtđịnhcompleteness. SSH/MQTT chưa đo trongstageH2; khôngtựmởA/P trướcđó.

SSHreadsuite sauD-H2audit: [protocol](../experiments/exp1_spe/ssh_content_protocol.json),
[metric/collector](analysis/exp1-spe-ssh-suite-20261113.md). KhácSSHuploadbaseline;
preflight2/control+F+Dredirect, reviewxongmớiphasepilot12fresh,khôngimport.

```bash
/home/odixe/Tools/miniconda3/envs/rcd/bin/python -B -m experiments.exp1_spe.ssh_content_campaign --phase preflight --out results/trial/exp1_spe/<fresh-SSH-preflight-root> --plan-only
/home/odixe/Tools/miniconda3/envs/rcd/bin/python -B -u -m experiments.exp1_spe.ssh_content_campaign --phase preflight --out results/trial/exp1_spe/<fresh-SSH-preflight-root>
```

Qua longjobs/inhibit/taskset8–15;marker`EXP1_SPE_SSH_CONTENT_PREFLIGHT_COMPLETE`.
Pilotdùng`--phase pilot`ởfreshrootriêng,marker`EXP1_SPE_SSH_CONTENT_PILOT_COMPLETE`.
Khôngtựmởpilotkhipreflightmethod/harnessfail;giữraw/outcomes,khôngretryđếnpass.

MQTT receiver witness: [scope/metric](analysis/exp1-spe-mqtt-witness-20261113.md),
[protocol](../experiments/exp1_spe/mqtt_witness_protocol.json). Cùng client B1/F;
preflight2 review rồi mới pilot8, không F+D/honey-content claim.

```bash
/home/odixe/Tools/miniconda3/envs/rcd/bin/python -B -m experiments.exp1_spe.mqtt_witness_campaign --phase preflight --out results/trial/exp1_spe/<fresh-MQTT-witness-root> --plan-only
/home/odixe/Tools/miniconda3/envs/rcd/bin/python -B -u -m experiments.exp1_spe.mqtt_witness_campaign --phase preflight --out results/trial/exp1_spe/<fresh-MQTT-witness-root>
```

Qua longjobs/inhibit/taskset8–15; marker `EXP1_SPE_MQTT_WITNESS_PREFLIGHT_COMPLETE`.
Pilot riêng dùng `--phase pilot`, marker `EXP1_SPE_MQTT_WITNESS_PILOT_COMPLETE`.
TCP1883 như baseline; không gọi receiver witness là MQTT-over-TLS/durable storage.
Baseline Exp1 mã hóa, user2026-11-12 chốt20/cell=120fresh (3protocol×2arm).
ChẩnđoánH2 hoàn tất;giữB1/MSS/queue vàworkloadnguyên,khôngobserver.
KS chỉmôtả,khôngpassgate. Protocol `experiments/exp1_spe/baseline_protocol.json`:

```bash
$PY -B -u -m experiments.exp1_spe.baseline_campaign --out results/official/exp1_spe/<fresh-baseline-root>
```

Chạyqua longjobs/inhibit/taskset8–15 nhưmọicampaignmạng. Guard/harnessanomaly
đầutiên thìdừng/quarantinecảblock6ra`results/trial/exp1_spe/runtime_exclusions/`,
khôngretry;methodfailuresgiữtrongN. Rootđãmanifestkhôngresume. Marker
`EXP1_SPE_BASELINE_120_COMPLETE` chỉsauartifact120/analysis/cleanup;
completionnotificationphảikiểmrawđộclập. [Nguồn/cơchế/giớihạn](analysis/exp1-spe-baseline-diagnosis-20261112.md).

Continuation đã audit prefix102/block1–17: root mới, chỉ rep18–20. Không gọi fresh
launcher để nối. Worker `--start-rep` tránh sinh lại rep1–17; launcher kiểm hash raw,
source/profile/protocol/boot; chỉ cho phép hai source scheduler khác snapshot cũ.

```bash
$PY -B -u -m experiments.exp1_spe.baseline_campaign --continue-from results/official/exp1_spe/baseline_b1_kernel43_3600_20261112 --out results/official/exp1_spe/<new-continuation-root>
```

Sau reboot thêm `--allow-reboot`: chỉ cho đổi bootID/IRQnumber khi kernel/Python/
images/protocol/limits/source đo và profile còn giữ; phân bố IRQ affinity phải khớp.
Trong cùngboot vẫn so exact toàn profile. User đã chấp nhận giới hạn thiếu device
identity bootcũ. `measurement_end` kiểm trước analysis; `campaign_end` vẫn giữ.

Vẫn qua longjobs/inhibit/taskset. `combined_run_map.json` trỏ102 cũ +18 mới;
không sửa raw cũ. Marker `EXP1_SPE_BASELINE_RESUME18_COMBINED120_COMPLETE`.
Completion phải audit cả hai root; hash root mới không duyệt nội dung symlink.
CSV analyzer ở `combined/redirect/{rounds,aggregate}.csv`; report/metrics/KS/wire ở root mới.

Exp1 mã hóa smoke B1: [protocol/runner](../results/trial/exp1_spe/baseline_smoke_kernel43_3600_20261112/README.md).
6run=N1redirect+control/SSH,H2,MQTT,60s/H2stream16/duplex/MQTTcompat/requestcap100000.
`pipeline.py` trong root trial chỉ chạy một lần; không relaunch root đã cómanifest.
Reproduce phải tạo root mới cùng script trước khi launch. Source/config/metric giữ;
wrapper bổ sung admission/thermalabort/hostpolicy/resourcebudget/snapshot/audit/cleanup.
Chỉ có6run không đủ empiricalKS p; không tự mởofficial20/cell.

Dùng `codex-long-jobs`, `--delivery auto --viewer none`, `systemd-inhibit --what=sleep`
và `taskset -c 8-15`. Launcher skill cài hiện tại cần gọi bằng `bash`.
Successmarker `EXP1_FRESH_BASELINE_280_COMPLETE` chỉ sau receipt280 và cleanup.
Không modelpoll; completionqueue kích hoạt audit. Exit0/markerpause không bằng đủN.

```bash
bash /home/odixe/.codex/skills/codex-long-jobs/scripts/codex-long-jobs status --name <job>
bash /home/odixe/.codex/skills/codex-long-jobs/scripts/codex-long-jobs cancel --name <job>
docker inspect --format '{{.Name}} running={{.State.Running}}' rcd-controller rcd-ids rcd-lab
```

Nếu container còn chạy sau cancel: `docker stop rcd-controller rcd-ids rcd-lab`.
Không tự relaunch sau userpause hoặc anomaly. Lượt partial giữ bằng chứng, không
nhập vào balancedN. Khác kernel/profile/source phải root mới và kiểm compatibility.

## Tài liệu theo nhu cầu

- [Exp1 reconstruction](analysis/exp1-baseline-reconstruction-20261105.md), [metric](analysis/exp1-metrics-20261105.md), [module protocol](analysis/exp1-ablation-protocol-20261105.md).
- [Logging/timeout](analysis/exp1-timeout-diagnosis-20261106.md), [recovery](analysis/exp1-baseline-recovery-20261105.md), [findings](findings.md), [lessons](lessons-learned.md).
- [Exp1 mã hóa](../experiments/exp1_spe/README.md): baseline B1 audit120; full/ablation audit640 có giới hạn, xem report và bàn giao.
- [Reset raw kernel42](operation/baseline-reset-20261107/README.md), [reset trước đó](operation/baseline-reset-20261106/README.md).
- [Setup](setup.md), [restore backup](operation/backup-20261030-v2/RESTORE.md), [Kaggle ledger](operation/kaggle-runs.md).
