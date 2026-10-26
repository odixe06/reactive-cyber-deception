# Bàn giao — dừng theo yêu cầu user, 2026-10-26T16:09:04+07:00

User nhắc lại: hoàn thành task đang chạy, tổng hợp tài liệu và **dừng phiên**.
Không mở trial/kernel mới; chỉ tiếp khi user yêu cầu. Đọc
[phân tích nguyên nhân](../analysis/performance-root-causes.md),
[bài học](../lessons-learned.md), [kết quả](../results.md),
[trialmap](../results-trial.md), [đối chiếuPDF](../paper/measurement-clarifications.md).
CONTEXT.md local là chỉ mục, AGENTS/CLAUDE cùng rulecheckpoint50%/trướccompact.

## Runtime lúc đóng

- **Mọi runner/generator/watcher local đã kết thúc.** Docker lab/controller/IDS
  đã dừng; daemon không dừng, không tác động dự án khác.
- **Cả6kernel mới COMPLETE,6pull exit0, coverage/import/render đã kiểm.**
  Qwenfaithful/hybrid mỗi nhánh2×1000; constrainedLlama/Qwen2×100/model.
  Không có kernel dự án còn chạy. Owner/ID/lầnpush/pull tại
  [ledger](kaggle-runs.md); nguồn thật ở experiment.json/status_before_close.json/
  pull_status.json/coverage_audit.json của từngtrial.
- **Chưa launch scorer/chưa có FC/CC/SS mới** vì user yêu cầu dừng. Không
  promote Qwen/constrained hoặc đưa pilot thayfull. Không cần sinh lại.
- NativeUbuntu7.0.0-38-generic/tsc. Host suspend14:05:52→15:15:37 làm
  directkernel fullclock_ok=false/step4181.069s; journal/CSVgiữ đủ.
  Không đổi NTP/clocksource. Giờlocal còn có suspend15:45→15:53 sauđó;
  đây là sleep thật, không quay lại lỗiWSL.
- Hạn cũ15:33 đã qua do thời gian máy ngủ; user đã yêu cầu dừng, không tự
  suy thêm ngân sách. Hiện không cần thao tác tay.

## Kết quả / giới hạn đã lưu

1. ICMPproactiveOVS+IDS:3cặp, control3/3connectfail; treatment3/3 alert100/
   cut101/no loss/RST, RTT151.711ms/Δ1.188ms. HostCPU~63.92%, costIDS/lab
   chưa tách và achievedofferedrate khác: **giữtrial**, không gọi Pi tươngđương.
2. CUBIC/FQfunctional vàTh~49.7Mbps đạt nhưngKSmin3.915e−135. BBRallendpoint
   dumpđạt/restorebindfail; **khônghandover**, không cómetricpostredirect hợp lệ.
   Chưa chứng minh BBR là nguyênnhân. Public-onlyBBR chưa làm, CLI chưa thêm.
3. Directkernel:5cặpboot-only4.0274→3.1886s(−20.83%), clockđạt;3cặpfull
   hoàn tất nhưng suspend làm controlr2RTT~4184s, **khôngpromote**. Sourcekernel/
   initrd từimageoptimizedcũ; coldboot/CoW/2048MiB/1vCPU/hai probe giữ nguyên.
4. Qwenfullraw/renderđủ. Strictfields lỗi8/3doc; model-fieldfraction94.38/94.26%.
5. Constrainedpilot:JSONparse **397/400**, baJSONdở đều finishlength;
   strict còn lỗi duplicate/originaloverlap. Llama fieldfraction tăngnhẹ,
   Qwen giảm từ~94.7–94.9 xuống~87.2%. Macro chưachấm, không chọn.
6. Fieldauditfullhybridcũ:PHONEuniqueLlama4.6–5.95%, gpt14.85–16.3%, Faker100%.
   Heuristictype không phải countryvalidator/metricpaper; cardformatkhôngnhận
   dạng đánhunchecked. Không outputrawPII trongaudit.
