# Bàn giao — 2026-11-07T23:42:37.111403+07:00

**Chuẩn bị thử cap3,4GHz theo yêu cầu mới; officialN0.**
User cho chẩnđoán/thửkhóakhác,đãretargetsudo3400;readback16policy/CPU-RAM/
IRQ/partition/images/budgetPASS.272testsPASS. Chưalaunch24mới;pushcode/protocol
trướckhifreeze. Giữngưỡng±1%,N6pair/case/seed/proxy/workload/metric;khôngretry.
[Plan](../analysis/exp1-kernel43-cap3400-20261107.md). Canonicalbaseline3600giữ,
trialexpectedpolicychỉoverride6max3400;khôngđổiCPUhost/governor/EPP/C-state/NTP.
Không measurementprocess/stressor còn chạy;3containerRunningfalse/OOMfalse.

## Kết quả kiểm nghiệm kernel43

- Job `rcd-exp1-kernel43-isolation24-20261107` failed23:39:51 do CIgate,
  khôngphảiharnesscrash.24/24 complete,12pairs; [audit](../../results/trial/exp1/isolation_kernel43_20261107/audit.json).
- 62SHA snapshot+active đúng; recompute24rawintegrity/metrics/operationalchecks và
  cả6pairedCI khớp. CPU/RAM9noswap/IRQ/rootpartition/images/16policy/budget fixed.
  Mọi blockingruntimecheck đạt; khôngtimeout/guardabort/labswap/OOM/replyloss/
  DAQdrop/captureloss. Record-onlythermal23false khôngphảilýdochặnjob.
- 5/6endpoint CI95% nằmtrong±1%. **One/sat RTTp99:** ratio1,00641488,
  CI95%[1,00229710;1,01260265] = [+0,230%;+1,260%], vượtbiên1%.
  Pair2 +2,126% (154,785→158,075ms); giữmọimẫu,khôngdrop/đổiN/retune/retry.
- Chưađủkếtluận kernel43 gây lệch;N6paired hữu hạn,ngoạitải/điện/LLC/DRAM
  vàthờiđiểmboot còn giới hạn. Khônggọikhóatàinguyênthấtbại haymiễnnhiễumọitải.
- [Sensitivity](../../results/trial/exp1/isolation_kernel43_20261107/sensitivity.json), [log](../../results/trial/exp1/isolation_kernel43_20261107/pilot.log).
  State `/home/odixe/.codex/long-jobs/jobs/rcd-exp1-kernel43-isolation24-20261107/state.json`.
  Queuefailed đãxửlý;khôngphéprelaunch từnotification này.

## Việc tiếp

1. Pushhelper/runtime/protocol/tests/diagnosisdocs đãkiểmtrướccohortmới.
2. Launchfresh24cap3400qua long-jobs/taskset8–15/inhibit,sourcefreeze/rootmới,
   diagnosticreport/gate6CIgiữ. Khôngnhập24cũ/khôngauto-nextcap.
3. Completionauditraw/62source/policy/alloc/infra/CI/cleanup;failthìdừngbáouser.
   Nếuđạt chọnprofilechung rồivalidation14→audit→freshofficial280.
4. BaselineN0;trial3400khôngtựnhậpNofficial. NoH/noL+Clockcònchờ.

Rawkernel42đãxóa theo user;[receipt](baseline-reset-20261107/README.md),Nnew0,
khôngcontinuation182. Kernel43locksđãapplycùngboot,khôngapplychồngsnapshot.
Cohort3600sourcefreeze giữnguyên;activehelper/runtime/protocolđãthêmcandidate3400 saukhipilotcũdừng,khôngghiđèbằngchứngcũ.

## Phần việc khác

Exp1 mã hóa đang dừng sau pilotF/D; A rồiP chưa chạy. Trạng thái, giới hạn và
việc tiếp ở [exp1_spe](../../experiments/exp1_spe/README.md).
Exp2–4 chưa có yêu cầu chạy mới; historicalcohort giữ trial theo registry.

## Việc tay / phạm vi phiên

Hiện không cần user thao tác tay. Sau reboot mới cần 5lệnh ở runbook;
không đổi bootdefault hay quay kernel42 nữa. Không đọc/đụng `archive/`.
Push chỉ source/config/tests/docs/instructions và provenance/summaries cần thiết;
không `.env`, credentials thật, cache, VM hoặc rawbulk. Dữ liệu local khác giữ nguyên.
