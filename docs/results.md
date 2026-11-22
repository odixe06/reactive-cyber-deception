# Kết quả — campaign mới

## Exp2 official — 280 lượt hoàn tất audit, N=20/arm

20 khối × 14 lượt, gồm 12 arm và hai đối chứng ghép cùng khối, boot và root.
252 lượt kernel 43 và 28 lượt kernel 44. Kiểm 9.360 SHA prefix, 1.040 SHA
raw mới, 54 SHA source và tính lại đủ 280 metric. [Report](../results/official/exp2/full_ablation_combined280_20261122/REPORT.md),
[audit](../results/official/exp2/full_ablation_combined280_20261122/audit.json).

Full `prepare_70` có pause **3,16 ± 1,09 ms**, baseline **4422,58 ± 23,71 ms**.
Full đạt 20/20 redirect, không mất phản hồi, không RST, không server retrans
và xử lý đúng một lần. Tại workload này, PREPARE giảm thời gian chờ sau alert.
Bảng theo boot/kernel ghi N=18 và N=2 mỗi arm. [Aggregate](../results/official/exp2/full_ablation_combined280_20261122/aggregate.csv),
[theo kernel](../results/official/exp2/full_ablation_combined280_20261122/by_kernel.csv).

Tổng 102 lượt loại vận hành và 12 lượt khối gián đoạn ngoài N. Khối 20
loại 5 lượt ở attempt đầu vì tải 14,10%, rồi hoàn thành attempt 2 sau
cooldown. Thất bại phương pháp giữ trong N. [Receipt](../results/trial/exp2/runtime_exclusions/full_ablation_resume28_kernel44_3600_20261122/block20_attempt01/exclusion.json).

## Exp3 — official full mới không format (2026-11-18)

**4LOO đãhoàn tất/auditPASS:** sentence-style/typedvalidation/entityregistry/PHONEcanonicalization,4model×2×1000;56metriccells(full/baseline/Faker+4LOO)100%coverage,112fileviewsSHA. [Ablationreport](../results/official/exp3/canonical_ablation_20261118/REPORT.md),[paired32row](../results/official/exp3/canonical_ablation_20261118/paired_ablation.csv). KhôngLLMcallmới;full/hybridbyteexact8000. Full8ô0PHONE/EMAILcollision/inconsistency/invalid. Bỏregistry:tới172PHONE/248EMAILcollisiongroups+5EMAILinconsistententities/run. BỏPHONEnorm:tới61PHONEcollisiongroups/run. Bỏtyped:tới1PHONE/4EMAILinvalidfields/run;macrođổi nhỏ/cóhồiquy. Sentence-styledeltaCC+0.040812–0.222187,SS_doc0;khôngsuytăngattackercredibilitytừmetricđơnthuần. Giữmọizero/negativeeffects,2run/modelkhôngpseudoreplication.

User chọnfull=hybrid+typed validation+canonicalentityrepair,FormatP5→trial; quyết định sauxemquality/outcomes,khôngfreshvalidation. [Reporthiệnhành](../results/official/exp3/canonical_full_20261118/REPORT.md),42ô×1000observations:4model×5nhánh×2run+Faker2ô(Nđộclập1). Mỗimodel/nhánh2generationruns; mean±sampleSDgiữa2runmeans,khôngdocreplicate.

Full mới:

| Model | FC | CC BERT | SS_doc |
|---|---:|---:|---:|
| Llama-3-8B | 0.987654 ± 0.000187 | 0.950786 ± 0.000415 | 0.925361 ± 0.000046 |
| gpt-oss-20B | 0.988915 ± 0.000041 | 0.950682 ± 0.000847 | 0.922539 ± 0.000109 |
| Qwen3-8B | 0.988381 ± 0.000131 | 0.946512 ± 0.000339 | 0.926761 ± 0.000017 |
| Gemini-flash-lite | 0.990382 ± 0.000266 | 0.943121 ± 0.000690 | 0.926876 ± 0.000056 |

