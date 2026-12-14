# Runbook hiện hành

Chạy từ repo root. Python: `/home/odixe/Tools/miniconda3/envs/rcd/bin/python`.
Trạng thái/root/job thật: [bàn giao](operation/handover.md).
Source và protocol ở [mục lục experiment](../experiments/README.md). Đường dẫn
output và cách tra lượt ở [cấu trúc kết quả](../results/README.md). Ràng buộc
từng campaign ở [quyết định](decisions.md).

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

## Exp1 plaintext

Baseline 280, full 280 và ablation 840 đã audit. Với campaign mới, tạo root
mới và kiểm profile trên kernel đang boot. [Protocol baseline](../experiments/exp1/baseline_protocol.json),
[protocol cô lập runtime](../experiments/exp1/runtime_partition_pilot_protocol.json).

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

## Exp2

Arm, N, tiêu chí, guard: `experiments/exp2/protocol.json`; mô tả arm: [experiments/exp2](../experiments/exp2/README.md).
Campaign đã hoàn thành 280 lượt. Dùng các lệnh dưới cho lần chạy mới có
phê duyệt. Thời gian tham chiếu khoảng 15 giờ khi lượt không bị loại.

**Điều kiện.** Giữ máy rảnh, cắm sạc, tránh suspend hoặc reboot trong từng root đo.
Sau reboot, nối qua root mới theo khối hoàn chỉnh khi đã xác minh prefix.
Official chỉ chạy khi user đồng ý.

**1. Khóa host** (bắt buộc sau reboot; chạy lại trong cùng boot cũng được: bước đã áp và đọc lại đúng thì bỏ qua, trạng thái khác thì
dừng để kiểm, không tự restore):

```bash
cd /home/odixe/project/reactive-cyber-deception
docker stop rcd-controller rcd-ids rcd-lab
sudo bash scripts/exp2_host_setup.sh        # phải in EXP2_HOST_READY
```

Smoke không khóa (bỏ `compose.locked.yaml`) tạo container ngoài `rcd.slice` → cũng chạy lại lệnh này trước phép đo.

**2. Kiểm trước khi chạy** (cả ba phải đúng):

```bash
PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python
$PY -m pytest tests/test_exp2_official.py tests/test_clone_wait_ack.py tests/test_exp2_selection.py -q
git status --short experiments/exp2 lab controller rcd ids scripts compose.yaml    # ghi nhận source đang dùng
$PY -c "import psutil; v=psutil.cpu_percent(interval=10, percpu=True); print(round(sum(x for i,x in enumerate(v) if i not in range(2,8))/(len(v)-6),1))"    # ≤ 10
```

Số cuối > 10: còn tải nền, tìm bằng `ps -eo pcpu,psr,args --sort=-pcpu | head`, dừng rồi đo lại.

**3. Chạy** (một root mới cho mỗi campaign; không sửa file source trong lúc chạy, runner dừng nếu SHA đổi):

```bash
$PY -B -u -m experiments.exp2.run --stage preflight --out "results/trial/exp2/preflight_$(date +%Y%m%d-%H%M%S)"
NAME=full_ablation_$(uname -r)_$(date +%Y%m%d-%H%M%S)
nohup $PY -B -u -m experiments.exp2.retry_cooldown --stage official --out results/official/exp2/$NAME \
    > results/official/exp2/$NAME.log 2>&1 &
echo $NAME
```

**Nối qua reboot khi user đã chọn giữ prefix.** Xác định khối đầu tiên còn thiếu
từ manifest và selection. Ví dụ sau khi audit khối 1–18:

```bash
$PY -B -u -m experiments.exp2.retry_cooldown --stage official --first-rep 19 \
    --out "results/official/exp2/${NAME}"
```

`continuation.json` ghi parent, boot/kernel, SHA và danh sách prefix đã audit.
Chọn nguyên khối đủ 14 lượt cùng boot/root, gồm hai controls. Giữ seed và N cuối 20.
Báo pooled và theo boot/kernel nếu có nhiều môi trường đo.
Khi chạy lại cùng root trong cùng boot, giữ nguyên `--first-rep`. Mỗi root giới hạn 5 attempt/khối;
không mở root mới để reset giới hạn khi chưa được user cho phép.

