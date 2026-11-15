# Sự cố vận hành

## 2026-11-14 ~11:55 — backup trial: tmpfs đầy, verify manifest sai (lỗi script agent)

`scripts/backup_trial_release.sh` lần 1 đặt part tạm trên `/tmp` (tmpfs 7,7G) → ENOSPC khi split `full_preflight` (10G);
chưa upload part nào của thư mục đó. Chạy lại với workdir trên đĩa `~/rcd-backup-work-20261114`. Lần 2 upload xong, mọi
part khớp digest Release; bước `sha256sum -c` báo sai do 2 thư mục rỗng sinh dòng manifest `-` (đọc stdin = chính
manifest). Kiểm lại bằng Python: 53.257/53.257 file khớp, xóa 6.239 file untracked, giữ 47.018 file git-tracked. Không mất dữ liệu.

## 2026-11-14 09:22 — campaign full/ablation dừng vì đĩa root đầy (ENOSPC)

Campaign `results/official/exp1_spe/full_ablation_kernel43_3600_20261114` (start 03:10) dừng tại lượt 223
(b4 content_h2/noO/redirect): `OSError 28` khi ghi runner.log; `failure.json` rỗng (không ghi được). Block 1–3
hoàn tất (222 lượt, checkpoint); block 4 dở → loại nguyên block. Driver không có guard dung lượng; ~0,19 GB/lượt
(41,5 GB/222) và không ước tính đĩa trước launch (lỗi agent). Container còn chạy sau crash → agent `docker stop`.
User chốt xóa local thứ không cần: `results/trial/exp1_tls` (48 GB, trial 26–30/10) đã đối chiếu SHA256 6.699/6.699 file
với manifest backup `backup-2026-10-30-v2` (VERIFIED) rồi xóa local. Nối tiếp cần ~88 GB (472 lượt b4–20) + biên → chưa đủ.

## 2026-11-13 23:40 — agent chạy phân tích PCAP trong lúc A pilot8 đo

Khi A pilot8 đang ở lượt1 (f_a/redirect/ssh_r1), agent chạy phân tích tcpdump offline
~1 phút trên PCAP cũ (`nice19`, taskset CPU8–15, trong host partition). Vi phạm quyết định
"campaign đo mạng chạy một mình". Guards runtime/policy của campaign vẫn kiểm trước/sau
lượt; không có bằng chứng ảnh hưởng nhưng không loại trừ. Ghi trong report A8; lượt1
đánh dấu có tải phân tích đồng thời, không lọc theo outcome. Từ đó không chạy phân tích khi đo.

## 2026-11-13 09:55 — cap drift trước pilot F, phục hồi trước traffic

Read-only thấy CPU2–7maximum4500000 thay3600000kHz; toàn fieldhostpolicy
khác giữ, AC1/Performance, CPU/RAMrootpartition đúng, stackdừng.
Cùngboot607b8eb5/kernel43; không có lượt đo mới, không quywriter/thờiđiểm
hoặc thaydispositionbaseline đãaudit. Sudo cầninteractiveauthentication;
user được yêu cầu `restore && apply --max-mhz 3600`, sau phản hồi readback
toànbộhostpolicy khớp. Preflight10:05:56 CPU/RAM/IRQ/partition/backgroundbudgetPASS.
[Receipt](exp1-spe-full-20261113/preflight.json). Không nới guard hoặc tắt daemon.

## 2026-11-12 21:45 — B1 continuation đủ18 nhưng final policy guard fail

Job `rcd-exp1-spe-baseline-resume18-20261112` failed21:45:02/exit1/marker thiếu.
18 workloads exit0, raw đủ102+18=120. Lượt cuối đo xong21:07:15, after guard
21:07:28 đúng; campaign_end21:44:52 CPU2–7 maximum3600000→4500000kHz.
Readback gap2243,712s khi phân tích; không có exact writer/timestamp hoặc record
liên tục để loại trừ transient. Replay guard xác nhận REJECT; không nới guard.
Raw audit120/2239 checks/240 endpoint policies PASS,3100 file SHA; no OOM,
3 containers stopped. Không có measurement block dở mới; giữ raw tại chỗ,
không tự quarantine20 hoặc chạy lại. Campaign acceptance BLOCKED_FINAL_POLICY.

