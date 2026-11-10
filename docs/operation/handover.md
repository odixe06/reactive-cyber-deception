# Bàn giao — 2026-11-10 08:17 UTC+7

**User đãsetuproot;continuationchặn vì thiếu IRQ identity bootcũ. Chưa phát traffic.**

User cho phép soIRQtheothiếtbị/phạmviCPU,chỉnốikhiprovetươngđương.
CPU/RAM/policy/images/budget/partition/source/packages/kernelđạt;
IRQaffinity đổi số:158mất/144mới,142hiệnGPIOtouchpad,159NVMe.
Snapshotbootcũ chỉcóIRQnumber→affinity,khôngchip/action/deviceidentity;
journalkernelbootcũ khôngcófullmapping,khôngđủprovetươngđương.
Receipt `results/official/exp1/paper_baseline_kernel43_3600_20261110/resume_preflight_20261110_0818.json`.
Khôngsửasource/guard/manifestcũ,khônglaunch. Cầnuserchọnfresh280vớisnapshot
identitymới hoặcgiữ252đangdở;khôngtựbỏcompatibilityguard.

Kiểm08:17:kernel43/Python/packages/clocksource/57sourceSHA khớpmanifest.
Policy sau khi áp cap3600 dự kiếnkhớp toàn bộ;continuationnextrep19.
Docker socket vắng,không có `/run/rcd-*`,CPU2–7trần4,5GHz;
`sudo -n true` cầnxácthực. Chờuserchạy5lệnh setup trongrunbook,
rồi kiểmactualDockerresources/16policy/CPU-RAM-IRQ/partition/budget.
Giữ18blockđủ=252;rootcontinuationmới cho28lượt(rep19–20),khôngnhậppartial19.

## Trạng thái dừng

- Job `rcd-exp1-baseline280-k43-3600-20261110`:cancelled theo user,
 effective07:31:48,SIGKILL saugrace.3containersdừng,khôngmeasurement/challenge.
- [Raw/log/checkpoint](../../results/official/exp1/paper_baseline_kernel43_3600_20261110/README.md):
 260finalized;18blockđủ=252balanced;block19có8finalized+1pending.
 Pending `baseline/seq_sat_r19`;toànbộrawgiữnguyên,fullscientificauditcònchờ.
 `owner_pause_audit.json` kiểmartifact/source57SHA;khônggọiđủ280.
- State `/home/odixe/.codex/long-jobs/jobs/rcd-exp1-baseline280-k43-3600-20261110/state.json`.
 Completionnotificationcancelled không phảiủyquyềnresume.

## Profile và evidence đãđạt trước tắt

- Kernel7.0.0-43;CPUlab2–7cap3600/rootexclusive;controller2/2GiB,CPU3reserved,
 lab4–7/6GiB,IDS4–7/1GiB,parentRAM9min=max/noswap. Host0–1,8–15,
 IRQ/workqueueff03,Kagglelocalslice8–15/CPU200%/IO16MiB/s.
- [Isolation24audit](../../results/trial/exp1/isolation_kernel43_3600_p99_3pct_20261110/README.md):
 raw24/62SHA/6CIđúng,mọi6CIđạt±1%,worst0,651%. UserkhóagateCImean/request/s±1%,
 p99±3%,báo±1%thamchiếu. Whole-hostswap-out4lượt(recordonly),lab0swap/OOM.
- [Validation14audit](../../results/trial/exp1/baseline_runtime_validation_kernel43_3600_20261110/README.md):
 raw14/59SHAđúng,0operationalexclusion. Methodoutcomes12requestdư/4backendIDthiếu/
 4replyIDmismatch/1echofailgiữ. RuntimePASS khônggọi methodPASS.
- Sourcecheckpoint93c75bdđãpushtrướcofficial;278testsPASS,khôngsửasourcekhichạy.

## Việc tiếp sau khi user chạy setup

1. Đọc actualboot/kernel/Docker/CPU-RAM-IRQ/partition/budget/16policy/images;
 không suy lockcòn sau reboot. Nếu cầnroot,chuẩn bịlệnh từactualsnapshot rồi
 nhờuserchạy;khôngapplychồng/đổiC-state/NTP/governor/profile.
2. Kiểmcompatibilityvớimanifest/source/packages/kernel/clocksource trướcresume.
 Nếucompatible:rootcontinuationmới,giữ18blockđủ,rep19–20chạylạitoànblock;
 partial19rawgiữtạichỗ,khôngnhậpNbalanced. Khôngresumeinthesameroot.
 Nếuruntimekhác:dừngbáocụthể,khôngbỏguard/tựxóacampaign/chạyfreshthaythế.
3. Auditremaining+280toàncampaign,giữmethod/detector/appfailure;
 operational/harnessanomalydừng,khôngretry. NoH/noL+Clockcònchờpilot;
 khôngtựmởfull/ablation.

## Phạm vi / việc tay

Userđãchạysetuprootthànhcông;khôngcầnlệnhrootkhác.
Lỗi bước nào dừng bước đó;khôngapplychồng. Locks mất sau reboot.
Exp1SPEdừngsauF/D,A→Pchờ;Exp2–4khôngchạymới. Khôngđọcarchive.
Env/credentials/cache/rawbulkngoàiGit;thayđổiGitcósẵnngoàiphạmvigiữnguyên.
