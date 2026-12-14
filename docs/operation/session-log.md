## 2026-12-15 — Exp4 Pi 500 MHz baseline và Full

Chốt 500 MHz. Thêm `--arms` xen kẽ baseline/Full theo khối, thư mục con theo arm
và loại lượt theo cohort. Lần chạy đầu dừng do tên thư mục `_full`; chạy lại
10 khối, 40/40 hợp lệ, host restore. [Kết quả](../../results/trial/exp4/pi500_baseline_full_20261215.md).

## 2026-12-14 — Exp4 envelope Pi khóa, hai mức xung

Thêm `--mhz`, khóa `user.slice` 50% và guard xung. `pi_campaign.sh` chạy pilot và
6 cặp ở 600 rồi 500 MHz; 24/24 hợp lệ, host restore. [Kết quả](../../results/trial/exp4/pi_locked_20261214.md).

## 2026-12-14 — Exp4 envelope Pi 500 MHz

Khôi phục khóa host theo runbook. Thêm `pi_host.sh`/`pi_profile.py`, pilot ba
dải tải, chạy 3 cặp ở 220 request/s; 6/6 hợp lệ. Đã trả CPU2–5 về 3,6 GHz,
host policy khớp. [Kết quả](../../results/trial/exp4/pi_envelope_500mhz_pairs_20261214_203148/README.md).

## 2026-12-13 — Khởi động batch Exp4 Full hai tải

Setup host đạt trên kernel 7.0.0-48. Lượt đơn bị guard CPU ngoài lab loại
ở 10,13% sau workload. Khởi động 20 cặp Full ở 0 và 40 ICMP request/s,
đảo thứ tự theo cặp như baseline. Xem [job và output](handover.md).

Job dừng sau ba lượt có tải vượt guard CPU ngoài lab. Lượt không tải đầu tiên
đã nhận và khớp 9 SHA raw. Giữ cả bốn lượt bị loại ở `runtime_exclusions/`.

## 2026-12-13 — Gom hồ sơ xuất bản báo cáo

Chuyển hồ sơ Notion, LaTeX, hình và generator vào `submission/report/`.
PDF NT204 giữ trong gói nộp. Sơ đồ SVG và script biểu đồ đợt đầu chuyển vào
`archive/20261213-report-drafts/`. Giữ bộ skill trong `.agents/skills/`.

## 2026-12-13 — Rà dự án và gom demo

Đã chuyển hướng dẫn, script và 10 lượt demo vào
[submission/demo](../../submission/demo/README.md). Đối chiếu SHA-256 của
336 file dữ liệu. Kiểm 432 test, cú pháp code/cấu hình và 13 chế độ xem
offline. Docker daemon đang dừng. Xem [bàn giao](handover.md) trước khi quay.
Cập nhật hướng dẫn Kaggle theo helper hiện hành. Lưu ba bản hướng dẫn
huấn luyện cũ trong archive cục bộ.

## 2026-11-29 — Rà soát cuối báo cáo

Sửa lỗi gõ và chuẩn hóa nhãn, số liệu khớp nguồn. Hồ sơ cục bộ `submission/report/publication.md#đợt-22-2911`.

## 2026-11-29 — Sửa demo Exp4 chờ CPU ngoài lab

- Take `exp4_sat_kl3gpfcz` đạt guard nhiệt 41°C, chờ CPU ngoài lab
  khoảng 230 giây, mẫu cuối 13,1%, rồi bị ngắt trước workload.
- Demo giữ guard nhiệt và profile, ghi CPU ngoài lab vào kết quả.
  Bỏ chờ và loại lượt theo ngưỡng 10% dành cho campaign. Kiểm bằng
  tải 13,1% mô phỏng. Take `exp4_sat_hdgkgk_c` vào workload rồi
  bị guard nhiệt dừng tại 100°C. Thông báo nay ghi nhiệt độ và ngưỡng.

## 2026-11-29 — Chuyển demo Exp3 và Exp4 sang live

- Exp3 sinh một memo từ một yêu cầu Gemini; take `exp3_live_gpaz36ax`
  đủ 17 trường model, không fallback. Terminal 4 đối chiếu kết quả mới.
- Exp4 chạy riêng một lượt tải nền; take `exp4_sat_gfk5h528/one_sat_r1`
  nhận 120/120, RTT 159,82 ms, CPU 37,76% quota, handover cổng 2.

## 2026-11-29 — Chuẩn bị clip Exp4 baseline PC

- Thêm [kịch bản Exp4](../../submission/demo/exp4-resources.md) với bốn terminal,
  so sánh Normal và Saturated theo bản ghi đã audit.
- Kiểm bốn lệnh, 40 dòng tổng hợp và 18 SHA raw của hai lượt minh họa.

## 2026-11-29 — Chuẩn bị clip Exp3 honeydata

- Thêm [kịch bản Exp3](../../submission/demo/exp3-honeydata.md) với bốn lệnh Python
  hiển thị dữ liệu gốc, bản che, honeydata và đối chiếu từng trường.
- Kiểm SHA generation/metrics và chạy đủ bốn lệnh với memo d0000.

## 2026-11-29 — Chuẩn bị clip Exp2 PREPARE

- Thêm [kịch bản prepare_70](../../submission/demo/exp2-prepare.md) cho một khối trial,
  mô tả cấu hình và bằng chứng cho PREPARE, handover integrity, reply và RTT.
- Kiểm lệnh và viewer bằng log mẫu. Take live để user chạy khi quay.

## 2026-11-29 — Dàn lại báo cáo một cột

Bản thảo Elsevier 12 pt có 36 trang, đủ bảng, hình và trích dẫn. Hồ sơ cục bộ `submission/report/latex/README.md`.

## 2026-11-29 — Chuẩn bị clip Exp1 mã hóa

- Thêm [kịch bản SSH-in-TLS B1](../../submission/demo/exp1-encrypted.md) với mục tiêu
  kiểm tra, bốn terminal và lời thoại đọc liền mạch.
- Kiểm cú pháp, chế độ xem bằng log mẫu, host policy và CPU affinity.
  Take live để user chạy khi quay.

## 2026-11-29 — Chuẩn bị clip Exp1 hai attacker

- Thêm [hướng dẫn và runner](../../submission/demo/README.md) cho một lượt Full `two/nosat`.
- Thêm bốn lệnh chạy và xem log, tự chọn thư mục take. Kiểm viewer với log mẫu, xác nhận Docker và các image pin sẵn sàng.

## 2026-11-29 — Bổ sung tiêu đề, topology và biểu đồ Exp4

Đã cập nhật Notion trước, giữ mục 5 và 6 của user, đồng bộ LaTeX. Hồ sơ cục bộ `submission/report/latex/README.md`.

## 2026-11-29 — Xuất báo cáo LaTeX

Bản Elsevier hai cột biên dịch thành PDF. Đã đối chiếu bảng, ảnh và trích dẫn. Hồ sơ cục bộ `submission/report/publication.md#bản-latex-2911`.

## 2026-11-29 — Sửa trích dẫn và cách ghi chỉ số trên Notion

Đã cập nhật nguồn, Hình 11 và các đoạn chỉ số liên quan. Hồ sơ cục bộ `submission/report/publication.md#đợt-19-2911`.

## 2026-11-29 — Rà cuối báo cáo Notion

Đã đối chiếu bảng, ảnh, phạm vi đo và nguồn trích dẫn. Hồ sơ cục bộ `submission/report/publication.md#đợt-18-2911`.

## 2026-11-29 — Đổi tên cơ chế thành bàn giao toàn vẹn

Đã cập nhật nội dung, bảng và ảnh. Hồ sơ cục bộ `submission/report/publication.md#đợt-17-2911`.

## 2026-11-29 — Đổi tên Entity Registry trong Exp3

Đã đổi tên trong nội dung và ảnh. Hồ sơ cục bộ `submission/report/publication.md#đợt-16-2911`.

## 2026-11-29 — Đổi tên Handover Integrity

Đã đổi tên trong nội dung và ảnh. Hồ sơ cục bộ `submission/report/publication.md#đợt-15-2911`.

## 2026-11-29 — Nêu tên, hoạt động và mục tiêu của từng cải tiến

Đã sắp lại đoạn cải tiến theo cơ chế và đồng nhất năm biểu đồ.
Hồ sơ cục bộ `submission/report/publication.md#đợt-14-2911`.

## 2026-11-29 — Ghi tên cấu hình trực tiếp trên biểu đồ

Thay sáu ảnh trên Notion, giữ nội dung user đã cập nhật.
Hồ sơ cục bộ `submission/report/publication.md#đợt-13-2911`.

## 2026-11-29 — Đưa đối chứng bỏ cơ chế vào từng thực nghiệm

Đã chuyển năm cặp hình và bảng, bỏ mục 4.6 và xác nhận các chỉnh sửa
của user còn trên trang. Hồ sơ cục bộ `submission/report/publication.md#đợt-12-2911`.

## 2026-11-29 — Sắp lại cấu hình, cải tiến, kết quả và đánh giá

Đã sắp lại Exp1-4 trên Notion, kiểm số liệu bảng, công thức và thứ tự hình.
Hồ sơ cục bộ `submission/report/publication.md#đợt-11-2911`.

## 2026-11-29 — Nêu đóng góp theo từng thực nghiệm trên Notion

Đã bổ sung cơ chế và số đo kiểm chứng, rút phần đóng góp Exp4 còn một
câu về cấu hình tái dựng. Hồ sơ cục bộ `submission/report/publication.md#đợt-10-2911`.

## 2026-11-29 — Gộp sáu ô Exp1 vào Hình 5

Cột RTT, RAM và CPU căn theo hai điều kiện tải. Đã đọc lại trên Notion.
Hồ sơ cục bộ `submission/report/publication.md#đợt-9-2911`.

## 2026-11-29 — Sáu biểu đồ đường Exp1 theo Fig. 4

Thay ba biểu đồ cũ bằng sáu ảnh RTT, RSS và CPU của bản cải tiến. Kiểm
raw và thứ tự ảnh trên Notion. Hồ sơ cục bộ `submission/report/publication.md#đợt-8-2911`.

## 2026-11-29 — Chọn nhóm duy trì đặc trưng TCP cho báo cáo

Thay Trường hợp 1 bằng đối chứng bỏ T và Clock. Thêm hai biểu đồ đường
so tải ICMP của bản cải tiến. Hồ sơ cục bộ `submission/report/publication.md#đợt-7-2911`.

## 2026-11-29 — Đổi tên bản cải tiến và dọn ảnh báo cáo

Đã cập nhật nhãn và cách viết hoa trên Notion. Dọn 13 PNG báo cáo đã
được thay. Hồ sơ cục bộ `submission/report/publication.md#đợt-6-2911`.

## 2026-11-29 — Đồng nhất thuật ngữ báo cáo Notion

Đổi tên mục 4.1 và đồng nhất nhãn trong văn bản, bảng và 8 biểu đồ.
Hồ sơ cục bộ `submission/report/publication.md#đợt-5-2911`.

## 2026-11-29 — Đối chiếu và chỉnh báo cáo Notion đợt 4

Đã đối chiếu trang user chỉnh với dữ liệu official, sửa phạm vi và định nghĩa
số đo, chuẩn hóa bảng và thay các biểu đồ nhiều panel. Readback khớp.
Hồ sơ cục bộ `submission/report/publication.md#đợt-4-2911`.

## 2026-11-29 — Báo cáo Notion đợt 3 và bộ skill viết báo cáo

Viết lại trang theo đủ đề mục bài gốc, vẽ lại 7 hình bằng draw.io, thêm 5
biểu đồ matplotlib và hyperlink cho 35 tài liệu tham khảo. Đóng gói quy
trình thành skill `/paper-report` và 4 skill con. Không chạy thêm thí nghiệm.
Hồ sơ cục bộ `submission/report/publication.md`.

## 2026-11-27 — Báo cáo cuối kỳ trên Notion

Viết báo cáo theo cấu trúc bài gốc từ campaign official, vẽ 7 sơ đồ từ cấu
hình thật và upload 10 ảnh. Không chạy thêm thí nghiệm.
Hồ sơ cục bộ `submission/report/publication.md`.

## 2026-11-22 — Chuẩn hóa cấu trúc và đồng bộ GitHub

Chuẩn hóa 5 README experiment, gom 26 receipt, dọn 309 file sinh tạm và xóa
bản đề xuất cũ đã được thay bởi quyết định và protocol. 429 test PASS.
Giữ root campaign, kiểm link tài liệu và backup 1.626 file ngoài Git.
[Hướng dẫn khôi phục](backup-20261122-evidence/RESTORE.md).

## 2026-11-22 13:16 — Exp4 baseline PC hoàn tất