Audit helper đầu tiên yêu cầu client_exit0 quá chặt: SSH dùng timeout60s nên124
ở cả40 B1/control. Đã sửa helper giữ mọi client outcome; wrapper exit0 xác nhận
riêng. Code cũ/hash/correction giữ, không đổi raw/measurement source.
Numeric audit offline job `rcd-exp1-spe-baseline120-offline-audit-20261112` đã
user-cancel22:11:50 trước shutdown; checkpoint/hash/partiallog giữ, không traffic. [Raw audit/receipt/log](../../results/official/exp1_spe/baseline_b1_resume18_kernel43_3600_20261112/README.md).

## 2026-11-12 20:11 — B1 baseline policy drift khi GPU task nặng

Userhỏikiểmtranhiễuvừakhởitasknặng;r18H2B1đo20:06:50–20:07:49,
Python130634/130635start20:07:00,cgroupuser.slice/CPU0–1,8–15;
GPU99%/~69,92W. Đây làbằngchứngchồngthờigian,khôngxácnhậnwriterpolicy.
Lúccheck20:09policycònđúng/guardwaiting86–88°C;admissioncontrolH2r18
đợi113,049s,rồi≤80°C10s/ready59°C. Lượtcontrolexit0,nhưngafterpolicy
20:11:20 CPU2–7maximum3600000→4500000kHz,fieldkhácgiữ. Guardstopđúng;
jobfailed20:11:31/exit1/markerthiếu. Userđãyêucầupause;cancelđếnkhijobterminal,
khôngcancel-effective.3containersstopped/OOMfalse. Currentcap4,5GHz,chưarestore.

Quarantinecảblock18:2H2rawđủmeta/exit0,51fileSHAgiữ;nobased-outcomeexclusion.
102raw/17block trước:73current+snapshotSHA/1537checksPASS,2635fileSHA,
meta/startup/images/allocations/swap/CLI/16policy/IRQ/budget/admission/temp/
PCAPreadability,17/cell. Khôngchấmmetric/CIcuốitrongpauseaudit.
Actorwritechưatrace;khôngtắtDynamicBoost/thermaldhoặcđổipolicyhost tựý.
KhônggiếtGPUtask/khôngretry. Còn18run/rep18–20 chỉsauuser yêu cầu vàpreflight.
[Incident/checkpoint/rawaudit](../../results/official/exp1_spe/baseline_b1_kernel43_3600_20261112/README.md).

## 2026-11-12 06:06 — userpause/audit trước tắt máy

User yêu cầu tạm dừng/audit/lưu tiến trình. Longjob252cancelled06:06:34;
cancelrequested/effective06:06:24,controllerrecordcancel_signalSIGKILL saugrace10s.
3containersstopped/OOMfalse;currentpolicyCPU2–7max3,6GHz/resourceskhớp.
Không coi interruption này làlỗi phương pháp. Không chạy traffic mới/relaunch.

Raw87:84đủblock15–16 đã raw auditPASS;2finalized+1interrupted block17 quarantine
nguyên3raw,37keyartifactSHA trước/sau move khớp. Tổng672/N16 audited,
105rawoutsideN,còn168rep17–20. Full frozen source/manifest/raw/lineage/checkpoint
ởổđĩa. `/run` root0600 khôngcopy được vìsudoauth;actualpolicy/resource/budgetreadback
đãsave,khôngcầnJSONcũ đểresume saureboot. Setupmới tạo snapshotmới,không replaybootcũ.
[Evidence/checkpoint](../../results/official/exp1/ablation_tstar_h_l_resume252_20261112/README.md).

