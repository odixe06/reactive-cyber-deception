# Bàn giao — 2026-11-10T01:35:43+07:00

**Môi trường3,6GHz/kernel43 đạt audit24. Validation14 đã auditPASS;fresh official280 đang chạy.**
User yêu cầu chạy lạibaseline;đãchốt kiểm môi trường trước,3,6GHz và
CI95%mean/request/s±1%,p99±3%,báo±1%thamchiếu. Khôngretryanomaly.

## Validation đãkiểm

- [Raw14/audit59SHA](../../results/trial/exp1/baseline_runtime_validation_kernel43_3600_20261110/README.md),
 jobvalidation14 exit0/01:32:59;0operationalexclusions,DAQ/PPS/profile/CLIđúng.
- Giữ outcomes12requestdư/4backendIDthiếu/4replyIDmismatch/1echofail;
 runtimePASS khônggọi methodPASS. Currentboot/profile/infra khớp.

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

- `rcd-exp1-baseline280-k43-3600-20261110`,supervisorPID90607,runningverify1lần.
- [Root/log](../../results/official/exp1/paper_baseline_kernel43_3600_20261110/README.md).
- State `/home/odixe/.codex/long-jobs/jobs/rcd-exp1-baseline280-k43-3600-20261110/state.json`.
- Checkpoint `93c75bd` push/remoteverified trướclaunch. Manifest57frozenSHA,
 280planned/no-continuation/profilematchedvalidation verified. Khôngimports.
- codex-long-jobsqueue/sleepinhibit/taskset8–15,khôngmodelpoll. Worker
 run280→audit_stage→receipt280→cleanup;marker `EXP1_FRESH_BASELINE_280_COMPLETE`.
- Kiểm khi cần:
 `bash /home/odixe/.codex/skills/codex-long-jobs/scripts/codex-long-jobs status --name rcd-exp1-baseline280-k43-3600-20261110`.
 Dừng chỉ khi useryêu cầu:thay `status` bằng `cancel`.

## Việc tiếp / tiêu chí

1. Đợi completionqueue;khôngrelaunch/sửa frozensource/buildimage khi đo.
2. Completion kiểmstate/log/receipt280/raw/source/profile.280 gồm120primary,
 120matchedcontrols,40echo-ID;khôngimports. Method/detector/appfailures giữ.
 Operational/harnessanomaly dừng,khôngretry;partial/excluded giữtrial/provenance.
 Báo N thực theo finalized/balanced blocks,không lấy jobexit0 thay đủ280.
3. Sau baseline mới sofull;noH/noL+Clock còn chờpilot,khôngtựmởfull/ablation.

## Phạm vi

Cap3600/cap3400kernel43cohort07/11fail giữtrial,khôngreclassifytheogatemới.
Rawbaselinekernel42đãxóatheouser;[receipt](baseline-reset-20261107/README.md).
Exp1SPE dừngsauF/D,A→Pchờ;Exp2–4khôngchạymới. Khôngđọcarchive.
Khôngsửafrozensourcekhijobchạy;env/credentials/cache/rawbulkngoàiGit.
ThayđổiGitcósẵnngoàiphạmvigiữnguyên.