Full cả8ô0PHONE/EMAILcollision/0inconsistency/0invalidfield;0placeholder/literaloverlap. Gemini newfull cả3metriccao hơnbaseline;baseline run1/run2 placeholder16/11doc,literaloverlap2/1doc. Chưa cóauditentitytươngđươngchobaselinefaithfulviếtlạitựdo,khôngsuybaselinekhôngcollision. MộtRemoteProtocolErrorlịchsửbaseline cóoutputsuccessreplacement;coverage1000/run.
Canonical từnggọiwithout_format, nay làfull; khôngcòngọiablation. Hybrid/typed/entity_surface làcumulative;4moduleLOOđãbổsungriêng,JSONscaffoldchưaablate. QwenSSgiảmso baseline:giữoutcome.
Gemini2000rawexactID/params/prompt/sourcePASS,16schemasaiqua frozenrepair;Kaggleoutlookcheck/rcd-exp3-gemini-official-20261118v1chấm14ô×1000cùngruntime,T4×2,BERTuncased/MiniLM,644giây,20filepull0missing;metricfinite/summarymeanPASS. 3modelcũreuse,crosssessionlimitgiữrõ.
FormatP5regressiontrong [trial](../results/trial/exp3/format_p5_demoted_20261118/relocation.json),điểmcũ/SHA/audittiếptụcgiữ;khôngxoábằngchứng. Oldreportreused/GeminiP5đãmarkSUPERSEDED,khôngofficialhiệnhành.

## Full/ablation Exp1 mã hóa — 640 lượt, audit PASS có giới hạn (2026-11-15)

640 lượt/320 cặp, block1–20: primary20/cell, suite5/cell; full/noO/noD/noA.
Chọn168+208+264 lượt từ ba root, loại nguyên block4/root1 và block10/root2 dở.
Source155 khớp; không thiếu640 bộ meta/PCAP/events. Audit raw/numeric/KS PASS:18600fileSHA mới,9624SHAgốcroot3khớp; root1/2 thiếuSHAgốccuối do ngắt, chỉkiểm hiệntrạng.

| Full workload | N cặp | Functional | Budget candidate |
|---|---:|---:|---:|
| SSH-in-TLS primary |20|20/20|20/20|
| H2 primary |20|20/20|19/20|
| MQTT primary |20|20/20|20/20|
| H2 content |5|5/5|5/5|
| SSH content |5|5/5|0/5|
| MQTT witness |5|5/5|5/5|
| A isolation |5|5/5|Không gate performance; control expected4/5|

H2/full fail throughput ởblock10; SSHcontent/full mọi lượt fail |ΔRTT|≤3ms,
block3 còn fail throughput. Không kết luận stealth cho mọi workload.
H2/noO chỉ2/20 candidate; paired full−noO: Δgap−66,022ms CI95[−96,831;−35,213],
|ΔRTT|−11,668ms CI95[−18,429;−4,908]. Chưa suy O cải thiện mọi giao thức.
D content đúng; noD giữreal nhưpositivecontrol; A giữlegit trênvictim, noA divertlegit.
[Chi tiết mean/CI/paired](../results/official/exp1_spe/full_ablation_resume10_kernel43_3600_20261114/analysis/REPORT.md).
KS combined12cell hoàn tất riêng vìanalyzer nhiều root bỏKS: fullmedianD SSH0,138/H20,027/MQTT0,048; detection0/20mỗiô, Wilson95[0;0,161]. Chỉmôtả, khônggate; khôngchứngminh bấtkhảpháthiện.
B1/full khác campaign, chỉ so mô tả; không paired.
[Báo cáo đầy đủ/giới hạn integrity/IRQ/controlfailures](../results/official/exp1_spe/full_ablation_resume10_kernel43_3600_20261114/AUDITED_REPORT.md).

Policygiữđúng nhưngruntimecónhiễu: packagecounter tăng40/640run,hostswapout tăng34/640run trongmonitor; chưachứngminh tácđộngmetric. [Ràhardware](findings.md).

