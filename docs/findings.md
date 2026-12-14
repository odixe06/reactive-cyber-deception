# Phát hiện đã kiểm chứng

## Exp4 — Full không bão hòa trên envelope Pi — 2026-12-15

Cùng 240 ICMP request/s, baseline đưa Ryu lên 96,7% một core 500 MHz, còn Full
giữ 4,8% và RTT 157 ms vì `icmp_flow_cache` chuyển ICMP xuống OVS sau gói đầu,
vẫn mirror cho IDS. Ngưỡng pilot 90% sát nhiễu: 220/s cho 87,5–95,1% giữa các ngày.
[Trial](../results/trial/exp4/pi500_baseline_full_20261215.md).

## Exp4 — xung thực CPU2 trong baseline quota — 2026-12-14

`host_samples.csv` của official baseline cho CPU2 trung vị 400 MHz (normal) và
692–825 MHz (sat), không phải 3,6 GHz giả định khi đặt quota 0,13. Quota vì vậy
áp lên core đã chậm; năng lực Ryu thấp hơn ước lượng Pi. Bỏ quota, khóa trần
500 MHz: CPU Ryu normal 7,5% một core, RTT 162 ms, bão hòa ở ~220 request/s.
Listing 1 dùng cửa sổ 100 gói/60 s: RTT trên ~600 ms làm mất alert (300 request/s:
804 ms, 0 alert). [Trial](../results/trial/exp4/pi_envelope_500mhz_pairs_20261214_203148/README.md).

## Exp4 — baseline PC quota 0,13 — 2026-11-22

Pilot đủ 120 phản hồi ở 40 ICMP request/s. Cùng cấu hình trong campaign,
saturated có 8 lượt hết hạn kết nối, 3 lượt hết hạn ngay yêu cầu đầu,
3 lượt nhận 2–4 phản hồi và 6 lượt nhận đủ. Sáu lượt chuyển tuyến đều ghi
bộ đếm controller bằng 100. Bốn alert khớp ID yêu cầu 94, 96, 96, 99 qua
đối chiếu trace. Hai alert khớp ID 100. Cả 40 lượt qua guard, đủ capture
cho các yêu cầu đã gửi và Snort DAQ báo 0 dropped. Kết quả đơn lẻ của
pilot đánh giá thấp biến động dưới tải.
[Theo lượt](../results/official/exp4/baseline_pc_q013_kernel44_20261122/rounds.csv),
[pilot](../results/trial/exp4/baseline_quota13_knee_retry_20261122/rounds.csv).

## Exp3canonicalLOO4module — 2026-11-18

Matched4model×2run×7arm,56cells/1000ID,fullbyterepay8000:fullPHONE/EMAILquality0collision/inconsistency/invalid. NoRegistrymax172PHONEcollisiongroups,248EMAILcollisiongroups,5EMAILinconsistententities/run;NoPHONEnormmax61PHONEcollisiongroups;NoTypedmax1PHONE/4EMAILinvalidfields. Macrotyped/normeffectnhỏ/cóâm,khôngsuyvôíchvìqualitygiảm. Sentence-styleCCfull-minusablation0.040812–0.222187,SS_doc0:metricnhạycấutrúccâu,khôngtựchứngminhattackercredibility. N2run/model,khôngdocpseudoreplication;fixedJSONscaffoldchưaablate. [Audit](../results/official/exp3/canonical_ablation_20261118/audit.json),[report](../results/official/exp3/canonical_ablation_20261118/REPORT.md).

## Exp3 Faker ngày hệ thống ảnh hưởng ablation — 2026-11-18

Fakercredit_card_expire dùngdatetime.now nênseedđịnhtrướcchưachophépbyte-exactreplayngàykhác. Pinrawcreated_atchohybridfallbackvàoriginalcanonicalfilemtimechoEntityRepairgiúpreplayhybrid/full8000/8000exactbytes. Fresh4LOOchấmcùngfull/baseline/control,khôngreusemetricscumulativekhácreference. Historicaltyped/entitysurfacegpt2/Qwen1/Qwen2khác4/6/8doc;gộplỗinhưhiệuứngmodulelàsai. Khôngsửamethod/sourcecũ,refdateđượckhóachungmọiarmmodel/run. [Protocol](../results/official/exp3/canonical_ablation_20261118/protocol.json).

## Exp3Gemini canonical vàP5 — 2026-11-18

Gemini2runfullP5EMAILcollision51/57groups,3entityinconsistent/run;canonicalparentEMAIL2245/2245,PHONE2000/2000,0collision/inconsistency/invalidfields. P5tăngFC/CC/SSnhưnglàmgiảmentityconsistency;rerunsamplingkhôngbảohếtregressionphươngpháp. OwnerchọncanonicalkhôngformatlàmfullvàP5trial. Baselinefaithfulresidue16/11doc,literaloverlap2/1doc;khôngauditentitybằngexacttemplatechobaselineviếtlạitựdo. Literaloverlaplàcheckchuỗi,chưatựchứngminhPIIđượctiếtlộcóchủđích. [Currentreport](../results/official/exp3/canonical_full_20261118/REPORT.md).

## Exp3 full P5 làm mất EMAIL consistency của canonical — 2026-11-17

Audit lại output có sẵn, không sinh/chấm BERT lại: canonical-control cả6bộ có PHONE2000/2000,EMAIL2245/2245 entity,0collision/0inconsistency.
Full P5 vẫn PHONE2000/2000 nhưng EMAIL chỉ1942–2100 distinct trên2245sourceentities,73–105 nhóm va chạm và3entity có nhiều output ở từng model/run.
Source phù hợp với regression: `FormatRepair` seed theo doc/placeholder, dựng lại domain theo TLD/fake.last_name; không reuse sourceentity EMAIL qua doc, không reserve field giữ nguyên và bỏ uniqueness sau20attempt. Chưa attribution từngcollision cho nhánh cụ thể. Không phải thiếu scoring; full vẫn0literaloverlap/0residue và3metric cao hơncanonical.
Giữ pipeline/output nguyên; đưa cả regression vào official retrospective theo user. Không tuyên bố guarantee entity đi qua stage cuối.
[Qualityaudit](../results/official/exp3/baseline_full_ablation_reused_20261117/audit.json), [report](../results/official/exp3/baseline_full_ablation_reused_20261117/REPORT.md).


## Full mã hóa: policy giống nhưng runtime có nhiễu — 2026-11-15

Rà640run đượcchọn:40run cópackage_throttle_count tăng,34run cóswap_out_bytes tăng
trongít nhấtmộtmonitor (admission gồmsetup/traffic, runmonitor hẹp hơn). Với runmonitor
nếu có,khôngcóthìadmission:36/32run. CPU2core_throttle_count khôngtăng; không
suypackageevent tácđộngđúngCPUlab. Nhiệt mẫu30–97°C, guard98°C khôngđảmbảokhôngthrottle.
Block17 primarySSH/noO/redirect: packagecount+4562,time+18047ms ởadmission,
runmonitor+3795/time+14091ms. Block2 contentH2/full/control: hostswapout+1800056832byte.
Cácpairđó vẫn đạt candidate; chưa xácnhận nhiễu làmđổi verdict. Hostswap khôngphảilabswap
(containerSwapMax0), nhưngcóthểchia sẻIO/băngthôngRAM/packagepower.
H2fullblock10fail khôngghi throttle/swap; SSHcontentfullblock1–4fail cũngkhôngghi
throttle/swap ởmonitor. SSHcontentfullblock5redirect cópackageevent+1/3ms,swapout+69632byte.
Không quytoànbộfailurechohardware; khôngkhẳngđịnhhardwarekhôngảnhhưởng.
Giữmọirun/N/threshold; chưa có bằngchứng causal hoặc pairedrerun cùngđiềukiện.
[Telemetry chi tiết640run](operation/receipts/exp1_spe/full-hardware-audit-20261115.json).

## Full/ablation mã hóa: functional đủ, SSH content còn lộ hiệu năng — 2026-11-15

640run/320pairs đạt hànhvikỳvọng từngnhánh; fullprimarybudgetSSH20/H219/MQTT20trên20,
fullSSHcontentfunctional5/5 nhưngcandidate0/5do|ΔRTT|,khôngsuyphiênsốnglàstealth.
H2full19/20so noO2/20;pairedfull−noO giảm|ΔRTT|11,668msvàgap66,022ms,CI95khác0.
D phục vụhoney/noDreal;A giữlegit/noAdivertlegit5/5. KhôngsuyOgiúpmọigiao thức.
[Bằng chứng/CI/giới hạn](../results/official/exp1_spe/full_ablation_resume10_kernel43_3600_20261114/AUDITED_REPORT.md).

## Preflight full/ablation: relay lỗi sau tap end là teardown — 2026-11-14

Mọi 16 lượt primary H2/SSH (redirect+control, 4 nhánh) có đúng 1 lỗi relay EPIPE/ECONNRESET trên socket client,
0,01–0,3 s sau gói cuối tap a1: capture dừng trước teardown client nên không có FIN để làm mốc. Sửa analyzer
(mốc = FIN/RST attacker, không có → gói cuối tap). Control a_suite noD/noO fail `actual_alert_packet100`
(Snort ordinal97, như A8) — báo riêng, functional = redirect như launch gate. Raw không đổi; ghi
`analysis_revision_20261114` trước campaign. Report gốc ở
`results/trial/exp1_spe/full_preflight_kernel43_3600_20261114/analysis/REPORT.md`.

## Lỗi104 relay A là reset teardown chung workload — 2026-11-13

Client SSH-in-TLS thoát không gửi TLS close_notify; stunnel ghi `unexpected eof`
rồi `Connection reset` sau khi relay chuyển FIN client sang backend → relay recv
backend nhận ECONNRESET. PCAP post_collector: mỗi lỗi ~1ms sau FIN của chính
client đó và sau lần hoàn tất cuối của role đó (vd.43002 FIN400.2139→lỗi400.2149).
stunnel B1 6/6 log và F pilot 8/8 log có cùng reset; relay socat cũ không ghi.
Không do A. Gate prospective cho pilot8 ở [suite A](analysis/exp1-spe-a-isolation-20261113.md);
raw/verdict preflight giữ nguyên.

## Khựng tại cut: B1 lộ, F che — 2026-11-13

Max gap server→attacker trong [alert−0,2s; done+1s] so control cùng offset (offline
PCAP, N2 F pilot + B1). B1: H2 55–73ms vs control0,3ms; MQTT114–127ms vs22ms.
F: redirect=control mọi giao thức (0,3/20,5/149ms; SSH control vốn có gap150ms).
Relay F giữ public TCP và buffer nên dump/restore (~80–120ms) không hiện ở tap.
TTL/IP-ID/TSval liên tục qua cut ở cả B1 và F (CRIU TCP repair). Hệ quả: P (pre-dump)
không còn khựng attacker-visible để giảm khi có F; alert→done113–175ms là khoảng
attacker còn ở victim, pre-dump lúc alert sẽ kéo dài thêm.

## A theo IP: endpoint/state đúng nhưng gate còn đỏ — 2026-11-13

Preflight4/N1/SSH-in-TLS/A-noA×redirect-control workflow succeeded19:43:32.
2048attempts=terminal, từngrole ledger/nonce/counter/PID/endpoint checks đạt,
publicRST0. A old/newattacker→honey, old/newlegit→victim; noA legitold159/
legitnew41 postcutreceipt ởhoney, positivecontrol nhạy. Globalrelaygate vẫn
FAIL cả4lượt: mỗi log4connection+4ConnectionResetError104, errorrow thiếu
identity/direction/phase; chưa quy harmless hoặc migration. A performance
trượt legitoldΔRTT+4,3819ms, legitnewΔRTT−25,4260ms/ΔTh−16,8175%.
Giữ failure/gate/window/profile; chưa chọn A/full, không mở pilot8 từ exit0.
Auditor đầu tuple/list sau JSON; normalize ở helper làm replay4/4 khớp,
không đổi raw/source đo/verdict. [Audit/số liệu/giới hạn](../results/trial/exp1_spe/a_isolation_preflight_kernel43_3600_20261113/AUDITED_REPORT.md),
[bước tiếp](operation/handover.md).

## MQTT pilot B1/F nhận đủ, không chứng minh delivery gain riêng F — 2026-11-13

8freshtrial/N2 audit1486checksPASS/264artifactSHA/143sourceSHA,
69600attempts=queue_returns=received; missing/duplicate/corrupt/unknown/ordererror0.
Functional/candidate4/4, B1 và F đều đạt; witness phù hợp suite nhưng chưa có
delivery gain riêng F. TCP1883/self-subscription/N2, không TLS/durablestorage/
externalconsumer/A proof. [Report/giới hạn](../results/trial/exp1_spe/mqtt_witness_pilot_kernel43_3600_20261113/AUDITED_REPORT.md).

## MQTT receiver witness qua preflight thật — 2026-11-13

F redirect/control/N1 audit602checksPASS/79artifactSHA/143sourceSHA,
17400attempts=received; mỗiarm8700message đủ/đúng/hash/order, no reconnect/RST,
subscription giữ qua CRIU, actualPSH100/full20s. Candidate1/1:
ΔRTT+0.130177ms/ΔTh−0.008058%. N1/self-subscription/TCP1883, không TLS/
durable storage/externalconsumer/A proof. [Report/giới hạn](../results/trial/exp1_spe/mqtt_witness_preflight_kernel43_3600_20261113/AUDITED_REPORT.md).

## SSH pilot: D đúng nội dung nhưng chưa qua gate full — 2026-11-13

Fresh12 trial audit1802 checks PASS/410 artifact SHA/137 source SHA,
3067 attempts=terminal; functional6/6. D postcut223 honey/rep, real-other-failed0,
noD/control real, nonce/counter/size đúng, wall overhead≤10ms cảhai.
D candidate0/2 vì absolute RTT; cả B1/F cũng trượt absolute RTT.
Không đổi gate/retry, chưa chọn D-SSH vào full.
[Số liệu/giới hạn](../results/trial/exp1_spe/ssh_content_pilot_kernel43_3600_20261113/AUDITED_REPORT.md).

## SSH read: functional đạt, performance preflight trượt — 2026-11-13

