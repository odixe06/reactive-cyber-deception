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

## Exp1: trial trước fresh official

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
Fullcampaign vẫn chặn tới validation/protocolfreeze; noH/noL+Clock còn cần pilot.

Guard chung98°C, admission≤80°C liên tục10s, wait≤900s. Phiên hiện tại dùng
`--stop-on-operational-anomaly`: dừng lần rejection đầu, quarantine cả matchedblock
ra trial, **không retry**. Missingartifact/profile/source/CLI drift dừng harness.
Redirect/detector/appfailures là outcomes; không chạy lại tới pass. Nhiệt/throttling
chỉ evidence vận hành, không nằm bảng/plot kết quả chính thức.

## Long jobs và dừng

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
- [Exp1 mã hóa](../experiments/exp1_spe/README.md): B1 và các pilot F/D/A/P; chưa official.
- [Reset raw kernel42](operation/baseline-reset-20261107/README.md), [reset trước đó](operation/baseline-reset-20261106/README.md).
- [Setup](setup.md), [restore backup](operation/backup-20261030-v2/RESTORE.md), [Kaggle ledger](operation/kaggle-runs.md).