Hai job exit 0, đã chạy lại audit 40 lượt, 360 SHA raw, 34 SHA source,
profile/guard trước và sau. Stack đã dừng.
[Kết quả](../results.md#exp4--baseline-pc), [phát hiện](../findings.md#exp4--baseline-pc-quota-013--2026-11-22).

## 2026-11-22 12:07 — Exp4 baseline PC

Đọc §4.5 và thử quota 0,13 từ Geekbench 6.7.1 cùng single-core recipe.
Dựng runner từ baseline Exp1 và Listing 1, giữ host lock Exp2. Test liên
quan 43 PASS. Pilot 1.000 request/s không kết nối, 25 chưa bão hòa, 50 thiếu
reply. Pilot 40 dừng do 100°C, lần thử lại đạt 97,42% quota, 120 reply và
đúng mốc 100. Mở job 20 cặp, source/images/boot đã khóa.
[Bàn giao](handover.md), [catalog trial](../../results/trial/README.md).

## 2026-11-22 05:48 — Exp2 hoàn tất 280 lượt

Job 68647 exit 0 và có EXP2_COHORT_COMPLETE. Audit 28 lượt mới, replay
280 metric, kiểm 9.360 SHA prefix và 54 SHA source, ghi 1.040 SHA raw mới.
Khối 20 loại 5 lượt vì 14,10% tải, invocation attempt kế sau 205,03 giây.
Tổng 102 lượt loại vận hành và 12 lượt khối dở ngoài N. Báo cáo gộp
N=20/arm, theo boot/kernel và đối chứng ghép đã công bố local. Lab đã dừng.
[Report](../../results/official/exp2/full_ablation_combined280_20261122/REPORT.md).

## 2026-11-22 05:03 — thử nối Exp2

User yêu cầu thử lại sau timeout. Kiểm boot, khóa, source và hai lượt đã lưu.
Nối cùng root từ checkpoint, PID 68647. Cap 5, cooldown 180 giây và guard giữ
nguyên. [Bàn giao](handover.md).

## 2026-11-22 04:48 — hết admission Exp2

Job 58809 dừng trước lượt 3 sau 900 giây, tải 15,5%. Audit lại 2 lượt,
PCAP/replay/guard, 9.360 artifact SHA và 54 source SHA đều khớp.
Còn 26 lượt. Dừng stack, đo lại 14,33%/10 giây. Chờ giảm tải.
[Bàn giao](handover.md).

## 2026-11-22 04:32 — áp 5 attempt/khối Exp2

Lượt 2 qua admission 2,5% và hoàn thành với housekeeping 9,68%. Dừng job
55025 tại khoảng chờ giữa lượt để áp cap mới, giữ hai lượt đã replay metric.
Chỉ đổi cap và SHA runner trong manifest, lưu phiên bản cũ. Cooldown 180 giây
và ngưỡng guard giữ nguyên. 32 test PASS. Nối job 58809. [Bàn giao](handover.md).

## 2026-11-22 04:25 — nối Exp2 với cooldown

User giữ 3 attempt/khối, thêm 180 giây sau loại vì tải và yêu cầu chạy lại.
Launcher bổ sung thời gian chờ trước guard nhiệt và housekeeping. Runner,
manifest và checkpoint khớp source/profile cũ. 31 test PASS. Job 55025
đã xác nhận EXP2_PRESERVED. Admission chạy theo ngưỡng cũ. [Bàn giao](handover.md).

## 2026-11-22 04:12 — kiểm lại sau thông báo job Exp2

State và log cùng xác nhận timeout admission. Kiểm lại raw lượt đã lưu,
9.360 artifact SHA, 54 source SHA, boot, khóa và image IDs đều khớp.
Tải housekeeping 15,23%/10 giây. Chờ giảm tải để nối 27 lượt.

## 2026-11-22 — nối Exp2 trên kernel 44 và chuẩn hóa tài liệu

Journal xác nhận round4 dừng khi tắt máy giữa direct_boot/r19. Giữ 252 lượt
khối 1–18. 97 lượt loại vận hành và 12 lượt khối dở ngoài N. User đồng ý kernel
44 và xác nhận EXP2_HOST_READY. Source 54 SHA, prefix 9.360 SHA, image IDs,
golden image, Python packages, lock/policy/budget và 27 test PASS. Launch job
28 lượt khối 19–20 với guard tải và nhiệt đã khóa. Lưu lượt đầu, audit PCAP,
metrics, guard PASS. Admission lượt kế hết 900 giây ở 15,7%, đo lại 15,05%.
Lab đã dừng. Chờ giảm tải rồi nối 27 lượt cùng root/boot.
Xem [bàn giao](handover.md) và [audit round4](receipts/exp2/exp2-round4-interrupted-20261122-audit.json).

Chuẩn hóa index Exp1 plaintext/mã hóa, Exp2, Exp3, Exp4 và đường dẫn lượt đo.
Cập nhật context, restart và links official hiện hành. Raw giữ đường dẫn gốc
để kiểm provenance. Chi tiết tại [cấu trúc kết quả](../../results/README.md).

## 2026-11-18T03:53:00.705588+07:00 — kiểm lại/nốiExp2round4

252valid/replayguard/source/prefix9360SHA PASS;hostlock/policyPASS,CPU47°C,housekeeping17,19%/10s. Ownerchotiếpsaucapkhối19;đợtmới3attempt/khối19–20,target28,95excludedgiữ. Longjob82220queueauto/chờquiet<=10%;khôngsửamethod. Exp3đãhoàn tấtkhôngđộng.

## 2026-11-18 — canonical4LOOhoàn tất56cells

4kernelCOMPLETE/pull80file0missing;56cells×1000/scorerc0/encoder/meanCSV/sourceSHA PASS. Import/publish112links,32pairedrows,fullreplay8000,FakerN1. Modulequality:registrycollision172PHONE/248EMAIL+5inconsistent;PHONEnorm61collision;typed1PHONE/4EMAILinvalidmax. Sentence-styledeltaCC0.040812–0.222187,SS0;negative/zeroeffects giữ.8testPASS. Docs/ledger/registry/currentfullreportlinkupdated. KhôngjobExp3cònchạy;Exp2vẫnchờbudget28remaining.

## 2026-11-18 — 4canonicalLOO/4Kagglekernels

Full/hybrid8000byteexact/SHA PASS,8testPASS.Fakerdatehistoricalpin.4LOO4model×2×1000,0LLMcalls,56GPUcells.4private2T4kernelsone/account,outlookcheck/dinhan25/novahihi/heykewtiie,35min/stall20. Watcher59646running/queueauto,pullERROR/COMPLETE;chưametricsaudit. Exp2chờ28remaining.

## 2026-11-18 — Gemini hoàn tất;ownerđổi full khôngformat

14ômetricKaggleauditPASS/2000raw/derive.P5EMAILcollision51/57+3inconsistent/run,canonical0. BaselineGeminiresidue16/11doc,literaloverlap2/1doc;1historicalnetworkerrorpreserved. Userchọncanonicalkhôngformatlàmfull,P5trial. Officialcanonical_full_20261118:42cells4model+Faker,84linksSHA;P5view/filemovevớireceipt;historicalreportsmarkSUPERSEDED. Retrospectiveselection/LOOmissingghirõ. Exp2vẫn252,còn28,chờbudget;khôngjobnềncònđượcclaimrunning.

## 2026-11-18 01:25 — Gemini2000/derivePASS,pushKagglescoring

2x1000rawexactIDs/params/prompt/sourcePASS,16schemasai giữ;derivefrozen5arms/run1000IDs. Baseline/Fakercũbyteidentical,cùngGPUeval. Accountoutlookcheck17,26h/reserved0,pushv1rcd-exp3-gemini-official-20261118/private2T4pinimage/budget35/stall20. Watcher53561longjobsqueue/pullERRORvàCOMPLETE. ChưađiểmNofficial. Exp2vẫnchờbudget28remaining.

## 2026-11-18 01:00 — khối19hếtbudget

Round3giữ14khối18;auditPASSsource/prefix/PCAP/guard/log. Combined252/N18,còn28. Khối19housekeeping11,07/12,04/11,74%>10%;6newexcluded,tổng95ngoàiN. Combinedpartial252+bootstrata,stoplabidle,pendingownerbudgetdecision;Geminiunaffected.

## 2026-11-18T00:27:58.732006+07:00 — nối42/496 sau reboot

Ownerhostsetup;lock/policyPASS,CPU66°C.238prefix8840SHA/sourcePASS.Gemini1504rawexact752/run/sourcePASS,oldprocessidentitygoneboot. Exp2round3job31399max3/khối,89excludedgiữ;Geminiresume496job31415samemanifest. Cả2queueauto;chưanewNofficial.

## 2026-11-17 14:12 — round2budgethết

Attempt2/3khối18housekeeping10,78/11,59%>10%,7+8runloại;rootround2tổng16,ctổng89ngoàiN. 0newvalid,238/N17giữ,còn42.8840prefix/sourceSHAPASS. Stoplabidle,khôngretrybudget;Geminiunaffectedđợiquota15:01.

## 2026-11-17T13:45:51.433941+07:00 — owner yêu cầu thử lại

Preflight51°C,source/boot/hostpolicy/238prefixSHA PASS; nốisamerootround2 attempt2/3 bằnglongjobrcd-exp2-round2-attempt2-20261117. Guard98°C/10% giữnguyên;74excludedgiữngoàiN. Geminiunaffected.

## 2026-11-17 13:40 — thermalabortlặp

Round2admission41°C nhưngdirect_boot/r18nhiệt99°C≈9s,monitor137,khôngOOM.0newvalid,giữ238,còn42,total74excluded. Prefix8840SHA/sourcePASS. Khôngrelaunchunchanged;đợiownercoolingcheck,giữ2attemptkhối18. Geminiunaffected.

## 2026-11-17T13:36:53.818530+07:00 — owner cho tiếp42run

Bootmới;lock/policyPASS,nhiệt92°C chờadmission80. Verify8840SHAfile/238prefix+1412GeminiSHA. Exp2rootround2job14717max3/khối,giữ73exclusions; Geminioldprocessidentitymất reboot,đãnốijob14734samemanifest588missing,chờquota. Cả2queueauto.

## 2026-11-17 10:42 — khối18 hết3attempt

Housekeeping12,51/14,42/10,15%>10%. Audit56new/238combinedPASS,N17,còn42. Tổng73excluded ngoàiN. Combined238+bootstrata;stoplabidle. Pendingownerdecision3attemptthêm;Geminiunaffected. Xemaudit/handover.

## 2026-11-17T09:20:22.000916+07:00 — Exp2 thermal recovery

99°C>98°C guardkilllab,khôngOOM;28run14–15auditPASS,tổng210/280,còn70. Nhiệtvề36°C;guard/source/boot/prefixPASS. Nốisameroot/trong3attempt bằnglongjob38088,queue. Evidencekhối16attempt1giữngoàiN,tổng57excluded. Xemaudit/handover.

## 2026-11-17 — kiểm lại key3 theo owner

Key thứ ba lưu ngoài Git. Generate probe trả 403. [Receipt đã ẩn thông tin nhạy cảm](receipts/exp3/gemini-key3-probe-20261117.json).

## 2026-11-17 08:36 — nối sau reboot

Bootmới,kernel43; ownerhostsetup,agentlock/policyPASS. Verify6760fileSHA/182prefix+1412GeminiSHA. Exp2resume98job5883first_rep14; Geminiresume588job5240running/chờquota15:01. Cả2queueauto,khôngdeadlinecũ. Xemhandover.

## 2026-11-17 07:10 — đóng phiên trước tắt máy

TimerPASS; Gemini cancel_effective07:10, Exp2scheduledpause. Kiểm lại182selection/source/SHAprefix và1412rawSHA PASS. Dockerkhôngcontainerchạy. Handoverviếtlạitrạngtháicuối; session-summary cóaggregatepartial vàbước nối. Khôngrestartlocaljob.

## 2026-11-17 06:22 — Exp2 scheduledpause auditPASS

154new+28prefix=182/280,N13,98remaining;2newexcluded,total50. Combinedpartial/commonanalyzer +bootstrata. Gemini1412raw auditexact706/run+source/SHA;3keydaily500exhausted,1key403;reset15:01. Timer07:10 giữnguyên. Xemhandover/audit.

## 2026-11-17 03:10 — tiếp tục có hạn giờ

Owner máy rảnh, còn4h45; đặt deadline07:10 để tổnghợp trước07:50. Exp2rootresume252 mới/3attempt mỗikhối giữguard10% và28prefixSHA;27testPASS, job151124running. Gemini273/2000 lúc03:04, giữjob127308. Timerlongjob151751 canceljobcònchạy07:10 +receipt+autoqueue; khôngtựshutdown. Chi tiết tại handover.

## 2026-11-17 02:38 — Exp2 lại dừng do tải, giữ28run

Jobresume266 failed exit1 lúc02:35:18: khối3 hết3attempt guard10%, tínhlại sampleskhớp12,49/10,10/14,40%. Rootmới còn14run khối2; parent14run khối1 giữnguyên,combined28/N2,còn252. Rootmới loại24run (11khối2,13khối3), cảhairoot48excluded ngoàiN.
PartialauditPASS requiredfiles/14PCAP/logcontroller/source/boot/520parentSHA; [receipt](receipts/exp2/exp2-resume266-20261117-audit.json). Không bugcode đượcxácnhận, không nớiguard/resetattempt/mởrootláchlimit. Snapshotload sau dừng8,2%/10s; khôngPIDtrace quákhứ nênkhông attribution actor. Gemini jobkhôngbịdừng, vẫnworkflowhiệnhành. Sauaudit stoprcd-labidle, controller/ids đãdừng; giải phóngtài nguyênlab, không dừngGemini. Cần ownerxửlýtải vàquyết sauattemptlimit.

## 2026-11-17 — chuẩn bị chạy Gemini full/ablation/cumulative

User yêu cầu Gemini cho phầncònthiếu, ưu tiênfull/without_format. 2000field-generation dùngchungmọinhánh; baseline đãcó. User bổ sung3key vàxácnhận khácproject/tàikhoản, cho phép xoaykhiquota hết.
Lưuprivate mode600 ngoàiGit, modelaccess3/3PASS; keycũ modelgetPASS. Thêmrunner `experiments/exp3/gemini_generate.py` vàtest:18PASS, rawschemafail giữ nguyên/khôngretry chọnđẹp; quota receiptsanitized, resetPacific. Model/params/processing giữ nguyên; chấmBERT đểKaggle khi sinhxong. Launch `rcd-exp3-gemini-fields-20261117`, supervisor127308, running/queue; outputđầu1/2000strictOK. Root/job/nextsteps ở [handover](handover.md).

## 2026-11-17 — Exp3 baseline/full/ablation official từ kết quả Kaggle cũ

User cho tái sử dụng và yêu cầu đưa official; có quyền chạy bù khi thiếu, giữ method. Rà cohortfaithful/hybrid/typed/entity/canonical/P5, đủoutput/metric nên không gọi LLM/BERT.
Thêm `experiments/exp3/{protocol.json,reuse.py,publish.py,README.md}`: audit IO/CSV throttled10% của1CPU housekeeping; exactID/means/finite/SHA, PHONE/EMAIL quality. Audit40ô×1000,109SHA,58historicalentries PASS; publisher tạo80hardlink raw/metric và selectioncatalog/baseline/full/ablation/cumulative/control views.
Full=P5, ablation thật=without_format; laddercũ ghi đúng ý nghĩa, pilot100 không nhập1000. Phát hiện full phá EMAIL consistency:73–105collisiongroups,3inconsistententities/run; canonicalcontrol0. Báo nguyênoutcome, không sửa method.
Root `results/official/exp3/baseline_full_ablation_reused_20261117`; registry/results/fidelity/index/handover cập nhật. Exp2 vẫn được giữ nền; không chạm sourcefrozen củaExp2.

## 2026-11-17 — nối Exp2 sau reboot, giữ14 + chạy266

User yêu cầu chạy lại/tiếp tục; phát hiện boot đổi, đã hỏi và user chọn giữ14/chạy266.
Host/source/profile PASS; thêm runner `--first-rep`, manifest field; 27test PASS kiểm đúng suffix/pairedcontrols và reject0/21 trước startup.
Auditprefix14,520fileSHA lưu `continuation.json` root mới; giữ nguyên root cũ/24excluded. Method/image/policy/golden khớp; chỉ orchestration runner đổi.
Launch job `rcd-exp2-resume266-20261117`, supervisor71988, queue; targetkhối2–20,266run, combined280/N20. Root và lệnh ở [handover](handover.md).

## 2026-11-16 21:42 — Exp2 dừng do tải housekeeping, hết3attempt khối2

Job failed exit1 lúc21:39:51. Replay host_samples khớp3guard:11,11/11,61/10,87% >10%. Giữ14run khối1, N1/arm;24run khối2 (12+4+8) đã loại ngoài N. Partial audit PASS source/boot/artifacts/14PCAP/log controller rỗng; [receipt](receipts/exp2/exp2-official-20261116-audit.json). Không lỗi code được xác nhận, không sửa source/guard, không reset retry. Cần user xử lý tải và quyết định sau giới hạn; rcd-lab cònUp, controller/ids dừng.

## 2026-11-16 20:51 — khởi chạy Exp2 official

Đọc index/handover, quyết định, findings, deviations, runbook và source Exp2. User yêu cầu bắt đầu official;
không cần xin lại quyền chạy. Máy đã reboot (boot ID ở handover), Docker inactive, sudo cần mật khẩu tương tác.
User hoàn tất `sudo bash scripts/exp2_host_setup.sh`; readback lock/policy/budget/images PASS.
Suite Exp2 24/24 PASS, housekeeping 10 s = 4,3%, trống đĩa 64 GiB.
Launch `rcd-exp2-official-20261116`, supervisor79554, root `results/official/exp2/full_ablation_kernel43_3600_20261116`;
đã kiểm running, target280/N20/14arm+control; không nhập trial. Completion queue về phiên, sau đó audit.
Skill long-jobs 0.4.2: queue available, update check not-due; gọi wrapper qua bash vì thiếu executable bit.
Trạng thái tiếp tục: [handover](handover.md).

## 2026-11-16 — dựng Exp2 official: baseline + trial + ma trận chốt, official chưa chạy

User chốt yêu cầu Exp2 ([quyết định](../decisions.md)). Tạo `experiments/exp2/`: adapter baseline
code KVM tác giả pin SHA, `study.py` (arm baseline/full/ablation/ứng viên/control), `run.py`, `analysis.py`,
Compose/rule/config. Controller thêm (mặc định tắt): `clone.exposure_budget` (async clone + selective blocking),
`clone.prepare_msg` (clone sớm theo rule PREPARE), giữ payload khi chờ clone dù tắt H; `RCD_CLONE_PORTS`
ở clone manager. Unit test 22 pass (kèm `tests/test_exp2_selection.py`). Adapter baseline import được trong image controller pin.
Smoke chức năng baseline **không khóa CPU** ×2 (`results/trial/exp2/smoke_unlocked*_20261116`): alert@100, clone ready 3,2 s,
không handover, request 100 timeout; nguyên nhân ở [findings](../findings.md) (thiếu đường ARP honey → client; reply Victim
xếp hàng bị nhánh migration reverse viết sai). Phiên tiếp (04:30–): user chạy 4 lệnh khóa, 2 lệnh sau lỗi vì container smoke nằm ngoài `rcd.slice` → thêm
`scripts/exp2_host_setup.sh` (một lệnh, tạo lại container + 4 bước khóa + kiểm). Thêm adapter ARP cho baseline; smoke
`results/trial/exp2/smoke_arp_20261116` 4 arm: baseline redirect nhưng kẹt từ request 101 (code tác giả cần ACK thuần của honey),
`blocking_full` 125/125, control sạch. User chọn thêm adapter ACK thuần cho baseline ([quyết định](../decisions.md)) → smoke `smoke_ackadapter_20261116`: baseline 125/125.
User chạy `scripts/exp2_host_setup.sh` → khóa đủ. Preflight khóa `results/trial/exp2/preflight_20261116` 4/4 sạch.
Trial `results/trial/exp2/method_search_20261116` (12 arm × 3) xong 36/36: `prepare_70` pause ngang control, `async` thuần không chuyển hướng kịp,
`hybrid_k*` đổi phơi nhiễm lấy pause. Tìm và sửa lỗi thiếu đuôi `a1.pcap` (`lab/exp2.py`), kiểm ở `captail_check_20261116`.
Thêm arm `prepare_70_without_*`; trial `ablation_search_20261116` (13 arm × 3) xong 39/39: 4 module đều có tác dụng ở chế độ chờ clone;
ở `prepare_70` chỉ T và H còn tác dụng. User chốt full = `prepare_70`, ablation hai chế độ, N=20, arm phụ do agent chọn (`direct_boot`). Thêm `protocol.json`, stage official,
deviations; khối kiểm `official_preflight_20261116` 14/14 sạch chức năng, phát hiện tải nền project khác làm lệch RTT ≈ −3 ms.
User đồng ý thêm guard tải housekeeping và hoãn official vì máy đang bận: thêm guard (≤ 10 %, loại/chạy lại cả khối) vào stage official,
24 test pass; viết quy trình chạy official đầy đủ ở [runbook](../runbook.md). Chưa chạy official, chưa commit.

## 2026-11-15 — dọn toàn bộ file tạm backup đã nhận diện

Xóa staging rỗng .backup-full-20261115, workdir ~/rcd-backup-work-20261114
và3cache.pyc helper; tổng15888289bytes. Workdir cũ có manifests.tar.gz/SHA256SUMS
remoteSHA/size PASS, localmeta khớp archive. Không backup process đang chạy.
Giữ rawofficial, scripts và versioned restore/receipts/logs.

## 2026-11-15 21:29 — backup đủ3root, official giữ local

Uploader succeeded0;57part/3manifest remoteSHA/size PASS, staging trống.
Cleanup cuối0file mới; root3 không có excludedrun cần xóa. Đủ18600selectedfiles/640run
còn local. Tổng xóa2643excludedfile/12156006446bytes; free109.61GiB.
Cập nhật restore/registry/handover, version receipts/manifests/logs. Không việc tay; có thể tắt máy.

## 2026-11-15 — xác minh cleanup root1/root2 hoàn tất

Watcher succeeded0. Receipt excluded-prune.json: root1 xóa2322file/9881259952bytes;
root2 xóa321file/2274746494bytes; tổng2643file/~11,32GiB. Tất cả file trong deletion
inventory đã vắng;18600selectedfiles vẫn tồn tại. RemoteSHA/size backups2root PASS.
Root3uploader vẫn running, chưa completion; đợi receipt rồi cleanup excluded root3.
Diskfree72GiB tại kiểm tra.

## 2026-11-15 — user chốt chỉ giữ run chính thức

Thêm cleanup exact inventory theo selected_raw_sha256.json:640run và admission giữ local,
source/shared metadata/tracked reports giữ. Chỉ xóa excluded khi receipt remoteSHA/size
và localSHA khớp; root chưa receipt bỏ qua. CleanupPID29901 đang chạy;
watcher excluded-prune-watch-20261115 PID30468 queue completion, không model polling.
Python hệ thống thiếu scipy; cleanup đọc audited selectedmanifest, không import analysis.
Sau root3backup chạy cleanup lần nữa để xử lý excluded còn lại và push receipts.

## 2026-11-15 21:19 — giữ official, khôi phục part cuối

User đổi policy: xóa file backup xong nhưng giữ official.
Job cũ20/21part verified; `.001` chưa remote sau40phút; chưa chứng minh nguyên nhân mạng.
Cancelcontroller để ngăn prune; thêm timeout900s x3, giữ toàn bộ official.
Launch `spe-full-backup-retain-official-20261115` PID29432; py_compile PASS.
Staging verified xóa ngay như trước; chưa xóa raw official. Hỏi user phạm vi partial/excluded.

## 2026-11-15 20:30 — resume backup theo yêu cầu user

Đọc context/handover/restore/lessons; không uploader cũ còn chạy.
Launch `spe-full-backup-resume-20261115-2030`, running PID7994, queue delivery,
systemd-inhibit sleep. Tái dùng script upload part song song, verify trước prune.
Controller thiếu executable bit; gọi bằng bash thành công, không sửa skill.
Chưa cần việc tay ngoài giữ máy/mạng hoạt động.

## 2026-11-15 17:42 — đã pause sau root2

Root1/2remoteassetsSHAverifyPASS; uploadercancelled17:41:54, watcher succeeded,
khôngprocesscònsống. Root3chưabackup; raw3rootchưaxóa; stagingtrống, free108GiB.
Cậpnhậtrestore/handover; usercóthểtắtmáy,khôngautoresume.

## 2026-11-15 — user yêu cầu dừng sau root2

Đã hỏi/chốt rootthứhai/resume4,khôngchờtoànbộ3root. Watcher localreceipt→remoteSHAverify→cancelcontroller,completionqueue; giữraw và chưaautoresume.

## 2026-11-15 17:07 — upload tối đa part song song

User yêu cầu hơn4luồng, tốiđa cóthể. Cancelv2qua controller rồi launchspe-full-backup-parallel-20261115. ChỉuploadpartchưacóSHAkhớp;maxworker theo part/disk, giữ8GiBfree; verifytrướcdọn giữnguyên.

## 2026-11-15 — recovery backup

JobđầufailPermissionErrorroot600partialCRIUlog. Dockerisolatedchown27root-ownedentries,SHAbefore/afterkhớp,allfileprobePASS. Bổsungpreflight; launchv2,khôngbỏraw.

## 2026-11-15 — backup full và dọn local

User yêu cầu backup rồi dọn raw/context. Job spe-full-backup-prune-20261115 đang chạy: ba root125GB, privateRelease, kiểm memberSHA/GitHubdigest trước xóa untracked. Handover/CONTEXT gọn lại; báo cáo và evidence giữ.

## 2026-11-15 — đồng bộ GitHub theo yêu cầu user

Bỏ trạng thái pilot/full chưa chạy trong README hiện hành; cập nhật runbook/handover. Version docs và artifact tổng hợp/audit; raw PCAP/log lớn giữ local, archive không truy cập. Không thay source đo.

## 2026-11-15 — user hỏi khác biệt phần cứng

Ràtelemetry640run; phát hiệnpackagethrottle/hostswap, ghi findings và JSONoperation. Policykhônglệch nhưngkhôngđồngnhất runtime; causalchưachứngminh. Bổ sungreport/receipt/results; khônglọc hoặc rerun.

## 2026-11-15 — đóng full/ablation mã hóa audit có giới hạn

Post-auditv2PASS:18600selectedfileSHA,9624originalSHAroot3khớp,155source/root,
1280policyreadback/640cpulock;12KScellđủN20. FullKS0/20mỗigiao thức, upperCI16,1%.
SupplementPASS72pairedCI;bybootvàAcontrolnull40cặp phụthuộcđủ.
AUDITED_REPORT/README/results/findings/registry/handovercậpnhật; root1/2thiếuSHAgốccuối,
IRQdeviceidentityvà6Acontrolordinalfailuresnêu rõ. Khôngrerunmeasurement/khôngđổimethod.
Khôngjobđangchạy;khôngviệctay;chưacommitpush.

## 2026-11-15 — combined analysis đủ320pairs; post-audit v2 đang chạy

Đọc state/artifacts analysis. Fullprimary candidate SSH20/H219/MQTT20 trên20; SSHcontent0/5 dùfunctional5/5.
Khởi post_audit v1 lỗi đường invocation A-suite; v2 sửa đúng runner, giữ v1/log; không rerunmeasurement.
Registry/results ghi pending; chờ SHA/profile/numeric/KS12cells rồi chốt báo cáo.

## 2026-11-15 — full đo xong, phân tích đang chạy

Root3 hoàn tất264; coverage640 không thiếu core artifacts, source155 khớp. Combined analyzer PID314728; watcher queue spe-full-analysis-watch-20261115. Audit/kết luận còn chờ.

# Phiên 2026-11-14 — tiếp full mã hóa

User xác nhận setup xong. Không có full_campaign đang chạy; kernel43, đĩa trống186G. Launch root3/start-block10 qua longjobs `spe-full-resume10-20261114`, queue completion, giữ source/protocol. Sau hoàn tất audit/combined analysis ba root; không retry anomaly.

# Nhật ký phiên

## 2026-11-14 (tối) — root 2 nối tiếp, dừng chủ động để tắt máy

Root `full_ablation_resume4_kernel43_3600_20261114` (`--start-block 4`) launch 12:47, SIGTERM 18:49 theo yêu cầu user:
block 4–9 hoàn tất (216 lượt), block 10 dở loại. Stack đã stop. Tiếp `--start-block 10` root mới. [State](handover.md).

## 2026-11-14 — full/ablation Exp1 mã hóa: preflight, bỏ pilot, campaign dừng vì đĩa đầy

Source full F+O+D+A (`RCD_A_MODE`, relay Python, D overlay, `exp1_spe_full.py`), protocol/driver/analyzer full,
403 test PASS. Preflight 56/56 đạt (28/28 redirect functional sau revision analyzer). User: đủ căn cứ → bỏ pilot;
campaign 640 lượt launch 03:10, dừng 09:22 ENOSPC sau 222 lượt (block 1–3 hoàn tất). Xóa local `results/trial/exp1_tls`
(48 GB, SHA khớp backup). [Incident](incidents.md), [state](handover.md).

## GitHub sync bổ sung — 2026-11-13

Source`c9a7d9301`/evidence`3cc6b532b`/docs`7021b8636` đã push
main, đối chiếu remoteSHA=payloadHEAD. Scan3055files/668linksPASS, supplemental
57docs/564linksPASS,390testsPASS. FrozenCSV/log whitespace giữ nguyênSHA.
Chỉ archive và hai nestedMemGuardcheckout còn untracked, không stage credentials/
ignoredPCAP/runtime. [Receipt](github-sync-20261113-evening/receipt.json).


## 2026-11-13T19:44:42+07:00 — A preflight audit, khóa phiên và chuẩn bị GitHubsync

JobApreflight4 succeeded19:43:32/exit0/marker; audit1497checks/276artifactSHA/
150sourceSHA/16roleledgers/2networkpairsPASS. 2048attempts=terminal; A endpoint/
state đúng, noA legitdiversion nhạy; globalrelaygate fail cả4lượt vì4error104/
log, chưa đủsocket/phaseattribution. A legitold/new performancefail, candidate0/1;
không nới gate/window hoặc retry/pilot8. Auditor tuple/listnormalize sửahelper
duy nhất, frozenraw/source/verdict giữ; replayPASS. Stackstopped/noOOM và
sessionclosepolicyPASS. User yêu cầu khóa phiên/ghi nextsteps rồi yêu cầu
pushGitHub, giữ info giátrị/sửa stalecontext. Full390testsPASS/6,09s; rà
currententrypoints, phân biệt oldtrialreview với currentfindings, checkpoint
handover rõ diagnosis104/performance→review→A8→P→chốtfull. [State](handover.md),
[A report](../../results/trial/exp1_spe/a_isolation_preflight_kernel43_3600_20261113/AUDITED_REPORT.md).

## 2026-11-13T19:35:20+07:00 — chốt IP A, restore profile, mở preflight4

User chốt IP nguồn lab cố định; nhắc giữ hoàn toàn cấu hình baseline/Exp1.
Reboot bootb4af6dce/kernel43: Dockerinactive/cap4,5GHz, không traffic; user
chạy setup5lệnh rồi actualprofile/images/stackstoppedPASS. Giữ allocation,
images/WARNING30/IDS/guard, không tăng budget hoặc tuning. Ghi quyết định,
protocol A SSH-in-TLS bốnrole/noncecounter/endpointnamespacePID và two-ownedtrees;
A chuyển attacker/noA chuyển cảhai để kiểm sensitivity. Sourceport cốđịnh,
oldreceiptbarrier/newcutgate, exactpublic-privateflow và ledger đầyđủ.
Full390testsPASS/6.67s, targetA12PASS sau kiểm trigger/migration bổ sung,
gitdiffcheckPASS. Job `rcd-exp1-spe-a-isolation-preflight4-20261113`
supervisor16759 running/queuedelivery/systemd-inhibit; không polling, không
autoofficial. Skill wrapper thiếuexecute, gọi bằngbash trước launch; exit126
không tạo lượt đo. Sourcefreeze, auditor chuẩn bị cho completion; chưa runtime
A/Pproof hoặc candidateacceptance. [State/next](handover.md),
[suite](../analysis/exp1-spe-a-isolation-20261113.md).

## 2026-11-13T12:55:34+07:00 — MQTT8 audit PASS, chờ identity A

MQTT pilot8 succeeded12:51:11/exit0/marker. Audit1486checks/264artifactSHA/
143sourceSHA/8ledgers/4network-wire-KSpairsPASS;69600attempts=queue=received,
functional/candidate4/4. B1/F đều đủ/đúng, chưa chứng minh deliverygain riêng F;
N2/TCP1883/self-subscription, không TLS/durablestorage/externalconsumer proof.
[Report](../../results/trial/exp1_spe/mqtt_witness_pilot_kernel43_3600_20261113/AUDITED_REPORT.md).
Auditor đầu đòi optional mqtt_criu_compat ở B1meta; sửa helper kiểm exactargv+
metadata nếu có, không sửa raw/source đo/retry traffic. Stack3stopped/noOOM
xác nhận12:55:34; không còn job đo. Cập nhật module matrix và ca A bốn nhóm/
endpoint/state/positive control trong review; identity A (IP lab/tài khoản)
đã hỏi async nhưng chưa có đáp án. Chưa implement A/P hoặc mở full/ablation;
không có việc tay máy mới. [State/next](handover.md).

## 2026-11-13T12:38:00+07:00 — MQTT preflight audit PASS, mở pilot8

Preflight2 succeeded12:35:22/exit0/marker; audit602checksPASS/79artifactSHA/
143sourceSHA/2ledgers/1network-wire-KSpair. 17400attempts=received, mỗiarm8700
đủ/đúng/order, oneTCP/subscription giữ qua CRIU, candidate1/1. RTT+0.130177ms/
Th−0.008058%, KS chỉ mô tả; không MQTT-TLS/durable storage/externalconsumer proof.
Auditor đầu vấp serialize numpy.bool; sửa helper theo writer, replay PASS,
không sửa raw/collector/primary hoặc retry traffic. [Report](../../results/trial/exp1_spe/mqtt_witness_preflight_kernel43_3600_20261113/AUDITED_REPORT.md).
Preflight profilePASS12:37:09, mở fresh8/B1-F/N2+owncontrols cùng source/workload/
budget. Job `rcd-exp1-spe-mqtt-witness-pilot8-20261113` PID211135/queue delivery.
Không import preflight, không auto official/full; identity A vẫn chờ user,
chưa thao tác tay. [State/next/manual](handover.md).

## 2026-11-13T12:32:00+07:00 — SSH12 audit, mở MQTT witness preflight2

SSH job succeeded12:22:28; audit1802checks/410artifactSHA/137sourceSHA,
12ledgers/6pairs/Dextra-candidate replay PASS. 3067attempts=terminal,
function6/6, D đúng nội dung2/2 nhưng candidate0/2 vì absolute RTT; không đổi
gate/retry, chưa chọn D-SSH vào full. [Report](../../results/trial/exp1_spe/ssh_content_pilot_kernel43_3600_20261113/AUDITED_REPORT.md).
Thêm MQTT same-connection subscribe/publish witness/ID-hash/attempt-queue-receive
ledgers, analyzer fullsocketidentity/no ambiguous-flow fallback, protocol preflight2
trước pilot8/B1-F. MQTT TCP1883 giữ, không TLS/honey-response claim.
Local paho1.6.1 trùng image; full376testsPASS + target12PASS sau2test bổ sung;
MQTT preflight profilePASS12:30:43. Job `rcd-exp1-spe-mqtt-witness-preflight2-20261113`
PID207539/queue delivery; source đo freeze, không analysis nặng song song.
Hỏi async identity A theo IP lab hay tài khoản ứng dụng, đang chờ; chưa việc tay.
[State/next/manual](handover.md), [scope](../analysis/exp1-spe-mqtt-witness-20261113.md).

## 2026-11-13T12:01:18+07:00 — SSH preflight audit, diagnostic, pilot12

User bấm nhầm ngắt, yêu cầu tiếp tục. Preflight2 succeeded11:51:31,
audit546 checks/81 artifact SHA/137 source SHA/510 attempts=terminal PASS;
function đạt, primary RTT+64.080ms/Th−2.644938% FAIL. Replay đỏ hai lần;
offline windows/echo mixture/app tails cho thấy deficit đầu5s và pooled RTT
nhạy echo mix; chưa quy D. [Bằng chứng/giới hạn](../analysis/exp1-spe-ssh-performance-20261113.md).
Không sửa measured source/workload/threshold; giữ failure và raw. Review xong,
mở fresh pilot12 theo protocol đã chốt để có B1/F-noD/F+D+own controls,
không import hoặc retry preflight. Environment preflight PASS12:00:09.
Job `rcd-exp1-spe-ssh-content-pilot12-20261113` PID187141 running/queue delivery;
không model polling, không job nặng song song. [State/next/manual](handover.md).

## 2026-11-13T11:49:09+07:00 — D-H2 audit PASS, SSH content preflight2

DH2jobcomplete11:32:03,audit1559checks/389artifactSHA/130sourceSHA,
12ledger/6metric-wire-KSpairsPASS;15752attempts=terminal,Dgate2/2,
postcutreal/other/failed0,honey890/889. N2H2only,giữứngviênchưaofficial.
ThêmSSHservice/clientID-nonce-counter/reopenfile,wrapperB1/F,
analyzerdownstream+allpublicSYNidentity,ledgerstatusok/independentnoncecounter.
Khôngsửaanalyzerbaselineupload hoặcraw/sourceH2. 366testsPASS/222linksPASS/
preflightprofilePASS,readpermissionsPASS. ProtocolSSHkhóapreflight2trướcpilot12,
khôngautonextphase/import. Job`rcd-exp1-spe-ssh-content-preflight2-20261113`
PID181533running/deliveryqueue. [Job/next/manual](handover.md),
[suite](../analysis/exp1-spe-ssh-suite-20261113.md).

## 2026-11-13T11:18:19+07:00 — rà lượt cũ theo user, giữ D-H2 đang đo

RàreportF/D/MSS06-11,proxy/comparison25-26-10,MQTTordinal-byteoffset/
NODELAY,H2requestcap/headroom,KS/P6bonline vàP4VMrestore;khôngreplayraw,
khôngarchive hoặcchạyanalysisnặng. [Tổnghợpnguồn/cáchdùng/giớihạn](../analysis/exp1-spe-prior-runs-review-20261113.md).
CótiềnlệD-H2vàbackendproof,khôngđủchứngminhpendingcompleteness/appwitness.
Suy luậnmới:SSHreadfileđảochiềubulk,thêmMQTTwitness/Akhôngthểchọnlongestflow
mặcđịnh;phảiđịnhdanhrole/kiểmtriggerPSH100. Chưatìmthấypilotactivechứngminh
Aoldlegit/Ppre-dump;P4Exp2khácPExp1. KhôngđưaoldKSgate/p95retry/highwater
retranschưareplayvàocampaignmới. Djobrunningkhiđọcstate/recovery11:15:49;
khôngrelaunch/sửasource/config/protocol. Cậpnhậtdocs/handover/index;khôngviệctaymới.

## 2026-11-13T11:07:43+07:00 — audit F PASS, mở suite D-H2

Fjobcompleted10:51:18;raw1832checks/682artifactSHA/126sourceSHA và12metric/
wire/KSpairsreplayPASS;Fscreening6/6,B1H2vẫnhụt≈51%. Giữtrial/N2,
khôngclaimOcausal/IDSfullcoverage/appintegrity. Audithelperđầutiênđòimeta
mqtt_compatởB1khôngcófield;đãsửaauditor dùnginvocationflags,khôngđổiraw.
UserchốtD:H2+SSHfile/MQTTreceiverwitness,Aold/newattacker+legit.
SửaH2collectorghiattempt/pending/terminalcoverage,thêmB1contentwrapper/
applicationreport/protocolD-H2. 354testsPASS/132linksPASS/preflightPASS;
h2==4.1.0 thêmcondađểtest,khôngrebuildimage.
Job`rcd-exp1-spe-d-h2-pilot12-20261113` PID161982 running/deliveryqueue,
12freshtrial/N2/B1-F-F+D+owncontrols. SSH/MQTT/A/P/officialfullchưađo.
[Job/nextsteps/manual](handover.md),[suite](../analysis/exp1-spe-application-suite-20261113.md).

## 2026-11-13T10:08:46+07:00 — rà full Exp1 mã hóa, mở pilot F mới

User chốt Exp1mãhóa/pilotF→D→A→P/chọnfulltheobằngchứng;giữB1/120,
thêmsuiteứngdụngB1/full/ablation riêng. Ràsource thấy D chỉH2/A-Pchưacó,
appwitness/pendingcoveragecònthiếu; [review](../analysis/exp1-spe-full-review-20261113.md).
Capdrifttrướctraffic đãuserphụchồi;preflightPASS. Thêm protocol/launcherF24trial,
pairedowncontrols+B1cùngđợt,nguồncũ khôngđổi. 341testsPASS/91linksPASS/diffPASS.
Job`rcd-exp1-spe-f-pilot24-20261113` PID128049 running/deliveryqueue;
root`results/trial/exp1_spe/f_pilot_kernel43_3600_20261113`. Chưa có kếtquảpilot,
chưaofficialfull/ablation. [State/nextsteps/manual](handover.md).

## 2026-11-13T02:37:33+07:00 — rà context và push GitHub theo user

Sửa trạng thái lỗi thời trong README/CONTEXT/experimentindex/setup/runbook/
architecture/fidelity/demo;kernel43/backup30-10/rulebydstseparate/N20/CRIU,
ICMPcache đã có,quotaPi chưa calibration. Source/raw/report frozen giữ nguyên.
334testsPASS,491links/22docsPASS,entrypointhelp3PASS;scan137292file/6,43GB+
79supplemental không phát hiện token/credential theo rules. Không chạy traffic.
Commit source`e154cdf`,120025evidencefile`51ad147`,docs`7db4359`;
pushmain vàremoteSHA=localHEADverified. Closingreceipt lưu ngay sau đó.
NestedMemGuard52snapshotfiles vàpatch vàoGit dạng file,khônggitlink;
archive/ignoredraw/runtime/credentials/nested.git giữlocal. Không tạo Release mới.
[Receipt/phạmvi](github-sync-20261113/README.md). Không còn việc tay của task.


## 2026-11-13T01:53:34+07:00 — baseline B1 mã hóa120 hoàn tất, audit cuốiPASS

Job `rcd-exp1-spe-replace18-audit120-20261113` succeeded01:50:03/exit0/marker.
18thay+102giữ=120/N20;raw2242checks/3100SHA/source73/sourcepipelinePASS.
FrozenPCAPestimatorsreplay60metric/60wire/KS3khớp;completionturnrehash/lineage/
24summary/15WilsonCI/byboot17+3verified,khôngreruntraffic/analyzertốnCPUlầnnữa.
Guardcampaignstart/measurementend/campaignendgiữ;currentcap3,6PASS;
3containersstopped/noOOM. 60session/migrationPASS,RST0;budgetSSH20/H20/MQTT20
trên20mỗiô. H2ΔTh−47,3296±15,5386%,19/20vượt2%;KS3/15/1detectiontrên20,môtả.
Registry/results/findings/README/handoverupdated;khôngmởfull/ablation.
18continuationcũtrialgiữtạichỗ;khôngviệctay/khôngjobcầnresume.


## 2026-11-13T00:17:48+07:00 — user resume, thay18/audit120

Đọccontext/handover/decisions/lessons/findings; replayguard cuốiPASS→REJECT đúng.
Userchốtconfiguredcapcriterion,conservative18replacement,giữ102,old18trialtạichỗ.
Bootmớiactualpolicy/cpulock/resources/budgetPASS;IRQ158/159renumber,distributiongiữ.
Thêmoptinrebootcontinuation/measurement_endguard,guardwithinbootexact/sourceđogiữ;
10regressionRED→GREEN,fullsuite334PASS. Prefix102/source73/3100rawSHAverified.
Launch `rcd-exp1-spe-replace18-audit120-20261113`,supervisor5890,queue/taskset/inhibit;
pipeline18→analysis120→cleanup→auditraw/numeric/CI/report,noautoretry.
Root `results/official/exp1_spe/baseline_b1_replace18_kernel43_3600_20261113`;registry/docs/trialdispositioncậpnhật,chưaclaimcompleted.
Khôngcầnviệctay,khôngarchiveread/credential/externalmessage/otherjobstop.

## 2026-11-12T22:14:23+07:00 — user pause/shutdown, audit cancelled; giữ120 raw

User yêu cầu tạm dừng để tắt máy, lượt CPU vượt trần phải chạy lại.
Cancel numeric audit effective22:11:50/SIGTERM, childgroup169457 empty;
3 containers stopped/no OOM. Rehash3100 raw/73 source khớp, checkpoint+jobstate/
partiallog+frequencyinventory+hashes lưu rootresume18. Numeric log40 pair PASS
(SSH20/H220), KSssh PASS, chưa fullnumeric/report/CI; không restart trong pause.
Raw120 giữ tại chỗ,2 H2block18 cũ trial giữ; campaign final policy BLOCKED.
Scope rerun chưa xác định:240 endpoint policy khớp, final mismatch sau37phút;
CPU2 measured readback max3600341kHz, chưa chọn dung sai hoặc suy writer.
Docs/registry cập nhật; không tự resume từ notification hoặc replay /run cũ sau reboot.

## 2026-11-12T21:52:35+07:00 — failed final policy, raw120 PASS; audit offline chạy

Resume18 failed21:45:02/exit1/marker thiếu tại campaign_end;18 workload exit0.
Last workload end21:07:15, after policy21:07:28 cap3,6GHz đúng; final21:44:52
cap CPU2–7 lên4,5GHz, field khác giữ. Replay actual guard PASS/REJECT đúng;
writer/exact change time chưa biết, không record liên tục để loại trừ transient.
Re-audit120/2239 checks/240 endpoint policies PASS,3100 raw SHA/source73;
containers3 stopped/no OOM;không block đo dở mới,không quarantine20/rerun.
First audit helper overstrict client_exit0 rejectedSSH124; sửa giữ outcomes,
initial code/hash/correction giữ. SSH40 timeout124,H2/MQTT0;wrapper120 exit0.
Launch audit-only `rcd-exp1-spe-baseline120-offline-audit-20261112`,PID169455,
running verified/queue/taskset/inhibit; frozen estimators replay60metrics/60wire/3KS,
raw/source hash recheck,CI/report. Campaign vẫn BLOCKED_FINAL_POLICY.
Docs/registry/report banner updated; không cần sudo restore cho offline audit.

## 2026-11-12T20:39:18+07:00 — resume baseline B1:102 giữ +18 mới

User xác nhận task nặng xong/yêu cầu tiếp; CPU cap vẫn4,5GHz nên cần sudo.
User đã restore→apply3,6GHz; actual host policy/CPU lock/budget PASS.
Prefix102 raw/checkpoint SHA và73 snapshot reverified; cùng boot/profile/protocol.
Chỉ scheduler2 file thêm continuation/start-rep; exact worker diff và guard AST checked.
324 tests PASS; manifest18 unique rep18–20, không phát lại1–17.
Launch `rcd-exp1-spe-baseline-resume18-20261112`, supervisor140388, running verified,
queue/inhibit/taskset8–15; root `results/official/exp1_spe/baseline_b1_resume18_kernel43_3600_20261112`.
Combined symlink view102+18 sau chạy; raw audit cuối phải kiểm cả hai root.
Hai H2r18 cũ trial giữ; KS descriptive/method outcomes không lọc.
Docs/registry cập nhật; completion chờ raw audit/metrics/CI/report, không mở full/ablation.

## 2026-11-12T20:16:19+07:00 — userheavyload/pause, guardpolicyfailed, giữ102/N17

Userhỏikiểmtrasautasknặng:startPython130634/13063520:07:00/GPU99%69,92W,
chồngH2B1r18đo20:06:50–20:07:49. Check20:09hostpolicy/profile/budgetđúng,
CPU86–88,admissionchờ113s rồi59°C/10s;chưaguardfail. Userchọnpause.
Cancelcontrollerđếnkhijobđãtựfailed20:11:31/exit1:aftercontrolH2r18
CPU2–7max3600000→4500000;fieldkhácgiữ,workloadexit0. Khôngcancel-effective,
3containersstopped/OOMfalse;writerchưađượctrace,chỉtrùngtaskGPU.
Quarantinewholeblock18tựđộng:2H2rawgiữ/51fileSHA,khônglọctheoutcome.
Auditprefix102/17block/N17PASS1537checks,73live+snapshotSHA/2635rawSHA,
meta/CLI/images/allocation/policy/resources/budget/admission/PCAPreadable;
chưachấmscientificmetric/CI. Checkpoint/incident/registry/docsđãlưu.
Còn18rep18–20,chỉresume sauuser yêu cầu/tasknặngxong/restorecap3,6/preflight;
chưacócontinuationlauncher,khôngtựfreshrelaunch hoặc đụngGPUjob.

## 2026-11-12T17:06:41+07:00 — auditprobe2, xác nhận MSS/queue, launchfreshB1120

ProbeH2 succeeded16:51:20/marker,post-completion43checksPASS/76artifactSHA/
72snapshotSHA;metrics/KS/wire tínhlạikhớp. ssMSS1448→524giữ451samplehoney,
Th25,138so49,733Mbit/s,−49,453%;cwnd×MSS/RTT≈25,327,netemdrop3734so235,
kernelretrans1.645.258bytekhitapoverlap0. Netfilterrulesvictimcounter0,honeyempty.
Report/PNG/PDF/CSVđãlưu;N1/observergiữgiớihạn. Firstauditparserfailvì522Kb,
sửagiữrawunits/packetcount;khôngsửaraw. Sauprobe bỏKSkhỏilegacyCRITERIA,
khôngđổinumericalKS/metric;320testsPASS.
UserchọnNgiốngExp1→20/cell,120fresh. Protocol/launcherplan120unique/pairsadjacent/
blockquarantinetestsPASS;actualpreflightAC/Performance/3,6GHz/profile/IRQ/budgetPASS.
Launch `rcd-exp1-spe-baseline120-20261112`,supervisor21850,queue/inhibit/taskset,
root `results/official/exp1_spe/baseline_b1_kernel43_3600_20261112`;khôngobserver/MSS/queuetuning/importtrial;
methodoutcomesgiữ,KSdescriptive,guardstopfirst/noauto-retry. Registry/docsupdated,
completionphảiauditraw/CI/tradeoff;khôngfull/ablationlaunch.

## 2026-11-12T16:48:27+07:00 — diagnosisB1, sửa analyzer, launchH2socketprobe2

Userhỏinguyênnhân/ngưỡng/baselinegốc;đãđọcPDF/sourceauthor/KSsampling/fresh/
rootcause/lessons. GitHubtreechỉTCPmigrationkhôngTLS/KSbenchmark. Userxácnhận
**giữB1CRIU táidựng;KSdescriptive khônggate**;protocol/ks.pythểhiệnlạiquyếtđịnh.
FixtureRED2budget;intervalunionpháthiệnwirehighwaternhầm796/30out-of-order
làretrans,overlapthật0/0. RegressionRED→GREEN/suite317PASS;rawfrozengiữ,
reportbanner/preimage/hashescũ+CORRECTIONmới,findings/results-trialđínhchính.
Th−2,104%tậptrung5sđầu;5–20scùng49,733Mbit/s. Tảicontrollerkhôngalways100%,
chưacausalMSS/cwnd/queue. Probe2H2B1+controlcóss/queue/netfilter,baseworkload/
controllergiữ,actualpreflightPASS. Job `rcd-exp1-spe-h2-diagnosis-20261112`,
supervisor15401,runningverify1lần/queue/taskset/inhibit;khôngpoll/officiallaunch.
Root `results/trial/exp1_spe/baseline_diagnosis_20261112`;completionphảiaudit/
phântíchsocket vàchốtbaselinekhôngobserver. DocbulkeditfirsttrySyntaxError,
khôngmutate;đãsửavàrerun. Nocredentials/externalmessages/archivereads.

## 2026-11-12T16:33:41+07:00 — B1 baseline smoke6 hoàn tất, raw audit95PASS

Job `rcd-exp1-spe-baseline-smoke-20261112` succeeded16:29:44/exit0/marker;
notificationđãxửlý,khôngrelaunch. Audit95checksPASS/171artifactSHA/71sourceSHA/
raw6/profile/resources/images/CLI/budget/CRIU;metrics/KS/wire tínhlạikhớp.
CRIU/session3/3,RST0;H2Th−2,104%,byte-rangeretrans0,931%so0,035%control,
segment524thoángqua0,1–0,5s rồi1448,khôngquycausalMSS. SSH/MQTTperformance
đạtngưỡngtrongN1;KS empiricalp/detectionN/A. Report/source/audit/raw giữtrial;
khôngsource/config/metricchange,khôngofficial/fullmới. Mininetwarning6/6giữgiớihạn.
Docs/findings/results-trial/README/handoverđãcậpnhật;3containersstopped/OOMfalse;
khôngjobđangchạy hoặcviệctay. Báocáoở
`results/trial/exp1_spe/baseline_smoke_kernel43_3600_20261112/REPORT.md`.

## 2026-11-12T16:18:55+07:00 — chuẩn bị và launch B1 baseline smoke6

User yêu cầu thử baseline mã hóa sau plaintextablation hoàn tất. ĐọcCONTEXT/
handover/decisions/lessons/findings/SPEsource/protocol; baselinechốtB1.
BootmớiDockertắt,khôngsnapshot;sudo cầnmậtkhẩu. User đãsetup5lệnh;
actualAC/Performance/3,6GHz/16policy/exclusiveCPU/RAMswap/IRQ/budget/imagesPASS.
316testsPASS;khôngđổimethodsource/config/metric. Freshtrialroot
`results/trial/exp1_spe/baseline_smoke_kernel43_3600_20261112` cóprotocol/
wrapperfreeze/admission/thermalguard/audit/cleanup. N1baseline+control/giao thức,
60s/H2stream16/duplex/requestcap100000/MQTTcompat,KS empiricalpN/A.
Job `rcd-exp1-spe-baseline-smoke-20261112`,supervisor4960,queue/inhibit/taskset;
khôngmodelpoll,completioncầnauditraw/report;khôngofficial/fulllaunch.

## 2026-11-12T11:30:22+07:00 — completion168, re-audit840PASS, pairedablationreport

Job `rcd-exp1-ablations-resume168-20261112` succeeded11:15:59/exit0/marker; artifact8406rootverified,
3containersstopped/OOMfalse. Re-auditraw840/integrity/metrics/snapshot60/config/
CLI/images/allocations/resources/policy/budget/DAQ/PPS/invocationPASS.
Firstroot scheduler chỉthêmallowlistcontinuation,exactdiffverified; methodsourcegiữ.
AuditCSVcheckvướngNone/NaN; sửa normalizemissing,khôngđổiN/A/metric,
rerunauditPASS; failurelogs giữ. 105partialtrialngoàiN,khônglọcmethodfailures.
Report20/cell/pairedStudentt95%/Wilson/discordance/bootN4/7/5/4 vàsegmentN4/5/2/3/2/4,
PNG/PDF/CSV/hashreceiptđãlưu. NoT*headerđổi140so0;noHduplicate240so0;
noLCPUsat≈62%so≈3%,nhưngfullp99caohơn3,60–4,19ms,khônggiấu hồiquy.
Docs/registry/handovercậpnhật; khôngtraffic/jobmới,khôngcầnviệctay.

## 2026-11-12T07:24:37+07:00 — reboot/setup/AC, actualpreflightPASS, launch168

User yêu cầu đọc context/tiếp baseline; baseline280/full280 đã xong, tiếp phần
ablation còn168 theo handover. Firstpreflight AC0 chặn trước traffic; user xácnhận
cắm sạc, AC1/fullpreflightPASS. 60SHA/16policy/resources/partition/budget/kernel/
Python/packages/images/clocksource và IRQidentity/normalizedactions/affinitymultiset
khớp. Prefix672/5root/source/lineage/SHAauditreceipts verified;42testsPASS.
Root6 `results/official/exp1/ablation_tstar_h_l_resume168_20261112`, first17/last20/168planverified. Job `rcd-exp1-ablations-resume168-20261112`,
supervisor4107, running1lần,queue/taskset8–15/inhibit sleep; không modelpoll.
Marker chỉ840artifacts6root; completion cầnrawreaudit840/pairedCI/Wilson/tradeoff/
bootstrata. 105rawtrial cũ ngoàiN. Không sửa source method/metric/config.
Docs/registry/README cập nhật. Hiệnkhôngcần việctay; giữnguồnAC.

## 2026-11-12T06:09:56+07:00 — usershutdown, cancel252, audit84PASS, checkpoint672

User yêu cầu tạm dừng/audit/lưu đểtắtmáy. Job252cancelled06:06:34 saurequest/
effective06:06:24,controllercancel_signalSIGKILL saugrace10s.3containersstopped/
OOMfalse,currentpolicy3,6GHz/resources/budgetkhớp. Khôngtrafficmới/khôngrelaunch.
84đủblock15–16rawauditPASS(60SHA/integrity/metrics/CLI/config/images/allocation/
resources/policy/budget/DAQ/PPS/invocation,outcomes84exit0),prefix588reverified;
combined672/N16,bootN4/N7/N5,segmentN4/N5/N2/N3/N2,còn168rep17–20.
Block17dở3raw(2finalized+1interrupted)quarantinewholeblock,37keySHAkhớp;
105rawcampaignoutsideN. Checkpoint nhỏ state/manifest/preflight/launcher/controlmap/
log/pause/quarantine/rawfileinventory/audit/lineage/actualreadbackSHA saved.
3/runroot0600chưacopy vìsudoauth;freshsetup saureboot làđủ,khôngreplaybootcũ.
Docs/registry/decisions/handoverupdated. Chờuseryêucầutiếp→setup5lệnh→compatibility→
newroot6/first17/168/verifier6root. Khôngautoresume từnotificationcancelled.

## 2026-11-12T04:08:10+07:00 — userrestore/apply3600, preflightPASS, launch252

User báo sudo restore→apply3600 success. ActualpreflightPASS:16policy/CPU-RAM/
IRQidentity/partition/budget/kernel/Python/packages/images/clocksource/source60;
588artifact/source/lineage/auditreceipts verified. Không thêm thayđổi method/source.
Launch `rcd-exp1-ablations-resume252-20261112`,supervisor260126,queue/taskset8–15/inhibit sleep;
statusrunning1lần/manifestfirst15,last20,252planverified. Guardstopanomalyđầu,
khôngauto retry,cleanup3containers. Completionmarker chỉ840artifacts5root;
notification phải rawaudit840/pairedCI/Wilson/tradeoff/bootstrata.
588/N14giữ,102rawtrialngoàiN;targetbootN4/N7/N9,segmentN4/N5/N2/N3/N6.
Docs/registry/handovercậpnhật,khôngmodelpoll.

## 2026-11-12T03:44:00+07:00 — userresume, chuẩn bị252; blockedsudo

User yêu cầu tiếp tục ablation. Sameboot,stack3stopped,actualCPU2–7max4,5GHz;
GPUcompute/tracerkhôngthấy. sudo-n yêu cầuinteractiveauthentication.
Chuẩn bịroot5ablation_tstar_h_l_resume252_20261112:launcher/preflight/verifier5root,
prefix588 artifacts/source/lineage/SHAauditreceipts4rootverified;60SHA/images/
resources/IRQ/partition/budget/kernel/Python/packages/clocksourcekhớp;42testPASS.
Offlinepreparation ghiBLOCKED_FREQUENCY,khônggiảPASS/chưatraffic/chưalaunch.
Đãchuẩnbị2lệnhuserrestore→apply3600;saubáoxongactualpreflight→longjob252trong
ủyquyền hiện tại. Khôngauto-retarget/nớiguard/bypassDocker/killjobkhác.
Docs/registry/handover cập nhật;588/N14giữ,102rawtrialngoàiN,remaining252rep15–20.

## 2026-11-12T02:52:42+07:00 — failure policy drift, userpause, audit126/checkpoint

Notificationfailed02:49:00/exit1/markerthiếu. Actual log/raw:lastnewrun168
noT*/two_nosat_r15exit0/02:48:50,beforepolicykhớp,afterCPU2–7max3600000→4500000.
Replay actualguard beforePASS/afterexception.3containers stopped/OOMfalse;
currentpolicy4,5GHz;daemonjournal02:45–02:50noentries,writerchưarõ.
User báo mới chạy job nặng, yêu cầu pause/chờupdate; khôngauto restore/retry,
khôngkilljobkhác. CurrentPythonstart02:49:21sauoutcome,khôngquynguồntừPIDđó.
Quarantine nguyên42rawblock15(41finalized+1rawexit0/guardfailed),585keySHAkhớp;
102rawcampaignoutsideN. Audit126block12–14raw/integrity/metrics/source60/CLI/
config/resources/images/policy/budget/DAQ/PPS/invocationPASS. Prefix462lineage
reverified;combined588/N14,bootN4/N7/N3,segmentN4/N5/N2/N3,remaining252rep15–20.
Docs/registry/pausecheckpoint/rawaudits/lineage588 saved. Chờusercho tiếp rồi
restore→apply3600/actualcompatibility/root5verifier; không tựresume từnotification.

## 2026-11-11T23:00:00+07:00 — reboot/setup, audit84 PASS, tiếp378

User yêu cầu tiếp ablation, đã chạy setup/mở Docker. Raw audit84 block10–11 PASS,
tổng462/N11;60 partial cũ vẫn trial. Recompute integrity/metrics; kiểm60SHA,
CLI/config/profile/images/budget/DAQ/PPS/invocation, không lọc method outcomes.
Tests ablation+continuation20PASS. Actual16policy/CPU-RAM/IRQ/partition/budget/
kernel/Python/packages/images/clocksource khớp. Device identity sysfs/normalized
actions/affinity multiset khớp; raw action orderIRQ122/27 khác, receipt ghi rõ.
Root4 mới `ablation_tstar_h_l_resume378_20261111`, preflight vàverifier4root; source method frozen giữ.
Launch `rcd-exp1-ablations-resume378-20261111`, supervisor20133/statusrunning, queue/taskset8–15/
inhibit;378rep12–20,target840. Stop anomaly đầu, khôngretry, cleanup3containers.
Completion marker chỉ840artifacts; sau notification rawaudit840/pairedCI/Wilson/
tradeoff/bootstrata, không nhập freshreference vào full280. Docs/registry đã cập nhật.

## 2026-11-11T16:36:31+07:00 — admission pause, user shutdown, checkpoint lưu

resume462 failed16:32:35 sau102 raw:84 đủblock10–11,18 partialblock12. Trước lượt103
waitcool expired900s/90°C, runner pause đúng; verifier từ chối pause. Current2–7max
4,5GHz, writer chưa rõ. User báo vừa mở job nặng, yêu cầu dừng thí nghiệm/loại ảnh hưởng/
lưu cho lần sau. Proc tree start16:16 chồng cuối block12; không dừng job dự án khác.
3containers stopped/OOMfalse, không relaunch. Quarantine nguyên18 partialblock12,
keySHA khớp;84 mới artifact/policy checked, raw audit pending,378 đã audit giữ.
Candidate462/N11, còn378 rep12–20 nếu audit84 PASS. Shutdown checkpoint11fileSHA
bao gồm3/run snapshots đã lưu ổ đĩa; snapshot cũ không replay sau reboot.
Docs/registry/handover cập nhật; user quay lại mới audit/resume root thứ tư.

## 2026-11-11T13:59:11+07:00 — đối chiếu watcher completion, xác nhận lượt thay thế

Observer v2 success/exit0/marker collector_stopped; actual artifact/trace/helper SHA/
policy kiểm khớp,0write mới, nguyên nhân vẫn inconclusive. Notification đã xử lý,
không launch thêm; ablation462 còn running, supervisor identity346210 khớp.
User hỏi chạy lại42 lượt loại: inventory xác nhận block5 đã có42 lượt thay thế,
manifest hiện tại có42 lượt block10 thay thế;42 raw bị loại=18+24 partial,
không bổ sung42 mẫu ngoài20 matched blocks/840 mục tiêu.

## 2026-11-11T13:58:03+07:00 — user dừng tracer/GPU, tiếp ablation462

User nhớ có thể có tác vụ GPU/tải nền/đổi mode ở hai lần lỗi; yêu cầu loại lượt bị
ảnh hưởng và tiếp tục.42 partial đã quarantine, giữ378 đã raw audit PASS; chưa có
window mới chứng minh cần loại thêm. User xác nhận Ctrl-C tracer và dừng GPU nặng.
Watcher v2 kết thúc collector_stopped sau1844,50s,0write/policy khớp; audit inconclusive.
Preflight source60/current16policy/CPU-RAM/IRQ/partition/budget/kernel/Python/images
khớp,378 artifact/source/lineage verified. Viết launcher/preflight/completion verifier
riêng3root; không sửa core source. Launch `rcd-exp1-ablations-resume462-20261111`,
PID346210/queue/taskset8–15/inhibit, reps10–20=462, guards giữ/dừng anomaly đầu.
Docs/registry cập nhật; chờ completion rồi raw audit840/phân tích paired/chốt module.

## 2026-11-11T13:23:40+07:00 — thông báo lỗi observer lần đầu đã xử lý

Đọc state/log thực: attempt1 exit1 tại import vì Python hệ thống thiếu psutil,
chưa bắt đầu observation. Đây là thông báo đến sau bản sửa; v2 dùng Python rcd
vẫn running, supervisor340820/worker340821/inhibit340822 khớp identity;
root tracer332918 còn chạy. Không launch thêm job, không resume official.
[Receipt](../../results/trial/exp1/frequency_writer_20261111/watch1h/attempt1_notification_review.json).

## 2026-11-11T13:22:12+07:00 — probe3 audit xong, quan sát thụ động

Job probe3 succeeded13:10:05; actual raw3/3 và58 source SHA/profile/CLI/DAQ/PPS/
metrics/policy audit PASS. Không write trong workload; trace chỉ12 helper writes
trước probe. Nguyên nhân inconclusive, package max63–66°C so với90°C ở failure.
NVIDIA doc đúng driver xác nhận nvidia-powerd có khả năng ghi scaling_max_freq,
không chứng minh culprit; finding ghi nguồn/giới hạn. Không đổi daemon/profile.
Launch `rcd-exp1-frequency-passive-watch1h-v2-20261111`, supervisor340820, queue,
tối đa1giờ chỉ quan sát; tracer user332918 giữ. Official378/840 giữ,462 chưa resume.
Observer attempt1 fail trước observation do Python hệ thống thiếu psutil; giữ log/state.
Đã kiểm import/policy bằng Python rcd rồi launch v2; không thay script/workload.
Handover/trial indices/state cập nhật; không sửa measurement source/method.

## 2026-11-11T13:05:50+07:00 — selftestBPFpass,launchprobe3

Userrestore/apply3600;rootBPFbắtpython3PID333626/333637ghi4500000/3600000đúng
CPU2–7vào13:04:09,selftest6/6PASS. Actual16policy/locks/budget/images/source60
khớp,tracerPID332918alive. Launch`rcd-exp1-frequency-writer-probe3-20261111`,
PID333874,running/queue;3casebaseline_diagnosiscũvớiworkload/profile/guards
giữ,traceroverheaddiagnosticonly. Khôngofficialresume/khôngstopdaemon/tracer.
Rootprobe3lưureadback/selftesttracesnapshot/preflight/state;trapcleanup3containers
+copytracelog. Đợicompletion(successhoặcguardfail)→audit/window/traceattribution.
Official378/840giữ,462cònlạichưa chạy.

## 2026-11-11T13:00:20+07:00 — roottracerattached,probe3prepared

UserrootbpftraceAttached2probes/READY;agentkiểmPID332918/logđúng,chưawriteevent.
CPU2–7max4500vẫnkhác3,6GHz,mọi16policykháckhớp,3containersstopped;sudononinteractive
vẫnbịđòixácthực. Chuẩnbịprobe3plan/README/run.sh(bash-nPASS),3casecũvớicùng
workload/guard/chỉtrial. Chưatraffic/chưalongjob. Usercầnrestore/apply3600ởterminal
khác;helperselfwriteslàBPFpositivecontrol. Sauactualreadback mớilaunchprobe3
qua longjobs,giữtraceruserowned;khôngofficial/khôngstopthermald. Handoverđồngbộ.

## 2026-11-11T07:54:31+07:00 — drift lần2,giữ378,tracerrootpending

Resumefailed07:48:47,lượt234new/block10:CPU0–7configuredmax3697000after,
currentCPU2–7max4500000;beforekhớp,replayguardđúng,rawexit0. 3containersstopped/
OOMfalse. Reaudit210newblock5–9raw/source/profile/CLI/DAQ/PPSPASS,cộng168cũ=378,
N9/bootN4+N5. Quarantine24rawblock10,giữ18partialcũngoàiN;no retry.
Thermaldactive/binarycósetterlàcapability,chưaactor. Chuẩnbịread-onlywriter
tracerbt;sudo-nbịđòixácthực,codegenbịtracingpermissiondeny,chưaattach/testruntime.
Khôngsửamethod/config/guard/daemon. Diagnosis/partialaudit/checkpoint/registry/
results/incidents/lessons/handoverđồngbộ. Cầnuserroottracerreadytrướcdiagnostic
writer/correction;chưađưarestore/rerunmùlần3. Resumeđíchrep10–20=462saucổngkiểm.

## 2026-11-11T02:17:41+07:00 — resumeablation672 sau setup

Usergửisetup5lệnhPASS. Actualprofile3,6GHz/CPU-RAM-IRQ/rootpartition/budget/
kernel43/Python/packages/images/clocksourcekhớp. BareIRQaffinitymapexact;19IRQ
identityđổisốWiFi/Ethernet/GPU,semanticidentity+affinitymultisetkhớppreboot.
KhôngbậtIRQrenumberflag. Chỉrun.pyallowlistablationcontinuation,316testsPASS;
compatibilityfirstrep5,59measurementsourcesgiữ,parent60snapshotSHAđúng.
Launch`rcd-exp1-ablations-resume672-20261111`,PID5697,running/queue;168retained+
672newtarget840,18partialtrialngoàiN. Trapcleanup/verifierreceipt672frozenSHA;
markerchỉartifactcomplete,rawauditpending. Handover/registry/index/runbookđồngbộ;
đợicompletion→auditinventory840theorootbyrep→pairedCI/bybootN4/N16→chốtmodule.

## 2026-11-11T02:12:21+07:00 — kiểm sau reboot

User báo reboot xong. Bootmới6cb3090e/kernel43giữ;hash6filecheckpointkhớp,
168retained+18quarantinecònnguyên. Dockerinactive/socketchưacó,rcd.slicemất,
CPU2max4500000;chưaapply/chưalaunch. Lưupost_boot_check.json trongcheckpoint
vàhandover. Usercầnsetup5lệnhsudo trướcactualreadback/compatibility/resume.

## 2026-11-11T01:48:47+07:00 — checkpoint trước reboot

User restore/apply3600 thành công rồi chuẩn bị reboot. Agent actualhostpolicy/
CPU-RAM-IRQ/rootpartition/budgetPASS,60sourceSHAkhớp,3containersstopped.
Lưu receipt/prebootpolicy/CPUlock/IRQidentity vàhashcheckpoint trên disk tại
rootablation/reboot_checkpoint_20261111;168retained/18quarantine giữraw.
KhôngcầnVM/RAMsnapshot,khôngcopyback/runstatequa boot. Handover/restart đồngbộ;
sau reboot cần setup5lệnh vàcompatibility trước chuẩn bịresume newrootrep5–20.
Khônglaunch/sửamethod/config/metric.

## 2026-11-10T23:03:22+07:00 — ablation dừng policy drift

Jobfailed22:59:04;after_workloadlượt186CPU2–7maximum3600000→4500000kHz,
beforekhớp/aftervàcurrentlệch6field;replayguardtáihiệnđúng. AC/profile/governor
ởsnapshotgiữ,actorchưarõ,journalkhôngđủquynguồn. 3containersstopped/OOMfalse.
Auditprefix4block168raw/source/profile/CLI/DAQ/PPSPASS,completeexit0. Quarantine
nguyênblock5dở18run(17finalized+1rawcomplete)theoruleoperational,khônglọcmethod
failures;officialroot168meta/quarantine18meta. Diagnostic/exclusion/partialaudit/
checkpoint/registry/results/incidents/lessons/handoverđồngbộ. Khôngsửacode,không
restore/relaunch. Cầnrootrestore→apply3600+userrequestresume;saucompatibility
chuẩnbịablationcontinuationnewrootrep5–20,giữ168,chưaallowlistresumeởrunner.

## 2026-11-10T18:40:09+07:00 — full audit/report,launchablation

Fulljobsucceeded18:31:03. Reaudit14+280raw/metric/59SHAroot/profile/CLI/DAQ/
PPSkhớp,0exclusion;containersstopped. Xuấtreportbaseline–full/perrun/meanSD/N/
Wilson/WelchCI/byboot/PNG/PDF,kiểmplot;full20/20echo,khôngthiếuID/replay,
p99/owncontroltailvàCPUgiảm. Khôngquycausalchoriêngmodulehaicampaignkhácboot/
thờiđiểm/engine. Registry/results/findings/indexđồngbộ.
Thêmablationstage/protocol/launcher,testsharedcontrols/freshreference/flagdiff/
cleanupgates;313testsPASS,actualpreflightPASS. 57sourcefullmeasurement/method
giữ,chỉscheduler vàauditcountthay. Launch`rcd-exp1-ablations-840-20261110`,
PID422643,running/queue:420ablation+140freshfullreference+280controls,20/cell.
Fullreferencemớikhônggộpvàofull280cũ. Đợicompletion→audit→pairedCI→chốtmodule
đónggóp;state/log/criteriaở[handover](handover.md).

## 2026-11-10T11:33:26+07:00 — audit pilot, launch full pipeline

Pilot23succeeded11:28:21;raw/metric recompute/57SHA/CLI/config/profile/DAQ/PPS
PASS,0exclusion. Audit script ban đầu vướng None/nan khi soCSV; chuẩn hóa null
trong verifier rồi khớp, không sửa raw/analyzer. Findings vàREADMEghiN1/giới hạn.
Thêmfullstage/scheduler,fullprotocol vàlauncher validation14→rawaudit→fresh280;
method/config/workload/metric/images giữ. 56sourcechungbaseline khôngđổi, chỉ
run.py khác;baselineplan khớpmanifestđãđo. 308testsPASS,actualpreflightPASS.
Launch`rcd-exp1-full-280-20261110`,PID36603,running/queue;registry/index/docs
đồngbộ. Chưa có kết luận hiệu quảcuối; đợicompletion→audit→so baseline–full,
rồiablation. State/log/nextsteps ở[handover](handover.md).

## 2026-11-10T10:56:47+07:00 — bắt đầu pilot trước full

User authorize chạy, chọn cuối theo đóng góp rõ vào pipeline/vấn đề/baseline;
đã cập nhật decisions. Actual kernel43/3,6GHz/policy/CPU-RAM-IRQ/rootpartition/
budget/images PASS; 283tests và authorSHA/allComposePASS. Không sửa code.
Launch `rcd-exp1-full-combination-pilot-20261110`, PID6256, running/queue;
stagepilot23 ở roottrial mới, kiểm noH/noL+Clock, stop-on-operational-anomaly,
trapcleanup3containers. Đợi completion→audit→freeze/fullfresh; trạng thái và
lệnh kiểm trong [handover](handover.md).

## 2026-11-10T10:53:20+07:00 — đối chiếu baseline với full

Đọc context/handover/lessons/report280 và module-selection/protocol/config/source
liên quan. Full=T*+H+L đã chốt; H nhắm correctness/replay, T*/Clock nhắm
dấu vết TCP, L giảm controllerCPU; không suy giảm p99 hay hết mismatch từ
screening cũ. Nguồn bằng chứng: [screening](../analysis/exp1-module-selection-20261105.md),
[baseline](../results.md). Kiểm job succeeded/3containers stopped. Chưa đo mới,
chưa sửa code; campaign còn guard chặn, noH/noL+Clock cần pilot trước freeze.

## 2026-11-10 — giải thích ảnh hưởng lỗi ID

Đọc analyzer/metricprotocol/paper§4.2,đốichiếucell280. Primary47IDthiếu(seq),
probe31thiếu/60mismatch;giảithíchrecvRTTkháccorrecttransactionlatency,
khôngquybackendIDmissingthànhwirepacketloss/khôngkếtluậnpapersai.
BổsungREPORT/findings;khôngsửametric/raw,khônglaunchtrial.


## 2026-11-10T09:08:46+07:00 — audit đủbaseline280

Jobresume28succeeded09:05:33;recompute280rawflows/metrics,57SHA/root,
CLI/images/resources/hostpolicy/IRQwithinboot/budget/DAQ/ICMPPPSđúng.
252parent+28new,14cell×20,0exclusion;partial19cũkhôngvàoN.
Xuấtreceipt/report/per-run/mean±sampleSD/N/Wilson95 vàby_boot18/2.
Baselineecho-ID5/20,route/alert140/140,RST0;mọimethodfailuregiữ.
Registry/results/findings/handoverđồngbộ. Containersdừng,khônglaunchmới.


## 2026-11-10 — user chốt chạy tiếp, IRQ distributionopt-in

Usercho tiếp tục cùngcấuhình/điềukiệnđo;acceptIRQrenumber/phânbốaffinity.
Sửarun.pyopt-incontinuationonly;giữexactper-runguardsvàsourceengine/hash.
283testsPASS;actualpreflightPASS,retain252/new28,savecurrentIRQidentity.
Legacyidentitykhôngbiết,báogiớihạnkhôngclaimdeviceequivalence. Push7219042
remoteverifiedtrướclaunch;jobbaseline28resumePID7122,queue,runningverify1lần.
Manifest57SHA/28new/inherit18blockverified;completionaudit280cònchờ.


## 2026-11-10 08:21 UTC+7 — setupPASS,IRQlegacychặncontinuation

Userrootsetupthànhcôngsaukhiđổivềrepođúng. ActualCPU/RAM/policy/images/
budget/partitionvàruntimesourcekhớp. IRQnumbermapkhác;userchophépsemantic
comparetheodevice,chỉnốikhiprovetươngđương. LegacykhônglưuIRQactions/chip/
device;journalbootcũkhôngcófullmap,khôngđủchứngminh. Lưuold/newreceipt,
khônglaunch/sửaguard/sửaoldmanifest. Chờchọnfresh280hoặcgiữ252dở.


## 2026-11-10 08:17 UTC+7 — yêu cầu resume, kiểm compatibility trước setup

User yêu cầu tiếp tục cácbaseline. Ưutiên Exp1dở;kernel43/Python/packages/
clocksource/57sourceSHA khớpmanifest;nextrep19. Predictedpolicy saucap3600
khớp;actualcap4,5GHz,Docker chưa chạy,`/run/rcd-*`vắng. sudo cầnxácthực;
chờuser5lệnhsetup,agent sẽreadback→rootcontinuationmới28run.
Chưalaunch/traffic;giữ18block252balanced,partial19 khôngnhậpN.


## 2026-11-10T07:32:47+07:00 — user tạm dừng để tắt máy

Cancel jobbaseline280 bằngcodex-long-jobs;cancelled/cancel_effective07:31:48,
escalatedSIGKILL.3containersstopped,khôngmeasurement/challengeprocess.
Checkpoint `owner_pause_audit.json`:260finalized,18blockđủ=252balanced;
block19có8finalized+1pending(`baseline/seq_sat_r19`),57SHAkhớp.
Khôngdelete/move/retryraw. Registry/results/handoverđãđồngbộ;fullscientific
auditcònchờ. Chỉ khiuserresume mới kiểmactualruntime/locks sauboot rồi chọn
continuationrootmới từrep19 nếucompatible;khôngtựrestart hoặc resetcampaign.


## 2026-11-10 01:34 UTC+7 — audit validation14PASS,chuẩn bị official280

Jobvalidation14 exit0/markerđúng;raw14/flows/59SHA/guards/profile/CLI/DAQ/ICMP
đúng,0operationalexclusion. Giữ methodoutcomes:12 requestdư,4 backendIDthiếu,
4replyIDmismatch/1echofail. Currentboot/profile/infra khớp;containersđãdừng.
Đăng ký freshroot `paper_baseline_kernel43_3600_20261110`280/20block;
khôngimports,stop-on-operational-anomaly,khôngretry. Push93c75bdremoteverified
trướclaunch. Job `rcd-exp1-baseline280-k43-3600-20261110`,PID90607,queue,
runningverify1lần;manifest57SHA/280plan/no-continuation/profilematchverified.


## 2026-11-10 01:12 UTC+7 — audit môi trườngPASS,chuẩn bị validation14

Jobenv3600exit0/markerđúng;raw24/metrics/checks/6CI/62SHArecomputekhớp.
6/6CIđạt cả±1%,worst0,651%;lab0swap/OOM,mọi blockingruntimecheckPASS.
Whole-hostswap-out4lượt(recordonly),khôngloạimẫu;containers/challengeđãdừng.
Actualpolicy/boot/infra vẫnkhớp. Chạyvalidation14rootmới,rồiaudit→official280
theoủyquyềnuser;khôngimporttrial/khôngretryanomaly.
Push `e0d0aa5` remoteverified trướclaunchvalidation14. Job
`rcd-exp1-validation14-k43-3600-20261110`,PID69034,queue,runningverify1lần;
59frozenSHA/14planverified. Completionaudit trướcofficial280.


## 2026-11-10 00:26 UTC+7 — nạp context, chuẩn bị kiểm lại3,6GHz

Đọc CONTEXT/handover/decisions/lessons/findings và docs thiết kế hiện hành;
không mở archive/raw lịch sử. User yêu cầu baseline, sau đó chốt kiểm lại môi
trường3,6GHz trước. Kernel43; Docker socket vắng, `/run/rcd-*` vắng,
CPU2–7 max4,5GHz. 272tests PASS/4,02s, author source/Composeconfig PASS.
User đãsetuproot;actual16policy/resources/images/CPU-RAM-IRQ/partition/budget
PASS. ChốtbiênCImean/request/s±1%,p99±3%,báo±1%thamchiếu trước fresh24;
protocol/report đãsửa,278tests PASS/3,64s. Không sửa/reclassifyrawcũ,khôngretry tới pass.
Push `3c78c3d` remoteverified trướclaunch. Job `rcd-exp1-env3600-p99-3pct-20261110`,
PID13022,queue,runningverify1lần/logattempt1/24. Worker đo→report→gate24/6CI;
completion auditraw trướcvalidation14/official280. Khôngmodelpoll.

## 2026-11-08T00:43:26+07:00 — audit cap3400 thất bại gate, giữ baseline dừng

Job kết thúc00:39:34 exit1 tại assertion CI;24attempt đều exit0.
Recompute24raw/metrics/checks/6CI khớp;62SHA/source/profile/allocations/infra
đúng, mọi blocking runtime check PASS.4/6endpoint đạt, one/two p99 đều fail.
3container/stressor dừng; không harness crash, không retry/auto-nextcap.
Actual3400/canonical3600 giữ; validation14 chưa chạy, officialN0.
Receipt và giới hạn causal lưu [trial](../../results/trial/exp1/isolation_kernel43_cap3400_20261107/README.md);
checkpoint docs/bàn giao, chỉ version evidence nhẹ, giữ bulkraw tại chỗ.

## 2026-11-07T23:57:20.216691+07:00 — launch trialcap3400 sauuserroot/readback

Userretarget3400success;only6labmaxchanges,16policy/resources/IRQ/partition/
images/budgetreadbackđúng.272testsPASS,push4bf7c56remoteverifiedtrướclaunch.
Job `rcd-exp1-kernel43-cap3400-20261107`,PID63867,queuerunningverify1lần,
62sourcefreezeverified. Fresh24sameprotocol/CI±1%;noretry/auto-nextcap,
khôngclaimfixtrướcevidence. Canonical3600giữtớikichọn,chưaofficial.
[Bàn giao](handover.md).

## 2026-11-07T23:55:05.750377+07:00 — chẩn đoán offline và chuẩn bị trialcap3400

User cho thửkhóakhác. RawRTTp99loopredtáihiệnCI1,260%;rank3hypotheses,
offline thấypair2p90+2,81ms/median+0,880ms,clockstep0,005ms,controller≈96–99%.
Chưakếtluậncausalpower/kernel/IRQ. Chọnonetrial3400chỉ6labmaximums,N6/24/
seed/proxy/metric/±1%giữ. AddcandidateCLI+protocol,safeguardtestsred→green,
272testsPASS. Userretargetsudo3400/readback16policy/resources/infra/imagesđúng.
Pushsnapshottrướclaunch;official0,khôngnextcap/retryuntilpass. [Bàn giao](handover.md).

## 2026-11-07T23:42:37.111403+07:00 — auditkernel43 failedCI, dừngđúngprotocol

Jobfailed23:39:51 sau24complete,CIonep99upper+1,260%>1%;5/6CIđạt.
Recompute24raw/metrics/checks/6CIkhớp,62SHA/allocations/policy/infrafixed,
allblockingruntimePASS. Khôngharnesscrash/guardabort/timeout/OOM/labswap/
replyloss/DAQdrop. Record-onlythermal23khôngphảilýdojobfail. Cleanup3container/
stressormatches,noactiveprocess. Official0/validation14chưabắtđầu;khôngretry.
Raw/audit/sensitivitygiữtrial,khôngloạipair2/nớingưỡng/quynhânquảkernel.
[Bàn giao](handover.md).

## 2026-11-07T23:00:29.736201+07:00 — launch kiểm nghiệm kernel43 trước baseline

User yêu cầu kiểm nghiệm rồi baseline. Actualpreflight CPU/RAM9noswap/
partition/IRQ/budget/images/16policy đúng;sourceGitHubdf6d6f7remoteverified.
Launch `rcd-exp1-kernel43-isolation24-20261107`,PID11622,queuerunningverify1lần.
Fresh24/N6pairedcase,cùngprotocolcap3600/guard98/6CI±1%,62frozenSHAverified.
Localworker đo→report→gate24/CI/artifacts;khôngmodelpoll. Completionaudit,
đạt mớivalidation14 rồifreshofficial280;anomalystopnoretry. [Bàn giao](handover.md).

## 2026-11-07T22:21:54.748253+07:00 — reset raw kernel42, gọn context và checkpoint GitHub

User authorize xóa raw campaignhiện tại, gọncontext/docs,pushtrướcbaseline.
Xóa đúngbaseline/controls:10765files/55345287bytes. Trước xóa export193metrics,
fileinventorySHA;57frozenSHA/manifest/log/receipts giữ,trialkhác nguyên vẹn.
CONTEXT12dòng,bàngiao47dòng,runbook97dòng;loạiquyếtđịnhvậnhànhđãthaythế,
giữevidence/lịchsử trongfindings/sessionlog. Registryrawdeleted,Nnew0,
khôngcontinuationkernel42. Kernel43 cầnvalidationtrước fresh280.
268activetestspass,24Composeconfigspass,linkcheckngữcảnhhiệnhànhpass;614stagedblobs
secretpatternscan0match. VersionCONTEXT/instructions/
skillsproject vàsource/config/docs/provenance,khôngenv/credentials/cache/rawbulk.
Archivekhôngđọc/index;oldtrackedscriptđãmove/deletegiữtrongGithistory.
Checkpointtrênmainđãpush,remoteSHAverified;receipt ởchecksreset20261107.
Chưa chạy baseline. [Bàn giao](handover.md).

## 2026-11-07T22:10:54.861186+07:00 — xác nhận kernelupdate; chờchốtscopebaseline reset

Aptlogdist-upgrade15:26–15:27ngày2026-11-07 cài43;bootmớikíchhoạt43.
Userđềcậpxóa/chạylạibaseline;inventoryroot193finalized+1pending,81MiB.
Đãhỏi xóachỉrawbaseline/controls(giữprovenance/trial)haygiữraw/newrootN0,
trênkernel43cầnvalidationtrướcfresh280. Chưaxóa/chưalaunch.
[Bàn giao](handover.md).

## 2026-11-07T22:08:14.084947+07:00 — hướng dẫn boot kernel baseline

Usermuốnđúngcấuhìnhtrước. MáyUEFI,GRUBhidden/timeout0;kernel42vẫncài.
Hướngdẫnreboot/Esc/Advancedoptions/chọn42khôngrecovery,verifyuname,
áp lại5lệnhkhóa.Chưatraffic/khôngđổibootdefault;grub.cfgrootonlysudocầnuser.
[Bàn giao](handover.md).

## 2026-11-07T22:05:47.761745+07:00 — user reboot/khóa, continuation bịkernelguard chặn

User áp5lệnhsudo thànhcông. ReadbackCPU/RAM/IRQ/rootpartition/budget/images/
16policy đúng;Python/packages/clocksource/57sourceSHAkhớp. Kernel42→43,
strictcontinuationrejectkernel;khôngtraffic/khônglaunch/3containerđãdừng.
Kernel42vẫncàisẵn. Đãhỏiuserboot42tiếp13blocks hoặcgiữ43lậpcohortriêng;
khôngnớiguardhoặctrộnbootkernel. [Bàn giao](handover.md).

## 2026-11-07T20:04:49.013366+07:00 — user yêu cầu pause để tắt máy

Cancel `rcd-exp1-baseline3600-official-20261107-1539` hiệu lực20:04:04;controllerescalateSIGKILL,
explicitdockerstop3verifiedRunningfalse/OOMfalse,khôngmeasurementprocess.
193finalized,13completeblocks=182balanced;block14có11finalized+1pendingrawmeta
thiếuoutcome/integrity/study/backgroundafter.57snapshot+activeSHAverified.
Giữraw/log,saveowner_pause_audit,registry/docs/handover;khôngautoresume.
Chờuserbắtđầulại,khóasau reboot,newrootcontinuechỉcompatiblecompleteblocks.
[Bàn giao](handover.md).

## 2026-11-07T15:40:13.091603+07:00 — launch officialbaseline3,6GHz sau reboot

User xác nhận đã khóa và chọn stopfirstoperational/harness, giữ methodoutcomes.
ActualCPU/RAM/IRQ/rootpartition/budget/images/16policyverified;79testsPASS.
Thêm runnerstopflag+official-onlypipeline, cleanup bắt lỗi; giữ scientificsettings.
Prelaunch/snapshot57SHA verified; launch `rcd-exp1-baseline3600-official-20261107-1539`
PID30474,queue,taskset8–15/inhibit; statusrunningverify1lần.
Fresh280/rootpaper_baseline_3600_20261107,khôngrepeat14/24,khôngimporttrial.
Long-jobs chờ local; anomaly dừng không retry/relaunch. [Bàn giao](handover.md).

## 2026-11-07 15:35 UTC+7 — đọc context, preflight baseline sau reboot

User yêu cầu officialbaseline cấu hình khóa qua long-jobs, dừng bất thường.
Đọc context/handover/decisions/lessons/findings/protocol/source/receipt liên quan.
Recheck14validation đủ, frozenSHA nguyên vẹn; active3diff chỉ bỏ emptygroupgate/
metadata. Runtime Python/kernel/packages/clocksource khớp;47testsPASS.
Chưa launch: Docker chưa bật, /runlocks mất, sudo cần user nhập mật khẩu.
Đã gửi5lệnhsetup và hỏi stop phạm vi operational/harness hay cả methodoutcomes;
runner cũ retry3 nên cần chốt trước run. [Bàn giao](handover.md).

## 2026-11-07 13:00 — userpauseđểtắtmáy; sửa incorrectKagglewait

Cancelledbaselinepipeline12:58:57,explicitdockerstop3containersverified.
Isolation24đãxong,validation14/14auditreceiptđủ,official0/chưamanifest.
PipelineđãchờnonemptyKagglegroupnhiềugiờ. UserxácnhậnKaggleđãxong;agentnhầm
processpresencevớiunfinishedwork,đãnhậnlỗi. Bỏloopemptygroup vàstrictflag,
giữCPU/RAM/IRQ/partition/budgetguards,42testsPASS;khôngrestarttask.
Source/rawoldfreeze giữ,pauseaudit/registry/handoversaved;usercóthểtắtmáy.
[Bàn giao](handover.md).

## 2026-11-07 05:01 — isolation24 đạtCI,auditxong;launchbaselinepipeline

Jobisolationrestart kếtthúc04:57:22;24/24,12pairs,6CI95%±1%đạt,worst0,559%.
Recompute24rawkhớp;62SHA/cpu-ram/irq/rootpartition/budget/knowncoverageđúng,
0timeout/guard/OOM/labswap/replyloss/DAQdrop,cleanupđúng. Recordonlythermal23
khôngblocking,reportqualifiedfalsevìdiagnostic,nosuperclaim. Ownerđãauthorize
baseline sauisolation;Kagglelocalgroupvẫnpop1. Chuẩnpipelinevalidation14trước,
đợiKagglegrouprỗngtrướcofficial280,strictquietguardcampaingstart/pre/post;
100relatedtestspass. Launch `rcd-exp1-baseline3600-pipeline-20261107`,PID154424,
deliveryqueue,trialrootbaseline_runtime_validation_3600_20261107,officialroot
paper_baseline_3600_20261107 đăngkýpreparedN0,khôngimporttrial. [Bàn giao](handover.md).

## 2026-11-07 04:14 — owner làm rõ isolation trước baseline; restart24fresh

Useryêucầubaselinekhi máyriêngvàbáorảnh;agentcancelpilotđểchuyển04:07:47,
explicitdockerstopcleanup,3finalized+1rawunfinalized giữ,source snapshot62đúng,
reportincomplete/noCI. GroupKagglevẫnIO22MiB/15s,CPU0,006core;nêufact/hỏiwait.
Userlàmrõ **isolationtrước** nênchưabaseline. Chuẩnbịbaselineguardresourceprofile/
pipelinevalidation14→official280,nocorerulemetricchange;98relatedtestsPASS.
Canonicalmax6labgiờ3600(cùngactualtrước),baselineproto trạngtháipreparedpending.
Launch `rcd-exp1-isolation-locked-restart-20261107`,PID105793,deliveryqueue,
24fresh/N6pair/case,cùngprotocol/CI±1%/hardware,noimports. Khôngsourceedit khiđo.
[Bàn giao](handover.md).

## 2026-11-07 04:02 — userapply thànhcông, launchpartition-budgetpilot

Userrootapply2helpers;readback04:01:43 đầyđủ partitionroot/exclusive2–7,
Kagglecommon200%CPU/E8–15/16MiB/s mỗi chiềuIO,knowncoverageđủ;16policy/
CPU-RAM/IRQ/images/sourceđúng. Launch `rcd-exp1-partition-budget-cap3600-20261107`,
PID96810,deliveryqueue,24fresh/N6/case,samescenario/metrics/CI±1%/guard98.
Successpatternchỉfull24JSON,khôngconditionalphase-complete. Officialpaused,
khôngPMU/perf/sourceedit/budgetchangesđođangchạy. [Bàn giao](handover.md).

## 2026-11-07 — chuẩn bị phương án scheduler partition + cap Kaggle

User yêu cầu thử cách khác; cho CPU/I/O cap nhómKagglelocal. Researchprimary
xácnhậnrootpartitiongiữbalancing,isolatedcầnpinning;systemd259khôngnative
CPUSetPartition. Chuẩn bị2helpersrootapply/undo,PIDFDscope+dùngslicequota
chung200%/E8–15/16MiB/s mỗi chiềuIO,noRAMcap,noStopUnit. Known parent
run_y50_transfer.py+wrappers/children,khôngIDE/session. Read-onlyplans/introspect
và127testspass;chưahostapply/chưatrialmới. Workerfreeze/guardpartitionbudget,
separateCPUlockbefore receipt+2helpersSHA;freshprotocol24/N6/±1%/guard98.
Đãhỏiuserchạy2lệnhsudo;khôngbypasspassword. [Bàn giao](handover.md).

## 2026-11-07 03:13 — audit pilot3,6GHz hoàn tất

Jobcap3600 kết thúc03:11:04,24/24 complete,12 cặp.60SHA và16policy/resources/
images/CPU-RAMnoswap đúng;raw24 integrity/metrics/checks recompute khớp;
khôngtimeout/guard/OOM/labswap/DAQdrop. CI p99 one vượt±1%, cácmetrickhácđạt;
chưa chốt profile, giữtrial/officialpaused,khôngautorerun. StressorPID/container
đãdừng. Ghi hạn chế cpu_lock pre receipt bịoverwrite; chưa sửa frozen source.
ResearchPMU đãxong,index note; defaultMemGuardevent khôngmatchADL,initfailpath
cầnfix;khôngprobe/load/đổiquạt/sysctl/Kaggle. [Bàn giao](handover.md).

## 2026-11-07 02:30 — launchpilot3,6GHz;userhỏicôngcụRAM/cache/bw

Userretarget3600 thànhcông,prelaunch16policy/resources/IRQ/CPU-RAM9noswap
verified,211testspass. Launch `rcd-exp1-isolation-cap3600-20261107`,PID33347,
deliveryqueue,24planned,source60SHAfresh/cáckhácgiữ. Khitraođổivẫntạodoc
handovervàlaunchtheoauthđãcó. Userhỏicôngcụ:dùngcgroupsRAMđãthật,MemGuard
cònPMU/initgate. Giao1researchagent chỉđọctìmIntelPMUhybrid/defaultIDs,
khôngbuild/perf/benchmark/moduleloadtronglúcpilot. [Bàn giao](handover.md).

## 2026-11-07 — userchọn3,6GHz;chuẩnbịretarget

Thêm3600vàohelper/runner/isolationcandidates;oldtimingprotocolgiữ3800gate.
211testsPASS,read-onlyplan6labmax3800→3600,containerstopped/rootstatecòn.
Đãhỏiuserchạyretarget3600bằngsudo,actualvẫn3800,chưađo. Fresh24plannguồn
ram_cpu_lock_cap3600,sameCPU-RAM/guard/workload/metrics/Kagglebackground.
[Bàn giao](handover.md).

## 2026-11-07 02:23 — auditpilotRAMlock controlledstop

Jobworkflowexit0 nhưngcandidatefailed_guard,4complete/5attempt trên24planned;
r5two/r2/challenge99>98,137khôngtimeout/OOM. Swap/OOMlab0cả5,60SHA/policy/
CPU-RAM/IRQ/image/CLIđúng,4metricrecomputekhớp. Peakparent≈441MiB,chưatest
đến9GiB. CleanupPID/3containersđúng,reportincomplete/khôngN6CI. Đãhỏiuser
thử3,6GHz(đềxuất)hoặcgiữ3,8làmmát;chưachọn/chưađổicodepresets/chưađổicap.
Khôngtựretry/nângguard/nhậpofficial. [Bàn giao](handover.md).

## 2026-11-07 02:14 — pilotCPU/RAMlockdướiKaggle + quạt/toolaudit

UserchophéptrialdướiKaggle;máyreboot,Dockeroff/lockmất/cap4,5. Userbootstrap
thànhcông sau lỗiCLIxuốngdòng;actualCPU/RAM9noswap/16policy3,8/imagesđúng.
MemGuardgốccompilefail,APIcompatbuildpass,chưanạpvìPMU/failpathgates.
Researchskilldelegate1agentread-onlyquạt:khôngverified82S9/JMCN,giữPerformance,
khôngEC/driverwrite. Thêmprotocolisolation:hostCPU/swaprecord,labNoSwap/OOM
blocking;208testsPASS,core/stressor/metricgiữ. Launch
`rcd-exp1-isolation-ramlock-20261107`,PID18111,deliveryqueue,24planned.
KhácprotocolN8cũ,khôngretrofit/importofficial. [Bàn giao](handover.md).

## 2026-11-06 21:17 — RAMapplyverified,giảithíchcôngcụsoftware

Userchạylockscript,parentMemoryMin/Max9GiB+SwapMax0verified,cùngDocker
2/6/1NoSwap/CPUlock/16policy3,8.3containersdừng,khôngchạymạng/chờKaggle.
Giảithíchpqos/resctrl cầnRDT;MemGuard/PALLOCsoftwarekernelcóthật nhưng
chưaverifyhybrid/kernel7.0,khôngtựcài hoặcđổicampaign. Nguồnprimarylưu
capabilityREADME;đây làgiảithíchkhảnăng,khôngquyếtđịnhpilotmới.
[Bàn giao](handover.md).

## 2026-11-06 — audit tài nguyên, tăngbảovệRAMtheouser

Read-onlyCPUIDP/E choRDT/CAT/MBA khôngexpose,L3chungall16/1NUMA. MemoryMin9
khôngreservephysical;parentmax/swapmaxcònmax,DockerSwap2×RAMcaps. Userchọn
giữDocker,tăngRAMprotection. Patchparentmin/max9swap0+overlaymemswap=RAM,
root/stoppedguard/readback/unlock;cpu_lock/resourcesfailfast. Bashsyntaxvà
201testspass (2fixtureMemorySwapcũđãcậpnhật). Dockercomposemerge kiểmđúng;
create--no-build3stoppedcontainers,pinnedIDs/RAM/swapđúng,khôngtraffic.
Hostparentchưaapply;đãyêucầuuser `sudo bash scripts/lock_cpus.sh`. Vẫnchờ
userKagglexongtrướcmọiđo;khôngVM/hostRAMcap/đụngKaggletasks.
[Bàn giao](handover.md),[audit](../../results/trial/exp1/resource_capability_20261106/README.md).

## 2026-11-06 — làm rõ khóaCPU và ngưỡngngoạitải

UserhỏiCPUđãkhóa thìcôngviệckhác dùnglabCPUđược không. ReadbackCPUset đúng;
78,45%đo10CPUlogicngoàilab,gồmproxy+nền,khôngchứngminhxâmnhậplabCPU hoặc
RTTbịsai. Ghi rõ“lượtbịnhiễu”trướcđóquámạnh;viphạmenvelope,chưacausalimpact.
Cache/RAMbandwidth/sharedplatformcònchung. Khôngđổicheck/launch,tiếptụcchờ
userbáoKaggleđãxong. [Findings](../findings.md).

## 2026-11-06 20:53 — N8 dừng8/32;chờuserxongKaggle

JobN8workflowexit0 nhưngcandidatefailoperational,lượt8outsidep9578,45%/50,
swapout4096B>0.8workloadscomplete,0timeout/loss;60SHA/resources/policy/CLI/
lock/metricsrecompute đúng;khôngguardabort. KhôngsuythiếuRAM (available6803MiB)
hoặcfrequencyfail. Userxácnhậnpull/auditKaggle,sẽbáoxongđểtiếp;paused,
khôngrerun/đổicheck/canthiệpKaggletasks. Raw8giữ/reportincomplete,cleanup
PID/3containers đúng. Khiuserresume cầnpreflightnền+freshconfirmationroot,
khônggộp8cũ. [Bàn giao](handover.md).

## 2026-11-06 20:37 — auditN6 đủ12pair;userchọnfreshN8

Boot2jobxong20:33:01,6/6mới+9paircũ=24selected/12pair,25rawgiữ.
Auditrecompute24metrics đúng,quality/resources/CLI/lock/policy/hashđúng,
stressor/containersdừng. MeanRTT/throughputCI±1%pass;p99CI còn vượtbiênphíaâm,
khônglàslowdown%. Userchọnfresh8pair/case32lượt mộtboot,guard98/±1%giữ,
khôngimportN6 hoặcrepeatđạt. Thêmprotocolconfirmation+flag/reportN;32testspass.
Prelaunchđúng;launch `rcd-exp1-timing-confirm8-cap3800-20261106`,PID22641,
deliveryqueue. Officialpaused/profilepending. [Bàn giao](handover.md).

## 2026-11-06 20:23 — tiếp tục diagnostic sau reboot

Userresume; bootmới d5d2284d… Dockerchạy nhưngCPUlockmất/cap4,5. Userchạy
lock_cpus.sh+apply3800; readback16policy/resources/images/lock đúng. IRQfixed18,
recordkhácboot. Thêmcontinuationfreshroot giữ9paircũ,6lượtmới đủ3pair,không
pair singleton qua boot; parentSHA/sourcefreeze.27targetedtestspass.
Launch `rcd-exp1-timing-cap3800-boot2-20261106`,supervisorPID9407,deliveryqueue.
Officialvẫnpaused;chưachốtprofile. [Bàn giao](handover.md).

## 2026-11-06 17:38 — dừng ngay để user tắt máy

Userđổi yêu cầu sangdừngngay/tiếpsaumởmáy. Canceljobdiagnosticqua longjobs,
SIGTERM17:37:38;worker/stressor hết,explicitdockerstop3 vàverifydừng.
Audit19/24finalized=9pairđủ+singletontwo/r5challenge;attempt20background
chưa rawrun.60SHAđúng,nonthermalchecksallpass. Reportincomplete/qualifiedfalse,
khôngCIcuối. Raw/sourcegiữ,paused. Bàn giao3paircònphải đo đủtrongbootmới
(two/r5,one/r6,two/r6),khôngghépsingletonqua2boot;runnerchưaresume,chưa
implementcontinuation. Docker/CPUlock/apply3800manualsaureboot,profilepending.
Khôngjobmới/khôngshutdownmáythayuser.
[Bàn giao](handover.md),[audit](../../results/trial/exp1/runtime_robustness_20261106/cap3800_timing/pause_audit.json).

## 2026-11-06 — user yêu cầu dừng sau diagnostic hiện tại

Để `rcd-exp1-timing-cap3800-20261106` hoàn tất,audit/tổnghợp rồi tạm dừng
cho user tắt máy. Khônglaunchmeasurementtiếp hoặc restartofficial. Chưa
báo antoànshutdown khi job cònchạy;callback xácnhậncleanup vàghi bàn giao.
[Bàn giao](handover.md).

## 2026-11-06 — auditgrid;launchdiagnostic timing3,8GHz theo user

3,8screen1/24failthermalbound,counter2091ms/38,608s;workloadcomplete,
60SHA/policy/resources/proxyđúng,11PID/3containersdừng. Gridkhôngprofileđạt,
khôngpairedtiming. Userchọn6cặp/case tại3,8GHz,guard98giữ,counterrecordonly,
khôngautopromoteofficial. Thêmprotocolriêng+workerflag+reportdiagnostic;
25targetedtestspass (17helper+8robustness). Prelaunch3,8GHz/lock/images đúng,
measurementcore/stressor khôngđổi. Launch`rcd-exp1-timing-cap3800-20261106`,
PID285552,deliveryqueue,24planned. Officialpaused/rawgiữ.
[Bàn giao](handover.md).

## 2026-11-06 — launch kiểm định3,8GHz

Userretarget3800 thành công. Prelaunch16policy/resources/images/lock đúng,
60sourceSHA khớp4GHz,stack/processđo idle. Launchjob
`rcd-exp1-robustness-cap3800-20261106`,supervisorPID282287,deliveryqueue,
24planned cùngprotocol/queue/guard98. Officialpaused/rawgiữ;không thay
source/method hoặc test song song trongphase.
[Bàn giao](handover.md).

## 2026-11-06 — audit3,9GHz, chờ3,8GHz

Job kết thúc16:41:02UTC+7;candidatefailoperational,dừng1/24. Workload hoàn tất,
khôngtimeout/mấtgói;CPU2 counter2792ms/38,410s vượtbound,không slowdown%.
60SHA/design/queue đúng,policy/resources/images/lock khớp. Proxy2,494cores,
RAM/swap đủ.11PID và3containers dừng. Đã yêu cầu userroot retarget3800;
khôngjobđo tiếp,official vẫnpaused/rawgiữ.
[Bàn giao](handover.md).

## 2026-11-06 — launch kiểm định3,9GHz

Userretarget3900 thành công. Prelaunch16policy/resources/images/CPUlock đúng,
60sourceSHA khớp4GHz,stack/processđo idle. Launchjob
`rcd-exp1-robustness-cap3900-20261106`,supervisorPID276951,deliveryqueue,
24planned,cùngprotocol/queue. Entrypointskill khôngexecutable nên gọi bằngbash,
không thay permission hoặc experiment. Official vẫnpaused;raw giữ nguyên.
[Bàn giao](handover.md).

## 2026-11-06 — xác minh callback hủy baseline

Thông báo hủy đến sau audit trước; state xác nhận SIGTERM theo user lúc
15:59:39UTC+7. Đếm lại raw:30observations hoàn tất;block1/2 đủ14mỗi,
block3 có2;1run dở thiếuoutcome/integrity. Không campaign_receipt cuối.
Ba container dừng;không resume hoặc sửa raw. Tiếp tục chờ output user
retarget3900 để kiểm định tài nguyên.
[Receipt](receipts/exp1/baseline-fixed-cancel-verification-20261106.json).

## 2026-11-06 — audit kiểm chịu ngoại tải4GHz

Job kết thúc16:29:47; workflow succeeded nhưng candidate không đạt, dừng1/24.
Workload đủreply, khôngtimeout/mấtgói;CPU2 counter5382ms/38,213s vượt bound.
Không là slowdown%; chưa có backgroundpair.60SHA/policy đúng, proxy2,494cores/
2064,625MiB.11PID và3containers đã dừng. Đã yêu cầu userroot retarget3900,
chờ output; không job đo tiếp. Raw official giữpaused.
[Findings](../findings.md), [bàn giao](handover.md).

## 2026-11-06 — userpauseofficial,kiểmchịungoạitải

Userchọnpause vàenvelopebrowser+IDE nhẹ/vừa. Canceljobbaseline230227 qua
longjobs,SIGTERM15:59:39,stop3containers. Raw30finalized/2block28balanced/
1pendingmeta giữ. Khôngreuse/reclassifyxóa vội. Thừa nhận4GHz chưa kiểmoutside
nên launchofficialquásớm. Khóaprotocol3cap/24runmỗi/pairedCI±1%+operationalbounds.
ProxyCPU25%mỗi10hostCPUs+RAM2GiB. Preflight1Eventsignaldeadlock,V2healthcheck
shutdownrace;sửaRawValue/stopflag,V3pass2,486CPUcores/RSS2065MiB/exit0/cleanup
0,264s.21targetedtestspass;không dữliệumeasurementbịtrộnpreflight.
Launch`rcd-exp1-robustness-cap4000-20261106`,PID273450,deliveryqueue. Retarget
3900/3800helperatomic+rollback đãtest,cầnuserroot khi đếnpha sau.
[Bàn giao](handover.md).

## 2026-11-06 — validation98 đạt14,launch freshofficialbaseline

Validation98job15:10:51,rawaudit14/14complete,0exclusion,56SHA/fullpolicy/
resources/CLI/lock đúng,PCAP/IDS/DAQdrop0,alert/route đúng. Baselineprobe sai
4replyID/backendmissing2,seq/satmissing2 giữmethodoutcomes. Active thermal-
state0,010s/14run khônglàcausalperformance-loss. Freeze cap4GHz/guard98 cùng
mọiarm. Freshrootpaper_baseline_fixed_20261106,20block/280run,khôngimporttrial.
Livepreflightsource/resources/policy/images/lockpass,systemdinhibitprobe pass.
Launch`rcd-exp1-baseline-fixed-20261106`,PID230227,deliveryqueue;registry/official
index cậpnhật. Wrappermarkerfullcompletehoặcpause,callbackphảiauditactualN.
[Bàn giao](handover.md).

## 2026-11-06 — guard95 controlledpause,launchguard98

Job95 succeededworkflow14:48:07 nhưng0/14complete,3attemptchạm96>95.
Audit56snapshotSHA/policy16CPUpre-post/startupallocation/CLI/CPUlock đúng;
khôngtimeout,partial125/125/0rows,không đủDAQ/completedRTT. Khôngquy riêng
chohostload (fullmonitorp9544,41/19,10/16,98%). Candidate95khôngvalidated.
Đổi98 trongphạmviđãủyquyền,cap4GHz/cácphươngpháp/workload/metricsgiữ.
Launch`rcd-exp1-cap4000-guard98-validation-20261106`,PID212264,deliveryqueue.
User hỏi98giảmxungkhông:guard chỉabort,khôngngăn giảm xung;chưa finalprofile.
[Bàn giao](handover.md).

## 2026-11-06 — captrial6/6,audit và validation14 ứng viên95

Capjob succeeded14:35:12; rawaudit6/6,54SHA/profile/resources/CLI/lock đúng,
0reject. RTTp99cost0,657/0,612%,throughputcost0,280/0,203%;thermal-state giảm
99,818/98,789%,không suy thành tăng hiệu năng. Outsidep9536,05% giữ nguyên.
Snapshot52/54source guard/captrial trước đổi policy,rerunaudit pass.
Chọn4GHz/guard95 ứng viên; thêm readonlyhostpolicyguard campaign/pre/post và
continuation check,208testsPASS. Canonical95,officialN0/root90khôngresume.
Launch`rcd-exp1-cap4000-guard95-validation-20261106`,PID207159,deliveryqueue;
14run6case+controls+probe,nguồn freeze mới. Chờcallbackauditmọiexclusion/outcome.
[Bàn giao](handover.md).

## 2026-11-06 — applycap4GHz thành công,launchtrial6

User sudoapplypassfullreadbackstable250ms. Agentkiểmactualsnapshotkhớpexpected,
AC1/52commonSHA/actualCPU-RAM/images/CPUlock đúng,stackstoppedprelaunch.
Receipt frequency_cap_4000_20261106/apply_verified.json. Launchjob
`rcd-exp1-frequency-cap4000-20261106`,PID192473,deliveryqueue;6loadedauthorcontrols
one/two×3,guardtrial98,cool80×10s,khôngretry. Canonical90/officialN0 giữ.
Cap4GHzgiữsaujobtớiuserrestore/reboot;khôngđổi policyngoàilab.
[Bàn giao](handover.md).

## 2026-11-06 — rootprobe xác nhận delayedreadback, sửa boundedwait

Receipt1793948821504672725:immediateCPU2/3max4,5GHz,sau250ms toàn bộsnapshot
khớp4GHz;restore4,5GHz cũngkhớp,khôngworkload,stalesnapshotcleared. Copyreceipt
vào guard_calibration_20261106/frequency_probe.json. Reproducepatternđỏ trước
fix;thêm boundedwait2s/fullpolicystable250ms,failfastfieldngoài6labmaximums,
rollbackchờlabmax.15testsPASS,replayfullreceipt thậtpass khôngfalse rollback.
Chưarootapplypersistent saufix;sudocầnuser nên đã gửi lệnhapply. Chuẩn bị
captrial6runner/README,khôngjobchạy,officialN0/canonical90 giữ.
[Bàn giao](handover.md).

## 2026-11-06 — user capapply lỗi, bổ sung probe root

User sudoapply4GHz báoreadbackdiff; kiểmactualCPU2–7 đãvề4,5GHz,Performance/
powersave giữ,stackdừng,root snapshot600 còn. Không có workload chạy. Nguyên
nhânchưabiết vì helpercũ không ghi fielddiff. Thêm regressionmissingdiff đỏ→xanh,
expected/actualvàrollbackreadback;probe rootthửghi/reread250ms/restore,lưu
receiptreadable,clearstalesnapshot chỉ khi khớpbaseline.12testsPASS. Chưa chạy
probe thật:sudo vẫn yêu cầu mật khẩu;user cần chạy`sudo python3 scripts/exp1_cpu_frequency.py probe`.
Không gọi bổ sungdiagnostics làfixrootcause. [Bàn giao](handover.md).

## 2026-11-06 — callback guard calibration, chuẩn bị cap4GHz

Job succeeded13:52:25,actualrawaudit12attempt/7complete/5guardreject,52SHA và
resources/profile khớp. Guard95complete1/6;98complete6/6,reply/capture/IDS/DAQ/
load/alert/routechecks đúng. Thermalstateone/twomean9,159/14,148s trên~38s,
không phải slowdown.135/135window2s cócountertăng;chưa tách causalheatpenalty.
Một outsidep9520,55%,không loại hồi tố. OfficialN0/canonical90 giữ.
Chuẩn bịhelpercap4,0GHzCPU2–7córootstate/restore/boundarychecks/rollback;
8testsPASS vàread-onlyplan thật. Sudo yêu cầu user nhập mật khẩu;chưaapply,
khôngjobchạy,stackdừng. Manual/nextprotocol tại[handover](handover.md).

## 2026-11-06 — kiểm quạt và trial chọn guard

User giới hạn calibration ở Exp1, cho cap CPUlab2–7 nhưng giữ CPU/RAM và
CPUhost/governor/C-state. Kiểm quạt read-only: không RPM/PWM;fan_mode133 ngoài
ABI, chưa xác minh chỉnh riêng tốc độ/restore. Không thay quạt/profile/firmware.
Lưu fan_capability_20261106/audit.json vàREADME. Chuẩn bị trial12attempt guard
95/98,one/two loadedcontrol×3/candidate, seed/frozenprofile/source52SHA,
khôngretry,canonical90 giữ nguyên. Syntax/import/CPUlock preflight pass.
Launch`rcd-exp1-guard-calibration-20261106`,PID147715,deliveryqueue;chờ callback.
Không thêm nhiệt vào officialresults,Nofficial0.
[Trạng thái](handover.md),[protocol](../../results/trial/exp1/guard_calibration_20261106/README.md).

## 2026-11-06 — callback Performance check

Jobcheck succeeded12:56:16;actualplatformPerformance ổnđịnh,52sourceSHA và
actualresources/CLI/CPUlock khớp. Controlone/sat vẫnguardreject trướcrequest
đầu;0completecase,two/satchưa chạytheoprotocol. KhôngOOM,stackdừng. Chưa
địnhlượngcải thiệnRTT/throughput;Nofficial0. Giữguard/profile/budget,không
lặpcũ;chờuserthayđổiđiềukiện vận hành.
[Audit](../../results/trial/exp1/performance_check_20261106/audit.json),[handover](handover.md).

## 2026-11-06 — user đổi Performance, kiểm điều kiện mới

User tự đổi platformmode balanced→performance. Đã xácnhậnsysfsPerformance,
governorpowersave/EPPbalance_performance;CPUlockbudgets giữ. Đãlaunchtrial`rcd-exp1-performance-check-20261106`,PID139927,queue;verifiedrunning1lần.
2loadedauthorcontrols,N1/case,cùngguard/rule/load/workload/metrics;dừngnếu
guardreject. Script/protocol ởresults/trial/exp1/performance_check_20261106.
KhôngnhậpNofficial;khôngđưamonitoring vào kết quảchínhthức.

## 2026-11-06 — callback freshbaseline controlledpause

Job`rcd-exp1-baseline-locked-20261106`succeededworkflowcontract12:42:02,
preflightlivepass;canonicalcampaign dừngtheoguardsau3excludedattemptblock1.
Audit52snapshotSHA/currentCPU/RAM/CLI/images đúng,khôngOOM. Nofficial0/280,
0/20block,nextrep1;excluded giữngoàirootphântích. Stackdừng,khôngjob chạy.
Chờuser cải thiện điềukiện vận hành,không tự sửaprofile hoặcrelaunchunchanged.
Không thêmoperationaldiagnostics vào kết quảchínhthức.
[Audit](receipts/exp1/baseline-locked-20261106-audit.json),[handover](handover.md).

## 2026-11-06 — user chốt guard vận hành

User giao chọn nhiệt tối đa và yêu cầu chỉ theo dõi,không đề cập trong kết quả
chính thức. Policy90°C,resume80°C×10s,900s wait,3attempt/block; hủyblock
quá ngưỡng/quarantine ngoàiofficial/retry,khôngthêmmetric hay đổiCPU/RAM/power/
workload. 182fulltestsPASS. Đãlaunch`rcd-exp1-baseline-locked-20261106`,PID132839,queue;verifiedrunning1lần. Driverlivepreflight trước canonicalfreshbaseline;controlledpause hoặccomplete phải auditNthật. Xemhandover.

## 2026-11-06 — callback thermal diagnosis

Job succeeded11:51:39UTC+7;3/3run/51sourceSHA/actualalloc/lock/startup/CLI/raw
đúng,0harnessfailure. Coretemp xác nhận control có tải97/98°C,thermalstate
17,704/18,132s trên≈38s khihousekeepingCPUmean2,87/3,35%;no-load0event.
Không đổi powerpolicy/load; hỏi user chọn làm mát/pilot trầnxung/giữthermal
outcomes trước official. Nofficial0. LưuCSV/readiness/PNG/PDF,stoplab,khôngjob
còn chạy. [Handover](handover.md),
[audit](../../results/trial/exp1/thermal_diagnosis_20261106/README.md).

## 2026-11-06 — callback CPU lock validation

Job14run succeeded11:39:20; audit52sourceSHA/actualalloc/CLI/CPUlock/raw đúng;
0harnessfailure,DAQdrop,capturemissing;6/6route,alerts100/200mọi flow.
Phát hiện thermalcounter tăng14/14 và nhiệtCPU bị gán nhầm Wi-Fi. Hai test đỏ
tái hiện,sửa sensor theo label/type rồi170fulltestsPASS;35targetedPASS gồm testcoretemp; thêmfreq/thermalms
trongHostMonitor200ms. Không đổi engine/load/powerpolicy. Đã launch trial3run
`rcd-exp1-thermal-diagnosis-20261106`,PID123812,queue;verifiedrunning một lần. [Handover](handover.md),
[audit](../../results/trial/exp1/locked_runtime_validation_20261106/review/readiness.json).

## 2026-11-06 — reset baseline plaintext, khóa hostCPU

User chỉ xóa baseline, giữ trial/bài học, vẫn dùng máy đồng thời. Đã kiểm hai bộ
46snapshotSHA; giữ manifests/inventory/checkpoint/log điều phối rồi xóa hai raw
campaign1,60GB. 168complete/12block cũ không resume/import; trial khác giữ nguyên.
Tách image manifest khỏi raw để runner mã hóa tiếp tục dùng cùng images.
Mọi plaintext arm/control thêm shared lock; guard trước/sau CPU/memory/IRQ/workqueue;
monitor thêm tải ngoài/RAM/swap, metric cũ giữ.168tests/18Composeprofiles pass.
Đã launch `rcd-exp1-locked-validation-20261106`,PID105195,queue; verify running một lần. Trial14run, chưa launch official mới.
[Receipt](baseline-reset-20261106/README.md), [trạng thái](handover.md).

## 2026-11-06 sáng — dựng lại exp1_spe: B1, F, chẩn đoán 524, D

User chốt baseline B1, tài nguyên chung theo Exp1 và bài §4.1 (bài không nêu cấp phát từng thành phần), không thêm Pilot V, KS v2 tự chuẩn hóa. Bổ sung pin orchestration, guard startup, khóa CPU/IRQ/RAM dùng chung, danh mục tham khảo. Xóa theo user 3 đợt chạy thử chưa khóa.

Block B1+F N=2 có khóa: F đạt 4/4; B1 H2 ΔTh −57%, −50%, retrans 1.0–1.4%. Xác nhận MSS 524 của socket restore. KS có thể bỏ sót lỗi này (D=0.012). Pilot D: đạt 5/5, sau handover 0 response thật.

## 2026-11-06 05:07 — pause sau block12 theo user

Cancelled supervisor sauverifyblock12đủ; stopcontroller/IDS/lab.168balancedrun,8block/112run còn; snapshotSHAkhớp. Giữpartial13 nếu có; resumechỉkhiuseryêucầu,rootmới/rep13, sameWARNINGprofile. Checkpoint vànextởhandover.


## 2026-11-06 — userchốtWARNING, khóaofficialbaselinechạylạitừđầu

AuditWARNINGvalidation14raw/47snapshots/CLI/resources/images/controlmapPASS,
0timeout/exception/DAQdrop/capturemissing,6/6primaryrouteđúng/250reply.
Echo245/250đúng,5mismatch/backendthiếu203/232,header/window/repeatedseqfaults
giữsourcegốc. UserchốtWARNINGchoallbranches,cấuhìnhruntimechuẩnkhônghỏilại.
Canonical6ComposeCLI30,protocol20/cell/280fresh. Thêmstartupguardtrướcworkload,
testswrongcommand/stoppedservicengănpháttraffic;148testPASS.18Composeprofiles
đúng;startthậtauthor/appPASS,3WARNcontrolvẫndạtloadcriterionCPUmedian≥80%.
Chuẩnbịofficialrestartrootđãđăngký,khôngimporttrial/2INFOattemptcũ.
Source/docsuncommitted; trạngthái/PID/nextởhandover.

## 2026-11-06 — loggingaudit cóhiệuứng, validateWARNINGtrênredirect

Jobloggersucceeded00:57:45; audit47snapshot/CLI/resources/images/raw4/4,
0exception/timeout/DAQdrop/capturemissing. INFOelapsed382/114s,WARNING38.21/
38.32s,CPU100→91.46%,p99mean2798→160ms,cùng2kPPS. Loggópphần,khôngclaim
duynhấtrootcause/N2significance. GiữINFOcanonical; tiếptrialWARNING14run
đủ6case/matchedcontrols/echo trướcchốtofficialruntime. Codechỉthêmstage,
readonlyplatformcaptured_at,khôngsửaTCPcore/analyzer.145testpass.

## 2026-11-06 — audit3diagnosis, phântáchlogging/capacity

Jobdiagnosissucceeded00:35:58;3raw/46snapshots/image/resources/config/recompute
PASS,0exception/DAQdrop/capturemissing,clockstepmax0.0132ms,actualPPS~2000.
No-loadbaseline250reply/redirectOK39s, controlsone/twosat875/1145s,CPU~100%,
alertthiếu. Khôngquyngaychoredirect/configsai,khôngmởofficial280. Chuẩnbị
ABBAINFO/WARNING/WARNING/INFO,N2level, fixedprofile/authorengine/control250;
ComposechỉkhácCLIloglevel. Đọcplatformendpointkhôngđổipowerpolicy.
144testpass. Trạngthái/PID/nextởhandover; fullT*+H+L/3ablationgiữnguyên.

## 2026-11-05 — chốtfull và gomtransport, chuẩn bịdiagnosis

UserchốtT+H+L+Clock, yêu cầucùngmọimetricbaseline, rồiđềnghịgộpT+Clock:
3ablationbỏT*/H/L. Canonicalstudy/configsđãbậtClocktrongfull/noH/noL,
noTransporttắtmetadata+clock; testskiểmchỉđổinhómđó. Trialclockcomparison
THL/THLWgiữphântíchtrongnhóm. Userhỏitimeoutdocấu hìnhhaymethod: chưakếtluận,
chuẩnbị3runbaseline_diagnosis cùnghardware/rule/load/sourceauthor trước
restartofficialdài.143testpass; khôngtựtắtlogging/hạload/chỉnhngưỡng.

## 2026-11-05 — baseline timeout, driverfix, user yêu cầu chạy lại

Jobofficialfailed23:34:50,1control250reply/1baselinepartial210reply0redirect,
chưađủblock. Hosttimeout1200khôngdừnglabPython, mn-cxóanetworklàmcleanuphỏng;
thiếumeta/reportgenerator. Bảo toànraw/snapshot, lấylogs/DAQ/allocation,
SIGTERMđúngorphanPID39001. Testcallsiteđỏ→sửa deadlinecontainer/recordoutcome→xanh;
Dockertimeouttest0.2sđãchạyfinally. User yêu cầuchạylạilượtlỗi, chạymớicảcặp
đầu đểmatchedcontrolgầnthờigian, rootfresh280,2attemptcũgiữngoàibảngcânbằng.
KhôngđổiTCPcore/load/rule/hardware/analyzer. Timeoutmớighiđủvẫntínhfailure.
GiảithíchClock: nốigiátrịTSchưabùthờigiantrôi; bùv2mốcSYNACK, metricfitrate
độclập. Tổhợpfullcuốichưachốt. Job/chạytiếp/checksởhandover.

## 2026-11-05 — rà kỹ thuật cũ, giữ L và đặc tả metric chung

User cho phépgiữL, yêu cầurà các cách đãthử và ghi côngthức metric/tínhngay
trênbaseline trướcsofull/ablation. Ràdocs/findings/lessons vàREADMEtrialcụthể,
khôngđọcarchive: proactiveICMP làtiềnthânLreactive; ACKclonewait thuộcExp2;
Clockv2 đãpilot/screenExp1; handshake-at-alert thuộcbaseline; đổi bộphát là
harnesschung. Tổhợpưu tiênTHL, Clock/full/ablationcuốichưachốt. Bổsung
metricdoc theođúng analyzerfrozen vàgiới hạn phase/unknown/repeatedseq/proxy
execution; snapshotbaselineSHAkhớp. Khôngsửaruntime/config, khôngmởbenchmark
khác. Trạngtháibaseline tiếp tục nhưhandover, khôngpolljobđểtrảlờicâuhỏi.

## 2026-11-05 — đủ8screening, chuyển baseline chính thức độc lập

Audit208run/90snapshot/source/image/resource/recompute,qualitycoverageđúng;
reportmeanSD/pairedCItheoboot vàfigure. T/H cóhiệuứngtrực tiếp, L chỉCPU chưa
cógainmatchedlatency, clockgiảmresidualnhưngchưachốtgainattacker. ĐềxuấtTH,
full/ablationchưachốt. Baselineunderloadcóroute/detectorfailures, giữnguyên.
User hỏi baselineofficial; làmrõ chỉtrialđãchạy, chờchốtmodulelàkhôngcầnthiết.
Chuẩn bịofficialbaseline120primary+120control+40probe=280fresh/20block14run,
sourceauthornoimprovements,profileunchanged. Protocol/registry/rootofficialmới;
rawcũkhôngpromote. Schedulerthêmstagebaseline_campaign,cặpseqcontrolđúngcase;
continuationnhậndiệnstageblockcount. Tests/profilechecks ởhandover.


## 2026-11-05 — resume, giảm screening8/cell, tiếp4block sau reboot

User hỏi tăng tốc song song; giải thích benchmark chung CPU/RAM/container cần
serialized. Docker được user bật. Profile45source/image/kernel/libs khớp, chỉ
bootID đổi. User giảm pilot6–8, chọn8; giữ4block trước và tiếp4block r5–r8 ở
root boot2. Chỉ giữ module có lợi ích đáng kể attacker-visible, không giữ CPU/
hiệu ứng nhỏ cho đủ kỹ thuật. Official baseline vẫn chưa chạy;20/cellgiữ riêng.
Thêm continuation guard/scheduler,3test mới;133pass.18Compose/104folders/control
mapping pass. Parentraw/snapshots không đổi, partialblock5 giữthamkhảo.
Trạng thái/PID/log và next ở handover.


## 2026-11-05 — user yêu cầu tạm dừng để tắt máy

Cancel screening effective16:30:10UTC+7, stop controller/IDS/lab, mncleanup.
105run finalize,4block cân bằng104run;1run block5 hoàn tất,1run raw chưafinalize
riêng. Giữ log/source/raw, tổng hợp mean±SD/N4, chưa chọn full/ablation. Pause
receipt/progress và trạng thái/khởi động lại ở handover. Chỉ resume theo user,
không tự restart vì notification cancel. Source/docs lưu local, chưa commit.


## 2026-11-05 — TS pilot6 audit, chuẩn bị screening20/cell

6run/44frozen sources/recompute/allocation/image đúng; mọi reply/route/capture
đạt,DAQknown6/6/drop0, không exception. Clock candidate giảm residual nhất ở
echo; chưa chọn full từN1. Khóa screening_protocol.json trước dữ liệu:520run,
20block/26cell, metric/group/CI/giới hạn, mọi failure/hồi quy và output vẫntrial.
Fix runner resume skip completed trước Dockerinspect/log copy để giữ raw cũ.
130testspass,controlmapping520folders/18composepass,disk đủ. Chuẩn bị launch
một job cùng hardware +inhibitor; trạng thái/PID/log chỉ ở handover.


## 2026-11-05 — audit module pilot23 và thử TS clock

Pilot v2 succeeded, audit đủ23run/39sourcehash/allocation/image/recompute,
không exception, IDS protected coverage đủ. T có hiệu ứng fingerprint; H giảm
replay execution/repeatedseq; L giảmCPU nhưng chưa cải thiệnRTT. Baseline echo
lộ4reply sai ID. TS clock còn lệch vài ms dù metadata giữ; thêm metric rate-fit/
phase residual và unit test, thử flag ts_wallclock sẵn có trước chọn full.
DAQ unknown do image chứa startupscript cũ; mount instrumentation hiện hành
mọi nhánh, cùng image. Pilot6 tiếp theo + screening lặp20 trước chốt, đều trial.
Trạng thái job/root và next chỉ ở handover.


## 2026-11-05 — nhận notification failure pilot đầu đã xử lý

Audit state/log/error và artefact: failed trước workload,38 source snapshot
hash khớp, không meta/PCAP. Receipt failure_verification.json lưu root đầu.
Pilot v2 vẫn running PID207488, queue pending; không launch trùng hoặc sửa
frozen source. Chờ completion để kiểm thực nghiệm module.


## 2026-11-05 — cleanup/context và chuyển ưu tiên sang thực nghiệm module

User phân loại toàn bộ raw cũ thành trial, giữ đường dẫn; registry mới ghi rõ,
không lấy N cũ cho campaign mới. Tổ chức experiments/exp1 và exp1_spe, từng ứng
viên có Compose/config, baseline source/manifest riêng. Archive launchers/config
đã thay thế, giữ audit cần regression tests trong scripts/audits. AGENTS/CLAUDE
thêm không đọc/tìm archive mặc định; context/docs index/runbook rút gọn.
Loadcal đã audit/chọn2000PPS (control3/3), không còn job calibration chạy.
T/H flags/echo probe/measurement bổ sung đã có,128 tests pass bước đầu.
User xác nhận thực nghiệm module/cách kết hợp trước, chọn full sau, rồi mới
chốt ablation; runner chặn campaign khi chưa chọn. Tiếp pilot23 ứng viên/control,
không dùng N=1 làm bằng chứng chọn. Pilot đầu dừng trước workload do mountpoint nested readonly chưa tồn tại;
đã sửa placeholder, container thực baseline/full mount PASS. Pilot v2 launch
PID207488 và xác nhận running, delivery queue; giữ root lỗi. Trạng thái chỉ ở handover.


## 2026-11-05 — audit baseline pilot và mở load calibration

Ba ca author-derived xong, source/allocation/controller log kiểm đúng, không
exception;250 reply/client, noRST, đúng số handover. Nối backend recv chunks
vẫn thấy seq thiếu2 request dù PCAP client đủ; không sửa TCP source. Thêm
integrity analyzer chung đo request coverage/reply/capture/header/window và
aggregate đúng đơn vị run (legacy two đếm flow rows). Kiểm raw đo thật xác nhận
missing IDs và N=1/case. Protocol nhóm T/H/L/probe/load selection ghi trước đo.
Adapter thêm ordinary ICMP L2 forwarding + react:false control để dựng các ICMP
connections của bài, không offload. Mở rcd-exp1-loadcal-20261105 PID132617,
delivery queue; state/log/next ở handover. Chưa có official mới; T/H flags và
echo-ID probe chưa triển khai, chưa chốt load.

## 2026-11-05 — nhận completion rule calibration, dựng author-derived baseline

Audit lại đủ40 run/20 mỗi rule: PCAP/summary tính lại, frozen source SHA và
allocation/image khớp. Chọn separate theo lịch100/200 cả hai flow, giữ shared
và cả calibration ởtrial theo yêu cầu user. [Số liệu](../../results/trial/exp1/paper_rule_selection_20261105/README.md).
Thêm adapter import source tác giả nguyên hash, manifest/download helper và
compose mount, không dùng rebuild TCP state. Scope theo flow/cổng attacker/
policy repeat là thích nghi theo bài, không tính là đóng góp mới. Import,
py_compile, compose config và diff-check PASS. Startup một ca đủ250 reply,
noRST/no loss, có dấu vết transport giữ nguyên. Mở job pilot3 ca
`rcd-exp1-author-pilot-20261105`; state/log/next ở handover. Chưa có official mới.

## 2026-11-05 — làm rõ baseline Exp1 không mã hóa và hiệu chuẩn rule

Đọc ngữ cảnh, audit/controller/harness và clone upstream, HEAD không đổi
`e4e3eb16061c59fd780274b41919caefa17def61`. Kiểm toàn tree: không có harness
6 kịch bản Exp1; topology một attacker, rule 5 gói, sleep 2 s, controller có
redirect/đảo chiều nhưng dùng cờ migration chung. Chưa chạy để suy kết quả.
User chốt baseline theo code, mọi ablation/full cùng workload và bộ metric;
ngân sách CPU/RAM tại [decisions](../decisions.md). Docker được user bật lại.
Đọc PDF trực tiếp, render tr.9–10: xác nhận Listing1 by_dst/100/60, 6 kịch bản,
nhưng mâu thuẫn count chung với mỗi attacker100 và sleep2 source. User chốt
bài ưu tiên code; pacing không sleep; thử cả hai rule. Viết hồ sơ
[reconstruction](../analysis/exp1-baseline-reconstruction-20261105.md), runner
detector-only react:false + override tài nguyên. Snort -T cả rule PASS,
compose config PASS. Pilot đầu thiếu đuôi PCAP (247/250), sửa drain2s opt-in;
pilot sửa PASS cả hai arm, separate đúng lịch100/200, shared lệch. Đã mở
job `rcd-exp1-rules-20261105` chạy20 cặp, supervisor62141, delivery queue;
state/log ở handover. Chưa có baseline redirection author-derived hay ablation.

## 2026-10-30 — Notion đợt 2 và backup Release thứ hai

User yêu cầu cập nhật cải tiến/kết quả lên Notion và tạo backup Release thứ hai.
Đã đọc CONTEXT/handover/trial; official vẫn chờ user chốt. Notion thêm 5 page, sửa trạng thái
P1/P4/P6b/trang mẹ; mỗi trang dẫn bằng chứng commit `5ec9e0b`, giữ thất bại/giới hạn và N riêng.
[Publication](notion-publication-20261030-round2/README.md). Backup v2 độc lập bản 24/10:
project/raw/PCAP/VM/P4c, Docker images+4 filesystem+volume, conda và HF cache; loại credentials thật.
Kiểm conda restore prefix mới: 95/95 tests PASS, pip check PASS; Git bundle verify PASS.
Inventory cũ dừng vì 2 symlink raw/boot trỏ kernel/initrd nội bộ; đã kiểm target và dùng
scanner tạm 4 worker có checkpoint + manifest symlink, không sửa helper nguồn.
Sự cố đóng gói: Docker ghi tar binary thành log ~132 GB, đầy đĩa; đã xóa container backup/part dở,
giữ runtime verified, thêm `--log-driver none` và preflight dung lượng. Chi tiết ở [STATUS](backup-20261030-v2/STATUS.md).
Tiến trình/bằng chứng hiện hành ở [handover](handover.md), [restore v2](backup-20261030-v2/RESTORE.md).

## 2026-10-30 (đợt 2) — chạy thử 5 đề xuất còn mở

User: "thực hiện thử nghiệm với tất cả các đề xuất trên" (5 việc của handover). Docker được user bật lại sau reboot.
Chốt: Exp2 honeydata live dùng Gemini flash-lite ([decisions](../decisions.md)).

- #4 RSS direct boot: smaps → bản sao kernel + initrd mmap trong QEMU (+~27 MiB), quiet không ảnh hưởng.
- #3 op_id: controller `clone.op_id` + `retry_timeouts_s`, image controller build lại (tag cũ `pre-opid-20261030`);
  4 arm×3 Exp2: manager gốc + retry không redirect 3/3, full 1 QEMU cut 101.
- #2 P4: identity (ISO `RCDID`, `rcd-idwatch`, reseed CRNG), image `victim-golden-restore-id.qcow2`, snapshot
  `golden-wiped-id-v1`; pilot 3 clone đồng thời 9/9; phát hiện CRNG tái phát; audit TCP timestamp; Exp2 + Gemini
  (service `HONEYDATA_METHOD=combo`, image honeydata build lại, tag cũ `pre-combo-20261030`); đề xuất mới P4d pool
  (cut 112–114). Controller thêm `ts_wallclock` (image build lại, tag `opid-20261030` cho bản trước).
- #1 P6b online: monitor stdlib + rollback CRIU; cơ chế đạt, false alarm 2/3 → không chọn.
- #5: thêm N Exp2 (blocking_ack_cold, async_restore → N=8) + arm ts_wallclock N=3 để user quyết định official.

## 2026-10-30 — phân tích nguyên nhân KS, P1/P2/P3 harness, đề xuất pipeline mới

User yêu cầu phân tích sâu KS, test P1–P3 và đề xuất pipeline Exp1/2/3. Chốt 4 quyết định
(KS song song placebo; P1–P3 code+harness+pilot; Exp2 hai nhánh; Exp3 offline trước).
Offline: [nguyên nhân KS](../analysis/ks-root-cause-20261030.md). Harness: P1 A/B/C, P2 fixture +
Exp3 offline, P3 netns. Code sau flag mặc định tắt; 113 tests PASS. Docker tắt nên chưa có KVM
pilot. [Đề xuất/tiêu chí](../analysis/pipeline-proposals-20261030.md); trạng thái ở [handover](handover.md).
Tiếp cùng ngày: user bật Docker, bỏ phương án đổi nguồn điện. KVM pilot P1–P3, Exp2 guarded 3 cặp
(3/3 chức năng), P4 restore pilot (0.25 s, đồng hồ lùi), P5 format repair offline. 115 tests PASS.
Cuối phiên: sink C/I wipe+attestation, fail-fast 0.22 s, P4 rtcsync + Exp2 full (async+restore cut 106–111,
RTTmax ~159 ms), P4 + honeydata hot-plug, P5 chấm GPU Kaggle, tiêu chí KS song song, P6b monitor offline.
Notion: 7 page mới + sửa P1–P3/trang mẹ. 117 tests PASS. Bàn giao: [handover](handover.md).

## 2026-10-27T18:06:55+07:00 — tiếp trial giữ pipeline và kiểm nghi vấn KS

User tiếp phiên, chỉ trial giữ pipeline; kiểm chứng nghi vấn KS. Hoàn tất
MQTTbyte-offset45/45eligible20s,18runH2calibration/freshKS và4controlrequestcap.
40872DkhớpECDF; nearestpre/post6/6 nhưng indexed/fixedpre-allpost0/6,
repeatcontrols0/6; exact/asymp0flip,30fallbackghiactualmethod. Thcalib~51.30Mbit/s
nhưngRSTcuốiflow cả9control/redirect; Nginx1.18requestcap điều tra theo official
docs,4control hỗ trợ configfix, chưafullhandover.109testsPASS3.23s.
Ba hồ sơ trial giữ pipeline mới đã tạo trênNotion; không thayofficial/P1/P2/P3.
Trạng thái verification/Git và việc tiếp theo ở [handover](handover.md).

## 2026-10-27 — chốt phiên và xuất Notion

Hoàn tất quietfull6run,native-ns9run,loadcurve30run,canonicalExp3GPU/scoring/audit,
MQTTordinal45runnegativefinding;105testsPASS. Không chọnofficialmới; kết quả và
tradeoffs ởREADME/lessons. Research3pipelineproposal chỉkếhoạchNOTRUN.
Notion83trial+3proposal,89/89pageđọcbackđạt; ZIPcompact/rawindex/PDF/primaryrefsđủ.
Không còn worker RCD/cloud đang chạy, không mở thử nghiệm mới. Source/evidence/docs
đã tách 6 commit theo chủ đề, push private tới `aec16fe`, xác minh remote khớp.
[Receipt dừng](receipts/sessions/session-close-20261027.json); commit bàn giao cuối theo `git log`.
Trạng thái chuẩn ở [handover](handover.md).

## 2026-10-27 — tiếp phiên sau dừng ngay11:03

Đọc handover, xác nhậnqueuecũ đãdừng; user mởDocker. Fulltests101pass,
canonicalregression táihiện formatcollision vàfix→103pass. Exp3auditcũfull/900ID
xong; PHONEsurfacekey còncollision, đãthêm canonicaltrial/auditPASS đủ6000docs.
Quietfull6run mới đủPCAPgates/clock, readiness−24.75%/QEMURSS+10.55%, giữtrial.
H2native-ns preflightPASS rồi hoàn tất9run; trạng thái kết phiên ở
[handover](handover.md). Không tác động Mobihet; Git được chốt ở mục kết phiên.


## 2026-10-27T11:03:06+07:00 — dừng ngay theo user

Đã ngắt queue/worker/Docker RCD, không tiếp test/phân tích/Git. H2 vàMQTT cohorts
đã xong; quietfull/Exp3audit cần kiểm partial. [Bàn giao](handover.md).


## 2026-10-27 — nâng tooling Kaggle theo steering owner

Nâng cảrcd/nckh2.2.4→2.2.5, dependencykhác giữnguyên; pins vàskill/helperhai
dựán cậpnhật. Sửa historicalversionlost trongpullhelper;93testsRCD/29mỗicâyMobihet.
APIquota/statushai envPASS, pullqualityv1 exit0/26file,globalcredentials giữ.
[Bằng chứng/bài học](kaggle-cli-upgrade-20261027.md). H2pauseởranhgiớiđo rồiđãresume.


## 2026-10-27 từ08:28 UTC+7 — tiếp pipeline timing/headroom

- User tiếp phiên; đọc CONTEXT/handover/lessons, Docker user đã bật sau reboot.
- Repro KS MQTT cũ đỏ; thêm probes buffered và nhánh một vòng lặp, preflight thật
  hai mode đều5publish/write/done,89tests pass. Khóa root mới, bắt đầu18run tuần tự.
- H2headroom4arm đã khóa thiết kế/chuẩn bị flags, chưalaunch. Trạng thái mới nhất
  và lệnh kiểm/resume trong handover; không suy đủrun từ kế hoạch.

## 2026-10-27 01:43–07:27 UTC+7 — pacing, MQTT, audit KS và dừng phiên

- Đọc handover/PDF, tái hiện KS cũ, phân tích trước can thiệp. H2factorial12 lượt,
  MQTT18 lượt tuần tự đã xong; clockOK. GSO1 bỏ burst nhưng KS chưa đạt;
  NODELAY đủ3rep không cải thiện KS so baseline. Không chọn official mới.
- Phân rã cùng packet H2source/path và MQTTtimestamp echo/return; không quy
  RTT giảm do propagation hoặc mọi KS fail do migration khi controls cũng fail.
- Theo yêu cầu năm câu hỏi, audit sampling/tap/N/event/p/null trên66lượt hiện có;
  native và VM tách riêng. ECDF kiểm độc lập khớp D; không đủ thông tin tác giả
  để chọn duy nhất cách dựng mẫu. Timestamp đảo thứ tự hai chiều không giải thích
  primary; guard time-aligned sai điều kiện ghi N/A. Báo cáo/variants đủ cơ chế.
- Khôi phục17control PCAP từ backup có SHA, không ghi đè file sẵn có. Sự cố vận
  hành chỉ trong incidents. Không cloudjob mới; không đổi official.
- 88tests pass2.48s; compile0,40Markdown không thiếu local link, manifests khớp,
  scan704file không thấy credentials. CSV/log giữ nguyên whitespace raw.
- User yêu cầu dừng: không còn job/container chạy, không mở trial mới. Đã chốt
  docs/CONTEXT index, sourcecce6cf7/evidence36b0c1e; docs commit kết phiên và trạng
  thái remote kiểm bằng gitlog/HEAD/origin. Native PCAP mới vẫn local/ignored,
  chưa có Release backup mới; không cần thao tác tay.

## 2026-10-26 23:20 → 2026-10-27 00:07 UTC+7 — Pi4 nguồn/cấu hình và dừng phiên

- UserkhôngcóPi, muốn phươngánPCbámsátpaper vàso1.5/1.8GHz; tra officialRaspberryPi/
  Docker/QEMU, lưu docs/paper/pi4-hardware-profile. Chuẩn bịresourceenvelope4hostcore/
  4GiB/no-swap, chỉCompose/runtimeprobe, khôngfullExp4/Pi tươngđương.
- Thử CPUbenchmarkpublic sbc-bench/7zip16.02dict24 để thayquota tùyý:10CPUbench
  (1base+9capped), budgets0.46/0.50;4networkrun (mỗiprofile1normal+1sat).
  Phát hiện actualworkerheader1500=4/1800=1, nênmappingbịbácbỏ. CPUusage100%/
  tasksetkhôngsuyra1worker. Khôngfitquota theoFig8/khôngpromote.
- Cả4TCPđủ120reply/alert100/cut101/0loss/RST/retrans; chỉbudgetIntel observations,
  khôngkếtluậnPiGHzgầnpaperhơn. Giữmọiraw/log/failure. Methodstopchủđích sauchildrun
  xong; sat0.50resource samplinggap43sđượcflag. Không sự cố vận hành ngoài.
- Useryêucầukếtthúc: đãchốtsummary4run/README, guardchặncảcalibration/network,
  frozenrootskhôngresume. 82testpass2.25s; actualguards exit1 đúng, summaryexit0.
  Archive test duplicatebasenameđãđổitên, giữfailurelog; khôngbỏtestthật.
- Hashreference/image/sourcepre+final, rawPCAP/evidence14filemỗiprofile, local
  linksPASS/staged137fileskhôngsecretpattern/oversize. Containers/jobđãdừng.
  KhôngGPUjobnew, khôngthayofficial. Khôngcầnmanualaction.
- Source71b762e, evidencedc40294; docs/push cuối bằnggitlog/HEADsoorigin.
  Handoverrewritten, CONTEXTindexhardwarelink; checkpoint50%/trướcdừngđủ.


## 2026-10-26 22:45–23:09 UTC+7 — nguyên nhân tiêu chí và15lượt kiểm tiếp

- Đọc CONTEXT/handover/results/measurementclarifications/lessons; lập bảng
  chưađạt/khôngtươngđương trong analysis/performance-root-causes. Không đổi
  primaryKS/threshold, không chạy lại fullLLM/boot đã đủ.
- ICMPprofile3arm×3, clockOK: processping~515% giải thích CPUlab527%;
  hping3payload56B giảm lab15.66%, actualrate1968vs2000echo/s, cacheTCP6/6đạt.
  Control0/3giữloss116/120/120; hpingjitter/IDSCPUkhông tốt hơn đồngđều, giữtrial.
- TLSCUBIC/BBRfixednamespace6lượt, clockOK: migrateok/0RST/retrans,
  deltaTh0/−.020729%, KSfail156/171 và125/163; repeatcontrolcũngfail152/171
  và125/164. BBRDgiảmnhưngTh49.734→47.490Mbps/N1/timeorderconfound, giữtrial.
- User xácnhậnkhôngcóPi4, tiếpPC/cgroup; ghi quyếtđịnh và giới hạn. Không cần
  thao tác tay. Khôngsuspend/lỗimạng ngoài; không thêm vào failurekỹthuật.
- SetupPYTHONPATH và JSONnumpyint của report đãsửa/log giữ, không phải fail
  phươngpháp. Phần sourceđầu và source_finalcóhash; rawPCAPlocalignored/hash
  evidence63/42file. Docs/lessons/deviations/findings/trialmap/runbook cập nhật.
- 80tests pass2.67s, actualsummaryexit0, missingMarkdownlocaltargets0,
  staged344evidencefile không>45MiB/khôngsecretpattern. RCDcontainersđãdừng,
  không kernelcloud/watcher/generator/trialrunner mới còn chạy.
- Sourcecommit3f6831a, evidence8262f24; tài liệu/push cuối kiểm gitlog/HEAD
  soorigin/main. Khôngpromote official mới, không gộpN hoặc sửa raw.


## 2026-10-26T21:46:21+07:00 — hoàn tất đợt tiếp tục

- Hai scorerretired-account-redacted COMPLETE/pull0/import đủ: Qwenfull2×1000 và constrainedpilot2×100, matchedcontrol/coderule không đổi.
- Chọn Qwenhybrid riêng, đủmacro/900ngoàipilot/coverage, công khaiSSgiảm/Fakernganghơn/PHONElặp. Constrainedkhôngchọn.
- Full directboot rerun3cặp hợp lệ, giữtrial vìtradeoff; phát hiện4serverretranscảcontrol/treatment.
- ReproACKhandler đỏ→xanh; ba cặp full táchACK4→0retrans, đủ chức năng, chọnExp2blocking_ack. NoLLM/coldboot/payloadblocking giữ nguyên; không giảmboot thêm.
- ICMPcache ba nhánh×3run: giảmqueueRyu/RTT nhưng lab/hostCPUtăng, DAQunknown; giữtrial.
- Phân loại lỗi ngoại cảnh sangincidents theo user; kỹ thuật/bài học/trial/official/handover đã đồng bộ.
- 80testpass; officialACK73hash vàQwen41hash đã xác minh. Không còn cloud/localjob, RCDcontainer dừng; Sourcef507c20/evidence25d2791;724fileevidence,246.96MiBlogical (nhiều blobcontrol trùngnguồn), khôngfile>45MiB/credentialmatch/privatepath. Links/hash/boundaryđạt; rawCSV/loggiữbytegốc, whitespacecheck chỉsource/docs. Commitdocs cuối xemgitlog; chốtpush kiểmorigin=HEAD.

## 2026-10-26T16:09:04+07:00 — hoàn tất lô đang chạy và dừng

- SáuKagglekernel COMPLETE/pull exit0/coverageđủ; Qwen2×1000/nhánh và constrained2×100/model đãimport/render, chưachấmmacro/khôngpromote.
- ICMP3cặp chức năng/RTTcải thiện, giữtrial vìhostcost; CUBICstillKSfail, BBRrestorebindfail. DirectbootN5boot-only nhanh20.83%, fullN3 chưa đủ điều kiện vận hành nênkhông chọn; [hồ sơ](incidents.md).
- AuditfullPHONEđa dạngthấp, schema vẫntruncation/khôngđảm bảonghĩa; lưu nguyênnhân/phépđối chứng vàviệcchưabiết.
- Analyzerfailedrun vàwatcherunknown/pullfail đãfix/regression;72testpass. Prototypecachechưachạy đãlưu patchriêng/gỡcore.
- Dừngmọi containerRCD, khôngcònwatcher/generator/GPUjob dựán. Chi tiết việc tiếp khiusercho phép tại [handover](handover.md).

## 2026-10-26 10:04 — checkpoint trước compact

- Viết lại handover thay trạng thái cũ04:07/08:53; ghi Git còn uncommitted, deadline10:38 và runtime thực.
- Full Exp3 đã promote d2ff49c; Gemini không còn thiếu. KS tick precision sửa/regression đạt; TLS mới vẫn fail KS.
- Async Exp2 giảm RTT nhưng chuyển muộn122–128; Exp4 calibration quá tải mấtgói/khôngcut. Cảhai giữtrial, chưa phân tích sâu counters Exp4.
- Qwen đãbuild4notebook/upload2dataset; **chưa push**. User cho cloud chạy quá tắt máy. Bướcđầu saucompact: datasetREADY/quota/push/ledger/watcher.
- Chi tiết trạng thái/lệnh/nextsteps tại [handover](handover.md), nguyênnhân/giớihạn tại lessons/trialREADMEs.

## 2026-10-26 03:46 — tiếp phiên trước hạn tắt máy

- User yêu cầu hoàn tất phiên trước, máy tắt sau 3 giờ (~06:46 UTC+7); ghi checkpoint
  khi context50%, áp giống nhau vào AGENTS.md/CLAUDE.md local và CONTEXT liên kết.
- Full bốn kernel đã kết thúc; validation chặn thiếu401 ID gpt-oss run2 do budget
  quên request-drain900s. Giữ thất bại/log/output cũ, sửa công thức budget + regression
  test (9175d23), đã push hai kernel bù đúng201/200 ID, guard70 phút gồm drain.
- Prompt missing khớp bundle gốc, không đổi model/GGUF/seed/precision hay fixed-rule
  processing. Manifest ghi source IDs; union/giao và coverage1000 phải kiểm trước chấm.
  Nguyên nhân/phòng tránh tại [bài học](../lessons-learned.md), trạng thái ở handover.

## 2026-10-25 → 26 — tối ưu, ghi bài học và kết thúc phiên

- User cho bỏ tracking agent skills/instructions/context nhưng giữ local/lịch sử;
  `587458d` đã push. `.gitignore` bao phủ secrets, env/cache và file agent lồng thư mục.
- Khôi phục VM/key/PCAP cần thiết, kiểm SHA; Docker và `.env` do user mở/thêm.
  Kiểm sau VS Code đóng: dữ liệu/kernel không mất. Xóa cache backup 13.29 GiB
  theo phép user sau audit; Release private còn nguyên.
- Exp2: profile boot, thử mask chờ ISO + repack, 3 cặp full và control repack-only;
  chọn phương án cold boot vào root official riêng. Không gộp WSL; source/kết quả
  commit `2096648`. Chi phí base image và blocking latency được công khai.
- TLS: thử VM native, TCP frontend cố định/backend CRIU, multiplex/duplex,
  OVS 4/16 stream, MQTT compatibility, fq pacing, CPU affinity. PCAP kiểm backend
  thực sự chuyển; strict KS còn trượt cả control–control. Không promote TLS;
  toàn bộ lô/lỗi/source ở commit `7ed4558` và [tổng hợp trial](../results-trial.md).
- Gemini baseline đủ 2 × 1000, đã chấm/import/Fig6. Thử hậu xử lý wrappers/residue,
  prompt JSON-fields, parser/renderer/Faker fallback và sentence-style; pilot chấm
  paired. Tooling `a797d70`, baseline/pilot `89f0ddf` đã push; baseline không đổi.
- Mở full 4 shard cho Llama/gpt-oss trên 2 account, guard và ledger; thêm faithful
  chấm cùng runtime, Faker-style control và 900 ID ngoài pilot. Kết luận cuối ở
  [results.md](../results.md), [trial](../results-trial.md), không lấy pilot thay full.
- Review/test và lưu cấu hình host/helper token-only có sẵn từ bước setup thành
  commit riêng `e331bb7`; không đổi đăng nhập global hoặc lộ credentials.
- Theo yêu cầu mới: dừng mở nhánh thử, tổng hợp [bài học](../lessons-learned.md)
  với nguyên nhân có bằng chứng/điều chưa rõ và cách tránh lặp. `docs/README.md`
  làm đầu mối có version; cập nhật `CONTEXT.md` local với liên kết/thứ tự đọc.
  Trạng thái dừng cuối, kiểm tra và việc còn mở ở [handover.md](handover.md).

## 25/10/2026 — thiết lập host mới

Clone repo, giữ env `rcd` (Python 3.11, torch CPU), cài dependency pinned; đồng bộ skill và sửa đường dẫn.
Kiểm import runtime và 49 test PASS; không resume campaign/Gemini, không launch Kaggle.
Token account-scoped dùng chung ngoài Git; user sẽ đăng nhập CLI sau. Cấu hình host: [setup](../setup.md).


Mỗi phiên một mục (mới nhất ở trên): đã làm gì, kết quả chính. Trạng thái hiện tại và việc tiếp theo nằm ở [handover.md](handover.md), không ở đây.

## 2026-10-24 — dừng phiên và backup trước xóa local

- User yêu cầu dừng, ghi toàn bộ tiến trình, push cả log và backup dự án/runtime; xác nhận phạm vi dự án hiện tại, cho phép khóa SSH/TLS lab và VM/checkpoint; loại `.env` và credentials thật.
- Campaign dừng an toàn 02:15:19 sau Exp1 `seq_sat_r7`; NTP tự bật lại. Exp1 7 lượt/cấu hình, Exp2/Exp4/TLS 6; mọi container RCD đã dừng. Không tự resume.
- Chạy lại 4 analyzer sau dừng, cập nhật CSV/figures và báo cáo snapshot. Đưa agent instructions/skills/helpers/log nhỏ vào Git theo yêu cầu mới, thay quy tắc local-only cũ.
- Đóng gói conda, 5 Docker images, 4 filesystem container, volume, model cache và toàn bộ project gồm PCAP/VM/raw/log; tạo manifest SHA-256, loại credentials thật. Gói lớn vào GitHub Release private, có tải ngược và kiểm restore; kết quả cuối xem `backup-20261024/VERIFIED.json`.
- User yêu cầu thêm hướng dẫn tải/setup/pull/build: đã thêm [RESTORE.md](backup-20261024/RESTORE.md), gồm dùng runtime có sẵn hoặc build lại source, cảnh báo giữ đúng golden VM basic, kiểm clock trước resume. Helper launcher đã dùng user/Python/path hiện tại để khôi phục trên máy khác.

## 2026-10-24 (sau reboot, từ 00:50)

- Đọc ngữ cảnh; tạo 3 skill Codex tại `.agents/skills/` từ `.claude/skills/`, giữ nguyên tài liệu tham chiếu; `project-docs` đổi quy tắc memory cho Codex. Thêm UI metadata, validator đạt cả 3; 21 test đạt. Skill vẫn local như bản Claude.
- User cho chạy lại 5 phép đo CPU cao rồi tiếp campaign; giữ Gemini dừng. Pipeline Drive/rclone dự án khác giữ nguyên theo user. Phép thử Exp4 ban đầu: CPU 2.49 %, ΔRTT 1.731 ms, nhưng clock probe trượt → chỉ trial.
- Clocksource đã đúng `hyperv_clocksource_tsc_page` vẫn nhảy. Can thiệp NTP A–B–A: bật có nhảy, tắt 90 s không nhảy, bật lại lại nhảy. User cho dừng NTP suốt phiên đo và tự bật lại khi campaign dừng. Sau chờ ổn định 60 s, probe 120 s đạt cả bước nhảy và tốc độ so raw; chi tiết [../findings.md](../findings.md).
- Chạy thay xong đúng 5 lượt, probe suốt mỗi lượt đạt; 97 file gốc khớp SHA-256, tham số workload khớp; bản cũ chuyển trial. CPU mới 3.09 / 5.95 / 15.35 / 4.24 / 4.05 %. Không pin CPU, không đổi code/config workload hay build/pull image.
- 4 analyzer chạy tuần tự thành công sau khi đo xong. Cập nhật [../results.md](../results.md), bao gồm các tiêu chí TLS/saturation còn trượt và giới hạn chưa tách riêng CPU với đồng hồ. Audit/manifest/comparison tại `results/logs/measurement_20261024/`.
- Service lô thay tự bật NTP lại thành công. Khoảng 01:31 khởi động service `rcd-network-campaign-20261024` để tiếp tới 100 lượt/cấu hình, có kiểm clock trước/suốt lượt và `ExecStopPost` khôi phục NTP. User yêu cầu push vài commit trước rồi tiếp; dừng service đúng lúc sang `two_nosat_r6`, giữ lượt bị ngắt trong trial, NTP đã bật lại. Đã push 3 commit `dea28f3` (trial), `18dac39` (kết quả), `e802ee1` (tài liệu), xác minh remote main khớp `e802ee1545aea8549401bf3247842beb6e9ad183`, rồi resume service campaign. Helper/lệnh dừng ở [restart.md](restart.md); trạng thái gần nhất ở [handover.md](handover.md).
- Sau push, probe trước campaign đạt; `two_nosat_r6` chạy lại hoàn tất 01:42:43, exit 0, clock probe suốt 67 s có 0 bước nhảy và tốc độ đạt. Campaign tiếp cấu hình còn thiếu lượt 6; chưa phân tích song song.

## 2026-10-23 16:33–21:10 (sau reboot)

- Clocksource đặt lại, campaign chạy tiếp lượt 6; Gemini dừng theo user.
- Exp3: nguyên nhân Llama-3 sót placeholder (chép nguyên header/footer template, findings); Fig. 6 trung bình 2 run (`rcd/honeydata/plot.py`). Gemini run 1 đủ 1000.
- Quyết định user: KS Table 2 giữ đúng bài; không sửa lỗi do model (`clean_output` để nguyên, mọi model cùng đầu vào); lượt bị tải nền → trial và chạy lại.
- Exp2 r1–r2 chạy lại: KPI#2 8.1 / 8.3 s (trước 14.5 / 11.8 s). Lượt 6 bị tải nền (phân tích chạy song song) → `results/trial/*/host_load/`. Exp2 KPI#2 TB 8.3 s.
- Lỗi vận hành: waiter `pgrep -f` khớp chính nó, treo 4 giờ sau khi campaign dừng 16:54 → kiểm theo PID, không dùng `pgrep -f` trong vòng chờ.

## 2026-10-22 23:00 → 2026-10-23 15:40

- Table 2: cách đo pre/post trong cùng lần chạy sai (cửa sổ pre còn slow-start). Thay bằng **lần đối chứng** (`controller/config/exp1_tls_ctrl.yaml`, `react: false`): pre = đối chứng, post = redirect, cùng cửa sổ [r, r+20 s], RTT trung vị.
- CRIU làm h2 chậm −27 % (socket restore ACK từng gói). Thay bằng **live migration VM QEMU** (`lab/exp1_tls_vm.py`, image `lab/vm/build_tls_golden.sh`, profile basic, migrate ~0.3 s).
- Tìm ra nguồn nhiễu mạng: đồng hồ WSL (clocksource `tsc`) nhảy +2–4 s mỗi ~35 s. Đổi sang `hyperv_clocksource_tsc_page` qua container lab (bước tay trong [restart.md](restart.md)). Mọi lần chạy trước 13:00 ngày 2026-10-23 chuyển vào trial.
- Sắp lại kết quả: `results/official/` (chỉ chính thức) và `results/trial/<thí nghiệm>/<đợt>/` (16 đợt, có README).
- Campaign chính thức 13:03–15:20: 5 lượt. Table 2: ΔRTT −1.0 → +0.2 ms, ΔTh −1.2 → +2.3 %, phiên tiếp tục 100 %, KS chưa chốt cách gộp.
- Exp3: chấm gpt-oss xong (FC 0.906, CC 0.747, SS 0.925). Gemini run 1 đủ 1000, run 2 500.

## 2026-10-22 (03:03–07:20, sau reboot)

- Quy tắc mới (user): notebook tự host **tự dừng** (cell `GUARD` trong `kaggle/probe_notebook.py`: ngân sách = set-up + công việc theo tốc độ đo × 1.3, dừng khi 20 phút không tiến triển; `--budget-min`); máy local RAM hạn chế → việc nặng chạy tuần tự. Ghi trong [../decisions.md](../decisions.md), skill `kaggle-notebook`, `kaggle-llm-hosting`.
- Campaign `--tls` chạy 03:05–07:14: **13 lượt** (14 cấu hình/lượt) + 3 cấu hình đầu lượt 14. Phân tích: tiêu chí cấu trúc Exp1/2/4 đạt 100 %; ΔRTT ≤ 3 ms không bão hòa 68–86 %; Exp2 KPI#2 7.31 s; Exp1 mã hóa phiên tiếp tục 100 %, ΔRTT/Δth/KS chưa đạt (cách đo để phiên sau).
- Kaggle: gpt-oss-20b 2 × 1000 xong (2 kernel × ~1 h 55 phút, 11.3–12.1 tài liệu/phút) và import; benchmark T4: 16 slot tốt nhất (5.08 tài liệu/phút/GPU); `kaggle/eval_notebook.py` chấm Exp3 trên GPU: Faker + Llama-3 xong (6.5 phút), gpt-oss đang chấm (v2).

## 2026-10-22 (01:10–03:00)

- Tài liệu: `CONTEXT.md` thành chỉ mục; nội dung chuyển vào [../decisions.md](../decisions.md), [../findings.md](../findings.md), `docs/operation/` (bàn giao, sổ Kaggle, lệnh khởi động lại, nhật ký); [demo](../../submission/demo/README.md) hướng dẫn demo bằng tay; skill `project-docs`. Script dùng chung chuyển vào `scripts/` (local).
- Kaggle: Llama-3 Exp3 v2 2 × 1000 xong và import; probe gpt-oss llama.cpp đạt (3.73 tài liệu/phút/GPU, 8 slot) → `kaggle/gen_batch_notebook.py` thêm chế độ llama.cpp (bản release, 1 server/GPU, thử 16→12→8 slot, chia shard), push 2 kernel; thêm kernel benchmark cấu hình T4.
- Campaign xen kẽ `rcd.netexp.campaign` (đích 100/cấu hình); lượt 1 không bão hòa: mọi tiêu chí Exp1 của bài đạt (ΔRTT tại attack 1.1–2.8 ms).
- CRIU cho Exp1 mã hóa: CRIU 4.3 trong `lab/Dockerfile`; agent `POST lab:8082/migrate` trong `lab/exp1_tls.py` (dump/restore trong netns + mntns của host Mininet, subreaper thu dọn PID); controller chế độ `migrate` (`exp1_tls.yaml`). Smoke: phiên ssh-in-TLS / HTTP/2 / MQTT tiếp tục trên honey, dump ~85 ms, restore ~48 ms.

## 2026-10-21 (phiên 2)

- Rà soát độ trung thành → [../fidelity-audit.md](../fidelity-audit.md); tìm nguyên nhân 2 tiêu chí lệch: SS (mật độ PII corpus → corpus v2, Faker SS_doc 0.929) và lệch latency Exp1 lúc cắt (bắt tay lúc alert → smoke 1.46 ms ≤ 3).
- Code: `PreHandshake` (`tcpstate.py`, `app.py`, env `RCD_HANDSHAKE_AT_ALERT`); runner số gói theo hình, Exp2 blocking, VM 2048 MiB, resume + chịu lỗi; `aggregate.py` + `rounds.csv`/`aggregate.csv`; corpus `--version v2`; `generate.py --out-dir --wait-on-quota`; `evaluate.py --gen-dir`.
- Kaggle: probe khả thi (boot/mount/fetch/hf/vllm/gptoss), batch vLLM Exp3; skill `kaggle-notebook`, `kaggle-llm-hosting`.
- Git: lịch sử viết lại 16 commit theo chủ đề, bỏ file agent; user force-push (`main` = `1b9cccf`).

## 2026-10-20 – 2026-10-21 (phiên 1)

- Dựng toàn bộ rebuild: Docker stack (lab Mininet/OVS, Snort, Ryu, honeydata), Exp1/Exp1-TLS/Exp2/Exp4 runner + phân tích, pipeline honeydata, chạy thử 3 lần/cấu hình (nay ở `results/trial/`, [../results-trial.md](../results-trial.md)).