## 2026-11-12 02:49 — continuation378 dừng policy drift; user yêu cầu pause

Lượt168/new, `ablation_no_transport/two_nosat_r15` outcomeexit0 lúc02:48:50;
policy before khớp, after CPU2–7max3600000→4500000kHz, field khác giữ.
Guard `after_workload` ném exception trước finalize integrity/study. Replay captured
before→PASS/after→exception qua actual guard xác nhận. Jobfailed02:49:00,
exit1/marker thiếu; không phải chỉ verifier lỗi.3containers stopped/OOMfalse.
Current policy vẫn4,5GHz; journal daemon02:45–02:50 không entries, writer chưa rõ.

User báo mới chạy job nặng, yêu cầu tạm dừng/chờ cập nhật. Chưa có exact onset
để quy nguồn drift hoặc loại thêm prefix; current Python PID quan sát start02:49:21
sauoutcome02:48:50, không đủ quy nguồn từ PID đó. Không kill job khác hoặc
đổi daemon/governor/C-state/NTP; không auto restore/retarget/retry.

Toàn block15 gồm42raw(41finalized+1rawexit0/guardfailed) quarantine nguyênblock;
585key artifact SHA trước/sau move khớp. Tổng raw ngoàiN102=18+24+18+42.
Block12–14 đủ126raw đã raw audit PASS;462 trước giữ, combined588/N14.
Remaining252/block15–20 chỉ khiusercho tiếp.
[Diagnosis/quarantine/checkpoint](../../results/official/exp1/ablation_tstar_h_l_resume378_20261111/README.md).

## 2026-11-11 16:32 — admission hết thời gian chờ, user pause/tắt máy

Root resume462 hoàn thành102 lượt rồi guard trước lượt103 (`ablation_no_isolation/one_nosat_r12`)
không đạt≤80°C liên tục10s trong900s; receipt cuối90°C/stable0. Runner pause đúng;
completion verifier từ chối checkpoint, không phải lỗi method hoặc chỉ lỗi verifier.
Current snapshot16:33: CPU2–7 max4,5GHz, governor/profile/AC giữ; chưa biết writer/thời điểm đổi.
3containers stopped/OOMfalse. User xác nhận vừa mở job nặng và yêu cầu pause/shutdown.

Cây tiến trình nckh còn sống bắt đầu16:16:03, chồng cuối block12; GPU child quan sát
16:32:39 khởi tạo sau guard pause nên không dùng riêng PID này để quy nguồn failure.
Block10–11 workload kết thúc trước15:52, đủ84 lượt artifact/policy checked,
chờ raw audit. Giữ378 đã audit; quarantine nguyên partial block12=18 lượt, raw/key SHA
bảo toàn. Known overlap không chứng minh exact writer hoặc loại hết trigger khác.
[Evidence/snapshot/prefix/checkpoint](../../results/official/exp1/ablation_tstar_h_l_resume462_20261111/README.md).
Không auto retry, không sửa governor/C-state/daemon/guard; user quay lại mới tiếp tục.

## 2026-11-11 07:48 — continuation CPU ceiling drift lần2

`ablation_no_handover/one_sat_r10`lượt234new/402combined:beforepolicykhớp,
afterCPU0–7maximum3697000kHz(thay4500000ở0–1/3600000ở2–7);current2–7lại
4500000. AC/profile/governor/fieldkhácgiữởsnapshot. Outcomecompleteexit0,
guardafter_workloaddừngđúng. Replaycapturedpolicyquaactualguardtáihiệnexception.

210newblock5–9raw/source/profile/CLI/DAQ/PPSauditPASS;giữ168ancestorblock1–4,
combined378/N9cell,bootN4/N5. Nguyênpartialblock10=24raw(23finalized+1rawexit0)
quarantine,khôngvàoN. 3containersstopped/OOMfalse,khôngrelaunch/khôngđổipolicy.