## Baseline B1 mã hóa — hoàn tất audit 2026-11-13

**120 lượt/N20 mỗi ô, 60 B1 +60 matched controls.** Giữ102/block1–17,
thay18/block18–20;18 continuation cũ trial tại chỗ,2 H2block18 cũ ngoàiN.
Job succeeded01:50:03/exit0/marker;2242 raw checks PASS,3100 raw SHA và73 source
reverified sau completion. Replay60metricpairs/60wirepairs/KS3 khớp;24 metric
summary/15outcomeCI kiểm lại. 240 policyreadback trước/sau120lượt/campaignstart/measurementend/
campaignend đúng;3containers dừng/noOOM. Không lọc/retry method/performance/KS failures.

| Giao thức | N cặp | ΔRTT ms mean ± sampleSD [CI95%] | ΔTh % mean ± sampleSD [CI95%] | Qua đồng thời5 budget /20 |
|---|---:|---|---|---:|
| SSH-in-TLS | 20 | +0,7201 ±0,4305 [0,5186;0,9215] | +0,0148 ±0,0833 [−0,0242;0,0537] | 20/20 |
| H2 TLS | 20 | −36,6001 ±15,9947 [−44,0858;−29,1144] | −47,3296 ±15,5386 [−54,6019;−40,0574] | 0/20 |
| MQTT QoS0 | 20 | −0,0993 ±0,4041 [−0,2884;0,0898] | +0,0013 ±0,0203 [−0,0082;0,0108] | 20/20 |

Migration/session60/60, khôngRST. Đây là session sống theoPCAP, chưa chứng minh
nội dung ứng dụng. SSHclient124 do timeout60s chủ động; không loại.
H2 throughput19/20 lệch>2%,RTT1/20 tăng>3ms; baseline hoàn tất đo/audit,
**không đạt yêu cầu hiệu năng/tàng hình H2**. Không diễn giải RTTgiảm nhưcải thiện
khi throughputgiảm mạnh. Budget5:ΔRTT≤3ms,|ΔTh|≤2%,legacyexactseqretrans<0,2%,
khôngRST,sessiontiếp tục. Không bao gồmKS.

KSdescriptive:medianD SSH0,153/H20,165/MQTT0,060;
detection@0,10=3/20,15/20,1/20;Wilson95%[0,0524;0,3604]/[0,5313;0,8881]/
[0,0089;0,2361]. Sharedcontrols nên không giả định lượt độc lập tuyệt đối.
Corrected byteoverlap tạiattacker tapmean SSH0,0051%/H20,0029%/MQTT0%;
không suy0upstreamretrans, khác estimatorlegacy.

B1CRIU tái dựng, không sourceTLSbenchmarktácgiả;MQTT không mặc nhiênmãhóa.
Hai boot17+3pairedblocks,bybootgiữ;N3bootmới nhỏ. Endpointpolicy không loại trừ
transient giữa readback; IRQdeviceidentitybootcũ thiếu, distributionđượcuserchấpnhận.
KS/CI không được dùng chọn mẫu hoặc ép khớp bài.
[Report/CI/giới hạn](../results/official/exp1_spe/baseline_b1_replace18_kernel43_3600_20261113/AUDITED_REPORT.md),
[verification](../results/official/exp1_spe/baseline_b1_replace18_kernel43_3600_20261113/final_verification.json),
[raw/source/lineage](../results/official/exp1_spe/baseline_b1_replace18_kernel43_3600_20261113/README.md).

## Ablation Exp1 plaintext — hoàn tất 2026-11-12

**840 lượt/20 matched blocks, N20/cell raw re-audit PASS** qua6root:
168+210+84+126+84+168. 420 ablation +140 fresh full reference +280 controls.
60 snapshot/root verified;59 measurement source chung khớp, scheduler root1 chỉ khác
allowlist continuation đã kiểm exact. CLI/config/images/allocation/resources/policy/
budget/DAQ/PPS/invocation/integrity/metric lưu khớp;840 outcomes exit0;
PCAP/IDS missing ID0,DAQ drop0. 105 raw partial trial ngoài N giữ nguyên.
Boot N4/N7/N5/N4, segment N4/N5/N2/N3/N2/N4; paired cùng rep/case/env/probe.