Guard official áp dụng từ [protocol Exp2](../experiments/exp2/protocol.json) và
[measurement limits](../experiments/measurement_limits.json). Mỗi lượt chờ
CPU package ≤80°C ổn định 10 giây và housekeeping ≤10% trong cửa sổ 10 giây.
Mỗi bước admission có timeout 900 giây. Workload dừng nếu CPU package >98°C.
Nếu tải housekeeping trung bình sau lượt >10%, loại cả attempt của khối.
Launcher `experiments.exp2.retry_cooldown` đợi 180 giây từ receipt loại rồi
kiểm lại guard nhiệt và tải trước attempt kế. Launcher official áp giới hạn 5 attempt/khối.
Chỉ chờ khi còn attempt. Manifest ghi guard và profile thực tế.

**4. Theo dõi** (đọc file, không chạy việc nặng):

```bash
tail -3 results/official/exp2/$NAME.log                     # EXP2_RUN i/280 arm/rN
grep -c EXP2_RUN results/official/exp2/$NAME.log
grep EXP2_BLOCK_EXCLUDED results/official/exp2/$NAME.log    # khối bị loại vì tải housekeeping
cat results/official/exp2/$NAME/housekeeping_wait.json      # guard đang chờ máy rảnh?
```

Xong khi log có `EXP2_COHORT_COMPLETE`; `runs.csv`, `aggregate.csv` nằm trong root.

**5. Khi campaign dừng** (dòng cuối log là `RuntimeError`):

| Thông báo | Nghĩa | Làm gì |
|---|---|---|
| `housekeeping CPUs stayed busy` | 900 s liền CPU housekeeping > 10 % | Dừng tải nền, chạy lại đúng lệnh bước 3 với cùng `NAME` |
| `CPU package did not cool` | Không về ≤ 80 °C trong 900 s | Như trên sau khi máy nguội |
| `Operational anomaly` | Guard nhiệt 98 °C, lỗi startup hoặc thiếu `meta.json`; cả khối đã chuyển sang `results/trial/exp2/runtime_exclusions/$NAME/` | Audit `exclusion.json` + run trong đó, rồi chạy lại cùng lệnh |
| `attempt limit reached` | Một khối đã chạm giới hạn attempt ghi trong manifest | Dừng hẳn, báo agent/user quyết |
| `Incomplete run already exists` | Run bị ngắt tay, không có `study.json` | Audit, chuyển cả khối lặp đó sang `runtime_exclusions` bằng tay, rồi chạy lại |
| `Cohort source/profile/boot/plan changed` | Đã reboot hoặc đổi source/profile | Root mới (`NAME` khác); root cũ giữ nguyên, báo agent để nối N |
| `Frozen source changed` | File source bị sửa lúc đang chạy | Khôi phục file, audit, root mới nếu nội dung đã khác |

Chạy lại cùng lệnh trong cùng boot: run đã có `study.json` được giữ (`EXP2_PRESERVED`), chỉ chạy phần còn thiếu. Khối bị loại vì tải
housekeeping tự chạy lại sau cooldown và khi guard thấy máy rảnh. Không retry-to-pass: thất bại của phương pháp là kết quả,
ở lại trong N.

**6. Sau campaign.** Báo agent audit raw (guard, log controller rỗng, `housekeeping_load.json`, số khối bị loại), ghi bảng vào
[results](results.md) và root vào `results/official/README.md`. Evidence được
version hóa theo [cấu trúc results](../results/README.md). Tra PCAP trong [chỉ mục khôi phục](operation/orico-pcap-move-20261212.md).

## Exp3 — công bố canonical từ output đã audit

[Source và protocol](../experiments/exp3/README.md).
Hai publisher dùng raw và điểm có sẵn. Báo cáo hiện hành ở
[canonical full](../results/official/exp3/canonical_full_20261118/REPORT.md) và
[canonical ablation](../results/official/exp3/canonical_ablation_20261118/REPORT.md).

```bash
PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python
$PY -B -m experiments.exp3.canonical_publish
$PY -B -m experiments.exp3.ablation_publish
```

Marker hoàn tất là `CANONICAL_FULL_OFFICIAL_COMPLETE` và
`CANONICAL_ABLATION_AUDIT_PUBLICATION_COMPLETE`. Xác minh 1.000 ID/ô và
SHA trong `publication.json`. Source generations/metrics dạng hardlink
và provenance ở `selection.json`. P5 thuộc trial theo quyết định ngày 18/11.
Nếu cần bổ sung artifact hợp lệ, kiểm source và ghi [Kaggle ledger](operation/kaggle-runs.md)
khi có kernel mới.

## Exp4 — baseline PC

