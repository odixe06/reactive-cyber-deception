**Dừng2026-11-11T07:48:47:hostpolicy driftlần2,lượt234new/block10.**
Rawprefixblock5–9=210auditPASS,cộng168ancestor=378/N9cell,bootN4/N5.
Block10dở24lượt(23finalized+1rawcompleteexit0)giữở
[quarantine](../../../trial/exp1/runtime_exclusions/ablation_tstar_h_l_resume_20261111/block10_attempt01/exclusion.json),
khôngvàoN. [Partialaudit](partial_audit.json),[rawmetrics](partial_recomputed_metrics.json),
[diagnosis](failure_diagnosis.json),[checkpoint](pause_checkpoint.json).
Beforekhớp;afterCPU0–7max3697000kHz,currentCPU2–7max4500000kHz. Actorchưarõ;
thermaldactive/binarycócpufreqsetter làcapabilityevidence,chưaattribution.
User đã attach/kiểm tracer; probe3 và passive watch không tái hiện writer.
2026-11-11 user xác nhận dừng tracer/tác vụ GPU nặng và cho tiếp tục;
[root thứ ba](../ablation_tstar_h_l_resume462_20261111/README.md) chạy462/block10–20,
không đổi common profile/guard. Actor vẫn chưa xác định. Nội dung dưới là kế hoạch
lần resume đầu, không phải số lượt còn lại hiện tại.

# Continuation ablation sau reboot — 2026-11-11

Giữ168lượt/block1–4tại[parent](../ablation_tstar_h_l_kernel43_3600_20261110/README.md),
chạy672new/block5–20ởrootmới;18partialblock5cũquarantinekhôngnhậpN.
Khôngimporttrial/khôngrerun4blockđủ. Target840/N20cell;pairedcùngblock,
reportbybootN4/N16,khônggộpfreshfullreferencevàofull280cũ.

[Preflight](resume_preflight.json):actual3,6GHz/policy/CPU-RAM/IRQ/rootpartition/
budgetPASS,kernel/Python/packages/images/clocksourcevà59measurement/configsources
khớp;chỉrun.pyallowlistcontinuationchoablationstage. 316testsPASS.
IRQbare-numberaffinityprofilekhớpexact;identityIRQWiFi/Ethernet/GPUpermutation
nhưngmultisetaction/chip/name/type/affinitykhớp. Khôngbậtallow-irq-renumbering.

Command:`experiments.exp1.run --stage ablation_campaign --continue-from
results/official/exp1/ablation_tstar_h_l_kernel43_3600_20261110 --out
results/official/exp1/ablation_tstar_h_l_resume_20261111 --stop-on-operational-anomaly`.
Longjobs/inhibit/taskset8–15,cleanup3containerskhiend. Khôiphụcprofiledo user
thực hiện,khôngtựretryanomaly;guardkhôngđổi,methodfailuregiữoutcome.

`verify_continuation.py`bấtbiếnSHAtrongpreflight;completionchỉsaukiểm672new/
168parent/source/requiredartifacts/controlmapsvàcleanup. Marker
`EXP1_ABLATION_RESUME672_ARTIFACTS_COMPLETE`khôngthayfullrawreaudit;
`continuation_receipt.json`đánhdấurawauditpending. Notification→reaudit840/
pairedCI/Wilson/meanSD/failures/byboot→chốtmodulegiữsaucảtradeoff/hồiquy.
