# Nhật ký phiên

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
[Receipt dừng](session-close-20261027.json); commit bàn giao cuối theo `git log`.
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

- Hai scoreraccanniez COMPLETE/pull0/import đủ: Qwenfull2×1000 và constrainedpilot2×100, matchedcontrol/coderule không đổi.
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

- Tài liệu: `CONTEXT.md` thành chỉ mục; nội dung chuyển vào [../decisions.md](../decisions.md), [../findings.md](../findings.md), `docs/operation/` (bàn giao, sổ Kaggle, lệnh khởi động lại, nhật ký); [../demo.md](../demo.md) hướng dẫn demo bằng tay; skill `project-docs`. Script dùng chung chuyển vào `scripts/` (local).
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
