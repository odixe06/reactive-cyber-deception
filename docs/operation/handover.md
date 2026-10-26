# Bàn giao — dừng theo yêu cầu user, 2026-10-27 00:07 UTC+7

**Không còn job chạy.** User yêu cầu hoàn tất việc đangdở, tổng hợp context rồi
kếtthúc phiên. Đã chốt báo cáo/guards/test/raw cho đợtPi4; không mở trialmới.
Lab/controller/IDS đãdừng, Dockerdaemon giữ. Không cần thao tác tay hiện tại.

## Ngữ cảnh phải giữ

UserkhôngcóPi, yêu cầu tìm cấu hình trênPC càngbám bài càngtốt, muốn so hai mức
1.5/1.8GHz. [Thông số chínhthức/khả năng mô phỏng](../paper/pi4-hardware-profile.md):
Pi4bốnCortexA72/4GB, xungtùyrevision/firmware; bài không nêuxung. Không quyđổi
GHz thẳngsangquotaIntel hoặc coiTCG làcycleaccurate.

Đợt hiệu chuẩnpublicbenchmark **bịbácbỏ** doactualworkers4vs1. Không có cấu hình
Pi1.5/1.8GHz đãhiệuchuẩnhợp lệ và không đủcăn cứ xếpprofilenào gầnpaperhơn.
Không tiếp tục bằngquota0.30/.36 nhưGHzthật. Không thay official.

## Artefact đã hoàn tất

- [Rolelimitsprobe](../../results/trial/exp4/pi4_role_limits_20261026/README.md):
  Compose/runtimeprobe4hostcore/4GiB/no-swap đạt, chưaRyu/networkExp4,
  không thểgọilà4coreARM/PiOS. Khôngápdefaultstack.
- [Sharedtrialbịbácbỏ](../../results/trial/exp4/pi4_indirect_calibration_20261026/README.md):
  10CPUbenchmarks (1baseline+9capped), 4networkrun giữraw. sbc-bench3EgS/3Gia
  Pi4Rev1.1/1GB/armhf/Buster/7zip16.02, firstworkers4vs1; taskset/100%CPU
  khôngchứngminh1worker. Đãkiểmdict24chung nhưng thiếuheaderworker trước chạy.
  Compression/decompressioncũngkhôngkhớp. reference_validation.valid=false.
- Frozenprofileownroots
  [1500label](../../results/trial/exp4/pi4_1500_indirect_20261026/README.md),
  [1800label](../../results/trial/exp4/pi4_1800_indirect_20261026/README.md):
  thựcquota0.46/0.50/Ecore8/4GiB/no-swap, lab+IDS12–15ngoàiRAMbudget.
  Mỗiroot1normal+1sat, khôngđủ3/case. Cả4đủ120reply/alert100/cut101/0loss/
  RST/retrans/IP-MAC-TTL-header giữ. RTTnormal155.536/155.758ms,
  sat345.413/328.265ms; không dùngsoPiGHz. Userdừngsau4, khôngresume12cũ.
- Khi phát hiệnmethodflaw, dừngmởrộng/đểchildrunhiệntạixong rồi interruptparent;
  network_sessionexit−2 cóchủđích, clockOK/0step. Lượtsatquota0.50 cósamplergap43s,
  resourceprofilemarked irregular/incomplete; controller/RTTraw vẫnđủ.
  Đây khôngphải sự cố suspend/mạngngoài, không ghi incidents.
- Sourcepre-network ởsource/, finalguard ởsource_final/. RawPCAP localignored,
  evidence14filehash/mỗiprofile; reference/raw hash/imageID đủ.

## Guard / kiểm cuối

- `scripts/validate_pi4_references_20261026.py` rejectactualworkers4vs1,
  testsactualrawreject/fixturematchedaccept. Guard chỉcheckworker, khôngthay
  việc ràtoànmetadata khi tìmsource mới.
- `scripts/calibrate_pi4_cpu_20261026.py` và
  `scripts/run_pi4_indirect_trials_20261026.py` cốýexit1 trước tạoCPUbenchmark/
  stack với referencecũ. Không bỏguard/sửaheaderraw/đổiN đểresume.
- `scripts/summarize_pi4_indirect_20261026.py` đọc4runhiệntại, đánh dấuinvalid
  frequency mapping vàsamplingcoverage; exit0. Khônglaunchnetwork.
- **82tests pass2.25s**. Đãsửaarchivebasename gâypytestimport-file-mismatch,
  giữfailurelog; snapshot không còn tênpytestcollect. LocalMarkdownlinksPASS,
  staged137evidencefiles không>45MiB/secretpattern. Không `.env`/credentials.
- Sourcecommit71b762e, evidence dc40294; docs/push cuối xemgitlog vàHEAD/origin.
  CONTEXTlocal làindex, AGENTS/CLAUDE đãcórulecheckpoint50%/trướccompact.

## Phiên sau chỉ tiếp khi user yêu cầu

1. Tìmrawbenchmark mới cùngversion/actualworkers/affinity/bitness/dictionary/
   clockverified cho1.5/1.8; đối chiếucomponent vàpacketpathnếucó. Không đủ
   sourcephảighi thiếu, khôngfitquota bằngFig8. UserkhôngcóPi, khôngyêucầulại.
2. Chỉ khisource hợp lệ tạotrialrootmới/matchedplanmới, khôngresume4runfrozen.
   Khớpbenchmarkchung vẫn không chứngminhPiRyu/wholeOS/NIC/memory/thermal.
3. Các vấnđề chung vẫn ở [analysis](../analysis/performance-root-causes.md):
   TLSKS/controlnoise; ICMPgeneratorcost/jitter; Exp2blockingpause/Ncampaign;
   Exp3entity/diversity. Đợttrước15networkrun ởsessionlog, khôngchạy lại.

Officialđanggiữ: Exp2ACK N3; hybridLlama/gpt/Qwen2×1000; Geminibaselineđủ;
constrainedkhôngchọn. Full100networkcampaignvẫnchưađủ. KhôngGPUjobmới/kerneldangdở
trong phiênPi4; khôngchấm/sinh lại cácLLMcohortđãđủ.