7. Exp2async vàExp4CFStrialphiêntrước đãanalyze, giữtrial:asyncRTT159ms nhưng
   cut122–128; CFSsatloss/khôngcut. Scopeaudit96.6–99.5%period bịthrottle.
8. Prototype reactiveICMPcache **CHƯA CHẠY**; implementation.patch/config đặt
   riêngtrial, đãgỡ khỏicontrollercore và build lại image. Script từ chối chạy
   khi configchưa cài. Không claim method này thành công.

## Official giữ nguyên

Exp2maskISO+repack đã chọn trước:3pairedfull readiness5.859→3.877s,
root results/official/exp2/no_honeydata_wait/. Không gộp native/WSL.
Exp3Gemini baseline đãđủ/chấm2×1000, khôngsinh lại.
FullLlama/gpt renderer/parser/Faker/style đãpromote ở
results/official/exp3/fields_sentence_style/,33filehashnguồn;
Faker-style ngang/hơnhybrid, không quy tăngđiểm choLLM. Baselinev2 giữriêng.
TLS cònKSfail; CPU/RAMscope/Pi vàsamplingKS từbài chưa rõ; campaign100chưaxong.

## Mã/test mới

- KS integerUS/NSticksfix và regression, samplingaudit32937Dtest khớpSciPy;
  đổi precisionkhông làmTLS đạt toànbộ.11nativeprofile reanalyze, CSVfloatcũ
  giữ analysis_epoch_float/. OfficialWSL chưarecompute hết vìthiếucontrolPCAP.
- Analyzer Exp1/4 khôngcrash connectfail; loss=planned−successful tính cả
  chưa gửi/EOF.3regression đỏ→xanh, rawfailures vẫn xuấtaggregate.
- Watcher chỉ gỡjob khi terminalrõ và pullthànhcông; DNSunknown/pullfail sẽretry.
  Regression đỏ→xanh. Test toànbộ **72pass** trướcđóng, logs được lưu.
- OptionalICMPproactive/BBR/directboot đã thực thi trongtrial; default baseline
  không đổi. Không thêm sourceprototype chưakiểm vàocontroller.

## Bước tiếp theo, CHỈ khi user cho tiếp

1. Đọc README/manifests/logs của Qwenfull/constrained. Chỉ build/pushscorer
   Kaggle, require1000(full)/100(pilot), matchedID và controlrenderer/Faker/
   faithful cùngruntime. Giữ metric/rulehash, báo coverage/fallback/length/diversity.
2. Rerun directkernelfullpaired khôngsuspend nếu muốnchọn; không dùng controlr2
   hoặc chọn riêng treatmentcũ. Giữ boot-only riêng, công bố kernel/initrdfootprint.
3. Tách costICMP method bằng ScopeMonitor vàDAQdrop/rate; reviewprototypecache
   trướcapply/build/chạy. Không chạy thêm chỉđể tăng N nếu causal/costchưa rõ.
4. Nếu tiếpTLS, cần controlnoise/samplingauthor; BBRpublic chỉ làhướng chưakiểm,
   CRIUbindrace cầnrepro. Không đổiKSthreshold/minp để tuyên bốđạtbài.
5. Git: source265afc5, evidence695d0b3, officialExp3d2ff49c; commitdocs cuối
   xem gitlog/status. Các thayđổi đãtáchcommit, không reset dữliệu. Credential/env/agents/context
   giữ local/ignored, không co-author. Quyếtđịnh/lessons vàmọi artefacttrialđãlưu.

Python: /home/odixe/Tools/miniconda3/envs/rcd/bin/python. PATH thêm env/bin
choKagglehelper. Process-scoped account, không đổi global login. Backupcache
13.29GiB đãxóa theoquyền cũ saurestore/hash; privateRelease cònnguyên.
