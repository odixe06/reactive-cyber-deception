# Baseline Exp1 plaintext — kết quả đủ280

**Audit PASS; không đồng nghĩa stealth/correctness PASS.**

20block×14:120primary+120matchedcontrols+40echo-ID (20baseline/20control).
Giữ252 lượt parent/block1–18;28 lượt mới/block19–20. Partial19 cũ gồm8lượt
finalized+1pending không nhập bảng này. Không nhập rawtrial/historical campaign.

## Timing và CPU baseline

Mỗi ô N=20;mean ± sampleSD. CPU% là phần trăm một logical CPU.
RTTp99 là p99 trong từng lượt rồi lấy mean ±SD qua20lượt.

| Case | Env | RTTmean (ms) | RTTp99 (ms) | CPUmean (%) | p99−control (ms) |
|---|---|---|---|---|---|
| one | nosat | 157.614 ± 0.296 | 160.424 ± 0.236 | 4.422 ± 0.179 | 2.350 ± 0.204 |
| one | sat | 155.105 ± 0.479 | 158.065 ± 1.891 | 98.519 ± 1.058 | 2.008 ± 2.768 |
| seq | nosat | 160.231 ± 1.240 | 290.807 ± 70.255 | 4.382 ± 0.269 | 132.838 ± 70.257 |
| seq | sat | 155.843 ± 1.510 | 202.306 ± 72.334 | 98.910 ± 0.773 | 46.196 ± 72.237 |
| two | nosat | 159.367 ± 0.678 | 163.076 ± 0.372 | 5.710 ± 0.441 | 3.099 ± 0.418 |
| two | sat | 155.957 ± 0.629 | 159.944 ± 2.320 | 99.273 ± 0.510 | 3.144 ± 2.452 |

## Chức năng và lỗi giữ nguyên

- Baseline gồmprimary+echo:route140/140,alertschedule140/140,RST0.
- Echo-ID:baseline5/20 đạt(25%);control20/20. Replycoverage thấpnhất0,984.
- Baseline:78ID backendthiếu,240requestnhậndư,60replyIDmismatch.
  Control:0/0/0;replycoverage1,0. Requestnhậndư là proxy log backend,
  không chứng minh tác dụng phụ nghiệp vụ đã thực thi nhiều lần.
- Không yêu cầu lỗi method biến mất để nhận mẫu;khôngretry/dropoutlier.

## Nguồn, giới hạn và artifact

- Hai boot;`campaign_aggregate.csv`/`campaign_rates.csv` cócombined vàby_boot
  (N18/N2 mỗi ô). Boot2N2 không đủ xácnhận thốngkê tínhbấtbiến qua reboot.
- User chấp nhận phân bố IRQaffinity tươngứng qua reboot;legacy khôngcó
  deviceidentity,khôngclaim IRQper-deviceequivalence. Within-boot snapshot exact.
- 57SHA mỗi rootverified;chỉscheduler run.py sửaopt-in,measurementengine giữ.
- Mọi280outcomecomplete/exit0;khôngguardexclusion;DAQknown/drop0,ICMPPPS đạt.
- `campaign_receipt.json`:inventory chính xác280run;`audit_campaign.py`:recompute.
- `campaign_run_metrics.csv`:mọimetric từnglượt,kèmroot/boot vàmatchedcontroldelta.
- `campaign_aggregate.csv`:mean/sampleSD/n_valid mọi metric;null không đổi0.
- `campaign_rates.csv`:success/known/unknown vàWilson95% theo ô/boot.
- Raw nằm ở2root;khôngcopy/di chuyển raw và khôngsửa partial cũ.

## Diễn giải correctness và giới hạn so paper

Primary120 có47backendIDthiếu,đềuởseq(35nosat/12sat);probeecho có31thiếu.
Tổng78 khôngphải78packetloss trênwire. Backendrequestnhậndư là proxy log,
khôngphải bộđếm TCP retransmission hoặc chứngminh businesssideeffect lặp.
Patternnhậndư:1/request/flow/handover phùhợpcơchếreplaylastrequest nhưng
chưa cótracecausalđểquymọilỗicho mộtnguyênnhân.

Primaryreplycốđịnh:coverage1 khôngchứngminh đúngrequest↔reply.
Echo15/20lượt cómismatch,60mismatch/5000requestplanned(1,2%);khôngdiễngiải
75%lượt fail thành75%request sai. Echo5/20làtiêuchítoànlượtnghiêmngặt.
RTT hiện đo thờigian send→recv,kểcảreplysaiID;nênkhôngđồngnhấtvớilatency
hoànthànhrequestđúng. Chưaxácđịnhbiaschiềunào/baonhiêuhoặcmọip99taildoID.
CPU/RAM vàtimingquantrắcvẫnlàsốđocủaphươngpháp,cầnđọc cùngcorrectness.

Paper§4.2đánhgiástealthbằngđịachỉ/size/loss/hop/latency;khôngnêuecho-IDtest.
Kếtquảrebuildkhôngđủkhẳngđịnhstealth/apptransparenttrọnvẹn;tuyvậychưaquy
đượclỗilênauthorimplementationhoặckếtluậnpapersai,vìbaselinecóadapter/
workloadquyước vàprobe bổsung. Muốnquynguồn cầntracehandover/backend/client.
