# Kiểm chịu ngoại tải Exp1 — 2026-11-06

User yêu cầu dừng official và kiểm nhiều cặp xung–guard dưới nền trìnhduyệt+
IDE nhẹ/vừa. Raw official giữ:30finalized,2blockđầyđủ=28balanced,1metadata
chưa finalized. Không import vào calibration hoặc tự loại/xóa.

[Protocol khóa trước](../../../../experiments/exp1/runtime_robustness_protocol.json),
[cách tính/giới hạn](../../../../docs/analysis/exp1-runtime-robustness-20261106.md).
Grid4,0/3,9/3,8GHz;giữ CPU/RAM/governor/EPP/minimum/CPUhost policy. Guard98 là
abort,với tiêu chí thermal-active/timing riêng để không chọn chỉ vì qua guard.
Mỗi trần:24plannedattempt=6rep×2case(one/two sat)×challenge/background.
Challenge thêm25%mỗi10CPUlogic ngoàilab (≈2,5CPUlogic)+2GiBRAM,khôngGPU.
Tất cả method/workload/rules/formulas giữ như authorcontrol trước đó.

CI95% paired bootstrap RTTmean/RTTp99/throughput nằm trong±1%,cùng checks
operational theo protocol. Mọi failure/earlystop giữ mẫu sốplanned,khôngretry
đến đẹp. Chỉ dùng dữ liệu trong envelope,không tuyên bố miễn nhiễu tuyệt đối.
Selectedcandidate cần8cặp mới mỗicase rồi14casevalidation trước official.

- `preflight/`:CPU/RAM/affinityđúng nhưngshutdownEventsignal lỗi,khôngmeasurement.
- `preflight_v2/`:đã bỏ sharedlocksignal,healthcheck hiểu nhầmshutdown làworkerfail.
- `preflight_v3/verified.json`:pass,≈2,486CPUlogic/RSS2065MiB,tắt0,264s,
  khôngchildsót;không cólabworkload. Cả2lỗi preflight được giữ.
- `cap4000/`: job kết thúc16:29:47UTC+7; **candidate không đạt**, dừng1/24.
  Workload/control hoàn tất, không timeout/mấtgói; chỉ thermal-bound không đạt.
  Không có backgroundpair, không tính sensitivityCI. Source60SHA/fullpolicy
  đúng; proxy giao2,494CPUlogic/RSS2064,625MiB. Tải thử và3containers đã dừng.
  [Audit](cap4000/audit.json), [report](cap4000/sensitivity.json).

- `cap3900/`: kết thúc16:41:02UTC+7;candidate khôngđạt,dừng1/24.
  Workload hoàn tất/khôngtimeout;chỉthermal-bound khôngđạt.60sourceSHA/design/
  queue khớp4GHz,CPU/RAM/images/lock/policy đúng. Khôngbackgroundpair nên
  không sensitivityestimate.11PID challenge/3containers đãdừng.
  [Audit](cap3900/audit.json),[report](cap3900/sensitivity.json).

- `cap3800/`: kết thúc17:01:25;candidatefail1/24,chỉthermal-bound.
  Workload/DAQ/capture/resources/policy đúng. [Audit](cap3800/audit.json).
- [Grid summary](screening_summary.json): không ứng viênđạt;khôngpairedCI.
- `cap3800_timing/`: diagnosticmới,userduyệt6cặp/caseone/two=24planned,
  guard98giữ;thermal-state chỉrecord,khôngstopriêngcounter. Mọicheckkhác giữ.
  Job `rcd-exp1-timing-cap3800-20261106`,supervisorPID285552,deliveryqueue,
  **cancelled theo user17:37:38 đểtắt máy**.19/24finalized,9pair+1singleton;
  [pauseaudit](cap3800_timing/pause_audit.json). KhôngCIcuối;tiếp3pair trongbootmới,
  khôngoverwriteoldroot/ghépsingletonqua2boot. Protocolriêng`runtime_timing_diagnostic_protocol.json`,sourcefreeze
  mới;core/stressor/workload/metricđo giữ. Reporttiming khôngautopromoteprofile.

Rawofficialgiữpaused. Khôngghi host bằngDocker/nângguard>98/mởrộnggrid.


- `cap3800_timing_boot2/`: userresume sau reboot;freshcontinuation6lượt đủ
  pairtwo/r5,one/r6,two/r6. Giữ9paircũ;khôngghépsingleton qua boot.
  Job `rcd-exp1-timing-cap3800-boot2-20261106`,PID9407,deliveryqueue,hoàn tất20:33:01;6/6mới đủ12pairN6.
  ParentcheckpointSHA+sourcefreeze;measurementcore/stressor/protocol giữ.
  Reportrootmới dùng18retained+6new=24selected,all25raw giữ nếuđủ6.
  [Prelaunch](cap3800_timing_boot2/prelaunch.json). Profilechưachốt.


- `cap3800_confirmation8/`: userduyệtfreshconfirmationN8/case32lượt,mộtboot,
  guard98/±1%giữ;khôngimportN6/retryđếnđạt. Job
  `rcd-exp1-timing-confirm8-cap3800-20261106`,PID22641,deliveryqueue,dừng20:51:00 ở8/32 dooutsideCPU/swapchecks;khôngđủN8.
  Protocolriêng,source60SHA mới;measurementcore/stressor giữ.
- [KếtquảN6 đãxong](cap3800_timing_boot2/README.md):mean/throughputCI±1%pass,
  p99chưa;khôngautochốtprofile/official.


Freshconfirmation8 dừng dooutsideCPU p9578,45%/50,swapout4KiB>0;
8workloadcomplete/runtimeconfigđúng. Usercópull/auditKaggle đồngthời,
chờuserbáoxongmớiđotiếp. Khôngtựretry/nớicheck/ghépsample.
[Auditvàtrạngthái](cap3800_confirmation8/README.md).
