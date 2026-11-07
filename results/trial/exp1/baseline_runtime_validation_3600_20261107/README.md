> **Trạng thái mới 2026-11-07 13:00:** đãpause theo user để tắt máy.
> Validation14/14đủ,official0/chưamanifest. UserxácnhậnKaggleđãxong;
> empty-groupwaitbêndưới là cấu hình cũ đặt sai,đãbỏ,42regressiontestsPASS.
> Khôngrestartphépđo;đọcbàngiaotrướcresume. Raw/sourcefreeze giữ nguyên.

# Baseline runtimevalidation14 → fresh official — 2026-11-07

Job `rcd-exp1-baseline3600-pipeline-20261107`,supervisorPID154424,deliveryqueue.
State `/home/odixe/.codex/long-jobs/jobs/rcd-exp1-baseline3600-pipeline-20261107/state.json`;
log[pipeline.log](pipeline.log),phasefile`pipeline_state.json`,[prelaunch](prelaunch.json).

1. Runtimevalidation14:6baseline scenarios +6matchedcontrols +echoIDseq/nosat
   baseline/control. Trialonly;method/deception/app/detectorfailures giữ,không
   selecttrênsuccess. Requirecompleteartifacts/source/resources/DAQ/ICMP;
   bấtkỳoperationalexclusion chặnadvance,khônggiấubằngreplacement.
2. Khi14đượcaudit,đợi `rcdkaggle.slice/cgroup.events`populated0;khôngkilltasks.
3. Chạy [freshbaseline20/cell](../../../official/exp1/paper_baseline_3600_20261107/README.md)
   280lượt. --require-kaggle-empty chặn ởcampaignstart vàtrước/sau từnglượt
   nếuKagglelocalcòntask. Khôngđòithêmuserapproval đãcó,tránhchạylúcIOnền
   chưakếtthúc. Khôngimportoldraw/trial.

Profile3,6GHz/rootexclusive2–7/RAM9min=max/noswap/CPU2GiB+6GiB+1GiB,
images/WARNING30/rule/payload/pacing/load/metric chung giữ. Samebaselineauthor
engine,khôngT/H/L/Clock. Source/CPU-RAM/IRQ/partition/budgetlưuvàkiểm trước/sau.
100relatedtestsPASS trước launch,quietguard/pipelineorder/drift/noselectmethod
vàkhôngchevalidationexclusionđãkiểm. Khôngbuild/perf/sourceeditkhiđo.