| Nhánh | Header đổi /140 | Backend nhận dư | Echo-ID /20 | CPU có tải %mộtcore |
|---|---:|---:|---:|---:|
| Full T*+H+L | 0 | 0 | 20 | 2,66–3,31 |
| Bỏ T* | 140 | 0 | 20 | 2,59–3,23 |
| Bỏ H | 0 | 240 | 20 | 2,53–3,27 |
| Bỏ L | 0 | 0 | 20 | 61,95–62,59 |

Mọi nhánh route/alert140/140, backend missing/reply-ID mismatch/RST0.
Giữ T* giảm dấu vết metadata, H loại replay dư, L giảm CPU/≈4000 PacketIn/s.
**Tradeoff L:** full p99 cao hơn noL3,60–4,19ms dưới tải;
own-control-adjusted cao hơn0,15–0,52ms (CI exploratory khác0 ởone/seq).
Không kết luận L cải thiện latency/deception; T* không cô lập Clock riêng.
Duplicate là proxy log nhận, không chứng minh side effect nghiệp vụ.

[Report mean±SD/N/pairedCI/Wilson/bootstrata](../results/official/exp1/ablation_tstar_h_l_resume168_20261112/REPORT.md),
[raw audit](../results/official/exp1/ablation_tstar_h_l_resume168_20261112/completion_audit.json),
[PNG](../results/official/exp1/ablation_tstar_h_l_resume168_20261112/ablation.png),[receipt](../results/official/exp1/ablation_tstar_h_l_resume168_20261112/campaign_receipt.json).
Fresh full reference không nhập full280 cũ; baseline mã hóa ở mục trên.
Job xong/stack dừng; [trạng thái](operation/handover.md).

## Full Exp1 plaintext so baseline — 2026-11-10

Full280 vàvalidation14 reauditraw/59SHA/profile/CLI/DAQ/PPS PASS,0exclusion.
20/cell:route/alert140/140,RST0;echo-ID20/20 so baseline5/20;replyIDmismatch
0so60,backendmissing0so78,requestnhậndư0so240,fingerprintchanged0/140so140/140.
Seq/nosatp99=157,799±0,373ms so290,807±70,255;seq/sat155,925±0,289so202,306±72,334.
CPUcótải2,85–3,61%so≈99%mộtcore. Δp99 vớiownmatchedcontrol giảm cả6case.
Đây làsohaicampaign khác thờiđiểm/engine/boot,khôngquynhânquảcho1module;
ClockbaselineN/A do mấtTS,khôngso như0. Đónggópnhóm đãkiểm bằngablation ởtrên.
[Report/CI/Wilson/byboot/raw](../results/official/exp1/full_thl_clock_kernel43_3600_20261110/REPORT.md),
[PNG](../results/official/exp1/full_thl_clock_kernel43_3600_20261110/baseline_full.png).

## Baseline Exp1 plaintext

**Baseline Exp1 plaintext hoàn tất280 sau audit — 2026-11-10.**
20lượt/cell:120primary+120matchedcontrols+40echo-ID;252parent/boot1+28new/boot2.
[Báo cáo mean±SD/N,giới hạn và raw](../results/official/exp1/paper_baseline_kernel43_3600_resume_20261110/REPORT.md).

- Raw280/57SHA mỗi root/CLI/images/resources/hostpolicy/IRQwithinboot/budget
  khớp;0operationalexclusion,DAQknown/drop0,ICMPPPSđạt. Mọioutcomeexit0.
- Baseline gồmprimary+echo:route140/140,alert140/140,RST0. Echo-ID5/20
  (25%,control20/20);78backendIDthiếu,240requestnhậndư,60replyIDmismatch.