Thermald2.5.11-0ubuntu1.1activeadaptive,installedbinarycócpufreqsettervà
`/cpufreq/scaling_max_freq`;đâylàcapabilityevidence,chưaPIDtraceattribution.
Systemjournalởwindowkiểmkhôngcóeventgiúpquynguồn. Otherpower/kernel/firmware/
manualwriterschưaloạitrừ. Khôngstopthermald/hạguardhoặclấynhiệtthấpđểbỏdrift.

User đã attach root tracer PID332918; positive selftest restore/apply13:04:09 PASS.
Probe3 hoàn thành3/3 runtime audit PASS nhưng không ghi nhận writer khác trong
workload. Nguyên nhân vẫn mở; [finding và giới hạn](../findings.md#frequency-probe3-chưa-tái-hiện-drift--2026-11-11).
User2026-11-11 báo có thể có tải GPU/nền hoặc đổi mode, chưa có window chính xác.
Đã dừng tracer/tải GPU nặng, cho tiếp tục; preflight khớp và root mới chạy462.
Không quy nguồn drift từ lời nhớ chưa chắc; [trạng thái hiện tại](handover.md).
[Receipt lần lỗi](../../results/official/exp1/ablation_tstar_h_l_resume_20261111/failure_diagnosis.json).


## 2026-11-10 22:59 — ablation dừng CPU ceiling drift

Guardafter_workload ởcontrols/full/two_nosat_r5(lượt186) bắtCPU2–7maximum
3600000→4500000kHz;cácfieldkhác/AC/profile/governorgiữ. Beforesnapshotkhớp,
after/currentcùnglệch6field. Replayguardvớiaftercapturereproduceđúngexception.
Khôngcólogkernelmatching suspend/resume22:56–22:59 vàpowerprofiles/logindlog
trongkhoảngkiểm;chưabiếtactor/thờiđiểmchínhxáctrongworkload/teardown,
khôngquychoCPUfirmware/daemon/userhoặcmodulephươngpháp.

168lượt4blockprefixraw/source/profile/CLI/DAQ/PPSauditPASS. Block5dở18lượt
(17finalized+1rawoutcomeexit0nhưngchưaquaafterguard)quarantine nguyênblock;
khôngimportN. 3containersstopped/OOMfalse. Policyhiệnvẫn4,5GHz,khôngtựrestore/
relaunchtheorulekhôngretryanomaly. Cầnrootrestore→apply3600 do snapshotcũcòntồn
(đừngapplychồng/retarget:currentkhácsavedapplied). Userrestorevàyêucầutiếptục
thìcompatibilityaudit+newrootrep5,giữ4block168đãaudit.
[Evidence/receipt/checkpoint](../../results/official/exp1/ablation_tstar_h_l_kernel43_3600_20261110/README.md).


Theo yêu cầu user 2026-10-26: suspend, tắt máy và lỗi kết nối bên ngoài được
ghi riêng tại đây, không phân loại thành thất bại kỹ thuật của phương pháp.
Raw/log giữ nguyên; lô mất điều kiện đo không được dùng để kết luận hiệu quả.
Bug phần mềm xử lý sự cố vẫn ghi tại [bài học kỹ thuật](../lessons-learned.md).

## 2026-10-26 — gián đoạn host trong lô direct Linux boot

- Host suspend 14:05:52–15:15:37 UTC+7, journal xác nhận. Realtime−monotonic
  bước 4181.069 s; control r2 RTTmax 4,184,746 ms. Sau lô còn suspend
  15:45–15:53. Đây là gián đoạn vận hành, không phải lỗi NTP hay thuật toán.
- Ảnh hưởng: không dùng **toàn bộ cohort full ba cặp** cho kết luận paired hoặc
  promotion. Không chọn riêng treatment không bị gián đoạn. Boot-only năm cặp
  có điều kiện hợp lệ vẫn báo riêng.
- Bằng chứng: [conditions.json](../../results/trial/exp2/direct_kernel_20261026/full_session/conditions.json),
  [journal](../../results/trial/exp2/direct_kernel_20261026/suspend_evidence.log).
- Khắc phục vận hành: chạy lại cohort mới, khóa sleep bằng `systemd-inhibit`
  trong thời gian đo, kiểm preflight và monitor suốt lô. Không đổi clocksource/NTP.

## 2026-10-26 — lỗi DNS/kết nối khi theo dõi Kaggle

- Watcher gặp lỗi DNS khi host hoạt động lại. Cloud vẫn hoàn thành cả sáu job;
  sau kết nối phục hồi, kiểm status và pull thủ công đều exit0, import đủ ID.
- Lỗi mạng là vận hành. Bug watcher coi trạng thái chưa rõ là terminal và bỏ job
  dù pull thất bại là lỗi phần mềm riêng: đã sửa và có regression test.
- Bằng chứng: `watch.log`, `pull_status.json`, `coverage_audit.json` trong
  [Qwen full](../../results/trial/exp3/qwen3_full_20261026/README.md) và
  [constrained pilot](../../results/trial/exp3/constrained_json_20261026/README.md).

## 2026-10-27 01:52 UTC+7 — Docker bridge metadata stale

Dockerdaemon hoạt động nhưng networkrcd-ctrl trỏ bridge br-c7167f2ed7ed không còn trênhost;
compose không tạo endpoint được. Không có traffic/measurement bắt đầu. Networkkhông có
endpoint, tất cảcontainerproject ởCreated; rmcontainer/networkproject rồi compose tạo lại.
Loggiữ results/logs/operation/docker_bridge_20261027/. Đây là sự cố vận hành, không là
nguyênnhân kỹ thuật TLS. Không tác động network/containerdựán khác hoặc đổiNTP.

## 2026-10-27 — thiếu raw control local, đã khôi phục

Audit KS phát hiện17/18 PCAP control VM không còn local; metadata và controller
event vẫn đủ, khớp backup. Không phải lỗi chuyển phiên hoặc công thức KS.
Khôi phục chọn lọc từ private Release backup-2026-10-24, xác minh chunk/file SHA;
18/18 control PCAP khớp backup, không ghi đè file có sẵn. Chỉ tải7chunk cần thiết.
[Eligibility](../../results/trial/exp1_tls/ks_sampling_20261027/backup_eligibility.json),
[receipt](../../results/trial/exp1_tls/ks_sampling_20261027/restore_report.json).


## 2026-10-27 phiên08:28 — quyền sở hữu preflight

Mini broker/feeder chạy bằngroot trongcontainer đã tạo parent sessionfolder rootowned;
wrapperhost không mởcommand.log/conditions.json. Chưa chạy traffic thực nghiệm.
Chown đúngprojectfolder vềuid/gid1000 qua rcd-lab rồi launch lại thànhcông.
Log: results/logs/operation/pipeline_resume_20261027/preflight_owner_failure.log.
Đây là quyềnfile vận hành, không phải thất bại kỹ thuật singleloop hoặc KS.

## 2026-10-27T11:03:06+07:00 — user yêu cầu dừng ngay

Dừng queue/worker và Docker RCD giữa phase, giữ partial. Không coi là lỗi kỹ thuật.
[Receipt](../../results/logs/operation/pipeline_resume_20261027/immediate_stop.json);
trạng thái/việc còn lại tại [handover](handover.md).

## 2026-10-27 13:40 — kết nối Kaggle mặc định bị timeout

wwwHTTPS200, api mặc địnhconnecttimeout; curlIPv4apiHTTP404 nhanh và SDKquota/
introspection với AF_INET hoàn tất<1s. Chưa quy nguyên nhân sâu choISP/IPv6.
Fallback chỉtheoprocessKaggle, khôngsửaDNS/IPv6toànmáy hoặcpackage. Khônglỗi
thuậttoán/CLI, khôngđưa vào technicalfailures. [Quota bounded probe](../../results/logs/operation/session_resume_20261027_1329/kaggle_quota_ipv4.json).