Audit546 checks/81 artifact SHA/137 source SHA PASS, 510 attempts=terminal,
nonce/counter/body đúng, postcut221 honey/real-other-failed0, một phiên TLS.
Fixed20s ΔRTT+64.080ms/ΔTh−2.644938% trượt; không bỏ failure.
Deficit tập trung5s đầu; pooled RTT nhạy mixture pure ACK/data echo,
app p99 cũng tăng. Chưa quy riêng D vì thiếu noD cùng workload.
[Bằng chứng/giả thuyết/giới hạn](analysis/exp1-spe-ssh-performance-20261113.md).

## D-H2 qua screening và ledger đủ — 2026-11-13

Fresh12trial/commonclientB1/F/F+D/owncontrols:1559checksPASS,
389artifactSHA/130sourceSHA/12ledger/6metric-wire-KSpairsreplaykhớp.
15752attempts=terminal,Dpostcutreal/other/failed0,honey890/889;gateD2/2.
GiữDứngviênH2,khôngsuySSH/MQTT/A/P hoặcđộthậtcủarandombytes;
B1workloadmới2/2trượtbudgetvẫngiữ. [Sốliệu/giớihạn](../results/trial/exp1_spe/d_h2_kernel43_3600_20261113/AUDITED_REPORT.md).

## Chuyển bài học cũ sang suite ứng dụng — 2026-11-13

RàREADME/report đãcó,khôngreplayraw: cótiềnlệD-H2/backendproof vàMQTT
byte-offset,nhưng khôngtươngđươngSSHread/MQTTreceiver/Aoldlegit/Ppre-dump.
SourcehiệnSSHbulkclient→server/flowdài nhất không phùhợp mặcđịnh cho suite
readfile/nhiềurole; đây làsuy luậnthiếtkế,chưađo suiteSSH/MQTT.
[Nguồn/giớihạn/việcápdụng](analysis/exp1-spe-prior-runs-review-20261113.md).

## F+O hiện hành qua screening; B1 H2 vẫn giảm throughput — 2026-11-13

Fresh24trial/N2cell audit1832checksPASS,12metric/wire/KSpairsreplaykhớp.
Fqua6/6candidatechecks; H2Thgầnowncontrol, B1H2cùngđợtvẫngiảm≈51%.
GiữF+Olàmứngviên, chưaofficial/causalO;appintegrity vàIDScoverageđầyđủchưachứngminh.
[Sốliệu/raw/giớihạn](../results/trial/exp1_spe/f_pilot_kernel43_3600_20261113/AUDITED_REPORT.md).

## Rà source full mã hóa sau B1 — 2026-11-13

F/O có source; D mới là H2pilot đổi client; privatepath hiện chuyển toànbackend,
CRIU chuyển cảservice tree, chưa có A/phân tuyếnlegit hoặc P/pre-dump.
SessionPCAP không chứng minh nội dung ứng dụng; H2collector cần ghi pending
requests để kiểm completeness. [Audit/module/metric đềxuất](analysis/exp1-spe-full-review-20261113.md).

## B1 replacement18 kết thúc đúng guard; H2 vẫn mất throughput — 2026-11-13

Giữ102/thay18 theo user;combined120/raw/numeric/hash/CI auditPASS,
policymeasurement_end/campaign_end giữ3,6GHz,khôngcóguardrejectionmới.
Session sống/RST không chứng minh giữ hiệu năng: H2 hụtthroughput ởcảhai boot,
17cặp đầu ΔThmean−46,50%,3cặp thay−52,04%;khôngquyriêngcho reboot hoặcMSS
vì khôngfactorial/socketobserver trong campaign. Không coi RTTgiảm là lợi ích
khi throughputđổimạnh. KS chỉmôtả; khônglấyp cao/thấp làmcompletiongate.
[Sốliệu/giới hạn](results.md), [rawverification](../results/official/exp1_spe/baseline_b1_replace18_kernel43_3600_20261113/final_verification.json).


## B1 đủ120 raw, policy cuối campaign đổi sau readback cuối — 2026-11-12

Continuation18 đo xong21:07:15; readback sau lượt cuối21:07:28 còn3,6GHz.
Sau phân tích, campaign_end21:44:52 thấy CPU2–7 max4,5GHz; job failed21:45:02.
Replay captured policy qua guard thật: receipt cuối lượt PASS, cuối campaign REJECT.
Raw120/20 mỗi ô audit2239 checks PASS,240 policy trước/sau đúng,3100 raw SHA;
73 current+snapshot source verified; chỉ scheduler2 file khác parent đã kiểm.
Container3 stopped/no OOM; không có block đo dở mới để quarantine.
Chưa có record policy liên tục; không loại trừ transient giữa readback, chưa biết
writer/thời điểm đổi. Giữ campaign acceptance BLOCKED_FINAL_POLICY; không restore
hiện tại để viết lại receipt quá khứ, không tự chạy lại traffic. Numeric replay offline
đã dừng theo user trước shutdown; [raw audit/evidence](../results/official/exp1_spe/baseline_b1_resume18_kernel43_3600_20261112/README.md).

## B1 H2: out-of-order bị đếm nhầm retrans — 2026-11-12

FreshN1kernel43/cap3,6GHz: CRIU/session3/3,RST0. H2modepost1448nhưng
0,1–0,5scó2155packet524byte. Highwaterwirecũbáo0,931%so0,035%control;
intervalunioncho0byteoverlapcảhai:đó làout-of-order,khôngphảiretransđãxácnhận.
TestRED→GREEN/suite317PASS;raw/oldreportgiữ,analyzerđãsửa.
H2Th−2,104%;toànbộthiệthại20,928Mbitở5sđầu,5–20scùng49,733Mbit/s.
Probe2run đãxong:451honeysssample đềuMSS524/PMTU1500,cwnd×MSS/RTT≈25,327Mbit/s,
ThB125,138so49,733control(−49,453%);queue1000packet/drop3734so235.
Kernelhoneyghi1.645.258byteretrans trongkhitapoverlap0:0tạitapkhôngloạitrừ
retrans upstream. RulesCRIUcòntạivictim/counter0,honeykhôngrule.
[Report/socket/queue/giớihạnN1](../results/trial/exp1_spe/baseline_diagnosis_20261112/REPORT.md).
[Replay/nguồn/giớihạn](analysis/exp1-spe-baseline-diagnosis-20261112.md).

## Ablation20/cell: lợi ích từng nhóm và tradeoffL — 2026-11-12

Raw840/6segment/4boot auditPASS. NoT* làm header đổi140/140 so full0;
noH nhận request dư240 so0 nhưng vẫn20/20 echo-ID đúng;
noL CPU sat61,95–62,59% so full2,66–3,31%, thêm≈4000 PacketIn/s.
Full p99 sat cao hơn noL3,60–4,19ms; own-control-adjusted cao hơn0,15–0,52ms.
L có lợi ích pipeline về CPU, không có lợi ích latency trong các case đo.
Không suy Clock riêng từ T* hoặc side effect nghiệp vụ từ duplicate proxy.
[CI/Wilson/mean±SD/N/byboot/raw vàgiớihạn](../results/official/exp1/ablation_tstar_h_l_resume168_20261112/REPORT.md).

## Frequency probe3 chưa tái hiện drift — 2026-11-11

Observer thụ động tiếp1844,50s không write mới, policy cuối khớp; dừng13:53:30
khi user Ctrl-C tracer để tiếp tục official. Chưa xác định writer, chưa quan sát đủ1giờ.
User báo có thể có tải GPU/nền hoặc đổi mode lúc hai lần lỗi; chưa có mốc chính xác
để mở rộng phạm vi loại mẫu. [Observation audit](../results/trial/exp1/frequency_writer_20261111/watch1h/audit.json).

3/3 raw/profile/CLI/source58/DAQ/PPS audit PASS; policy trước/sau khớp.
BPF bắt đủ restore/apply helper (12 write,13:04:09), không có write trong workload.
Package max63–66°C so với90°C ở lượt lỗi07:48; tải housekeeping cũng thấp hơn.
Khác biệt điều kiện chưa xác nhận nguyên nhân, không đủ để resume official.
[Audit và giới hạn](../results/trial/exp1/frequency_writer_20261111/probe3/README.md).