- RTTp99seq/nosat290,807±70,255ms;seq/sat202,306±72,334ms. Khônggiấu tail/lỗimethod.
- IRQdistributioncrossboot đượcuserchấpnhận;legacydeviceidentitykhôngbiết.
  Báo combinedvàby_bootN18/N2;mỗi lượt là đơnvịphântích,khônggộpflowthànhN.
- Partial19cũ8finalized+1pendingkhôngvàoN280;khôngimporttrial/historicalcampaign.

Tiến độ/job vàviệctiếp ở [bàn giao](operation/handover.md).

## Exp4 — baseline PC

**Hoàn tất 20 cặp trên PC, audit PASS ngày 2026-11-22.** Kiểm 360 SHA raw,
34 SHA source và guard trước/sau. Giữ cả 40 lượt. Ryu dùng 0,13 core Intel
và trần 4 GiB. Tải bão hòa chốt 40 ICMP request/s.

| Phép đo | Normal | Saturated |
|---|---:|---:|
| RTT trung bình theo lượt, ms | 212,93 ± 9,58 (N=20) | 2.748,00 ± 3.505,94 (N=9) |
| Đỉnh RSS Ryu, MiB | 54,80 ± 0,00 | 54,83 ± 0,10 |
| CPU cgroup, % quota | 43,01 ± 3,88 | 89,03 ± 9,02 |
| Đủ 120 phản hồi | 20/20 | 6/20 |
| Cảnh báo khớp yêu cầu số 100 | 20/20 | 2/20 |
| Chuyển tuyến | 20/20 | 6/20 |

RTT saturated có số đo ở 9/20 lượt. Chức năng suy giảm ở mức tải đã khóa.
Tương đương Pi 4 và phạm vi CPU/RAM trong bài chưa được xác nhận.
[Báo cáo](../results/official/exp4/baseline_pc_q013_kernel44_20261122/REPORT.md),
[audit](../results/official/exp4/baseline_pc_q013_kernel44_20261122/report_audit.json),
[fidelity audit](fidelity-audit.md#exp4--raspberry-pi-4-45-fig-78).

## Baseline trước reset

| Cohort | Trạng thái | Dùng cho N mới |
|---|---|---|
| `paper_baseline_3600_20261107` / kernel42 | Rawđãxóa theo user;193finalized,182balanced,1pending; giữprovenance+metricsreference | Không |
| `paper_baseline_fixed_20261106` | Giữraw30finalized/28balanced,1pending; profile cũ, chỉtrial | Không |
| Hai baseline reset20261106 | Rawđãxóa; giữreceipt | Không |

[Resetkernel42](operation/baseline-reset-20261107/README.md),
[resettrước](operation/baseline-reset-20261106/README.md),
[registry](../results/classification.json). Thư mục mang tênofficialkhôngtựchứngminh
cohortđượcdùng; registry quyết định phân loại.

## Bằng chứng chọn thiết kế

- [Screening8/cell](analysis/exp1-module-selection-20261105.md) làtrial; fullđãchốt
  T*+H+L, T*=T+Clock;3ablation bỏT*/H/L. NoH/noL+Clock đãpilot23/auditPASS;fullfresh280 vàablation840 đãhoàntất,chi tiết ởtrên.
- [Isolationkernel42](../results/trial/exp1/isolation_pilot_20261107/scheduler_budget_cap3600_restart_20261107/README.md):24run/12pairs,
  6CI95% trong±1%,worst0,559%. Runtimevalidation14 đủartifact; không thayvalidation43.
- WARNING30làsettingruntimechung,khôngđónggópmethod. Tấtcảmethodfailures trong
  lượt admitted giữoutcome; missingredirect khôngđượccoi stealthsuccess.

Dữ liệu trước campaign mới và experimentkhác giữtrial; [results-trial](results-trial.md).
Côngthức/đơnvị/gộp ở [metrics](analysis/exp1-metrics-20261105.md).
