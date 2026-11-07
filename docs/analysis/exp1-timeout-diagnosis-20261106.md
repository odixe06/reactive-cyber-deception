# Exp1 — audit timeout/configuration, 2026-11-06

`rcd-exp1-baseline-diagnosis-20261105` completed00:35:58UTC+7, khôngtimeout.
Đã audit3run,46snapshotSHA,allocation/images/config/engine3/3, recompute raw3/3.
Khôngcontrollerexception; DAQknown3/3/drop0,0protectedIDthiếuởcapture/IDS;
maxclockstep0.0132ms, satgeneratorreports30/run, achieved≥99.9999898%nominal.
Tất cả làtrialN1/cell, không nhậpNofficial.

| Case, engine | Reply đúng | Workload elapsed | Request100 sau request1 | Alert | CPUcontroller mean | RTTp99 |
|---|---:|---:|---:|---|---:|---:|
| one/nosat, baseline | 250/250 | 39.21s | 15.26s | 100,200;1redirectđúng | 3.99% | 161.49ms |
| one/sat, no-redirectcontrol | 250/250 | 875.24s | 58.39s | chỉ100 | 99.97% | 6851.43ms |
| two/sat, no-redirectcontrol | 250/250mỗiattacker | 1144.70s | 425.87/425.73s | khôngalert | 99.98% | 6743.77ms |

Elapsed từrequestđầu đếnreplycuối, khôngcộngsetup/cleanup. Two là1run, không
tăngNthành2. Controlkhôngredirecttheothiếtkế, khôngđượcdùngroute[]đúng để
claimstealth. Mọiflow/backendđủrequest; giữkếtquảalertthiếu.

[Verification](../../results/trial/exp1/baseline_timeout_diagnosis_20261105/review/verification.json),
[runmetrics](../../results/trial/exp1/baseline_timeout_diagnosis_20261105/review/run_metrics.csv),
[summary](../../results/trial/exp1/baseline_timeout_diagnosis_20261105/review/summary.csv),
[manifest](../../results/trial/exp1/baseline_timeout_diagnosis_20261105/manifest.json).

## Kết luận được phép

- AuthorTCPcore redirectđượckhikhôngtải. Chậm/thiếualertxuấthiệnngayởcontrol
  khôngredirect, nên chưa thểquycho thuậttoánchuyểngiao của bàibáo.
- ChưapháthiệnnhầmCPU/RAM/images/rule/pacing/payload/sourceadapter. Actualload
  đủ2000PPS; thiếualertkhôngphảivìharnesskhônggửiđủtraffic. Clockổnđịnh,
  khôngcóbằngchứnglặplạibướcnhảyWSL.
- Cảone/two đều rấtchậm, khôngchỉtopologyone. ChênhN1giữacácbatchcũ/mới
  chưađượccôlập; khôngnhậnmộtlượtchạylạiđủ250làđãsửanguyênnhân.
- Calibration150request trướcđâychưađảmbảokếtquả250requestổnđịnhvềthờigian.
  Khônghạload/quotahoặcđổiruleđểcứuoutcome. Cầnphânbiệtchiphíruntime/logging
  vớinănglựcphụcvụ2000PPSduytrì trướcquyếtđịnhcấuhìnhofficial.

## Ba giả thuyết và phép thử tiếp

1. **INFOloggingtừnggói.** MãgốclogINFOởPacketIn/PacketOut; mỗi saturated
   controlvừarồighi~654/864MBstdout. GiảmsốlogcóthểgiảmchiphíCPU/I/O;
   chỉlàgiảthuyết, kíchthướclogkhôngtựchứngminhnguyênnhân.
2. **CPU/nhiệt/trạngtháiruntime.** HostAConline, governorpowersavekhôngđổi;
   counterthermalcógiátrịlớnnhưngchưacódeltađểquycholượtvừarồi. Đọctrước/
   saulượttới,khôngchỉnhgovernor/C-state/quạt. Endpointfrequency/tempkhông
   thaythếtrajectoryliêntụchoặcbằngchứngcausality.
3. **Loadduytrìvượtnănglực.** NếubỏINFOoutputvẫnbacklog/thiếualerttrongkhi
   config/actualrateđúng, saturationbảnyêucầuđangvượtkhảnăngcontroller. Bài
   khôngcôngbốPPS/loglevel; khôngđượcgọilàlỗiphươngphápchỉtừcấuhìnhnày.