Giữ khóa host Exp2, cắm nguồn AC, stack đo khác đã dừng. Nếu reboot và khóa
chưa áp dụng, dùng `sudo bash scripts/exp2_host_setup.sh` từ repo root.
Guard check cgroup lúc container chạy, boot/kernel, pin image, nguồn và tải
trước/sau. Chạy tuần tự hai nhóm trên một cấu hình.

```bash
PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python
$PY -B -u -m experiments.exp4.run --pilot-quota-us 1300 --out results/trial/exp4/<fresh-pilot-root>
$PY -B -u -m experiments.exp4.run --pilot-root results/trial/exp4/<fresh-pilot-root> --out results/official/exp4/<fresh-baseline-root>
$PY -B -m experiments.exp4.report --root results/official/exp4/<fresh-baseline-root>
```

Pilot xong khi có `selection.json` và `EXP4_PILOT_COMPLETE`. Campaign xong
khi đủ 20 lượt/điều kiện, có `audit.json`, `aggregate.csv` và
`EXP4_BASELINE_COMPLETE`. Cùng boot và manifest có thể chạy lại lệnh campaign
với đúng `--out` cũ. Runner kiểm SHA lượt đã nhận trước khi tiếp tục.
Đường dẫn cùng các giới hạn phần cứng ở
[Exp4](../experiments/exp4/README.md).

### Exp4 Full một lượt

Dùng cùng profile PC, image và Snort Listing 1. Chạy controller Exp1 Full
với bảo toàn transport và đồng hồ TCP, bàn giao toàn vẹn và cache ICMP.
Quota 1.300/10.000 µs, trần RAM Ryu 4 GiB, 120 request TCP và 40 ICMP request/s.

```bash
PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python
OUT=results/trial/exp4/full_pc_q013_$(date +%Y%m%d_%H%M%S)
"$PY" -B -u -m experiments.exp4.run --full-once --out "$OUT"
```

Một lượt dùng một thư mục trial mới. Kiểm `EXP4_FULL_TRIAL_COMPLETE`,
`manifest.json` và `one_sat_r1/admitted.json` để đọc kết quả, cổng bàn giao,
số reply, RTT và CPU. Guard dừng khi điều kiện đo lệch. Lượt này có N=1.
Đối chiếu kernel trong manifest của lượt Full và baseline trước khi so kết quả.

### Exp4 Full đủ hai tải

`--full-campaign` chạy 20 cặp. Cặp lẻ chạy 0 rồi 40 ICMP request/s, cặp chẵn
đảo thứ tự như baseline. Kết quả lưu dưới `results/trial/exp4/`.

```bash
PY=/home/odixe/Tools/miniconda3/envs/rcd/bin/python
OUT=results/trial/exp4/full_pc_q013_matched_$(date +%Y%m%d_%H%M%S)
"$PY" -B -u -m experiments.exp4.run --full-campaign --out "$OUT"
```

Kiểm `audit.json` đủ 20 lượt mỗi tải, `aggregate.csv` và marker
`EXP4_FULL_CAMPAIGN_COMPLETE`. Có thể tiếp tục cùng `--out` khi boot, source,
images và profile còn khớp manifest. Runner kiểm SHA của các lượt đã nhận.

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

## Exp1 mã hóa

[Exp1 SPE](../experiments/exp1_spe/README.md) dẫn tới B1/120, full và ablation/640
cùng protocol và các pilot lịch sử. Dùng root mới cho campaign mới.

```bash
SPE_BASELINE="results/official/exp1_spe/baseline_$(date +%Y%m%d-%H%M%S)"
$PY -B -u -m experiments.exp1_spe.baseline_campaign --out "$SPE_BASELINE"
SPE_FULL="results/official/exp1_spe/full_ablation_$(date +%Y%m%d-%H%M%S)"
$PY -B -u -m experiments.exp1_spe.full_campaign --phase campaign --out "$SPE_FULL"
```

B1 dừng ở guard hoặc lỗi harness đầu tiên và giữ bằng chứng khối chưa đủ.
`EXP1_SPE_BASELINE_120_COMPLETE` xác nhận artifact và cleanup. Full/ablation
dùng `completion_audit.json` và audit độc lập. Thất bại phương pháp ở lại
trong N. Kiểm `--help` trước khi nối từ prefix đã audit sang root mới.

## Long jobs và dừng

Dùng `codex-long-jobs` với `--delivery auto --viewer none`,
`systemd-inhibit --what=sleep` và `taskset -c 8-15`. Đối chiếu marker
hoàn tất, số lượt và audit artifacts sau notification.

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