`nvidia-powerd` PID1060 active; máy báo Dynamic Boost Supported, binary có
`scaling_max_freq` path. [Tài liệu NVIDIA đúng driver595.99.02](https://download.nvidia.com/XFree86/Linux-x86_64/595.99.02/README/dynamicboost.html)
xác nhận daemon có thể cập nhật CPU scaling_max_freq để phân bổ điện CPU/GPU.
Đây là khả năng kỹ thuật, **chưa quy nguồn hai lần drift**. Thermald cũng còn
trong diện nghi vấn. Không đổi daemon/profile; cần trace writer khớp policy/time.
GPU snapshot sau probe13:13 không thay thế telemetry GPU trong lượt lỗi/probe.

## Reboot ablation: IRQ identity khác số nhưng cùng affinity — 2026-11-11

CPU3,6GHz/policy/resources/budgetvàkernel/Python/packages/images/clocksource
khớp. Number→affinityIRQkhớpexactnhưngWiFi/Ethernet/GPUđổithứtựIRQ;đốichiếu
action/chip/name/type/affinitymultisetvớicheckpointtrướcrebootkhớp. Khôngsuy
number→affinitykhớplàdeviceidentitykhớpsố. Continuationkhôngnớiguard.
[Preflight/identity](../results/official/exp1/ablation_tstar_h_l_resume_20261111/resume_preflight.json).

## Full280 xử lý các vấn đề baseline đã đo — 2026-11-10

Reaudit14+280raw/metric/source/profile/CLI/DAQ/PPSkhớp,khôngexception/operational
exclusion. Fullhếtbackendmissing/requestnhậndư/echoIDmismatch trongcohort,
fingerprintkhôngđổi,p99vàchênhowncontrol giảm. KhôngquychoH/T*/Lriêng:haicampaign
khácengine/thờiđiểm/boot,ClockbaselineN/A. Cầnfullreference cùngblockablation.
[Sốliệu/CI/giới hạn](../results/official/exp1/full_thl_clock_kernel43_3600_20261110/REPORT.md).

## Pilot tổ hợp full sau baseline280 — 2026-11-10

Audit23raw/metric/57SHA khớp tại thời điểm audit,profile/CLI/config/DAQ/PPS
đúng,0operationalexclusion. noH/noL+Clock đã chạy được;full không thiếuID/
replay trong3ca đã pilot. NoH vẫn nhận dư2request/lượt,noT* đổi fingerprint;
N1 chỉ kiểm tổ hợp,không xác nhận hiệu quả cuối hay loại module từ một lượt.
[Số liệu/giới hạn/audit](../results/trial/exp1/full_combination_pilot_kernel43_3600_20261110/README.md).

## Diễn giải lỗi ID baseline — 2026-11-10

Primary120:47backendIDthiếu ởseq;probe20:31thiếu,60replyIDmismatch/5000planned.
15/20probefail khôngnghĩa75%requestfail. RTTanalyzerđếmrecvdelaykểcảreplysai;
khôngđồngnhấtvớicorrecttransactionlatencyhoặcpacketlosswire. Causalorigin
chưachốt;khôngquytấtcảp99tailhoặclỗilênauthorcode. [Diễngiải/report](../results/official/exp1/paper_baseline_kernel43_3600_resume_20261110/REPORT.md).

## Baseline plaintext280 audit xong — 2026-11-10

Raw280/metricsrecompute khớp,57SHA/root/profile/CLI/DAQ/PPSđúng,0exclusion.
Route/alert140/140,RST0nhưngecho-ID5/20;78backendIDthiếu,240requestnhậndư,
60replyIDmismatch. KhôngcoiTCProute/noRSTlàappcorrectness. Seq p99 tailcao;
khôngretry/filterđểcứubaseline. [Kết quả](results.md),[report/raw](../results/official/exp1/paper_baseline_kernel43_3600_resume_20261110/REPORT.md).

## IRQ renumber chặn legacy continuation — 2026-11-10 08:21

Setup3,6GHzđúng;source/runtime/policy/images/resources/budgetđạt,riêngIRQmapkhác.
Snapshotcũ chỉlưuIRQnumber/affinity,khôngchip/action/device;kerneljournalbootcũ
khôngcófullmapping. Current142=GPIOtouchpad,159=NVMe;khôngsuyranhãnbootcũ.
Usercho phépsemanticcompare nhưng thiếuoldidentitynênchưa chứngminhtươngđương.
[Receiptold/new](../results/official/exp1/paper_baseline_kernel43_3600_20261110/resume_preflight_20261110_0818.json).

## Validation14 kernel43/3,6GHz runtimePASS — 2026-11-10 01:34

Raw14/59SHA/flows tính lại khớp;0 operational exclusion;DAQknown/drop0,
ICMPdelivery/profile/CLI/CPU-RAM/IRQ/partition/budget trước/sau đúng.
Lỗi method giữoutcome:12 request nhận dư,4 backendID thiếu,4 replyID sai,
1lượt echo-IDfail. Không đồng nhất runtimePASS với correctness/stealthPASS.
[Audit/metric từng lượt](../results/trial/exp1/baseline_runtime_validation_kernel43_3600_20261110/audit.json).

## Kernel43/3,6GHz fresh24 đạt môi trường — 2026-11-10 01:12

Audit raw24/metrics/checks/62SHA/6CI khớp;mọi blockingruntimecheck PASS.
User đãchốt p99±3%,mean/request/s±1%;mọi6CI cũng đạt±1%,worst0,651%.
Lab0swap/OOM;4lượtwhole-hostswap-out thuộcrecordonly,khôngloại mẫu.
Giữ`qualified=false` vì diagnostictrial;khôngsuymiễnnhiễumọitải/causalkernel.
[CI/raw/receipt](../results/trial/exp1/isolation_kernel43_3600_p99_3pct_20261110/README.md).

## Kernel43 cap3,4GHz đủ24, hai p99 CI không đạt — 2026-11-08 00:41

24/24 complete, recompute raw/metrics/checks/6CI khớp;62SHA/profile/allocations/
infra giữ, mọi blocking runtime check PASS. RTTmean/request/s đạt cả hai case;
one p99CI[−0,508%;+5,402%],two[−3,344%;+5,255%] vượt biên±1%.
ControllerCPUmean99,35–100,01% theo24 run; dấu hiệu ít headroom, chưa chứng minh
nguyên nhân tail. Hai cap đo tuần tự; không suy hạ cap gây biến động.
Không retry/loại mẫu/nới gate; validation14/official0. Containers/stressor dừng.
[Raw/audit/CI/giới hạn](../results/trial/exp1/isolation_kernel43_cap3400_20261107/README.md).

## Kernel43 taildiagnosis từ raw — 2026-11-07 23:54

ReplayRTTCSV táihiệnone-p99CIgate<1s. Pair2p90 cũngtăng2,81ms,median0,880ms,
khôngchỉ3cựcđại; clockstep≈0,005mskhôngđủgiảithích. Controller≈96–99%CPU,
senderpair2missedslots0;200mshosttelemetrykhôngchứngminhcausalfrequency/IRQ.
Usercho thử ứngviên3,4GHz (chỉ6labmaximums);sudo/readbackđúng,272testsPASS.
Kết quả3,4 ở mục trên. [Chẩnđoán/giảthuyết/protocol](analysis/exp1-kernel43-cap3400-20261107.md).

## Kernel43 đủ24; one-p99 CI chưa đạt biên — 2026-11-07 23:41

N6paired/caseone/twosat,24complete/12pairs;62SHA,CPU/RAM/IRQ/rootpartition/
images/16policy/budgetgiữ. Recompute24rawintegrity/metrics/checks và6CI khớp;
blockingruntimechecksđềuđạt,khôngguardabort/timeout/labswap/OOM/DAQdrop/replyloss.
5/6CI95% trong±1%;one/satRTTp99ratio1,00641488,CI[1,00229710;1,01260265]
(+0,230%→+1,260%) nênkhôngđượcmởvalidation14/official. Pair2 +2,126%,khôngloại.
Record-onlythermal23falsekhôngphảigatefailure. Chưaquynhânquảchokernelupgrade;
N6/externalCPU-RAMproxy hữu hạn. Đãdừng,khôngretry/retune/đổingưỡng.
[Raw/audit/CI](../results/trial/exp1/isolation_kernel43_20261107/README.md).

## Reboot đổi kernel; continuation chặn đúng — 2026-11-07 22:05

Sau reboot, CPU/RAM/IRQ/partition/budget/images/hostpolicy/Python/packages/
clocksource/57sourceSHA khớp nhưngkernel7.0.0-42→7.0.0-43. Strictguard chặn
trướctraffic;không đủgọi cùngruntime. Kernel42vẫncàisẵn;chờuserchọnboot42
hoặclậpvalidation/cohortriêng cho43,khôngtựbỏkernelcheck.
[Receipt](../results/official/exp1/paper_baseline_3600_20261107/resume_preflight_20261107_2205.json).

Log`/var/log/apt/history.log` ghi `dist-upgrade` doUID1000 yêu cầu ngày2026-11-07
15:26:49–15:27:58,càilinux-image-7.0.0-43-generic vànânglinux-generic42→43.
Baseline15:39vẫnđangkernel42;rebootsauđókíchhoạtkernel43. KhôngphảikhóaCPUđổikernel.

## Rootpartition+Kagglequota: đủ24,6CI đạt±1% — 2026-11-07 04:58

N6paired/caseone/twosat,24/24 complete,12pairs;RTTmean/p99/request/s cả6CI95%
nằmtrong±1%,worst0,559%. Rawintegrity/metrics/checksrecompute24khớp,62SHA/
policy/resources/IRQ/partition/budgetpre-postđúng;khôngtimeout/guardabort/OOM/
labswap/replyloss/DAQdrop. Cleanupstressor/containerđúng. Chọncandidatecho
validation14rồifreshbaseline,dedicatedhostconditioncònphảikiểm. Khôngsuy
LLC/DRAMpartition,miễnnhiễumọitải hoặcquyriêngcausalbenefit từngcontrol.
[Raw/audit/CI/giới hạn](../results/trial/exp1/isolation_pilot_20261107/scheduler_budget_cap3600_restart_20261107/README.md).

## Scheduler partition và quota Kaggle được kernel nhận — 2026-11-07

Userrootapply:labpartitionroot/exclusive2–7 hợp lệ,giữbalancing;Kagglecommon
slice CPUmax200000/100000,8–15,blockIOread/write16777216B/s,chưa capRAM.
Agentverify16policy3,6/images/resources/CPU-RAMnoswap/IRQ/knowncoveragekhớp;
khôngcóknownlauncheroutsidegroup. Chưađủkếtluậnhiệunăng/LLC/DRAMisolation.
[Prelaunch](../results/trial/exp1/isolation_pilot_20261107/scheduler_budget_cap3600/prelaunch.json).

## Pilot 3,6GHz đủ24 lượt; p99 one chưa đạt biên — 2026-11-07 03:13

CPU/RAM/policy60SHA giữ,24/24 complete,12 cặp; raw integrity/metrics/checks
recompute khớp. Không timeout/guardabort/OOM/labswap/replyloss/DAQdrop.
RTTmean và request/s CI trong±1% cảhai ca; p99 one +1,237%, CI95%
[−0,165%;+2,882%], nên chưa xác nhận ổn định theo tiêu chí đã khóa.
Không suy nhân quả từ thermal counters, không import official hay tựretry.
[Full audit/CI và giới hạn receipt](../results/trial/exp1/isolation_pilot_20261107/ram_cpu_lock_cap3600/README.md).

## MemGuard default event sai nền tảng — 2026-11-07

Đối chiếu source upstream và Intel ADL: raw0x08b0 không là memory read
được tài liệu hóa trên P/E; trênP chọn B0/08 divider-family nhưng thiếu
cmask1 của event được Intel mô tả. Raw0x40b0 không có mapping P/E trongmap.
Không dùng count mặc định làm DRAM byte. Upstream Linux predicts raw4/CPU8
reject theo PMU mask; errno kernel Ubuntu còn cần runtime probe. Init partial
failure có đường BUG_ON NULL. Chưa nạp module, không hạ paranoid hay probe
khi measurement chạy. [Audit primary sources/gates](analysis/exp1-memguard-pmu-compatibility-20261107.md).

## RAMlock giữđúng5attempt,pilotdừngguard — 2026-11-07 02:21

CPU/RAM9min=max,noswap/cap3,8GHz dướiKaggle:4complete/5attempt trên24planned;
5th99°C>98guard,exit137/khôngtimeout. DockerOOMKilledfalse,swap/OOMlab0
cả5.60SHA/current16policy/resources/IRQ/image/CLIđúng,4metricrecomputekhớp;
stressor/3containerđãdừng. ParentRAMpeak≈441MiB,chưaépđến9GiB;khôngsuy
chứngminhRAMprotectionunderallpressure. KhôngđủpairedN6/CI±1%/fullisolation.
Sau đó user chọn3,6GHz; xem kết quả mới ở trên. Không tự nâng guard/retry.
[Raw/audit](../results/trial/exp1/isolation_pilot_20261107/ram_cpu_lock/README.md).

## MemGuard compilegate và quạt đúngmodel — 2026-11-07

MemGuard upstream613be205… build7.0failin_irq/hrtimer_init. APIcompatworktree
buildpassnhưngchưaload;PMUraw4P/Etype4/10/eventsemanticsvàNULLinitfailpath
chưaverifyansafe,exclude_kernel1chưađếmRAMkernel. Khôngdùngcompilepassđểgọi
modulehoạtđộng. [Audit](../results/trial/exp1/isolation_pilot_20261107/memguard/README.md).
[Fanresearch](analysis/exp1-fan-control-tools-20261107.md):chưatìmbằngchứng
support82S9/JMCN;Performance/native133giữ,chưađổiEC/driverfancurve.
UserchophéppilotCPU/RAMlockdướiKaggle,vậnhànhmớikhóaprotocolriêng;
208testspass,actualprofile/bootstrapđúng,đo24lượtchưacókếtquả.

## RAMprofilemới đãapply;softwarekernel khôngđồngnghĩaRDT — 2026-11-06 21:17

Userapplylockscript;readbackMemoryMin/Max=9663676416B,SwapMax0,
CPUlock/resources/DockerNoSwap/actual16policy(cap3,8GHz)verified.3containersdừng,
chưachạymạng,chờuserKagglexong. [Receipt](../results/trial/exp1/resource_capability_20261106/ram_profile_applied.json).
ThiếuCAT/MBAchặnđườngRDT/pqos,khôngphủnhậnmọigiảiphápsoftware. Có
[MemGuard](https://github.com/heechul/memguard) dùngPMUđiềutiếtbăngthông và
[PALLOC](https://github.com/heechul/palloc) allocator/pagecoloringkernel;
chưaverifytươngthíchmáy/kernel7.0,cầnpilot/overhead riêng,chưacài/khônghứa
hoàntoàncáchly. KhônggọiđãhỗtrợchỉtừREADMEcôngcụ.

## Máy khôngexpose CAT/MBA;RAMguard cũ chưacấmswap — 2026-11-06

CPUIDuserprobe P0/E8:leaf7EBX12/15false,0xF/0x10 toàn0;kernelcóresctrl
nhưngkhôngregisterfs/flags/interface.1NUMAnode;CPU2L1/L2chung2–3đãreserved,
L3chung0–15. KhôngphânvùngLLC/RAMbandwidth bằngCAT/MBAtrênmáyhiệntại.
Parentmemory.min9GiB,max/swap.max=max;DockerMemorySwap2×RAMlimit nênchưa
cấmswap. MemoryMin khôngpreallocatepool9GiB. UsergiữDocker/tăngRAMprotection:
codeparent9min/max+swap0,overlaypercontainernền2/6/1noswap,failfastguards.
201testspass,actualDockercontainers recreated/stopped+verified;hostparent
chờsudo. Khôngnetworkmeasurement/khôngđụngusertasks,khônghứamiễnnhiễu.
[Audit/prepared](../results/trial/exp1/resource_capability_20261106/README.md).
Nguồn:[cgroupv2](https://docs.kernel.org/admin-guide/cgroup-v2.html),
[resctrl](https://docs.kernel.org/filesystems/resctrl.html).

## Khóa CPU đúng nhưng outside-CPU không đo việc xâm nhập lab — 2026-11-06

Readback hiện tại:hostsystem/user/init0–1,8–15;rcd.slice2–7;
controller2,lab/IDS4–7,CPU3reserved,memory.min9GiB. `housekeeping_cpu_pct`
ởHostMonitor làmeanpercpu trên10CPUlogicngoàilab;78,45% làp95củachuỗimean
này trongactivewindow,gồmproxy/orchestration/nềnmáy,khôngCPU2–7 vàkhông
attributionriêngKaggle. CpusetgiớihạnCPUtaskđượcchạy,khôngphânvùngcacheLLC/
băngthôngRAM haymọinguồndùngchung. CPUngoàicaokhôngchứngminhcpusetfail.
Ngưỡng50%/swap0 làđiềukiệnvậnhànhkhóatrước;vượtngưỡngkhôngtựchứngminh
RTTbịsai. Cáchgọi trướcđó“lượtbịnhiễu” quá mạnh;đúnglàvi phạmenvelope,
chưađịnhlượng ảnhhưởngnhânquả. Khôngđổi protocol hồi tố/tựretry.
Nguồn:[cgroupv2](https://docs.kernel.org/admin-guide/cgroup-v2.html#cpuset-interface-files),
[resctrl](https://docs.kernel.org/filesystems/resctrl.html). TạmdừngchờuserKagglexonggiữ.

## FreshN8 dừng8/32 do envelope ngoài lab — 2026-11-06

Lượt8outsideCPU p9578,45%>50%,swapout4KiB>0. RAMavailable≥6803MiB,
khôngsuythiếuRAM/OOM.8workloadcomplete/0timeout/replyloss/DAQdrop;
60SHA/policy/resources/CLI/CPUlock/metricsrecompute đúng. Khôngdo cấu hình
trầnxung đọc sai hoặc guardabort;khôngđủN8đểchốtequivalence. Userxácnhận
pull/auditKaggle đồngthời;khôngperprocesstraceđểquynguyênnhântuyệtđối.
Tạmdừngchờuserbáoxong;khôngtựretry/nớicheck/ghépsample.
[Audit/vậnhành](../results/trial/exp1/runtime_robustness_20261106/cap3800_confirmation8/README.md).

## Diagnostic3,8GHz đủ12pair:mean/throughput ổn trongbiên,p99 chưa đủ — 2026-11-06

Audit24selected=12pair,allnonthermalchecks/resources/images/lock/CLI/policy/
source/metricsrecompute đúng.25rawgiữ gồm singleton;khôngpairquaboot.
RTTmean pairedratio changeone/two −0,123/−0,268%;throughput+0,123/+0,261%;
CI95% đều trong±1%. RTTp99 −0,490/−0,295%,CI[-1,257;+0,257]/[-1,040;+0,472]%
chưa nằmtrọn±1%. Khônglà slowdown1,26% (CIvượtphíaâm),không thaycriteria.
N6/2boot/proxygiới hạn;profilechưachốt,qualifiedfalse theo diagnostic.
UserchọnfreshN8/case32lượt mộtboot,giữthreshold/guard98;khônggộpN6/retrytớiđẹp.
[Audit/bảng/giới hạn](../results/trial/exp1/runtime_robustness_20261106/cap3800_timing_boot2/README.md).

## Grid3cap khôngđạt bound;chưađịnhlượng actualtimingeffect — 2026-11-06

3,8GHz cũngdừng1/24:workloadcomplete,khôngtimeout/mấtgói,CPU2counter2091ms/
38,608s mẫuactive.60SHA/CPU-RAM/images/lock/policy đúng. Khôngcapnàođạtbound
thermal0,1%;khôngbackgroundpair nênkhôngCI/slowdownestimate. Đây không
chứngminh chínhcounter làmRTTsai. Userđãduyệtdiagnostic6cặp/case3,8GHz,
guard98giữ,counterchỉrecord;trialonly/khôngautopromoteofficial.
[Grid](../results/trial/exp1/runtime_robustness_20261106/screening_summary.json),
[protocol/giới hạn](analysis/exp1-runtime-robustness-20261106.md).

## 3,9GHz chưa đạt kiểm chịu ngoại tải — 2026-11-06

Dừng1/24planned;workload đủreply/khôngtimeout/khôngmấtgói. CPU2 thermal-state
counter2792ms/38,410s vượtbound0,1%. Source60SHA/protocol/queue khớp4GHz,
CPU/RAM/images/policy đúng;proxy thực2,494CPUlogic. Khôngbackgroundpair,
không suy slowdown hoặc cải thiện nhân quả từ2lượt/cap tuần tự. Tiếp3,8GHz,
không tăngguard épđạt. Chỉ vận hànhtrial,không kết quả chính thức.
[Audit](../results/trial/exp1/runtime_robustness_20261106/cap3900/audit.json).

## 4 GHz chưa đạt kiểm chịu ngoại tải — 2026-11-06

Screening dừng sớm1/24planned, không phải lỗi workload: đủ reply, không
timeout/mất gói/DAQdrop. Proxy giao2,494CPUlogic/RSS2064,625MiB; CPU/RAM và
60sourceSHA đúng. CPU2 thermal-state tăng5382ms/38,213s mẫu active, vượt
bound0,1% khóa trước; không phải phần trăm mất hiệu năng. Chưa có background
pair nên không định lượng tác động timing hoặc quy nguyên nhân riêng cho
challenge. Guard98 không ngăn thermal-state xuất hiện. Không chốt4GHz chỉ
từ validation14 nền nhẹ; tiếp kiểm3,9/3,8GHz. Chỉ là dữ liệu vận hành trial.
[Audit](../results/trial/exp1/runtime_robustness_20261106/cap4000/audit.json),
[phân tích](analysis/exp1-runtime-robustness-20261106.md).

## Profile cap4GHz/guard98 đạt validation14 — 2026-11-06

Audit14/14 complete,0exclusion,56sourceSHA/actualCPU-RAM/images/CLI/CPUlock/
configuredhostpolicy đúng trước–sau. PCAP/IDS thiếu0,DAQdrop0,sender≈2000PPS,
alert/route đúng. Baselineecho sai4replyID vàbackendmissing2;seq/satmissing2;
giữ như methodoutcomes,không sửa core hoặc lọc để chọn runtime. Clockstepmax
≈0,0811ms. Active thermal-state tổng0,010s/14run,loadedCPU2median4GHz,nosat
0,4GHz làgovernoridle;không khẳng định ảnh hưởng bằng0 ở mọi điều kiện host.
N1/case chỉvalidate đo lường;outsideCPU p95max5,91% ở batch này. Chọn profile
chung trước freshbaseline20/cell,không nhậptrial.
[Audit/raw/metric/giới hạn](../results/trial/exp1/cap4000_guard98_validation_20261106/README.md).

## Guard95 không qua validation dù cap4GHz đúng — 2026-11-06

Job14:48:07UTC+7 succeeded workflow nhưng controlledpause:0/14 complete,
3attemptone/sat/control vượt95 tại96°C.56sourceSHA snapshot đúng;policy
16CPU/profile/AC trước–sau khớp cap4GHz;startupallocation/CLI/CPUlock đúng.
Không có postallocationreceipt hoặc DAQ/RTT hoàn chỉnh cho abortedattempt;
partialCSV125/125/0 không là completedruns. Fullmonitor outsidep9544,41%
lượt1,19,10/16,98%lượt2/3;không đủ quy nguyên nhân cho riêng hostload.
[Audit](../results/trial/exp1/cap4000_guard95_validation_20261106/audit.json).
Ứng viên95 chưa đủ ổn định. Chuyển98 đã nằm trong calibration,giữ cap4GHz
vàmọi phương pháp/workload/metric,validationrootmới đang chạy. Không tăng
trên98 hoặc coi guard98 là bảo đảm không giảm xung:guard chỉ abort;captrial
vẫn có thermal-state nhỏ,không phải thời gian mất hiệu năng đã định lượng.

## Cap4GHz: đủ điều kiện vận hành sơ bộ — 2026-11-06

Audit raw6/6 complete,0guardreject;54sourceSHA vàallocation/CLI/CPUlock/profile
khớp. Cùnganalyzer/control:RTTp99 tăng0,657/0,612%,throughput giảm0,280/0,203%
ởone/two so uncapped;đạt giới hạn5% đã khóa. Thermal-state9,159→0,0167s và
14,148→0,1713s/lượt;không phải slowdown được khắc phục tương ứng. Tmax91–93°C,
CPU2median4GHz. Một outsideCPU p95=36,05% vẫn giữ;N3/case vàbatchconfounding.
[Audit/CSV/giới hạn](../results/trial/exp1/frequency_cap_4000_20261106/README.md).
Chọn cap4GHz/guard95 làm ứng viên,validation14 đang chạy. Runner mới kiểm
hostpolicy tại campaignstart/pre/post,không tự chỉnh host;208testsPASS.

## Helper cap: readback hội tụ trễ, sửa kiểm quá sớm — 2026-11-06

User rootprobe xác nhận immediateCPU2/3max4,5GHz trong khi expected4GHz,
sau250ms toàn bộsnapshot khớp;restore4,5GHz cũng khớp,stalesnapshot đã xóa.
Không cóworkload. [Receipt thật](../results/trial/exp1/guard_calibration_20261106/frequency_probe.json).
Lỗi helper là chỉ kiểm tức thì nên false-reject; chưa quy sâu cho thành phần
kernel/firmware nào. Sửa chờ tối đa2s,fullpolicy phải khớp liên tục≥250ms;
chỉ dung sai thời gian hội tụ của6labmaximums,fieldngoàilabmax lệch thì failngay.
Rollback cũng chờxácnhận;không nới targetvalues.15testsPASS, regressionpattern
CPU2/3 đãđỏ→xanh, replayfullreceipt thật pass khôngfalse rollback. Chưa có
applythật trong lúc sửa;sauđó userđãapplythànhcông. Agentkiểmactualfullpolicy
khớptarget,CPU/RAM/images/lock/source52SHA đúng;captrial6 đãlaunch,
trạng thái ởhandover. Canonical90/officialN0 giữ.

## Guard95/98: hoàn tất khác ảnh hưởng hiệu năng — 2026-11-06

Trial12attempt tuần tự cùngallocation/profile/source52SHA:95°C complete1/6,
reject5/6;98°C complete6/6 vàintegrity/loadchecks đúng. Guard98 đủ điều kiện
sơ bộ của trial, chưa chốt vận hành cuối. RTTmeanone/two152,471/153,410ms;
core thermal-state mean9,159/14,148s trên~38s, không phải mất từng đó thời gian.
135/135cửa sổ2s có thermal-counter tăng; thiếu coolwindow cùng tải để tách
latency penalty do riêng nhiệt. Một lượt outsideCPU p95=20,55%; không loại
hồi tố. Canonical90 giữ, officialN0. Cần so cap4,0GHz đã được phép trênCPU2–7;
sudo cần thao tác user, chưa áp dụng. [Audit/số liệu/giới hạn](../results/trial/exp1/guard_calibration_20261106/README.md).

## Kiểm giao diện quạt Lenovo 82S9 — 2026-11-06

Chỉ đọc, không thay cấu hình. IdeaPadGaming3-15IAH7/BIOSJMCN48WW(V3.11),
platform Performance. Không có hwmon RPM/PWM hoặc firmware-attributes; WMI
Gamezone chỉ expose profile. Legacy fan_mode trả133 ngoài ABI0/1/2/4; upstream
store từ chối133, chưa có round-trip restore. ACPI chỉ binary0/1, không có
performance states/finegrain/RPM. Chưa xác minh điều khiển riêng tốc độ quạt;
không suy cur_state0 là quạt dừng. Giữ firmware tự điều khiển, không ghi thử.
[Bằng chứng và nguồn](../results/trial/exp1/fan_capability_20261106/README.md).

## Kiểm Performance ở tầng vận hành — 2026-11-06

User đổi platformmodePerformance đã xácnhận sysfs trước–sau;52sourceSHA và
actualallocation/CLI/CPUlock khớp. Loadedno-redirectcontrol đầu vẫn không
đápứng guard,probe dừng theo protocol;chưa có lượt hoàn tất để địnhlượng lợiích
RTT/throughput. Không suy modevôích từ1abortedcase. Chỉ operationalevidence,
không metric/cải tiến/phần kết quả chính thức.
[Audit](../results/trial/exp1/performance_check_20261106/audit.json).

## Thermal limiting có thật trong control có tải — 2026-11-06

Audit3/3complete/51SHA/actualCPUlock/CLI/raw khớp,0harnessfailure. Đo đúng
coretemp Package id0: no-load active0event,Tmax68°C; no-redirect controls
one/two sat,Tmax97/98°C,core thermal cumulative17,704/18,132s trên38s.
HousekeepingCPUmean chỉ2,87/3,35%,CPU2 median≈4,1GHz. Dữ liệu hỗ trợ nhiệt
gắn với workload ICMP,không cần redirection để xuất hiện;chưa chứng minh
nguyên nhân duy nhất. Không loại outcome do phương pháp tự sinh tải. Không
suy phần trăm thermal time thành giảm throughput. Đang chọn điều kiện vận hành
qua trial; nhiệt/throttling không xuất hiện trong kết quả chính thức theo user.
[Audit/phạm vi/công thức](../results/trial/exp1/thermal_diagnosis_20261106/README.md).

## CPU lock validation: đủ artefact, nhiệt chưa đủ căn cứ — 2026-11-06

14/14lượt/52snapshotSHA/allocation/lock trước–sau/CLI/raw đúng;0harnesserror,
6/6primaryroute đúng,alert100/200 mọi flow. Tải ngoài p95max11,455%,RAM
availablemin8215MiB,swap0. Tuy nhiên thermal counters tăng cả14lượt. Đã xác
nhận field nhiệtCPU đọc nhầm Wi-Fi (thermal_zone10 trong boot này); số nhiệt
cũ không chứng minh CPU mát. Hai regression test tái hiện đỏ rồi xanh sau
chọn coretemp theo label/type. Thêm telemetry200ms; không đổi power policy.
Chưa kết luận nguyên nhân throttling hoặc duyệt official; trial3run tiếp theo
tách nhiệt trong workload/setup/drain và tương quan tải ngoài.
[Audit](../results/trial/exp1/locked_runtime_validation_20261106/README.md),
[protocol](../results/trial/exp1/thermal_diagnosis_20261106/README.md).

## INFO logging góp phần đẩy baseline tới trầnCPU — 2026-11-06

ABBA2cặp, source/CPU/RAM/rule/loadgiữ: INFO382/114s→WARNING38.21/38.32s
cho250request; p99mean2798→160ms,CPU100→91.46%. Audit47snapshot/raw/CLI/
allocation/image4/4đúng,0DAQdrop/missingID. Hiệuứngcùngchiềucảhaicặp;
chưagọilàduynhấtmọnguyênnhân,N2CIrộng. CanonicalbaselinechưađổiINFO;
tiếpvalidateWARNINGcóredirectđủ6ca+probe trướckhoáofficialruntime.
[Sốliệu/giớihạn](analysis/exp1-timeout-diagnosis-20261106.md).

## Timeout baseline: control có tải cũng chậm — 2026-11-06

Audit3trialđúng46sourceSHA/resources/images/raw,DAQknown/drop0, đủcapture/IDS,
actualICMP~2000PPS. No-loadbaseline250reply/1redirect~39s; no-redirectcontrols
one/two đủ250reply/clientnhưng875/1145s,CPU~100%, thiếualert. Khôngquyngay
chobộchuyểngiao. Phântáchlogging/capacity/runtime bằngABBAtrial,khôngtựđổi
baseline/load/hardware. [Sốliệu vàgiảthuyết](analysis/exp1-timeout-diagnosis-20261106.md).

## Screening đủ8/cell — 2026-11-05

208run audit khớp source/image/allocation/raw. T giữ fingerprint; H loại repeated
seq/execution trùng; L tiết kiệmCPU nhưng pairedp99−control chưa thấy lợi ích
attacker. Clock giảmresidual thật, chưa quy thành khả năng giảmnhậndiện. User
đãchốtFullTHL+Clock sau review; khôngclaim stealth tuyệt đối. Baseline
trial córeplyID/detector/route failures, không tính thiếu redirect làstealthpass.
[Số liệu/CI/giới hạn](analysis/exp1-module-selection-20261105.md).
[Công thức metric chung cảbaseline](analysis/exp1-metrics-20261105.md).


## Pilot clock-correction Exp1 — 2026-11-05

Cohort6run đã audit raw/source/resource/DAQ. Clock correction giảm residual rõ
ở echo, giảm nhỏ ở paper; không thấy lỗi app/route/repeatedseq trong pilot N=1.
Chưa đủ chọn full hay chứng minh không hồi quy. Đưa vào screening20/cell, giữ
full cũ/control và mọi ứng viên khác; dữ liệu lựa chọn riêng với official sau.
[Số liệu/receipt](../results/trial/exp1/timestamp_clock_pilot_20261105/README.md).
DAQ instrumentation mount đã hoạt động; không còn coi unknown như zero drop.


## Module Exp1 pilot — 2026-11-05

23run đã kiểm source/image/resource/coverage, không exception. T giữ fingerprint;
H giảm execution trùng/repeated seq, chưa khác reply-ID giữa các engine cải tiến;
L giảm CPU nhưng chưa thấy lợi ích RTT ở cùng offered load. Không gộp ba kết luận
thành mọi module đều cải thiện deception. Baseline primary reply cố định che
lỗi request; echo-ID lộ sai response. Timestamp còn clock offset vài ms dù
options giữ nguyên. N=1/case, cần thực nghiệm lặp trước chọn tổ hợp.
[Bằng chứng/giới hạn và số liệu](../results/trial/exp1/module_pilot_20261105_v2/README.md).
DAQ stats v2 unknown do image chứa script cũ; cohort kế mount instrumentation
script cùng profile cho mọi ứng viên, không đổi rule/image/resource.


## Docker config Exp1 sau cleanup (2026-11-05)

Nested bind `/etc/rcd/experiments` không start khi parent `/etc/rcd` readonly và
thiếu mountpoint thật. `docker compose config` chỉ render nên không phát hiện.
Tạo `controller/config/experiments/.gitkeep` làm mountpoint có sẵn; chạy container
thực với baseline/full đều đọc đúng RCD_CONFIG. Không đổi image/resource/workload.
Root module_pilot_20261105 giữ lỗi trước workload; chạy mới root `_v2`.


Những điều đã đo hoặc thử ra, để không phải khám phá lại. Mỗi mục: hiện tượng → nguyên nhân / cách xử lý. Lựa chọn kỹ thuật kèm lý do nằm ở [deviations.md](deviations.md); chi tiết tự host LLM ở [llm-hosting.md](llm-hosting.md).

Bài học thực hành, thất bại cần tránh và mức chắc chắn của nguyên nhân:
[lessons-learned.md](lessons-learned.md).

## Mạng / controller

- Pilot author-derived plaintext N=1/case: đủ reply/noRST vẫn không đủ bảo đảm
  request backend coverage. Nối recv chunks rồi kiểm requestID ở seq thấy
  thiếu2 ID dù PCAP client có đủ; header/window cũng đổi sau handover. Đây là
  observation, chưa xác định nguyên nhân; không tự sửa baseline transport.
  [Raw/kết quả](../results/trial/exp1/author_baseline_20261105/README.md).
- Aggregate legacy Exp1 đếm attacker rows: two một run thành rounds=2. Cohort
  mới phải dùng run_metrics.csv/aggregate_by_run.csv từ integrity analyzer,
  không xem flow hay packet là replicate. Không sửa các kết quả lịch sử tại
  chỗ trong phiên này; [protocol](analysis/exp1-ablation-protocol-20261105.md).

- Listing1 một SID/by_dst đếm gộp hai attacker cùng victim, không giữ mốc100
  mỗi flow; rule tách source/SID giữ by_dst khớp lịch trên cohort20/arm.
  Đã audit PCAP/alert_seq/allocations/source hash; chỉ kết luận detector, chưa
  kết luận redirection. [Kết quả đầy đủ](../results/trial/exp1/paper_rule_selection_20261105/README.md).

- Hiệu chuẩn IDS Exp1 2026-11-05: kết thúc client rồi SIGINT tcpdump ngay có
  thể mất đuôi capture dù đủ reply. Opt-in drain2s sau workload khôi phục đủ
  PA và ghép alert trong pilot cùng cấu hình. Không tính thiếu capture thành
  mất gói mạng. [Pilot và raw](../results/trial/exp1/paper_rule_selection_20261105/README.md).

- OpenFlow/OVS không set được `tcp_seq/ack` → dịch trong controller (code tác giả cũng vậy).
- Cắt handover ở thời điểm **quiescent**, hướng sự kiện từ packet-in; gói client kích hoạt cắt được replay sang honey; trong lúc cắt bỏ mọi gói backend. **Bắt tay honey phải làm lúc alert** (SYN-ACK về ~2 ms), nếu không +~4 ms trên gói 101. Lượt 1 chính thức (2026-10-22, không bão hòa): ΔRTT tại attack 1.1–2.8 ms, mọi tiêu chí của bài đạt.
- RST cho victim phải trúng `rcv_nxt` (RFC 5961) → gửi cả `c_nxt` lẫn `b_ack`; challenge ACK → RST theo ack của nó.
- Snort DAQ `pcap` trễ alert ~0.8 s → `--daq afpacket`. Rule `by_src` (Listing 1 ghi `by_dst`, không tạo được ca 2 Attackers). Rule bắn mỗi 100 gói (100, 200…); ca one/two bỏ qua alert lặp.
- `ryu.lib.snortlib` giải mã Alertpkt sai → phân loại CIA theo message rule.
- Mininet: tối đa ~40 host phụ (PTY 4095 ký tự). Bão hòa: vòng kín `ping -f -l 25` × 30 host (RPi 10); `hping3` open-loop làm OVS mất controller.
- Bài tự mâu thuẫn: Fig. 4 RAM/CPU không bão hòa ~1000–1500 MB / 15–25 % vs chữ 660–760 MB / 11.6–12.6 %.
- Thời gian một lần chạy (2026-10-22): Exp1 ~70 s không bão hòa / ~117 s bão hòa; Exp4 ~49 s / ~100 s; Exp2 ~63 s; Exp1 mã hóa ~90 s/giao thức → một lượt campaign có TLS (14 cấu hình; lượt ≤ 10 thêm 3 `_hscut`) ~19–22 phút: 03:05–07:14 chạy được 13 lượt.
- 13 lượt đầu (2026-10-22), không bão hòa: ΔRTT tại attack ≤ 3 ms ở 86 % (one, seq) / 68 % (two, theo client) / 85 % (Exp4); lần trượt phần lớn 3–9 ms, rep 13 one/two ~1.5 s (cả hai cùng lượt → nghi sự cố máy lúc đó; xem `rtt_a*.csv` trước khi báo cáo). Trung bình bị outlier kéo → báo kèm trung vị.

- **Đồng hồ WSL nhảy giờ (2026-10-23):** trong lúc chạy thực nghiệm, `time.time()` nhảy **+1.7 → 4 s mỗi ~35 s** (đồng hồ chạy chậm ~8 % với clocksource `tsc`, Hyper-V time sync kéo bù theo bước). `time.monotonic()` không nhảy; máy và controller **không** đứng thật. pcap, controller, `latency_client` đều dùng giờ hệ thống → `rtt_max` ~1.8 s ở Exp1, lần trượt ~1.5 s (rep 13), "khoảng câm" 3 s trong pcap, throughput cửa sổ lệch ±15 %. Quét `controller/samples.csv`: **mọi lần chạy từ 2026-10-22 02:xx tới 2026-10-23 01:xx đều có bước nhảy**; lần đầu sau reboot 2026-10-23 10:xx thì không. Sửa: clocksource `hyperv_clocksource_tsc_page` (`docker exec rcd-lab sh -c 'echo hyperv_clocksource_tsc_page > /sys/devices/system/clocksource/clocksource0/current_clocksource'`, user cho phép; mất khi reboot). Kiểm: `python scripts/clock_probe.py 120` trong lúc chạy một lần thí nghiệm.

- **Tái xuất hiện dù clocksource đúng (2026-10-24):** sau reboot, đã đổi `tsc` → `hyperv_clocksource_tsc_page`, nhưng probe kèm 1 lượt Exp4 không bão hòa vẫn thấy bước nhảy +1.001 / +1.189 s. Probe riêng 80 s monotonic khi lab nghỉ thấy +1.138 / +1.123 / +1.177 s; realtime trôi qua 83.483 s, raw 82.661 s. `systemd-timesyncd` active, poll 32 s, NTP offset khoảng +1.1 s. Không đủ kiểm tên clocksource; phải kiểm cả probe không có bước nhảy trước khi nhận số chính thức. Dữ liệu: `results/trial/exp1_tls/clock_diag_20261024/idle_probe.jsonl`; can thiệp kiểm nguồn lỗi bên dưới.
- **Can thiệp NTP A–B–A (2026-10-24):** NTP bật → 3 bước nhảy/80 s; dừng 90 s theo phép của user → 0 bước; bật lại → 2 bước +1.087 / +1.120 s trong 80 s. NTP đã được bật lại đúng yêu cầu. Đây là bằng chứng việc chạy timesyncd góp phần gây bước nhảy trong trạng thái máy này; không quy toàn bộ lỗi đồng hồ cho clocksource hay CPU. So syscall trực tiếp với vDSO lệch tối đa <0.2 ms, cùng thấy bước nhảy. `CLOCK_MONOTONIC_RAW` khớp clock Hyper-V PTP trong probe ~30 s; monotonic sau khi bật lại NTP chậm ~2.76 % so raw. Dừng NTP 120 s tiếp theo không nhảy nhưng tốc độ còn lệch −0.424 % → **chưa đủ nhận kết quả chính thức**. Số gốc/tổng hợp: `results/trial/exp1_tls/clock_diag_20261024/{ntp_off_probe,ntp_restored_probe,hyperv_ptp_probe,ntp_off_120s_unsettled}.jsonl`, `summary.json`.
- **Nguồn vận hành NTP/WSL:** [Ubuntu WSL time sync](https://ubuntu.com/wsl/docs/stable/explanation/time-sync/) nêu NTP guest có thể xung đột đồng bộ Hyper-V và khuyến nghị tắt timesyncd trên Ubuntu 24.04 khi dùng đồng bộ Hyper-V. Máy hiện chỉ có distro Ubuntu chạy, `hv_utils.timesync_implicit=1`. Đây là cơ sở kiểm thêm thời gian ổn định, không thay chứng cứ đo tại máy. User cho phép dừng NTP trong phiên đo rồi tự bật lại; service tạm dùng `ExecStopPost=systemctl start systemd-timesyncd` để khôi phục cả khi job lỗi, không đổi auto-start.
- **Ổn định sau dừng NTP (2026-10-24):** dừng NTP, đợi 60 s, rồi probe 120 s: 0 bước nhảy, sai lệch monotonic/raw toàn probe −0.0095 ppm; mọi cửa sổ 10 s lệch <0.4 ppm. Dữ liệu: `results/logs/measurement_20261024/clock_clock.jsonl`. Điều này ủng hộ cần khoảng ổn định sau dừng NTP; chưa xác định thời gian tối thiểu. Helper dùng cùng bước chờ trước mỗi phiên, gate vận hành: không bước nhảy >50 ms, lệch với raw <0.1 % cả toàn probe và từng cửa sổ 10 s. Đây là gate chất lượng đồng hồ, không thay tiêu chí của bài; tiếp tục probe suốt từng phép đo.
- **Probe tải nền 2026-10-24:** `results/trial/exp4/background_probe_20261024/comparison.csv` so cùng cấu hình Exp4 `one_nosat` (120 gói, quota 3000/10000 µs, RAM 4 GiB, không pin CPU). Lượt mới: CPU toàn bộ mẫu 2.49 %, ΔRTT 1.731 ms, handover 0.881 ms, không mất gói/RST; bốn lượt cũ CPU thấp: ΔRTT 0.609–1.471 ms; r2 CPU 22.09 %: ΔRTT 4.748 ms, handover 3.342 ms. **Chỉ chẩn đoán** vì probe đồng hồ trượt; cũng chưa tái tạo tải CPU 21–35 %, nên chưa kết luận task nền không ảnh hưởng hay cô lập CPU đủ.

## CRIU (Exp1 mã hóa)

- criu 3.16 (apt) lỗi vDSO trên kernel 6.18; **CRIU v4.3 build từ source** (trong `lab/Dockerfile`) `criu check` = "Looks good".
- Chuyển tiến trình giữa 2 netns cùng IP/MAC chạy được: chạy `criu dump` **trong netns victim** và `criu restore -d` **trong netns honey** (`nsenter --net=/proc/<pid>/ns/net`), cùng mount/PID ns → không phải dump namespace. Thử (2026-10-22): kết nối TCP đang mở đi tiếp 40/40 message, dump 44 ms, restore 41 ms, image 3.8 MB.
- netns tạo bằng `ip netns add` để lại bind mount `/run/netns/*` → dump lỗi "unreachable sharing"; Mininet dùng `unshare` nên không gặp.
- Không cho cả cây tiến trình chung một file stdout: bash ghi "Killed" vào file sau khi dump → restore từ chối ("File … has bad size"). Supervisor để stdout `/dev/null`, mỗi dịch vụ tự ghi log.
- Restore in "Iptables configuration failed" (network lock trong netns mới) nhưng vẫn rc=0 và kết nối không bị RST.
- 13 lượt (2026-10-22): phiên tiếp tục, không RST ở 100 % lần chạy cả 3 giao thức. Đo trong cùng lần chạy: ssh alert ~2.4 s sau khi bắt đầu (pre còn slow-start, th 1.5 vs 8.3 Mbit/s); h2 sau CRIU RTT +3.5 ms trung bình (smoke +19 ms), th −12 %, KS p ≈ 0.
- **Thử đối chứng (2026-10-23, `results/trial/exp1_tls/ctrl_pre_clockfix/`, 5 lần/giao thức, alert chỉ ghi, không redirect; `rcd.netexp.compare_exp1_tls_control`):**
  - So trước/sau **trong cùng lần chạy** trượt cả khi không redirect: ssh ΔTh +210 %, h2 ΔRTT −32 ms / ΔTh +31 %, mqtt ΔRTT +32 ms → cách đo này không dùng được (cửa sổ trước gồm bắt tay + slow-start).
  - So lần redirect với lần đối chứng cùng cửa sổ: CRIU vẫn để lại dấu vết: ΔRTT ssh −11.5 / h2 +2.7 / mqtt −17 ms, h2 ΔTh −17 % (2 lần đối chứng lệch nhau 0.5 %), KS p trung vị ≈ 0 (đối chứng–đối chứng 0.08–0.35).
  - Nguyên nhân: socket CRIU khôi phục **ACK từng gói** (mqtt 1.01 gói dữ liệu/ACK sau chuyển, đối chứng 1.6–1.7, trước chuyển 1.9–2.0): TCP_REPAIR không mang trạng thái delayed-ACK của kernel → RTT attacker đo giảm, KS phân biệt được. h2 −17 % chưa rõ (dữ liệu/RTT không đổi).
  - KS giữa 2 lần chạy độc lập trượt cả khi không redirect (p min trên 28–44 cửa sổ) → tiêu chí "mọi p > 0.10" cần định nghĩa lại cách gộp p.
- **Live migration VM thay CRIU (thử, 2026-10-23, `lab/exp1_tls_vm.py`, image `lab/vm/build_tls_golden.sh`):** dịch vụ trong VM Debian 12 (1 vCPU, 1 GiB) trên port victim, QEMU đích `-incoming` trên port honey, cùng MAC/đĩa; controller không đổi. Smoke mqtt: migrate 0.248 s (downtime 14 ms, 251 MB), phiên tiếp tục, không RST, tỉ lệ dữ liệu/ACK giữ nguyên (1.90 → 1.88).

- Exp2 KPI#2 nhạy với tải nền trên host (2026-10-23): lượt có phân tích/vẽ chạy song song (CPU host TB 9–77 %) cho KPI#2 11.8–17.2 s; lượt sạch (CPU 3–5 %) 7.2–9.7 s. Các lần đo khác của lượt 6 cũng có CPU host 40–81 %. → Khi campaign chạy **không chạy gì nặng song song** (kể cả phân tích, script đọc file lớn); lượt bị tải chuyển vào `results/trial/*/host_load/`. `rtt_max` = KPI#2 là đúng thiết kế: ở chế độ blocking, gói của attacker chờ VM boot.

## CRIU làm giảm MSS phía server — 2026-11-06

Sau restore, socket giữ `mss:524` dù `advmss:1460`, `pmtu:1500`: H2 server→Attacker tụt segment 1448→524, Th −57%, −50% (B1, N=2). cwnd tính theo gói nên Th ≈ cwnd × 524 / RTT.
**Đã xác nhận** bằng đổi MTU route giữa phiên: kernel tính lại, `mss:1348`, Th 23.3→49.6 Mbit/s. 524 khớp 536 − 12 byte timestamp; nguồn gốc 536 chưa đo trực tiếp.
Rất có thể là nguyên nhân H2 −17…−27% chưa rõ trước đây, chưa kiểm trên raw cũ. SSH/MQTT bulk là client→server nên không thấy.
[Chẩn đoán](../results/trial/exp1_spe/mss_diag_20261106/README.md), [B1 vs F](../results/trial/exp1_spe/f_pilot_20261106/README.md).

F giữ 1448 tại Attacker dù backend private vẫn 524: relay che, không sửa.

Sốhighwaterwirecũ B1H2 1,38%/0,98% so control0,02–0,03% từng được gọi retrans. **Đính chính2026-11-12:** highwater cũngđếmbyteschưanhận đếnmuộn; rawpilotcũchưađượcauditunionnênchưadùngnhữngsốnàynhưretransđãxácnhận. Freshsmoke796/30hitđềuout-of-order,0byteoverlap; xem [chẩnđoán](analysis/exp1-spe-baseline-diagnosis-20261112.md). Exact-seqvẫn bỏsótpartialresegmentationnếucó;wiređãsửatheouniondảibyte.

KS trên IPI có thể không thấy các lỗi này: B1 H2 r1 D=0.012 dù Th −57%, vì packet rate gần như không đổi. Phải đọc KS cùng Th, segment và retrans.

## Nội dung honey trong phiên mã hóa — 2026-11-06

Bind-mount file honey cùng kích thước đè `blob.bin` trong mount namespace của honey lúc setup: CRIU restore thành công, nginx đọc nội dung honey qua cùng đường dẫn, phiên TLS/H2 không đứt, không thêm thời gian handover. Sau handover 0 response thật so với 888–896 khi không có D (N=2, H2). [Pilot D](../results/trial/exp1_spe/d_pilot_20261106/README.md).

## TLS native — các nguyên nhân đã tách

- Chuyển backend qua CRIU sau frontend TCP cố định giữ phiên; PCAP private kiểm
  dịch vụ chuyển thực sự. H2 cần multiplex và shaping đúng chiều để tiến gần
  throughput Table 2; OVS public forwarding giảm đường đi qua controller.
- FQ pacing và CPU affinity không cải thiện bộ tiêu chí, đã giữ mọi lượt lỗi.
  KS strict vẫn trượt cả control–control; chưa thể quy mọi lệch cho migration.
  Kết quả và giới hạn tại [tổng hợp TLS](../results/trial/exp1_tls/comparison_20261026/README.md),
  nguyên nhân đã biết/chưa biết và cách tránh lặp tại [bài học](lessons-learned.md).

## Exp2 — boot guest

- Trên host native 2026-10-25, `systemd-analyze blame` chỉ ra dịch vụ honeydata của
  rebuild chờ ổ ISO không tồn tại, trong khi Exp2 không dùng LLM. Golden riêng mask
  dịch vụ này giữ cold boot/CoW/readiness và qua 3 cặp full Exp2; đã chọn chính thức.
  Số đo và provenance ở [results.md](results.md#exp2--phương-án-chính-từ-2026-10-25),
  chi tiết boot ở [trial](../results/trial/exp2/boot_profile_20261025/README.md).
  Dùng `blame` cạnh `critical-chain`, không cộng thời gian các unit chạy song song
  ([systemd-analyze](https://www.freedesktop.org/software/systemd/man/258/systemd-analyze.html)).

## Exp3

- JSON-field renderer tăng FC nhưng dấu chấm của tên/viết tắt giả làm lệch căn
  câu, khiến CC index giảm dù CC best-match cao. Quy tắc định dạng theo phong
  cách trường gốc tăng CC pilot; full giữ fixed-rule và thêm Faker-style control,
  faithful chấm cùng runtime, 900 ID ngoài pilot. Đây là xử lý ngoài bài;
  [trial](results-trial.md), [bài học](lessons-learned.md#exp3--honeydata).

- **Trial hậu xử lý 2026-10-25:** bỏ wrapper không kéo CC lên, FC Llama còn giảm;
  điền placeholder theo mapping bằng Faker giải quyết residue gpt-oss nhưng CC gần
  như không đổi. Không chọn làm chính. Số đo đủ 2 × 1000/model và giới hạn ở
  [wrappers](../results/trial/exp3/wrappers_20261025/README.md),
  [residue](../results/trial/exp3/residue_20261025/README.md). Placeholder tự thêm
  ngoài mapping được giữ để báo lỗi, không âm thầm bỏ tài liệu khó.

- SS ≈ 1 − tỉ lệ từ bị thay (r = 0.94). Biến thể metric chính: CC = `CC_bert_text_idx`, SS = `SS_doc` (+ `SS_corpus`). Evaluate BERT trên CPU ~25 phút / ~47k câu (v2 dài gấp ~5) → chạy trên Kaggle GPU: 2 run × 2 file trong 6.5 phút (`kaggle/eval_notebook.py`).
- Llama-3-8B v2: 530 / 504 trên 1000 tài liệu còn sót placeholder (`residue`), FC 0.823 (bài 0.905). Không phải bị cắt (mọi tài liệu `finish=stop`): model **chép nguyên một phần template** (`[[NAME_4]]`, `[[EMAIL_1]]`…; trung bình 5.6, tối đa 65 placeholder/tài liệu, nhiều nhất NAME/EMAIL/EMPLOYEE_ID). FC nhóm sót 0.783, nhóm đủ 0.868. gpt-oss chỉ sót ở 6 % tài liệu.
  - Nguyên nhân (2026-10-23, run 1): trong tài liệu sót, model điền vài placeholder đầu (thường tên công ty ở dòng đầu, các giá trị trong thân) rồi **chép nguyên khối header/footer** của template; trung vị 65 % placeholder của tài liệu bị bỏ (Q1 6 %, Q3 94 %). Tỉ lệ bỏ theo loại: EMPLOYEE_ID 287/289, PROJECT 495/530, DOC_ID 382/530, các loại khác ~50 %, COMPANY 155/530. 245/530 tài liệu chỉ sót ở 7 dòng đầu. Là hành vi của model 8B với prompt dài (~3.2k token), không phải lỗi pipeline → giữ nguyên, báo cáo kèm cột "còn placeholder".
  - Lỗi phụ của `clean_output` (`rcd/honeydata/prompts.py`): khi model mở đầu bằng "Here is …:" rồi `<document>`, câu dẫn bị bỏ nhưng thẻ `<document>` còn lại (bỏ thẻ chạy trước bỏ câu dẫn). Llama-3: 338 / 350 trên 1000 output (run 1 / 2) còn dòng `<document>` đầu; gpt-oss: 0. Ảnh hưởng FC/CC nhỏ (thừa 1 dòng). Không sửa (user 2026-10-23: đầu vào và hậu xử lý giống nhau cho mọi model; đây là lỗi của model).
- Prompt v1 với Qwen3/Mistral: chép lại template hoặc in danh sách giá trị thay vì điền (FC ~0.5) — chỉ ghi nhận, các model này không dùng.

## Kaggle (chi tiết: [llm-hosting.md](llm-hosting.md), skill `kaggle-llm-hosting`)

- Mount Kaggle Models đọc ~16 MB/s; HF + hf_xet ~220 MB/s → luôn tải từ HF. Model gated trên Kaggle không mount nếu account chưa đồng ý license.
- Kaggle **không lưu log/output của session bị hủy** → để run lỗi tự kết thúc; log có cấu trúc + heartbeat trong `probe.log`.
- `python -m venv` hỏng do sitecustomize của image → venv bằng `uv`, env bỏ `PYTHONPATH`. Worker vLLM cần `if __name__ == "__main__"` (spawn). vLLM chọn TRITON_ATTN trên sm_75; KV ~81k token.
- vLLM không chạy gpt-oss MXFP4 trên T4 (cần sm ≥ 8.0) → llama.cpp. Build llama.cpp từ source trên Kaggle ~27 phút (CMake thiếu `CUDA::cuda_driver` → `-DGGML_CUDA_NO_VMM=ON`); release b11796 có sẵn bản `ubuntu-cuda-12.8-x64`.
- llama.cpp gpt-oss-20b trên 1 T4, 8 slot: một bước decode 68–76 ms với 8 request, 57 ms với 2 → thông lượng gần tỉ lệ với số slot.
- Image pin `gcr.io/kaggle-private-byod/python@sha256:37c64f…` = torch 2.10 cu128, Python 3.12, driver 580, transformers 5.0.
- Kaggle tự giải nén file `.tar.gz` trong dataset (thấy các file con trong `datasets files`) → notebook tìm cả file nén lẫn thư mục đã giải nén.
- Không có cách dừng session từ ngoài → mọi notebook có cell `GUARD` (hết ngân sách giờ / 20 phút không tiến triển → kill tiến trình con, kết thúc kernel, giữ output). Thử local 2026-10-22: dừng đúng cả 2 điều kiện, tiến trình con bị kill.

## Khác

- pandas `df.flags` là thuộc tính → `df["flags"]`. File container tạo trong `/work` thuộc root → runner `chown` / xóa qua `docker exec rcd-lab`.
- **Không chạy việc khác trên máy trong lúc campaign đo** (kể cả build image, phân tích, container thử): lần chạy trùng thời gian chuyển trial kèm lý do trước khi chạy lại trong thư mục mới. Muốn làm việc nặng → `touch results/campaign.stop`, đợi campaign dừng.
- `pgrep -f <mẫu>` trong một vòng `bash -c` khớp chính dòng lệnh chứa mẫu → vòng chờ không bao giờ kết thúc; chờ theo PID.

## Phiên 2026-10-26: đối chứng mới và giới hạn

- [ICMP offload](../results/trial/exp4/icmp_offload_20261026/README.md): OVS+IDS
  khôi phục TCP/alert/cut3/3 dưới cùng nominalICMPschedule, control3/3connectfail.
  RTT151.711ms, Δ1.188ms; hostCPU63.92% nên chưa kết luận giảm toàn platform.
- [Directboot](../results/trial/exp2/direct_kernel_20261026/README.md): boot-only
  N5 giảm20.83%; full chưa có cohort paired hợp lệ để chọn. Hồ sơ loại lô ở [vận hành](operation/incidents.md).
- [ConstrainedJSON](../results/trial/exp3/constrained_json_20261026/README.md):
  đãchấmmacro: LlamaCCgiảm, Qwentăngnhỏ nhưng model-fieldsgiảm; khôngchọn.
- [Fieldaudit](../results/trial/exp3/field_validity_audit_20261026/README.md):
  PHONE Llama unique4.6–5.95%, gpt14.85–16.30%, Faker100%; metricmacro không đủ realism.
- Hai lỗi tooling tái hiện/sửa/regression: analyzerconnectfailed/earlyEOF/loss,
  watcher bỏunknownstatus/pullfailed. Full72tests pass trước đóng phiên.

## Phiên tiếp tục: ACK starvation được xác nhận

Blocking cũ giữ ACK cùng request trong lúc clone boot; victim retransmit response
đã tới client. Repro handler với TCPstate thật phát hiện ACK không được forward;
control full ba lượt cùng có4serverpayloadretrans trước cut. Chỉ tách/forward ACK
thật, giữ payload chờ clone → ba treatment không retrans, giữ chức năng mạng.
Đây là cải tiến ngoài paper, không làm coldboot/blockingpause biến mất.
[Trial/PCAP audit](../results/trial/exp2/ack_during_clone_20261026/README.md),
[cohort chọn](../results/official/exp2/ack_during_clone/README.md).

ReactiveICMP học flow động hoạt động, giảm CPUcontroller nhưng lab/hostcost tăng;
không phải SnortCPU chi phối theo scopes đo được. Cần profile perprocesslab để
phân biệt nguồnICMP và kernel/OVS; chưa xác nhận busywait hay thành phần nào.
[Phạm vi và counter](../results/trial/exp4/reactive_icmp_cache_20261026/README.md).
Qwenhybrid đã chấm đủ/chọn riêng; Faker vẫn ngang/hơn, PHONElặp và SSgiảm so
faithful là giới hạn công khai, không kết luận LLM tốt hơn renderer/Faker.

## Profile ICMP — 2026-10-26 sau22:45

Cache+ping làm CPUlab tăng chủ yếu ở processping, không phải OVS: PID~515% trong
lab527%mộtcore. Canthiệp hping3/cùngIP84B giảm lab~15.66%, rate~1968vs2000echo/s,
TCP120reply/redirect101/0retrans cả3lượt. Timing/jitter và IDSCPU khác nên chưa
chọn official; nguồn/giới hạn ở [trial](../results/trial/exp4/icmp_process_profile_20261026/README.md).

## TLS pacing scout — 2026-10-26 sau22:45

BBRnamespace front/a1 với backendCUBIC chuyểnCRIU thànhcông; không táihiện bindfail
trong1lượt, chưa chứngminh nguyênnhân lỗicũ. CUBIC49.734Mbps/delta0%, BBR47.490/
delta−.020729%, cảhaiKSfail và repeatcontrol cũngfail. Dmedianrepeat lớn hơn
primary; chưa đủ quy riêng migration. [Raw/giớihạn](../results/trial/exp1_tls/public_bbr_20261026/README.md).

## Pi4 hardware mapping — 2026-10-27

Nguồnchínhthức cóPi4CortexA72bốncore/4GB,1.5và1.8GHztùybo/firmware;
paperkhôngnêurevision/xung. KhôngsuyCPUquotaInteltừGHz.
[Thông số/nguồn](paper/pi4-hardware-profile.md).

Reference7zip1500/1800đãthửkhácactualworkers4/1, mappingbịbácbỏ dùmedianmean
khớpmốc. 4runquota0.46/0.50đủ120reply/cut101/noRST/retrans nhưng không thể dùng
kếtluậnPiGHzgầnpaperhơn. Raw vàguard ở [trial](../results/trial/exp4/pi4_indirect_calibration_20261026/README.md).

## TLS packet pacing 2026-10-27

GSO1frontendcùngFQxóaburstIPI<=10usởsource/attacker trong3run, nhưngprimaryKS
vẫn96/171fail/controls90/171; giữtrial. TBFoneframe giảmarrivalburstnhưng thêm
queuedelay, TBFđơnΔRTT+46.398ms/KS171/171fail, kết hợp+3.416ms/85fail.
Khôngsuy causeGSOđơnđộc cho mọiKS; CPUTimeorderconfoundghiđầyđủ. [Artefact vàbài học](../results/trial/exp1_tls/single_segment_return_20261027/README.md).

## MQTT và KS sampling — 2026-10-27

NODELAY xác nhận tác động packetization/echo-wait, không giải quyết KS trên3rep;
[raw, cơ chế và giới hạn](../results/trial/exp1_tls/mqtt_nodelay_20261027/README.md).
Audit66lượt hiện có không thấy lỗi D; mẫu tham chiếu/cỡ mẫu/số cửa sổ ảnh hưởng p.
Timestamp đảo thứ tự gộp chiều không ảnh hưởng primary bulk trong cohort này.
[Trả lời năm câu hỏi và bằng chứng](analysis/ks-sampling-audit-20261027.md).


## MQTT scheduling — phiên tiếp2026-10-27

[Thread/singleloopcohort](../results/trial/exp1_tls/mqtt_single_loop_20261027/README.md)
đủ18run: singleloop giảmpublish→socketwrite nhưngKSchưaổnđịnh. Polltrước publish
đẩy networkprocessing lêndeadline; timerslackfeederactual50000ns. Đây làcăn cứ
thử poll-after/low-slack ởcohortmới, chưa chứngminh toàn bộnguyênnhânKS.

## Audit quality và scheduler refinement — 2026-10-27

MQTTpoll-after/timerslack giảm trễ lịch gửi nhưng primaryKS không ổn định;
[full27run/từng D,p](../results/trial/exp1_tls/mqtt_poll_after_slack_20261027/README.md).
Entityregistry v1 tăngPHONEdiversity nhưng surfacekeys bỏ sót collisiondigits;
[full2×1000×3model và paired900ID](../results/trial/exp3/entity_repair_20261027/README.md).
Không chọn official chỉ từ macro hoặc timerlateness đã cải thiện.

CanonicalPHONEregistry đã kiểm đủ6000docs: PHONE2000/2000, EMAIL2245/2245entity,
0normalizedcollision/0inconsistency từngrun. Đây làsửa uniqueness ngoài paper,
chưa kết luận macro khi chưa chấm. [Kỹ thuật và evidence](../results/trial/exp3/entity_normalized_repair_20261027/README.md).

H2native-ns audit đã đủ9run/3rep,354/2052windowverdict đổi khi floor-us cùngrecords,
nhưng cảhai vẫn0/3primaryKS. Độ phân giải ảnh hưởngp, chưa giải quyếtgate;
[raw/D,p/diễn giải](../results/trial/exp1_tls/timestamp_ns_20261027/README.md).

## Chốt phiên — 2026-10-27

Exp4loadcurve30/30functional,liveSnortDAQknown/dropped0; deadline đạt rate sát hơn
hping nhưng CPU không giảm đồng đều. [Kết quả đầy đủ](../results/trial/exp4/loadcurve_deadline_20261027/README.md).
MQTTordinalaudit0/45eligible do TCPsplit/coalesce, chưa có attributionjitter;
[witness và giới hạn](../results/trial/exp1_tls/mqtt_interval_decomposition_20261027/README.md).
CanonicalPHONE đã chấm/import/paired đủ; uniqueness tăng, macro chỉ tăng rất nhỏ
soentityv1, [source](../results/trial/exp3/entity_normalized_repair_20261027/README.md).
Ba module an toàn mới chỉ là [đề xuất/kế hoạch](analysis/pipeline-safety-references-20261027.md).

## MQTT byte-offset sau ordinal failure — 2026-10-27

[Audit45lượt](../results/trial/exp1_tls/mqtt_byte_offsets_20261027/README.md) ghép TCP
byte ranges kể controlwrites, giữ split/coalesce và gate coverage:45/45 đủ20s.
Có khác biệt KS ngay ở publish-call và repeat-controls; chưa thể quy mọi lỗi cho
migration/path. PUBLISH-completion diagnostic khác raw IPI, không đổi official.

## Fresh KS / Nginx request lifetime — 2026-10-27 tối

[Bằng chứng40872test](analysis/ks-fresh-confirmation-20261027.md): D khớp ECDF,
exact/asymp0verdictflip,30fallback được ghi thật. Nearestpre/post đạt6/6 nhưng
indexed/fixedpre-allpost0/6; hai control cũng0/6. Sampling và số cửa sổ ảnh hưởng
kết luận; chưa đủ biết cách tác giả tính. ACF thực lag1 âm, không dùng mô phỏng
AR1dương làm nguyên nhân mặc định.

Hiệu chuẩnTCPpayload khớp51.30Mbit/s nhưng chạm giới hạnrequest củaNginx1.18:
[4control kiểmdirective](../results/trial/exp1_tls/h2_request_cap_20261027/README.md)
hỗ trợrequestcap góp đóngphiên sớm. Chưa fullhandover vớicapcao, strictRSTgates giữ.

## KS và pipeline guards — 2026-10-30

- KS primary thất bại do ba lớp: đa kiểm định (P(đạt)=0.9045^K, khớp MQTT 4/6, SSH/H2 0/6),
  nền không dừng tăng theo khoảng cách (Attacker 7.2%→24%, khác run 30%; frontend ≈9–12%), và KS
  trên IPI đã pace đo jitter µs (D~Δtỉ lệ ở mode ρ=.81, ~tốc độ ρ=.09). Redirect thấy ở frontend,
  bị che ở Attacker. [Phân tích](analysis/ks-root-cause-20261030.md).
- Clone manager gốc: request đồng thời → nhiều QEMU cùng tên/orphan; lỗi sau spawn để lại QEMU.
  Sink ISO gốc ghi mọi tên theo basename, không kiểm PII/placeholder. Guest clone tới được API
  manager và SSH victim qua mgmt0. Đã tái hiện ở harness, chưa trên VM thật.
  [P1](../results/trial/pipeline/p1_clone_admission_20261030/README.md),
  [P2](../results/trial/pipeline/p2_artifact_gate_20261030/README.md),
  [P3](../results/trial/pipeline/p3_mgmt_isolation_20261030/README.md).
- Exp3: classifier ký tự tách bản gốc khỏi mọi generator (AUC≈1) qua định dạng giá trị. Hybrid
  official có 39–41% giá trị khuôn mẫu (gốc 1.6%); canonical 13–19%. FC/CC/SS không thấy điều này.
  [Trial](../results/trial/exp3/detectability_20261030/README.md).
- KVM: clone manager gốc kẹt sau một boot lỗi (port OVS mồ côi làm request kế tiếp 500); QEMU chết vẫn
  chờ 180 s. Không gate thì PII gốc vào `/srv/corp` guest; clone đọc được API manager và SSH victim qua
  mgmt0. Guard P1–P3 giữ chức năng Exp2 3/3, overhead ~+0.02 s. Exp2 không LLM: clone mang file thật
  (hd_leak=1.0). [Pilot](../results/trial/pipeline/kvm_pilot_20261030/README.md),
  [hồi quy](../results/trial/pipeline/exp2_guarded_20261030/README.md).
- P4 restore: readiness ~0.25 s so với ~4 s coldboot, nhưng đồng hồ guest lùi bằng tuổi snapshot; state
  lấy sau `stop` khiến clone kẹt paused. [Trial](../results/trial/pipeline/p4_restore_20261030/README.md).
- P5: sinh giá trị theo chữ ký định dạng đưa khuôn mẫu 13–19% → ~1%, FC/SS/CC-subset tăng nhẹ, nhưng
  ~50% giá trị trường do chương trình sinh. [Trial](../results/trial/exp3/format_repair_20261030/README.md).
- Tiêu chí KS song song trên H2: KS-placebo 4/6 (Attacker) / 5/6 (frontend), KS-local 6/6 / 5/6, primary
  0/6. Monitor cùng flow phát hiện jitter thêm 5 µs nhưng không cờ redirect thật ở Attacker (0/6).
- P4 + honeydata: snapshot đã wipe + hot-plug ISO approve + attest cho clone C/I sẵn sàng 0.7–1.35 s so với
  4.5 s coldboot. P5 trên GPU đủ 2×1000: CC primary +0.002, FC +0.004, SS +0.008 so canonical.

## Pipeline đợt 2 — 2026-10-30 (chi tiết: README từng trial)

- Direct kernel boot +~27 MiB RSS QEMU/clone = bản sao kernel trong QEMU (13.5 MiB anon) + initrd mmap (13.9 MiB, page cache chung); RAM guest như BIOS; `quiet` không đổi RSS → [rss_diag](../results/trial/pipeline/rss_diag_20261030/README.md).
- Manager gốc + client retry (timeout) → retry lấy lại tên clone đang boot, xóa overlay dưới QEMU đang chạy, 500; flow ở lại victim. op_id + admission full: retry gắn vào boot đang chạy, 1 QEMU → [p1_opid](../results/trial/pipeline/p1_opid_exp2_20261030/README.md).
- Clone restore từ cùng snapshot tái phát cùng chuỗi CRNG (16 byte urandom đầu: 3 giá trị/9 clone) tới lần reseed; seed + `RNDRESEEDCRNG` khi resume sửa được (9/9 khác). `boot_id` vẫn chung → [p4_identity](../results/trial/pipeline/p4_identity_20261030/README.md).
- Controller dịch TSval (`dts`) nên không lộ uptime clone, nhưng TS clock đứng yên trong lúc chờ clone: TSval hụt so với thời gian thực đúng bằng khoảng dừng (blocking −3.3…−4.6 s; async+restore −0.05…−0.11 s). Sửa `ts_wallclock` (cộng thời gian từ gói victim cuối tới lúc nhận SYN/ACK của clone): −2.8…−5.3 ms (blocking), −1.0…+1.2 ms (async+restore); dùng `now` thay thời điểm SYN/ACK thì tính trùng khi có bắt tay lúc alert (+85…+108 ms).
- Exp2 async + LLM live: LLM (Gemini ~2.5 s) chiếm ~70% readiness restore; coldboot + LLM không kịp trong 25 gói còn lại sau alert (teardown giết clone đang boot). Pool honeydata sinh trước → readiness 1.5–1.9 s, cut 112–114 → [p4_honeydata](../results/trial/pipeline/p4_honeydata_exp2_20261030/README.md).
- P6b online: ngưỡng placebo hiệu chỉnh ở cohort khác → false alarm 2/3 phiên mới; redirect thật và netem 50 µs phía backend không tách khỏi nhiễu ở frontend (FQ pacing hấp thụ); jitter cộng tại điểm đo 3/3; rollback CRIU 0.15–0.18 s an toàn → [p6b_online](../results/trial/exp1_tls/p6b_online_20261030/README.md).

## Exp2 baseline code KVM tác giả — 2026-11-16 (smoke không khóa CPU, 2 run, chỉ chức năng)

Raw: `results/trial/exp2/smoke_unlocked_20261116`, `smoke_unlocked_diag_20261116` (có pcap tap `vm1d`, `vm2d`). Hai run giống nhau.

- Alert@100, clone cold boot sẵn sàng 3,20–3,21 s, `handover_start` có, **không** `handover_done`; request 100 không bao giờ
  được trả lời (client timeout 60 s, mất 26/125; Victim phục vụ 1..100, clone 0; 8 server retrans, 8 client retrans, 0 RST).
- Nguyên nhân 1 (thiếu đường ARP cho honey): clone nhận SYN của controller (+3,222 s sau alert), phát ARP broadcast hỏi 10.0.0.3
  ở +3,222/4,237/5,261 s; code tác giả gửi mọi frame đích lạ ra `out_port = 1` (Victim) nên không ai trả lời → clone không phát
  SYN/ACK. ARP reply có `dst_mac` thuộc `backend_mac` thì code tác giả đã gửi cả port 1 và 2; chỉ thiếu chiều request honey → client.
  Topo tác giả (`topo.py`) không cho biết honey resolve MAC client bằng cách nào.
- Nguyên nhân 2 (hành vi phương pháp, do event loop Ryu bị chặn khi chờ clone): reply của Victim cho request 100 và 4 lần
  retransmit xếp hàng trong lúc chờ; sau `tcp_migrate_start` flow đã nằm trong `tcp_connections_migrated`, nên nhánh
  "migration reverse" viết lại 5 gói này thành `seq = seq của client`, không option → Attacker nhận gói sai, trả dup-ACK,
  Victim retransmit tiếp (+5,9/11,8/23,3/47,1 s), lặp tới timeout. Dự đoán, chưa kiểm: vẫn xảy ra khi ARP được giải quyết, vì hàng đợi
  được xử lý trước SYN/ACK của honey.
- Sau adapter ARP (request ARP của honey port 2 → port 3; `results/trial/exp2/smoke_arp_20261116`, 1 run/arm, chức năng):
  baseline có `handover_done` sau `handover_start` 0,17 s; request 100 được trả lời (pause 4432 ms, gồm clone 4,23 s) dù 5 gói
  reply Victim xếp hàng vẫn bị viết sai (dự đoán ở trên đúng: Attacker nhận 5 gói seq sai + trả 5 dup-ACK). Từ request 101
  kẹt tới timeout: mất 25/125, clone ghi `sent=101` 6 lần (mỗi lần client retransmit được chuyển thành dữ liệu mới), 9+9 retrans,
  gói sau cut không còn TCP option (`header_unchanged` false).
  Nguyên nhân: nhánh "migration reverse" của tác giả hoán đổi `src_seq/src_ack` **chỉ khi honey gửi ACK thuần** trước gói dữ liệu.
  Reply cho request 100 (replay) có ACK thuần đi trước → đúng; từ 101 clone gộp ACK vào PSH/ACK → không hoán đổi → reply tới
  Attacker mang `seq = seq client`. Code tác giả giả định server luôn phát ACK riêng rồi mới phát dữ liệu.
- Sau adapter ACK thuần (user chọn 2026-11-16; `results/trial/exp2/smoke_ackadapter_20261116`, 1 run chức năng): baseline 125/125,
  0 RST phía Attacker, pause 4443 ms, RTT sau cut +2,5 ms so với trước. Hành vi còn lại là của phương pháp tác giả: request 100 được
  Victim và clone cùng xử lý (replay gói dữ liệu cuối), 4 server + 4 client retrans trong lúc chờ, gói sau cut không còn TCP option
  (header 52 → 40 byte, frame 98 → 86) nên `size_unchanged`/`header_unchanged` fail. Adapter chèn ACK thuần ở cả hai chiều
  (event `pure_ack_inserted_first` cho honey và client).
- Cùng cohort: `blocking_full` alert@100, cut@101, 125/125, đúng-một-lần, 0 RST, 0 server retrans, 4 client retrans (request 101 bị giữ
  khi chờ clone), header không đổi, bước TSval −0,67 ms, pause 4136 ms; `rebuild_control` và `baseline_control` 125/125, pause ~2 ms.
- Vận hành: smoke không khóa tạo `rcd-controller/ids/lab` với `CgroupParent` rỗng → `exp1_kaggle_budget.py apply` và
  `exp1_scheduler_partition.py apply` dừng ở `verify_cpu_lock` ("CPU lock not active") dù `lock_cpus.sh` đã chạy. Sửa: tạo lại
  container bằng Compose có `compose.locked.yaml` (không start); `scripts/exp2_host_setup.sh` làm việc này. `exp1_cpu_frequency.py apply`
  lần hai báo `FileExistsError` khi snapshot `/run` đã có = trần đã áp ở boot này, không phải lỗi.


## Exp2 preflight khóa đủ — 2026-11-16 (`results/trial/exp2/preflight_20261116`, 4 arm × 1, chỉ kiểm harness)

Host khóa đủ (root partition 2–7, 3,6 GHz). 4/4 run hoàn tất, guard không báo, log controller rỗng, alert đúng request 100, 125/125.

| Arm | pause (ms) | RTT median (ms) | alert→cut (s) | KPI#2 (s) | server/client retrans | Tiêu chí fail |
|---|---|---|---|---|---|---|
| `baseline_control` | 0,92 | 157,21 | – | – | 0/0 | – |
| `baseline` | 4439 | 157,07 | 4,44 | 4,24 | 4/4 | `size_unchanged`, `header_unchanged`, `no_server_retrans`, `no_client_retrans`, `exactly_once` (1 request lặp) |
| `rebuild_control` | 1,56 | 155,85 | – | – | 0/0 | – |
| `blocking_full` | 4120 | 152,58 | 4,27 | 4,21 | 0/4 | `no_client_retrans` |

- Hai arm chuyển hướng: cắt ở request 101, Victim không phục vụ request nào sau alert, không RST, IP/MAC giữ nguyên.
- RTT sau cut lệch +4,5–4,7 ms ở cả hai arm chuyển hướng; `blocking_full` bước TSval −3,91 ms. N=1: chưa kết luận.
- Nhiệt: `blocking_full` chạm 88 °C trong 5 mẫu liên tiếp (các run khác ≤ 73 °C), dưới ngưỡng dừng 98 °C; package throttle +4
  (`baseline` +3, control 0), core throttle 0. Chưa rõ nguyên nhân; theo dõi ở trial `method_search_20261116`.

## Exp2 trial tìm bản full — 2026-11-16 (`results/trial/exp2/method_search_20261116`, khóa đủ, 12 arm × 3, trial)

36/36 run hoàn tất, guard không báo, log controller rỗng, alert ở request 100, 125/125 reply, 0 RST, 0 request thiếu ở mọi run.
Trung bình 3 run (SD pause trong ngoặc):

| Arm | Cut ở request | Victim phục vụ sau alert | pause (ms) | retrans server/client | boot clone (s) | Tiêu chí fail |
|---|---|---|---|---|---|---|
| `baseline_control` / `rebuild_control` | – | 25 | 3,1 (1,2) / 1,6 (1,1) | 0/0 | – | (không chuyển hướng) |
| `baseline` | 100 (lặp 1) | 0 | 4443 (40) | 4/4 | 4,18 | size, header, retrans server, retrans client, exactly-once |
| `blocking_full` | 101 | 0 | 4103 (2,8) | 0/4 | 4,17 | retrans client |
| `direct_boot` | 101 | 0 | 3075 (20) | 0/4 | 3,14 | retrans client |
| `prepare_70` | 101 | 0 | 4,5 (2,2) | 0/0 | 4,15 | không |
| `prepare_80` | 101 | 0 | 1035 (37) | 0/2 | 4,16 | retrans client |
| `hybrid_k5` | 106 | 5 | 3370 (16) | 0/4 | 4,19 | cut@101, Victim phơi nhiễm, retrans client |
| `hybrid_k10` | 111 | 10 | 2585 (8) | 0/3 | 4,18 | như trên |
| `hybrid_k15` | 116 | 15 | 1784 (12) | 0/3 | 4,15 | như trên |
| `hybrid_k20` | 121 | 20 | 1041 (10) | 0/2 | 4,16 | như trên; tiêu chí header/MAC/TTL/size không đo được (xem dưới) |
| `async` | không chuyển hướng | 25 | 2,7 (1,7) | 0/0 | 4,18 | redirected, cut@101, Victim phơi nhiễm |

- `async` thuần: 25 request còn lại xong trong ~3,9 s, clone sẵn sàng sau 4,2 s → flow kết thúc trước khi có clone, Victim phục vụ
  toàn bộ. Với workload của bài, async thuần không bảo vệ Victim.
- `hybrid_k*`: mỗi request cho Victim phục vụ thêm đổi lấy ~155 ms pause (K=5→20: 3370→1041 ms). Không cấu hình nào vừa hết pause vừa
  không phơi nhiễm.
- `prepare_70`: clone boot từ gói 70, sẵn sàng trước alert MIGRATE 0,37 s (lead 4,61 s so với boot 4,15 s) → cut ở 101, pause ngang
  control, 0 retrans, 13/13 tiêu chí pass 3/3. `prepare_80`: lead 3,07 s < boot → còn chờ ~1 s, 2 client retrans. Ngưỡng PREPARE phụ thuộc
  boot time / nhịp request (4,2 s / 0,155 s ≈ 27 request); mới thử 70 và 80.
- Ở `prepare_70` không có event `clone_wait_ack_forwarded` (không có pha chờ) → ACK splitting không hoạt động ở chế độ này; nó chỉ có tác
  dụng khi request bị giữ chờ clone (`blocking_full`: 5 event, server retrans 0 so với baseline 4).
- `direct_boot`: boot 4,17 → 3,14 s, pause giảm tương ứng; RSS đỉnh QEMU 362 so với 334 MiB.
- `blocking_full` so với `baseline`: hết server retrans, hết request lặp, frame/header giữ nguyên; pause vẫn ≈ boot clone.
- RTT median lệch control −1,1…+1,6 ms giữa các arm, SD trong arm 0,7–1,5 ms: chưa thấy khác biệt ở N=3.

**Thiếu đuôi pcap (lỗi harness, đã sửa sau cohort này).** `a1.pcap` ở mọi run mất 0,16–1,13 s cuối flow: `lab/exp2.py` dừng tcpdump
ngay khi client xong, libpcap chưa giao block cuối. Hệ quả ở cohort này và preflight: RST/retrans/header/size chỉ quan sát tới
~request 119–124, không thấy pha đóng kết nối; `hybrid_k20` không còn gói server nào sau cut nên 4 tiêu chí header để trống.
Không ảnh hưởng số liệu mức ứng dụng (reply, pause, RTT, ledger Victim/clone). Sửa: chờ 2 s trước khi dừng tcpdump.

**Nhiệt.** Một số run chạm 80–91 °C trong vài giây (kể cả `baseline_control` không có clone: 88 °C), trùng lúc CPU housekeeping (0–1, 8–15)
tải cao (tới 79 %); ngưỡng dừng 98 °C không chạm. Pause/RTT của các run đó không lệch khỏi run cùng arm. Nguồn tải nền chưa xác định
(một phần là lệnh của agent lúc trial chạy).

## Exp2 trial ablation hai chế độ — 2026-11-16 (`results/trial/exp2/ablation_search_20261116`, khóa đủ, 13 arm × 3, pcap đủ đuôi, trial)

39/39 run hoàn tất, guard không báo, log controller rỗng; mọi run 125/125, 0 RST (kể cả pha đóng kết nối), 0 request thiếu, Victim không
phục vụ request nào sau alert ở mọi arm chuyển hướng. Giá trị giống nhau ở cả 3 run trừ khi ghi khoảng.

| Arm | pause (ms) | retrans server/client | request lặp | frame/header sau cut | bước TSval (ms) |
|---|---|---|---|---|---|
| `baseline` | 4401–4435 | 4/4 | 1 | đổi | không có option |
| `blocking_full` | 4093–4109 | 0/4 | 0 | giữ | −3,7…+2,3 |
| `without_ack` | 4086–4103 | **4**/4 | 0 | giữ | −0,7…+0,7 |
| `without_clock` | 4089–4111 | 0/4 | 0 | giữ | **−4242…−4263** |
| `without_transport` | 4090 | 0/4 | 0 | **đổi** | không có option |
| `without_handover` | **5798–5829** | **1**/5 | **1** | giữ | −4,7…−2,5 |
| `prepare_70` | 2,6–3,4 | 0/0 | 0 | giữ | −1,3…+1,8 |
| `prepare_70_without_ack` | 3,0–4,2 | 0/0 | 0 | giữ | −0,4…+1,3 |
| `prepare_70_without_clock` | 3,3–4,5 | 0/0 | 0 | giữ | −3,4…−2,5 |
| `prepare_70_without_transport` | 2,6–3,5 | 0/0 | 0 | **đổi** | không có option |
| `prepare_70_without_handover` | 1,6–5,3 | **1**/0 | **1** | giữ | −2,1…−1,6 |
| control (2 arm) | 0,7–1,4 | 0/0 | 0 | – | – |

- Chế độ chờ clone (rule Listing 1): cả 4 module đều có tác dụng đo được, mỗi module một chỉ số riêng — A: server retrans 4→0;
  Clock: bước TSval −4,25 s→≈0; T: frame/header giữ nguyên; H: hết request lặp, pause 5,8→4,1 s.
- Chế độ clone sẵn (`prepare_70`): T và H còn tác dụng; A không có tác dụng (không có pha chờ); Clock chưa thấy khác biệt ở N=3
  (−3 ms so với ±2 ms) vì không có khoảng lặng để TSval lệch.
- `prepare_70` lặp lại kết quả cohort trước: pause ngang control, 13/13 tiêu chí 3/3. `blocking_full` còn 4 client retrans (request 101
  bị giữ) ở cả hai cohort.
- RTT median: arm rebuild 155,4–156,6 ms, `rebuild_control` 155,6–156,3 ms; `baseline` 156,5–158,0, `baseline_control` 157,7–157,9 ms.
  RTT sau cut của `baseline` lệch +3,7…+6,1 ms so với trước cut; arm rebuild −0,9…+2,4 ms.
- Nhiệt: tối đa 83 °C (1 run `baseline`), còn lại ≤ 78 °C.

## Exp2 khối kiểm ma trận official + tải nền — 2026-11-16 (`results/trial/exp2/official_preflight_20261116`, 14 arm × 1, trial)

- 14/14 run hoàn tất bằng runner có stage official (kiểm thêm Kaggle budget), guard không báo, log controller rỗng. Tiêu chí fail của
  từng arm trùng trial ablation (bảng mục trên); `direct_boot` boot 3,17 s, pause 3114 ms.
- **Tải nền làm lệch RTT.** 5 run cuối trùng lúc job của project khác (`python -m pytest` ~800 % CPU, `audit_run.py`) chạy trên CPU
  housekeeping 8–15: 4 run housekeeping trung bình 98–100 %, run còn lại (`without_transport`) 10,7 % nhưng 40 mẫu ≥ 80 °C (nguồn nhiệt chưa rõ); nhiệt 93–96 °C (ngưỡng dừng 98 °C),
  package throttle 95–588. RTT median 5 run đó 152,0–152,7 ms; 9 run máy rảnh 154,0–156,2 ms (lệch ≈ −3 ms). Cùng hiện tượng ở các
  run nóng trước đó (`preflight_20261116` `blocking_full` 152,6 ms; `method_search` `hybrid_k10/r1` 153,3 ms). Tiêu chí chức năng,
  pause, retrans, ledger không đổi.
- Hệ quả: guard nhiệt 98 °C không bắt được tình huống này; campaign official cần máy rảnh hoặc guard tải housekeeping khai báo trước.
- Gộp 96 run khóa đủ của 5 cohort trial Exp2 ngày 2026-11-16, theo CPU housekeeping trung bình trong run (CPU 0–1, 8–15):

  | Housekeeping trung bình | Số run | RTT median trung bình (ms) | Khoảng (ms) |
  |---|---|---|---|
  | ≤ 5 % | 55 | 156,31 | 155,06–158,01 |
  | 5–8 % | 18 | 155,31 | 154,58–157,07 |
  | 8–10 % | 10 | 154,76 | 152,58–156,82 |
  | 10–12 % | 6 | 154,05 | 152,51–155,23 |
  | 12–30 % | 3 | 153,34 | 152,61–154,09 |
  | > 30 % | 4 | 152,22 | 152,00–152,72 |

  Tương quan tải–RTT (run < 30 %) −0,75: tải càng cao RTT median càng thấp, kể cả ở mức tải nhỏ. Cơ chế chưa kiểm.
  Máy rảnh thật (`ablation_search_20261116`, 39 run): 1,4–6,1 %, trung vị 1,7 %. `method_search_20261116` (có lệnh agent + ứng dụng
  user): trung vị 7,6 %, 7/36 run > 10 %.
- Guard official khai báo trước ([quyết định](decisions.md) mục 11): trung bình housekeeping của run ≤ 10 %.