Trialtiếp: **INFO/WARNING/WARNING/INFO**,4run,2mức×2, hai cặpđảothứtự.
Toàn bộbaseline_control one/sat250request,30×.015s/56B. ChỉWARNINGthêmRyuCLI
`--default-log-level30`; sourceauthor/adapter,load/resource/rule/analyzer
khôngđổi. CảihệthốngRyuđượckiểmtừ`ryu/log.py` trongimagepinned: CLIIntOpt,
defaultINFO20, WARNING30. DockerCompose renderedjsonchỉkháccommandcontroller,
khôngkhácallocation/images/mountenv. GiữeventCSV/PCAP vàWARNING/ERRORlogs.

KhôngtựchọnWARNINGlàbaselinehayđưaLranhậncôngchiphílogtrướcđủdữliệu.
ReportpairedWARNING−INFOvềelapsed/p99/CPU/logbyterate, actualPPS/DAQ/
alert/correctness, platformcounterdelta; N2chỉdiagnostic. Root:
`results/trial/exp1/baseline_logging_diagnosis_20261106`.
Source/protocol: `experiments/exp1/baseline/logging_diagnostic_protocol.json`,
`trial_logging_warning.compose.yaml`; canonicalbaselineCompose giữnguyên.

Officialrestart280vẫnchờkiểmconfiguration. FullđãchốtTHL+Clock/gomT*,
khônghỏilạichọnmodule; noH/noLClockvalidationcònđợiđểbenchmarktuầntự.

## Kết quả trial logging — completed00:57:45ngày2026-11-06

Audit4run/47snapshotSHA/actualallocation/image/CLI/raw4/4PASS. Khôngexception,
timeout,DAQdrop,capture/IDSthiếuID. AchievedPPS≥99.999781%nominal;
maxclockstep0.0072ms. Tấtcả250replyđúng/backendđủ, no-redirecttheothiếtkế.

| Mức log (N2/mức) | Elapsed mean ± sampleSD (s) | RTTp99 mean ± sampleSD (ms) | CPUprocess mean ± sampleSD (%) | Đủalert100/200 |
|---|---:|---:|---:|---:|
| INFO20, invocationgốc | 248.38 ± 189.36 | 2798.13 ± 2838.06 | 99.97 ± 0.004 | 1/2 |
| WARNING30, CLItrial | 38.264 ± 0.073 | 159.84 ± 6.86 | 91.46 ± 2.29 | 2/2 |

INFOhai lượt382.28/114.48s; WARNING38.21/38.32s. Tronghai cặpđảothứtự,
WARNING−INFO elapsed−344.07/−76.17s vàp99−4649.96/−626.62ms.
INFOstdout~300/95MB; WARNING0byte, eventCSV/PCAP/samplesvẫncóđủ.
Thayverbosityđơnlẻcóhiệuứnglớn/cùngchiềucảhaicặp, hỗtrợ **logginggópphần
đẩybaselineđếntrầnCPU**; khôngchứngminhđólànguyênnhânduynhấtcủamọi
timeouttrướcđó. N2khôngđủkếtluậnabsenceofrareerror/hiệuứngchínhxác;
tCIpairedrấtrộng, khôngtuyênbốsignificancehaybỏlượtINFOchậm.

PlatformAConline/governorpowersavegiữởhaimốc. Counterthermalvẫntăngởmọilượt;
khôngcótimestampmốcchụptrongbatchnàynênchỉgiữdelta, khôngchiarawdelta
choworkloadđểgọilàthermalrate. Endpointbaoquátcảsetup/cleanup, khôngcôlập
thermalcausality. Batchtiếplưu captured_at đểtránhlỗigiảidiễnđó.

[Logger verification](../../results/trial/exp1/baseline_logging_diagnosis_20261106/review/verification.json),
[runmetrics](../../results/trial/exp1/baseline_logging_diagnosis_20261106/review/run_metrics.csv),
[mean/SD](../../results/trial/exp1/baseline_logging_diagnosis_20261106/review/summary_by_log_level.csv),
[paired](../../results/trial/exp1/baseline_logging_diagnosis_20261106/review/paired_warning_minus_info.csv),
[pairedCI](../../results/trial/exp1/baseline_logging_diagnosis_20261106/review/paired_summary.csv).

