# Bàn giao — 2026-11-07T23:42:37.111403+07:00

**Đã dừng: kernel43 chưa qua timinggate; không retry/validation14/official.**
User yêu cầu bất thường thì dừng; source/ngưỡng/profile không tự đổi.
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

1. Giữdừng vàbáouser: blockingcondition làtiêu chíCIp99chưađạt,khôngphảithiếu
   sudo/credentials/artifact. BaselineN0,validation14chưabắtđầu;raw24giữnguyêntrial.
2. Chỉchạyphépđomới khiuserchốthướngchẩnđoán;khônglặppilotđếnpass,khôngnới
   biên1% hoặcgiảmcap/đổikernelâmthầm. Cóthểđềxuấtdiagnostic phânbiệt tailtiming/
   sharedload nhưng khônghứanguyênnhânkhichưathử.
3. Nếuprofilemớiđượcchốt vàkiểmnghiệmđạt: validation14→audit→freshbaseline280;
   pushsource/configtrướcofficial. Methodfailuresvẫnlàoutcome,khôngchọnđiểmđẹp.

Rawkernel42đãxóa theo user;[receipt](baseline-reset-20261107/README.md),Nnew0,
khôngcontinuation182. Kernel43locksđãapplycùngboot,khôngapplychồngsnapshot.
CheckpointcodeGitHubdf6d6f7 đãpushtrướcpilot;chỉdocs/evidence đổi trongphiên này.

## Phần việc khác

Exp1 mã hóa đang dừng sau pilotF/D; A rồiP chưa chạy. Trạng thái, giới hạn và
việc tiếp ở [exp1_spe](../../experiments/exp1_spe/README.md).
Exp2–4 chưa có yêu cầu chạy mới; historicalcohort giữ trial theo registry.

## Việc tay / phạm vi phiên

Hiện không cần user thao tác tay. Sau reboot mới cần 5lệnh ở runbook;
không đổi bootdefault hay quay kernel42 nữa. Không đọc/đụng `archive/`.
Push chỉ source/config/tests/docs/instructions và provenance/summaries cần thiết;
không `.env`, credentials thật, cache, VM hoặc rawbulk. Dữ liệu local khác giữ nguyên.
