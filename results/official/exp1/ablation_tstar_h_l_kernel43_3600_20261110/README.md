2026-11-11 01:48: user restore/apply3,6GHz; agent actualpolicy/locks/budgetPASS,
3containersstopped,chuẩnbịreboot. [Checkpointpersistent](reboot_checkpoint_20261111/receipt.json).
Khôngrestore/runstatebootcũsangbootmới;sau reboot setup+compatibility rồi mớiresume.

**Dừng22:59:04 do trầnCPU2–7 đổi3,6→4,5GHz sauworkload lượt186.**
4blockđầu168lượt raw/source/profile/CLI/DAQ/PPSauditPASS,N4/cell,chưađủ20.
Block5dở18lượt giữở
[quarantine](../../../trial/exp1/runtime_exclusions/ablation_tstar_h_l_kernel43_3600_20261110/block05_attempt01/exclusion.json),
khôngvàoN. [Chẩnđoán](failure_diagnosis.json),[partialaudit](partial_audit.json),
[checkpoint](pause_checkpoint.json),[prefixmetrics](partial_recomputed_metrics.json).
Cả3containersstopped/OOMfalse;chưarelaunch. Chưabiếtactorđổitrần,
AC/profile/governorvàcácfieldkhácgiữ.Needrestoreprofile+userrequestcontinue,
newrootrep5saucompatibility,khôngtựretry. Khôngxem168làfull840hoàntất.

# Ablation T*/H/L — 2026-11-10

Sau[baseline–full đãaudit/so](../full_thl_clock_kernel43_3600_20261110/REPORT.md),
đo20/cell,42run/block×20=840fresh. Gồm420lượt3ablation,140freshfullreference,
280controls. Đủ6case+echo-ID cho4method và2control. Fullreference mới chỉthuộc
cohortablation,khônggộp vàofull280cũ. Sharedfullcontrol choT*/H/full;
reactivecontrolriêngchoL,kểcảecho-ID.

[Protocol frozen](../../../../experiments/exp1/ablation_protocol.json),
[prelaunch](prelaunch_receipt.json). Source/profile/CLI/DAQ/PPSguardchung;
stop-on-operational-anomaly,khôngretry;giữmọimethod/detector/appfailures.
Snapshot measurement/method/config/workload giữ nhưfull280;chỉscheduler thêm
stageablation vàauditor đếm sốtasktheoplan. 313testsPASS,trướcpháttraffic.

PairedCI:ablation−freshfull cùngrep/case/env/probe;mean/sampleSD/N,Wilsonrates
vàpairedboolean discordance. Báo rawtiming/owncontroladjustment/correctness/
transport/resourcevàhồiquy,khôngchọnmodule bằngmộtmetricđẹp. T*=T+Clock,
khôngtáchcausalClockriêngtừablationnhóm. Sharedcontrols/reference tạo phụthuộc
cáccontrast;phântíchthămdò,khôngclaimconfirmatorysignificance đaendpoint.

`pipeline.log`,`pipeline_state.json`,manifest/source/receipt tạirootnày.
Thờigianước≈20giờtheobatchfulltrước;markerchỉsauaudit840vàcleanup.
