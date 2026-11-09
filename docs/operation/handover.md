# Bàn giao — 2026-11-10T01:14:07+07:00

**Môi trường3,6GHz/kernel43 đạt audit24. Validation14 đang chạy;officialN0.**
User yêu cầu chạy lạibaseline;đãchốt kiểm môi trường trước,3,6GHz và
CI95%mean/request/s±1%,p99±3%,báo±1%thamchiếu. Khôngretryanomaly.

## Môi trường đãkiểm

- [Isolation24/raw/6CI/audit](../../results/trial/exp1/isolation_kernel43_3600_p99_3pct_20261110/README.md):
  job `rcd-exp1-env3600-p99-3pct-20261110` exit0/01:10:56,raw24/62SHA/6CI khớp.
  Mọi blockingruntimecheck PASS;6CI cũngđạt±1%,worst0,651%.
  Whole-hostswap-out4lượt(recordonly);lab0swap/OOM. Khôngimports.
- Kernel7.0.0-43;actual/canonical3600 đồngnhất. CPUlab2–7/rootexclusive,
  controller2/2GiB,CPU3reserved,lab4–7/6GiB,IDS4–7/1GiB,parent9min=max/noswap.
  Host0–1,8–15,IRQ/workqueueff03,Kagglelocalslice8–15/CPU200%/IO16MiB/s.
  All16policy/images/CLI/source/CPU-RAM/IRQ/partition/budgetđúng trước/sau.
- Userđãsetuproot;khôngcầnlệnh tay. 278testsPASS;sourceprotocolpush3c78c3d.
  Containers/challengeđãdừngsau24,currentboot/policy/infra khớp.

## Job đang chạy

- `rcd-exp1-validation14-k43-3600-20261110`,supervisorPID69034,runningverify1lần.
- [Root/log](../../results/trial/exp1/baseline_runtime_validation_kernel43_3600_20261110/README.md).
- State `/home/odixe/.codex/long-jobs/jobs/rcd-exp1-validation14-k43-3600-20261110/state.json`.
- Sourcecheckpoint `e0d0aa5` push/remoteverified trướclaunch;59frozenSHAverified,
 14planned,stop-on-operational-anomalytrue. Khôngsửasource/buildimagekhichạy.
- codex-long-jobsqueue/sleepinhibit/taskset8–15,khôngmodelpoll. Worker
 run→audit_stage14→receipt→cleanup;marker `EXP1_VALIDATION14_K43_3600_COMPLETE`.
- Kiểm khi cần:
 `bash /home/odixe/.codex/skills/codex-long-jobs/scripts/codex-long-jobs status --name rcd-exp1-validation14-k43-3600-20261110`.
 Dừng chỉ khi useryêu cầu:thay `status` bằng `cancel`.

## Việc tiếp / tiêu chí

1. Đợi completionqueue;xemstate/log/artifact,khôngrelaunch hoặc bỏguard.
2. Completionauditraw14/source/profile/DAQ/ICMP/guards;đủ14artifact và không
   operationalexclusion mới mởfreshbaseline280. Method/detector/appfailures
   giữoutcome,khôngyêucầumethodpassđểchọnruntime.
3. Freshofficial280 rootmới,20block×14,khôngimporthistorical/trial;
   `--stop-on-operational-anomaly`,khôngretry. Auditreceipt280 trước báoxong.
   Baseline→fulltrướcablation;noH/noL+Clock cònchờpilot.

## Phạm vi

Cap3600/cap3400kernel43cohort07/11fail giữtrial,khôngreclassifytheogatemới.
Rawbaselinekernel42đãxóatheouser;[receipt](baseline-reset-20261107/README.md).
Exp1SPE dừngsauF/D,A→Pchờ;Exp2–4khôngchạymới. Khôngđọcarchive.
Khôngsửafrozensourcekhijobchạy;env/credentials/cache/rawbulkngoàiGit.
ThayđổiGitcósẵnngoàiphạmvigiữnguyên.
