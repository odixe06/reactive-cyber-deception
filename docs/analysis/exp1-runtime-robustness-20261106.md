# Chọn cấu hình chịu ngoại tải — 2026-11-06

4GHz trước đây là ứng viên có chi phí timing nhỏ và đã qua14case validation;
chưa thử ngoại tải chủ động nên không phải bằng chứng mức ổn định nhất. User
yêu cầu dừng campaign và kiểm lại với phạm vi trình duyệt+IDE nhẹ/vừa.
Raw campaign giữ nguyên;không nhập vào calibration hoặc xóa/reclassify vội.

CPU máy là i5-12500H: P-core turbo tối đa4,5GHz,E-core3,3GHz.
[Intel](https://www.intel.com/content/www/us/en/products/sku/96141/intel-core-i512500h-processor-18m-cache-up-to-4-50-ghz/specifications.html).
4GHz là trần cấu hình của CPUlab2–7,không phải xung hằng số;
[intel_pstate](https://docs.kernel.org/admin-guide/pm/intel_pstate.html) vẫn điều
chỉnh theo tải. Guard chỉ admission/abort,không ngăn giảm xung.

Protocol định lượng khóa trước tại
[runtime_robustness_protocol.json](../../experiments/exp1/runtime_robustness_protocol.json):
3trần4,0/3,9/3,8GHz;6cặp bật/tắt challenge mỗi caseone/two có tải;giữ CPU/RAM/
images/rule/workload/metric. Challenge chỉ CPUngoàilab,25% mỗi10CPUlogic
(tổng≈2,5CPUlogic) và2GiBRAM;khôngGPU. Đây là proxy bổ sung lên nền máy đang
dùng bình thường,không mô phỏng mọi chương trình hoặc mọi loại nhiễu.

So mỗi rep cùng case bằng logratio(challenge/background),bootstrap theo cặp,
không theo packet. CI95% RTTmean/RTTp99/throughput phải nằm trong±1%;cùng
raw-accounting/guard/RAM/swap/thermal-active bounds của protocol. Giữ toàn bộ
attempt,mẫu số planned;candidate dừng sớm khi không đạt,không retry tới đẹp.
N6 bootstrap chỉscreening. Profile được chọn cần8cặp mới và14case trước official.

Chỉ gọi là **đủ ổn định trong envelope đã thử**,không gọi tối ưu toàn cục hoặc
miễn nhiễu tuyệt đối. Nếu không candidate nào đạt thì báo không có cấu hình
được dữ liệu hỗ trợ dưới các ràng buộc hiện tại;không nângguard trên98 hoặc
thay workload để ép đạt. Nhiệt chỉ vận hành,không module/metric chính thức.

Entry: `python -m experiments.exp1.runtime_robustness --ceiling-mhz 4000 --out ...`.
Phân tích: `python -m experiments.exp1.report_runtime_robustness --root ...`.
Đổi trần sau khi stack dừng cần userroot:
`sudo python3 scripts/exp1_cpu_frequency.py retarget --max-mhz 3900`.
Helper giữ snapshot gốc,atomiccommit vàrollback;không chỉnh governor/EPP/minimum/
CPUhost. Đã yêu cầu user đổi sang3,9GHz sau khi xác nhận phase4GHz và tải thử đều dừng.


## Audit phase 4 GHz

Job kết thúc16:29:47UTC+7, workflow exit0 nhưng candidate không đạt.
Dừng sau1/24planned: two/sat/control+challenge hoàn tất, không timeout,
reply/route/alert/capture/DAQ/load/RAM/swap đúng; chỉ thermal-bound không đạt.
CPU2 counter tăng5382ms trên38,213s mẫu active, fraction14,084% so giới hạn0,1%.
Không diễn giải thành14,084% mất hiệu năng. Median xung mẫu4GHz cũng không
phủ định counter. Chưa có cặp background, không có CI hoặc slowdown estimate.
60sourceSHA và fullpolicy trước/sau/current đúng. Proxy thực2,494CPUlogic,
RSS2064,625MiB; housekeepingp9537,3%; RAM trống≥6220MiB, swapoutdelta0.
Sau phase,11PID challenge không còn và3containers dừng. Không sửa ngưỡng
hoặc retry cùng cấu hình để đạt. Cần tiếp3,9/3,8GHz trước chọn profile.
[Audit](../../results/trial/exp1/runtime_robustness_20261106/cap4000/audit.json),
[report](../../results/trial/exp1/runtime_robustness_20261106/cap4000/sensitivity.json).


## Audit phase 3,9 GHz

Job kết thúc16:41:02UTC+7,dừng1/24planned. Workload hoàn tất/khôngtimeout,
reply/route/alert/capture/DAQ/load đúng;chỉthermal-bound không đạt. CPU2
counter2792ms/38,410s mẫuactive=7,269% >0,1% đãkhóa. Không là slowdown%,
chưa có backgroundpair nên không tính sensitivity. Không suy giảmcounter
so4GHz là lợi ích nhân quả:1lượt/cap,đo tuần tự.60sourceSHA/design/queue khớp,
fullpolicy/allocation/images/lock đúng;proxy2,494CPUlogic/RSS2064,613MiB,
RAM≥6047MiB,swapout0;11PID challenge và3containers đãdừng. Userđãđược yêu
cầu retarget3800 để kiểm mức cuốigrid.
[Audit](../../results/trial/exp1/runtime_robustness_20261106/cap3900/audit.json),
[report](../../results/trial/exp1/runtime_robustness_20261106/cap3900/sensitivity.json).


## Grid hoàn tất và diagnostic user đã duyệt

3,8GHz kết thúc17:01:25UTC+7,dừng1/24;CPU2counter2091ms/38,608s mẫuactive.
Cũng chỉthermal-boundfail;60SHA/resources/16policy/proxy đúng,workloadcomplete,
khôngtimeout/mấtgói. [Audit](../../results/trial/exp1/runtime_robustness_20261106/cap3800/audit.json).
[Grid summary](../../results/trial/exp1/runtime_robustness_20261106/screening_summary.json):
khôngprofileđạt theoearlystopbound0,1%. Bound làscreeningoperational,
khôngngưỡng chứngminh timingbịsai;3lượt khôngpaired khôngtrảlời được actualeffect.

Userchọn diagnostic6pairedrep/caseone/two tại3,8GHz (24planned),guard98 giữ.
[Protocolriêng](../../experiments/exp1/runtime_timing_diagnostic_protocol.json).
Worker `--timing-diagnostic`: ghi thermal_boundfalse nhưng khôngstop chỉvì nó;
guard vàmọi qualitycheck khác giữ. ReportpairedCI khi đủmọiô/nonthermalchecks,
operational_passvẫndựaallchecks,qualifiedluônfalse. ±1% giữ cho timing;
khôngtựpromoteofficial. Đổi protocol mới trước đo,khôngsửa frozenrootcũ.
Rootmới `runtime_robustness_20261106/cap3800_timing`;reviewevidence trước
chốtprofile/acceptance cuối.25targetedtestspass,core/stressorđo khôngđổi.


## Tiếp tục sau reboot — 2026-11-06 20:23 UTC+7

Bootcũ dừng19raw=9pair+singleton; user yêu cầu tiếp tục sau reboot. Dùng
freshroot `cap3800_timing_boot2`, cùngcap3,8GHz/guard98/CPU-RAM/protocol,
6lượtmới gồm đủpairtwo/r5,one/r6,two/r6. Singletontwo/r5challenge cũ giữraw,
khôngghép backgroundbootmới. Worker `--continue-from` giữ9completepairs
không lọc theo timing; parentqualityfailure thìreject,không chọn bỏsample.
Khóa parentprotocol/readiness/pauseaudit SHA vàfullsource snapshots; source
đo/stressor giữ,chỉorchestration/reporter đổi.27targetedtestspass.
Reportrootmới gộp18retained+6new=24pairedselected;mọi25raw được giữ kể cả
singleton. Khôngpairqua2boot;bootstrapmeanlogratio giữ6pair/case nhưng
boot-level drift/correlation vẫn giớihạn,không suyglobalequivalence.
IRQfixedcount18bootmới khácboottrước;actualpolicy/resources/CPUlock khớp,
snapshotIRQ từngboot giữ,khôngtuyênbố mọi nguồn nhiễu giống tuyệtđối.


## Kết quảN6 và xác nhậnmớiN8 userduyệt — 2026-11-06

Continuation kết thúc20:33:01UTC+7,6/6lượtmới+9paircũ đủ12pair/24selected;
25rawgiữ. Recomputemetrics từraw24khớp,quality/resources/policy/hashđúng;
khôngtimeout/loss,cleanupđúng. [Bảng/CIs/audit](../../results/trial/exp1/runtime_robustness_20261106/cap3800_timing_boot2/README.md).
MeanRTT/throughputCItrong±1%;p99CIone[-1,257;+0,257]%,two[-1,040;+0,472]%
chưatrọnbiên. Khôngsuyslowdown1,26%,khôngnớitiêuchí hoặc đổi mộtphía sauđo.

Userchọnfreshconfirmation8pair/case=32lượt tại3,8GHz/guard98/mộtboot.
[Protocolriêng](../../experiments/exp1/runtime_timing_confirmation_protocol.json)
khóatrướcđo:mọimeasurementsetting/threshold/stressor giữ,chỉN6→8 vàfresh
singleboot/noimport. Worker `--timing-diagnostic --confirmation` cấmparent;
reportbiếtN8,qualifiedluônfalse,trìnhbàykếtquảriêngN6/N8.32targetedtestspass.
Khôngrepeat confirmationtớiđạt. Root `cap3800_confirmation8`;nếuqualityfail
hoặcbịpause/reboot thì báoincomplete vàreview,trước thêm bấtkỳlô nào.


## FreshN8 dừng8/32;userchờKaggle — 2026-11-06 20:53

Workflow kếtthúc20:51:00 nhưngworkerfailoperational,8workloadcomplete.
Lượt8housekeepingp9578,45%>50 vàswapout4096B>0,RAMavailable6803MiB;
khôngkhẳngđịnhthiếuRAMhoặc xung3,8 khôngổn từlượtnày. CPU-RAM/policy/
source/CLI/CPUlock/metricsđúng,khôngtimeout/guardabort/mấtgói. Reportincomplete,
khôngpairedCIcuối. [Audit](../../results/trial/exp1/runtime_robustness_20261106/cap3800_confirmation8/README.md).
Userxácnhậncótácvụpull/auditKaggle,**tạmdừngtớikhibáoxong**. Khôngcanthiệp
Kaggletasks hoặcretryimmediate. Khiresume,kiểmnềntrởvềenvelope rồi freshN8
rootriêng,cùngprotocol;giữ8cũ/reportincomplete,khônggộp/đổiNlọcsample.
Đây làđiềukiệnngoạitảithayđổi cólýdo,khôngrepeatuntilpass. KhôngnớiCPU/swap
bound hoặctăngguard. Chưachốtprofile/official.


## Pilot isolation mới dưới Kaggle — userduyệt2026-11-07

UserchophépKaggletiếptụcvàthửcấuhìnhkhóa,mụcđíchmớikhácN8chờngoạitảithấp.
[Protocol](../../experiments/exp1/runtime_isolation_pilot_protocol.json):N6pair/
case,24planned,CPU/RAMmới9GiBmin=max/noswap,cap3,8/guard98. Ghi toànhost
CPU/swapasexposure;chỉlabmemory.swap.current0 vàOOMdelta0làguardmemory,
ngoàicácquality/policy/CPU-RAM/source/actualchallenge/RAMfloor4GiB giữ.
Khôngsửatiêuchítrênrawcũ,khônggộpN8/N6cũ. CI±1%giữ;diagnosticqualifiedfalse.
Cảhaiphía vẫnKaggle,chỉproxyCPU/residentRAMon/off;khôngRAMpolicyablation
hoặcRAMbandwidthquota/LLCtest. [Trialroot](../../results/trial/exp1/isolation_pilot_20261107/README.md).
208testspass. QuạtvẫnPerformance;MemGuardmớicompiletest,chưaload/runtimetest.


## PilotRAMlockunderKaggle dừngguard — 2026-11-07 02:21

5/24attempt,4complete=2pair,r5two/r2/challenge99>98guard. AllCPU/RAM/
16policy/IRQ/images/CLI/source60SHA đúng,labSwap/OOM0cả5,khôngtimeout,
4metricrecomputekhớp. PeakparentRAM≈441MiB nênchưatestmemorycapacitypressure.
KhôngđủN6CI/chứngminhcausalRAMlockbenefit. [Audit](../../results/trial/exp1/isolation_pilot_20261107/ram_cpu_lock/README.md).
Chờuserchọn3,6GHzgiữguard98hoặcgiữ3,8vàcảithiệnlàmmát,khôngtựretry.
Cácsốvậnhànhkhôngđưavàokếtquảofficial.


## Pilot 3,6GHz đã audit — 2026-11-07 03:13

User retarget3600; fresh24/24 complete,12 cặp/N6 mỗi case. Không timeout,
guardabort/OOM/labswap/DAQdrop;60SHA/policy/images/resources đúng,raw recompute
khớp. RTTmean và throughput CI trong±1% cảhai; p99 one CI vượt biên trên.
Chưa chốt profile, không import official/auto retry/nới tiêu chí. Chi tiết
[raw/report/audit](../../results/trial/exp1/isolation_pilot_20261107/ram_cpu_lock_cap3600/README.md).
[MemGuard PMU](exp1-memguard-pmu-compatibility-20261107.md) xác nhận default
không dùng được như DRAM events; chưa load/probe host. Không thay đổi hệ thống
quạt/kernel hoặc process Kaggle. Receipt CPUlock trước mỗi lượt chưa lưu riêng;
source/raw giữ, cần bổ sung trước lô mới.
