# Isolation partition + quota Kaggle — 24/24 đã audit, 2026-11-07

**Đủ24 lượt/12 cặp; cả6CI95% nằm trong±1%.** Job
`rcd-exp1-isolation-locked-restart-20261107` kết thúc04:57:22 UTC+7,exit0.
[Audit](audit.json),[report](sensitivity.json),[protocol freeze](protocol.json),
[prelaunch](prelaunch.json). Đây là trial; không nhập mẫu vào official.

## Điều kiện và kiểm chứng

CapCPU2–7=3,6GHz,rootpartition/exclusive2–7,controller2GiB/lab6GiB/IDS1GiB,
parent9GiBmin=max/noswap,images/WARNING30 giữ. LocalKaggle ởflatrcdkaggle.slice
chung200%CPU/8–15/read-write16MiB/s;proxy ngoài lab2,5logicalCPU+2GiBresident
on/off,cảhai phía giữ task user. N6pair/caseone/twosat,sameworkload/rule/
metric/seed/CI±1%,freshbatch sauownerdừngbatchtrước,khôngghép3lượtcũ.

Audit24 integrity/metrics/checks tính lại khớp,62SHA snapshot/activekhớp tại
04:58:35;boot/16policy/resources/images/CLI/IRQ/CPU-RAM/partition/budget/
knowncoveragepre/postkhớp. Không timeout/guardabort/OOM/labswap/replyloss/
missingcapture/DAQdrop;mọiblockingcheckđạt. OwnchallengePIDs và3container đãdừng.

## Paired challenge/background

100×(exp(mean(log(challenge/background)))−1);CI95%pairedbootstrap10000,
seed20261106,N6/case. MỗiCIphải nằmtrọn[−1%;+1%],khônglọcoutcomes.

| Case | Metric | Thay đổi | CI95% | Tiêu chí |
|---|---|---:|---:|---|
| one | RTT trung bình | +0.095% | [-0.104%; +0.336%] | Đạt |
| one | RTT p99 | +0.145% | [-0.040%; +0.323%] | Đạt |
| one | Request hoàn tất/giây | -0.095% | [-0.334%; +0.104%] | Đạt |
| two | RTT trung bình | +0.280% | [-0.091%; +0.559%] | Đạt |
| two | RTT p99 | +0.067% | [-0.169%; +0.292%] | Đạt |
| two | Request hoàn tất/giây | -0.260% | [-0.508%; +0.071%] | Đạt |

WorstCIdeviation0,559%;diagnostic_timing_within_tolerance=true.
Reportqualified=false theo thiết kếdiagnosticonly,không sửa thànhcertification.
Operational_pass=false do23/24 thermal_bound vượt boundcũrecord-only đãchốt
trướcđo;khôngblockingfailure. Nhiệt/throttling chỉvậnhànhtrial,khôngđưavào
metrics/tables/plots chính thức vàkhôngdiễn giải counterfraction=lệphíhiệunăng.

## Quyết định và giới hạn

Chọn cấu hình này cho bước runtimevalidation14 vàbaselinefresh sauđó theo
ủyquyềnuser. Đây là bằngchứng ổnđịnh trong proxy/ngoạitảiđãquan sát,không
chứngminhmiễnnhiễumọi tải,LLC/DRAMđượcchia riêng hoặc3,6GHz tốiưu toàncục.
Cấuhìnhđượcthửphốihợp,khôngquyriêngcausalbenefit partition/quota/thờigian;
RSS/affinityproxychỉkiểmreadiness,CPUserviceđoqua traffic,khôngcontinuousRSS.

Kagglelocalvẫnpopulated1 khi cleanup;pipelinechạyvalidation14trướcrồichờgroup
rỗngmớistartofficial,đúngđiềukiệnmáydànhriêng. Khôngstop/signalKaggle,không
nhậptrial. Sauselection,activebaselineprotocol vàpipeline được cậpnhậtquietguard;
sourceaudittrêntínhđúngtạithờiđiểmkhóalô,khoảnhắcfreezeđượcgiữtrongsource/.

[Pipeline baseline/validation](../../baseline_runtime_validation_3600_20261107/README.md).