Tiếptụcđượcuỷquyền: **trialWARNINGtrênbaselinecóredirect**,1block14run=
6case+6matchedcontrol+echo/control,250request, cùngmọiprofile/rule/metric.
Root `results/trial/exp1/baseline_warning_validation_20261106`;
stagebaseline_runtime_validation. Giữmọifailure/app/route,khôngrequire
baselineđánhlừa100%mớiđượcchọnruntime. Khôngnhậpmẫuđóvàoofficial20.
Sauauditđủkịchbảnmớichốtruntimeloggingchoofficial; **canonicalbaselinevẫnINFO**.
Logginglàthiếtlậpthựcnghiệmchung,khôngthêmnhómcảitiến/ablationvàkhông
nhậnchophươngphápT*/H/Lcônggiảmlog.

## ValidationWARNINGđủ14run vàquyếtđịnhuser

Completed01:21:58ngày2026-11-06. Audit47snapshotSHA/14raw/actualCLI30/
resource/imageđúng,7matchedcontrolmapđúngcase/probe. Khôngexception/timeout,
DAQknown14/14/drop0,capture/IDSđủID,maxclockstep0.068ms,actualsatPPS
≥99.99976%nominal. Mọi14flow-setđủalert100/200;6/6primaryrouteđúng vàđủ
250reply/attacker. Workload38.46–39.69s ởprimary,40.42sởecho-ID.

Khôngđồngnhất6/6routevớistealthhoànhảo: baselineđổifingerprint/window×128,
mấtposttimestamp,nênclockresidualunknown; repeatedseq3–11/run tùyca;
seq/satbackendthiếuID203/232dùprimarynhận250replycốđịnh. Echo-IDnhận250
nhưngchỉ245replyđúng,5IDmismatch/backendthiếu203/232. Cácđiểmnàygiữđúng
mãgốc,khôngsửađểbaselinepass. N1/cellchỉvalidation, khôngnhậpN20official.

[Validation verification](../../results/trial/exp1/baseline_warning_validation_20261106/review/verification.json),
[metricstừnglượt](../../results/trial/exp1/baseline_warning_validation_20261106/review/run_metrics.csv).

**UserchốtWARNINGchoallbranches.** ĐãápCLI30vàocanonicalComposebaseline/
full/3ablation/candidatevàcontrolsquaComposecùngnhánh. TCPcoreauthor,
sourceadapter,metricanalyzer,rules/pacing/payload/CPU/RAM/imageskhôngđổi.
Baselinecopy codegốc nhưngruntimeloggingkhácdefaultrepoINFO,khaibáorõ;
khôngclaimlogfixlàđónggópT*/H/L. INFOoriginalinvocationvẫnởtrialoverlay/
rawsnapshots đểđốichiếu,khôngtrộnvàocohortWARNINGmới.

Trướcofficial:148testsPASS,18Composeprofilesrenderchỉđúngengine/CLI30 và
allocationchuẩn; đãstartthật2engineauthor/appvớibudgetđúng, allservicesrunning.
Kiểmfull-lengthWARNcontrolsone/two/seq:medianCPU94.6/94.6/89.87%, đủ30report/
~2000PPS/alert100,cả3vẫndạtcriterionloadđãkhóa,khônghạloadđểcứubaseline.
[Startup preflight](../../results/trial/exp1/runtime_startup_preflight_20261106/verification.json).

Runnerthêmhookstartupchecktrướcworkload:đúngimage/cpuset/RAM,
controllercommandvà3containerrunning; lưustartup.json/allocation_before_workload.
Saulượtvẫnkiểmallocation/command/hashvàthuRAW; safetimeout1200s/cleanupgiữ.
Thêmtestwrongcommand/stoppedservice/ngănworkloadkhistartupfail. Đây là
giảmnguycơlỗivậnhành,khôngbảođảmhệthốngkhôngbaogiờlỗihoặcablationkhôngfail.

Officialrestartfresh280tại`results/official/exp1/paper_baseline_recovery_20261105`;
2attemptINFOgốcgiữriêng, khôngnhậpNbalanced. Giữmọifailuremethod/detector/app
ởcohortWARNINGđãkhóa,khôngretryđếnpass. Full/ablationdùngcùngruntime30.
