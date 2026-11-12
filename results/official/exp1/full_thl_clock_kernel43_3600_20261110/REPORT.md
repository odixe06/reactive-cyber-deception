# Exp1 plaintext — baseline so full T+Clock+H+L

**Validation14 và full280 audit PASS. Full cải thiện các vấn đề đã đo;
chưa tách đóng góp từng module.**

Full20/cell:120primary+120matchedcontrols+40echo-ID gồmcontrol,freshN280,1boot.
BaselinefrozenN280,2boot(N18/N2),khôngchạylại/nhậptrial. Mỗi lượt là1mẫu,
2attacker không nhânN. Mean ± sampleSD dưới đây tính qua20lượt.

## Correctness và dấu vết

| Tiêu chí | Baseline | Full |
|---|---:|---:|
| Route đúng,primary+echo | 140/140 | 140/140 |
| Alert đúng100/200,primary+echo | 140/140 | 140/140 |
| Echo-ID toàn lượt đạt | 5/20 | 20/20 |
| Reply echo saiID/5000planned | 60 | 0 |
| ID backend thiếu,primary+echo | 78 | 0 |
| Request backend nhận dư,primary+echo | 240 | 0 |
| Repeated server start seq,primary+echo | 810 | 0 |
| Đổi header fingerprint,primary+echo | 140/140 | 0/140 |
| RST tại attacker | 0 | 0 |

Echo controls20/20 đạt cảhai campaign. Wilson95% tỷ lệ echo đạt:
baseline11,19–46,87%;full83,89–100%. 20/20 không chứng minh lỗi hiếm bằng0.
Requestbackendnhậndư làproxy từlog,khôngchứngminh tácdụngphụ nghiệpvụ lặp.
Fingerprint chỉ cấu trúc header/options ởcửa sổ hiện hành;seqpre/postcuối
có thể bỏ sót phasehoney giữa hai lần chuyển,khôngclaim mọiOSfingerprintgiống.

## Timing và CPU

CPU% của một logicalCPU. Δp99=p99(method)−p99(ownmatchedcontrol),ms.

| Case/env | Baselinep99(ms) | Fullp99(ms) | MeanΔp99 baseline→full(ms) | CPUmean baseline→full(%) |
|---|---:|---:|---:|---:|
| one/nosat | 160.424 ± 0.236 | 157.605 ± 0.231 | 2.350 → 0.689 | 4.422 → 3.388 |
| one/sat | 158.065 ± 1.891 | 155.643 ± 0.271 | 2.008 → 0.587 | 98.519 → 2.852 |
| seq/nosat | 290.807 ± 70.255 | 157.799 ± 0.373 | 132.838 → 0.928 | 4.382 → 3.400 |
| seq/sat | 202.306 ± 72.334 | 155.925 ± 0.289 | 46.196 → 0.890 | 98.910 → 2.852 |
| two/nosat | 163.076 ± 0.372 | 159.038 ± 0.468 | 3.099 → 1.137 | 5.710 → 4.256 |
| two/sat | 159.944 ± 2.320 | 157.199 ± 0.315 | 3.144 → 1.181 | 99.273 → 3.610 |

Rawp99 vàchênhownmatchedcontrol giảm cả6case. Seq/nosat: chênhfull−baseline
củaΔp99=−131,910ms,Welch95%CI[−164,791;−99,028];seq/sat=−45,307ms,
CI[−79,115;−11,498]. CI mô tả thăm dò,không hiệu chỉnh nhiềuendpoint;
khôngtuyênbốconfirmatorysignificance hoặc tươngđương. BaselineRTT gồm cảreplysaiID,
khôngđồngnhất số này với thời gian hoàn tấtrequestđúng,khôngquy mọi tail choH.

CPU cótải≈99%→2,85–3,61%mộtcore. MeanmaxRSS từngcasefull≈50MiB,
baseline≈54,4–54,7MiB;khôngcoi CPU/RSScontroller là CPU/RAMtoànpipeline.
Khôngthấy hồi quymean ở6case vớiRTTp99/Δp99/CPU vàcorrectnessđãđo;
khôngsuy miễn hồi quy mọiworkload/failuremode.

## Timestamp và giới hạn

Full giữtimestamp;meanresidualmax từngcase≈1,01–1,67ms,maxquan sát140lượt
3,872ms. Baseline mấttimestamp sauhandover,clockresidual=N/A,khôngso như0ms.
Chưa códetectorattacker đo hiệuquảnhận diện;residualthấp khôngchứngminh
stealthtuyệtđối hoặc lợiíchriêngClock.

Hai campaign khác thờiđiểm/engine. Full cùngboot với2blockbaselinecuối,
18blockbaseline thuộcboottrước. Bảngby_boot giữ riêng;khôngcoi repgiốngnhau
làrandomizedpairbaseline/full. Ownmatchedcontrols hỗtrợdiễn giải nền nhưng
khôngloạimọiconfoundthờiđiểm/boot/engine. Khôngquytoànbộchênhlệchcho1module.
Ablation cầnfullreference cùngblock trước chốtmodulegiữ;T* gồmT+Clock,
khôngclaimnhânquảriêngClock từablationbỏT*.

## Audit và artifact

- Đã reaudit14validation+280official từraw:flowintegrity/59sourceSHA mỗiroot/
  CLI/config/images/resources/policy/IRQ/budget/DAQ/PPSkhớp.
- 280outcomecompleted/exit0,0operationalexclusion,0controllerexception;
  protectedcapture/IDSmissing0,DAQknown/drop0,maxhostclockstep0,205ms.
- Jobsucceeded18:31:03;containersdừng;khôngretry/filtermethodfailures.
- [Receipt](campaign_receipt.json),[completionaudit](completion_audit.json),
  [fullperrun](campaign_run_metrics.csv),[mean±SD/N/byboot](baseline_full_aggregate.csv),
  [Wilsonrates](baseline_full_rates.csv),[Welchcontrasts](baseline_full_contrasts.csv).
- [Baselinefrozen](../paper_baseline_kernel43_3600_resume_20261110/REPORT.md),
  [scriptreport](report_campaign.py),[PNG](baseline_full.png),[PDF](baseline_full.pdf).
