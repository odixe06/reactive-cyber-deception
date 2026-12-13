# Danh mục trial

[Cấu trúc lượt chạy](../README.md) và [registry](../classification.json) dùng
chung cho trial và official. Lượt loại vận hành có receipt tại
`<experiment>/runtime_exclusions/<campaign>/` nếu runner hỗ trợ. Exp2 round4
giữ khối 19 dở tại root gốc, xem [audit gián đoạn](../../docs/operation/receipts/exp2/exp2-round4-interrupted-20261122-audit.json).

- [Exp4 pilot quota 0,13 thử tải cao](exp4/baseline_quota13_load_pilot_20261122/rounds.csv),
  2026-11-22. Normal đủ 120 reply và chuyển tuyến. 1.000 ICMP request/s làm
  TCP không thiết lập được kết nối. Dừng lưới cao, giữ 2 lượt đo và lượt 2.000
  request/s dở. [Pilot lưới thấp](exp4/baseline_quota13_low_load_pilot_20261122/manifest.json).
- [Exp4 pilot 25 và 50 request/s](exp4/baseline_quota13_low_load_pilot_20261122/rounds.csv).
  Quota 0,13. Mức 25 dùng 68,71% quota và đủ 120 reply. Mức 50 dùng 98,83% quota,
  21/120 reply và 1 RST. Một attempt 25 bị loại do [housekeeping 10,45%](exp4/runtime_exclusions/baseline_quota13_low_load_pilot_20261122/one_sat_r1_attempt01/housekeeping_load.json).
  Giữ lượt 75 dở. [Pilot lưới 40–48](exp4/baseline_quota13_knee_pilot_20261122/manifest.json).
- [Exp4 pilot 40–48 request/s, thermal abort](exp4/baseline_quota13_knee_pilot_20261122/one_sat_r1/environment_invalid.json).
  Normal qua guard, 40 request/s bị dừng ở 100°C. Tải housekeeping khoảng
  21% trước khi dừng. Giữ dữ liệu và profile làm trial.
- [Exp4 pilot thử lại, chọn 40 request/s](exp4/baseline_quota13_knee_retry_20261122/selection.json).
  N1 mỗi điều kiện. Saturated dùng 97,42% quota, RTT trung bình 472,81 ms,
  120/120 reply và kích hoạt đúng mốc 100. [Số đo](exp4/baseline_quota13_knee_retry_20261122/rounds.csv).

- [Exp2 kernel 44, khối 20 attempt 1](exp2/runtime_exclusions/full_ablation_resume28_kernel44_3600_20261122/block20_attempt01/exclusion.json).
  Loại 5 lượt do housekeeping đạt 14,10% ở `baseline_control/r20`.
  Attempt 2 nằm trong [báo cáo official](../official/exp2/full_ablation_combined280_20261122/REPORT.md).

> 2026-11-14: raw untracked `exp1/`, `exp1_spe/` đã xóa local sau backup Release private `backup-2026-11-14-trial`
> (mỗi thư mục con = `<exp>__<tên>.tar.zst.NNN`, ghép `cat … | zstd -d | tar -x`; `manifests.tar.gz` = SHA256 từng file,
> `SHA256SUMS` = part). File git-tracked (README/report/log nhỏ) vẫn tại chỗ.

> 2026-11-14: raw local `exp1_tls/` đã xóa (đĩa đầy, user chốt). Bản đầy đủ, khớp SHA256 6.699 file, trong Release
> `backup-2026-10-30-v2` ([RESTORE](../../docs/operation/backup-20261030-v2/RESTORE.md)); link `exp1_tls/` dưới đây trỏ tới bản đó.

- Full/ablation preflight56 (`exp1_spe/full_preflight_kernel43_3600_20261114/`): 2026-11-14, trial, N1 mọi nhánh×workload×arm;
  56/56 không harness anomaly, 28/28 redirect functional sau `analysis_revision_20261114`. [Tóm tắt audit](../../docs/findings.md#preflight-fullablation-relay-lỗi-sau-tap-end-là-teardown--2026-11-14).
  `exp1_spe/full_smoke_20261114/`: smoke tích hợp, không phải bằng chứng.

- [A source-IP preflight4](exp1_spe/a_isolation_preflight_kernel43_3600_20261113/AUDITED_REPORT.md):2026-11-13,4freshtrial/A-noA×redirect-control/N1/SSH-in-TLS/bốnrole; audit1497checks/276artifactSHA/150sourceSHA/2048attempts=terminalPASS. Endpoint/state đúng nhưng globalrelaygate/performanceFAIL, candidate0/1A; khôngofficial/import/retry. [Protocol](../../experiments/exp1_spe/a_isolation_protocol.json).

- [MQTT witness pilot8](exp1_spe/mqtt_witness_pilot_kernel43_3600_20261113/AUDITED_REPORT.md):2026-11-13,8freshtrial/B1-F/N2×redirect-control; audit1486checksPASS/69600attempts=received/candidate4/4. Không import/official/TLS/honey-response hoặc deliverygain riêng F. [Protocol](../../experiments/exp1_spe/mqtt_witness_protocol.json).

- [MQTT witness preflight2](exp1_spe/mqtt_witness_preflight_kernel43_3600_20261113/AUDITED_REPORT.md):2026-11-13,2freshtrial/F×redirect-control/N1; audit602checksPASS/17400attempts=received/candidate1/1, không import/official/TLS/honey-response claim. [Protocol](../../experiments/exp1_spe/mqtt_witness_protocol.json).

- [SSH content pilot12](exp1_spe/ssh_content_pilot_kernel43_3600_20261113/AUDITED_REPORT.md):2026-11-13,12freshtrial/N2/B1-F-F+D×redirect/control; audit1802checksPASS/3067attempts=terminal/functional6/6, Dcandidate0/2 vìabsoluteRTT. Giữfailure,khôngofficial/import/retry. [Protocol](../../experiments/exp1_spe/ssh_content_protocol.json).

- [SSH content preflight](exp1_spe/ssh_content_preflight_kernel43_3600_20261113/AUDITED_REPORT.md):2026-11-13,2freshtrial/F+D+owncontrol,N1; audit546checksPASS/510attempts=terminal/functionalPASS, primaryRTT+64.080ms/Th−2.644938%FAIL. KhôngimportB1/120hoặcpilot12;giữfailure. [Protocol](../../experiments/exp1_spe/ssh_content_protocol.json).

- [D-H2 app suite](exp1_spe/d_h2_kernel43_3600_20261113/AUDITED_REPORT.md):2026-11-13,12freshtrialplanned/N2cell,B1/F/F+D+owncontrols,cùngclientđọc/hash/attemptledger;audit1559checksPASS/Dgate2/2/ledger15752đủ,khôngB1/120/official. [Protocol](../../experiments/exp1_spe/pilot_d_h2_protocol.json).

- [Pilot F+O hiện hành](exp1_spe/f_pilot_kernel43_3600_20261113/AUDITED_REPORT.md):2026-11-13,24freshtrialplanned/N2cell,kèmB1/owncontrols,cùngkernel43/cap3,6GHz;audit1832checksPASS/Fscreening6/6,B1H2vẫnhụt≈51%,khôngofficial hoặc promote trialcũ. [Protocol](../../experiments/exp1_spe/pilot_f_protocol.json).

- [B1 continuation18 cũ](../official/exp1_spe/baseline_b1_resume18_kernel43_3600_20261112/README.md):user2026-11-13 chọn thay bảo thủ toàn18 vì final policy rejection;raw giữ tại chỗ,ngoàiN;không chứng minh cả18 đo dưới policy sai. [Disposition](../official/exp1_spe/baseline_b1_replace18_kernel43_3600_20261113/rerun_disposition.json).

- [B1block18quarantine](exp1_spe/runtime_exclusions/baseline_b1_kernel43_3600_20261112/block18/exclusion.json):2H2raw giữnguyên,CPU2–7max3,6→4,5GHzsauworkload,taskGPUchồngrun;51fileSHA,ngoàiN,khônglọcTh/KS/methodoutcomes.

- [B1 H2 diagnosis](exp1_spe/baseline_diagnosis_20261112/README.md): sửa lỗi analyzerretrans bằngreplay/testRED→GREEN;2runH2auditPASS/MSS524kéo dài/Th−49,453%/kernelretrans/queuedrop,giữmethod/workload/profile;KS khônggate. [Report](exp1_spe/baseline_diagnosis_20261112/REPORT.md).

- [B1 baseline smoke](exp1_spe/baseline_smoke_kernel43_3600_20261112/REPORT.md): fresh1pair/giao thứcSSH/H2/MQTT,6/6rawauditPASS/profilekernel43/cap3,6GHz;CRIU/session3/3,RST0;H2chỉtrượtTh;retransđínhchính0/0,oldhighwaterđếmnhầmout-of-order;KS empiricalp=N/A,N1/descriptive;không official.

- [Block17 shutdown quarantine](exp1/runtime_exclusions/ablation_tstar_h_l_resume252_20261112/block17_attempt01/exclusion.json):3raw(2finalized+1interrupted), userpause/tắtmáy;nguyênblockngoàiN,37keySHAkhớp,khônglọcmethodoutcomes.

- [Block15 quarantine](exp1/runtime_exclusions/ablation_tstar_h_l_resume378_20261111/block15_attempt01/exclusion.json):42 raw(41finalized+1exit0/afterpolicyfailed), CPU2–7max3,6→4,5GHz; nguyên block ngoài N,585 keySHA khớp, không lọc theo outcome.

- [Block12 quarantine](exp1/runtime_exclusions/ablation_tstar_h_l_resume462_20261111/block12_attempt01/exclusion.json):18 lượt dở, chồng job nặng16:16; admission chờ nguội900s hết hạn, nguyên block ngoài N, raw giữ.

- [Frequency passive watch1h](exp1/frequency_writer_20261111/watch1h/README.md): kết thúc khi user dừng tracer sau1844,50s; policy khớp,0write mới, nguyên nhân chưa xác định.

- [Frequency writer probe3](exp1/frequency_writer_20261111/probe3/README.md): 3/3 runtime audit PASS; không write trong workload, nguyên nhân chưa xác định; không nhập N official.

- [Ablationblock10quarantine](exp1/runtime_exclusions/ablation_tstar_h_l_resume_20261111/block10_attempt01/exclusion.json):24lượtgiữraw,CPU0–7configuredmax3697000kHzafterworkload;operationaldriftlần2,khônglọcmethodfailure.

- [Ablationblock5quarantine](exp1/runtime_exclusions/ablation_tstar_h_l_kernel43_3600_20261110/block05_attempt01/exclusion.json):18lượtgiữraw,CPU2–7trầnđổi3,6→4,5GHz ởlượt186;toànblockngoàiN,khôngphảiloạimethodfailure.

- [Full runtime validation14](exp1/full_runtime_validation_kernel43_3600_20261110/README.md): đủ6case+echo trướcfull280,rawauditchặn trướcofficial.

- [Pilot tổ hợp full kernel43/3,6GHz](exp1/full_combination_pilot_kernel43_3600_20261110/README.md): 23/23auditPASS, kiểm noH/noL+Clock trước full fresh; không nhập N official.

- [Validation14 kernel43/3,6GHz](exp1/baseline_runtime_validation_kernel43_3600_20261110/README.md): sauauditfresh24PASS,trướcofficial280;methodfailuresgiữoutcome.

- [Kernel43/3,6GHz/p99±3%](exp1/isolation_kernel43_3600_p99_3pct_20261110/README.md): 24/24auditPASS,6/6CIđạt cả±1%;mean/request/s±1%,p99±3%đãkhóa;khôngimport/reclassifyrawcũ.

- [Kernel43/cap3400](exp1/isolation_kernel43_cap3400_20261107/README.md): 24/24đủ,4/6CIđạt;one/twop99vượt±1%,blockingruntimePASS. Dừng,khôngretry/auto-nextcap. [Trạng thái](../../docs/operation/handover.md).

- [Kernel43 isolation24](exp1/isolation_kernel43_20261107/README.md): 24/24đủ,one-p99CIupper+1,260%>1%;dừng,validation14/official0. [Trạngthái](../../docs/operation/handover.md).

Exp1WARNINGruntimevalidation: [baseline_warning_validation_20261106](exp1/baseline_warning_validation_20261106/README.md),
14run/đủ6ca+probe,authorbaseline, trialtrướcchọnruntimeofficial.

Exp1loggerdiagnosis: [baseline_logging_diagnosis_20261106](exp1/baseline_logging_diagnosis_20261106/README.md),
4runINFO/WARNING/WARNING/INFO, fixedhardware/load/sourceauthor, trialonly.

Exp1 timeoutdiagnosis mới: [baseline_timeout_diagnosis_20261105](exp1/baseline_timeout_diagnosis_20261105/README.md),
3runfixedprofile đểkiểmconfig/one-vs-two control trướcchạylạiofficial.

**Mốc 2026-11-05:** toàn bộ raw cũ đều là trial/tham khảo, gồm cả raw giữ vật lý
ở `results/official/`. [Registry](../classification.json) là trạng thái hiện hành;
không dùng tên thư mục cũ để xác định official. Giữ raw lịch sử, trừ hai baseline campaign plaintext user cho xóa ngày2026-11-06; receipt tại docs/operation/baseline-reset-20261106/.


Mọi lần chạy sai kỹ thuật hoặc chỉ để thử đều nằm ở đây, xếp theo thí nghiệm, rồi theo đợt. Kết quả chính thức: [../official/](../official/README.md). Số liệu và bàn luận về các đợt thử: [docs/results-trial.md](../../docs/results-trial.md).

| Thư mục | Thí nghiệm | Thời gian | Sai / thử điều gì |
|---|---|---|---|
| [isolation_pilot_20261107](exp1/isolation_pilot_20261107/README.md) | Exp1 khóa CPU/RAM/partition/quota | 2026-11-07 | root+Kagglequota24/24 audit,6CI±1%đạt;rawcũ/partialgiữ,noimports |
| [baseline_runtime_validation_3600_20261107](exp1/baseline_runtime_validation_3600_20261107/README.md) | Exp1 runtimevalidation14 trước freshbaseline | 2026-11-07 | pipeline154424:validate14→đợiKaggleempty→280official;khôngimporttrial |
| [resource_capability_20261106](exp1/resource_capability_20261106/README.md) | Exp1 khả năng cô lập tài nguyên | 2026-11-06 | CPUID khôngCAT/MBA;RAMprotection/noswapcode+201testspass,Docker/hostverified9GiB+swap0;khôngmeasurement |
| [runtime_robustness_20261106](exp1/runtime_robustness_20261106/README.md) | Exp1 chịu ngoại tải | 2026-11-06 | User yêu cầu kiểm4,0/3,9/3,8GHz với CPU/RAMproxy nhẹ/vừa;paired6rep;cả3cap dừng1/24 do operationalbound;diagnostic3,8GHz đủ12pairN6,mean/throughputpass,p99chưa;freshN8 dừng8/32 dooutsideCPU/swap;chờuserxongpull/auditKaggle |
| [cap4000_guard98_validation_20261106](exp1/cap4000_guard98_validation_20261106/README.md) | Exp1 vận hành | 2026-11-06 | Audit14/14complete,0exclusion,56SHA/policy/resources đúng;methodfaults giữ,không official |
| [cap4000_guard95_validation_20261106](exp1/cap4000_guard95_validation_20261106/README.md) | Exp1 vận hành | 2026-11-06 | Controlledpause0/14complete,3attempt vượt95 tại96°C;policycap4GHz đúng;không official |
| [frequency_cap_4000_20261106](exp1/frequency_cap_4000_20261106/README.md) | Exp1 vận hành | 2026-11-06 | Cap4GHz6/6complete,audit54SHA;so uncappedN3/case,đạt tolerance sơ bộ;không official |
| [fan_capability_20261106](exp1/fan_capability_20261106/README.md) | Exp1 vận hành | 2026-11-06 | Kiểm chỉ đọc giao diện quạt, chưa xác minh chỉnh RPM riêng; không đổi máy |
| [guard_calibration_20261106](exp1/guard_calibration_20261106/README.md) | Exp1 vận hành | 2026-11-06 | Trial95/98°C,one/two loadedcontrols×3 mỗi guard; CPU/RAM/profile/fan giữ nguyên, chưa official |
| [performance_check_20261106](exp1/performance_check_20261106/README.md) | Exp1 cấu hình | 2026-11-06 | User đổiPerformance;2loadedcontrols,N1/case,cùngguard/workload/resources,không official |
| `exp1/runtime_exclusions/paper_baseline_locked_20261106/` | Exp1 vận hành | 2026-11-06 | 3attemptblock1 bị guard hủy; ngoài cây phân tích,chưa có admittedsample; receipt ởdocs/operation |
| [runtime_gate_validation_20261106](exp1/runtime_gate_validation_20261106/README.md) | Exp1 vận hành | 2026-11-06 | Một admittedrun+2fault-injections,kiểm startup/midworkload abort trước freshbaseline;không nhập officialN |
| [thermal_diagnosis_20261106](exp1/thermal_diagnosis_20261106/README.md) | Exp1 tài nguyên | 2026-11-06 | Probe3run về thermal counters/temp sensor; sau audit CPUlock14run, chưa official |
| [locked_runtime_validation_20261106](exp1/locked_runtime_validation_20261106/README.md) | Exp1 baseline | 2026-11-06 | Kiểm shared CPU lock mới,14run/6case+probe, trial N1 trước fresh official |
| [d_pilot_20261106](exp1_spe/d_pilot_20261106/README.md) | Exp1 mã hóa D | 2026-11-06 | F có/không honey content + control, H2, N2, tiêu chí khóa trước |
| [mss_diag_20261106](exp1_spe/mss_diag_20261106/README.md) | Exp1 mã hóa chẩn đoán | 2026-11-06 | Xác nhận MSS 524 của socket restore bằng `ss` và đổi MTU giữa phiên |
| [f_pilot_20261106](exp1_spe/f_pilot_20261106/README.md) | Exp1 mã hóa F vs B1 | 2026-11-06 | Block B1+F, N2/giao thức/nhánh, profile Exp1 + khóa CPU, tiêu chí khóa trước |
| [icmp_capacity_20261105](exp1/icmp_capacity_20261105/README.md) | Exp1 load calibration | 2026-11-05 | Chọn ICMP offered load từ capacity control, cùng fixed hardware; không tune để khớp Fig4 |
| [author_baseline_20261105](exp1/author_baseline_20261105/README.md) | Exp1 author-derived pilot | 2026-11-05 | Kiểm lớp bao tối thiểu theo bài, source TCP tác giả nguyên hash; chưa phải official20/cell |
| [paper_rule_selection_20261105](exp1/paper_rule_selection_20261105/README.md) | Exp1 detector calibration | 2026-11-05 | So rule chung/riêng với react:false; không phải baseline redirection; pilot thiếu đuôi PCAP giữ riêng |
| `exp1_tls/h2_request_cap_20261027/` | H2 app config | 2026-10-27 | 4control-only cap1000/100000, requestlifetime/RST; ngoài paper, không fullstealth |
| `exp1_tls/mqtt_byte_offsets_20261027/` | MQTT measurement | 2026-10-27 | TCP byte-offset qua split/coalesce; diagnostic PUBLISH-completion, primary không đổi |
| `exp1_tls/h2_loadcalibration_20261027/` | H2 calibration + KS | 2026-10-27 | Fresh52/53.64Mbit,18run; kiểm sample definitions, ECDF, ACF/block permutation |
| `exp2/quiet_console_resumed_20261027/` | Exp2 full mới | 2026-10-27 | 3cặp/đủchức năng, readiness−24.75%/QEMURSS+10.55%; giữtrial |
| `exp3/entity_normalized_repair_20261027/` | Exp3 quality | 2026-10-27 | CanonicalPHONEownerkeys sửa formatcollision; phươngán riêng, audit trướcchấm |
| `exp1_tls/mqtt_interval_decomposition_20261027/` | MQTT diagnostic | 2026-10-27 | Ghép trace/seq/len, tách jitter theo interval; prereg trước audit, khôngthayprimary |
| `exp1_tls/mqtt_thread_trace_20261027/` | MQTT scheduling | 2026-10-27 | Buffered socket/publish probes; threaded control đủ9run,0/3primary |
| `exp1_tls/mqtt_single_loop_20261027/` | MQTT scheduling | 2026-10-27 | Một event loop; đủ9run,1/3primary; giữtrial |
| `exp1_tls/mqtt_deadline_control_20261027/` | MQTT deadline | 2026-10-27 | Poll-before/default slack, fresh control; xemhandover |
| `exp1_tls/mqtt_poll_after_20261027/` | MQTT deadline | 2026-10-27 | Poll sau publish, giữ default timer slack; xemhandover |
| `exp1_tls/mqtt_poll_after_slack_20261027/` | MQTT deadline | 2026-10-27 | Poll sau publish + timer slack1ns; xemhandover |
| `exp1_tls/headroom_control_20261027/` | H2 queue | 2026-10-27 | Không returnTBF;3rep,0/3primaryKS |
| `exp1_tls/headroom_0_20261027/` | H2 queue | 2026-10-27 | Source/return52Mbit; pathqueue~11–18ms,0/3primary |
| `exp1_tls/headroom_05_20261027/` | H2 queue | 2026-10-27 | Return54.6Mbit; bỏqueue dư nhưngKS0/3 |
| `exp1_tls/headroom_10_20261027/` | H2 queue | 2026-10-27 | Return57.2Mbit; bỏqueue dư nhưngKS0/3 |
| `exp1_tls/timestamp_ns_20261027/` | H2 measurement | 2026-10-27 | 9run/3rep;354/2052verdictflip,ns/us đều0/3KS |
| `exp2/quiet_console_20261027/` | Exp2 boot | 2026-10-27 | Quiet-console screen5pairs, full chỉnếu đạtgate; trạngtháihandover |
| `exp3/typed_repair_20261027/` | Exp3 quality | 2026-10-27 | Chỉ thay field fail typecheck bằngseededFaker; full2×1000/model |
| `exp3/entity_repair_20261027/` | Exp3 quality | 2026-10-27 | Typed + sourceentity registry PHONE/EMAIL; full2×1000/model |
| `exp3/quality_eval_20261027/` | Exp3 shared scoring | 2026-10-27 | PrivateGPU scorer và matchedhybrid/Fakercontrols; đủ20CSV×1000 |
| `exp4/loadcurve_hping_20261027/` | Exp4 offered load | 2026-10-27 | 12runhping/đủchức năng/liveDAQ0drop; giữtrial |
| `exp4/loadcurve_deadline_20261027/` | Exp4 offered load | 2026-10-27 | 12rundealine/rate sát hơn nhưngCPU khônggiảmđồngđều; giữtrial |
| `exp4/loadcurve_normal_20261027/` | Exp4 normal reference | 2026-10-27 | 6normal/placebo,đủchức năng/liveDAQ0drop, khôngnhânđôiN |
| `exp1_tls/mqtt_nagle_control_20261027/` | MQTT | 2026-10-27 | Matchedfastpath/compat, publisheroption0; instrumentgiốngtreatment |
| `exp1_tls/mqtt_nodelay_20261027/` | MQTT | 2026-10-27 | Chỉ publisherTCP_NODELAY1, kiểm packetization trước KS, rate/QoS/payload giữ |
| `exp1_tls/packet_baseline_20261027/` | TLS packet pacing | 2026-10-27 | Đối chứng FQ nguồn hiện tại; chỉ thêm chẩn đoán giống mọi nhánh. |
| `exp1_tls/single_segment_20261027/` | TLS packet pacing | 2026-10-27 | Chỉ đặt frontend public veth `gso_max_segs=1` trước tạo socket, giữ FQ 52mbit. |
| `exp1_tls/packet_return_20261027/` | TLS packet pacing | 2026-10-27 | Giữ GSO mặc định/FQ; return egress root TBF 52mbit, burst1540 byte, child netem delay150ms/limit1000. |
| `exp1_tls/single_segment_return_20261027/` | TLS packet pacing | 2026-10-27 | Kết hợp hai can thiệp: frontend GSO một segment + return TBF một frame. |
| `exp1_tls/cpu_affinity_20261026/` | TLS scheduling | 2026-10-26 | Pin process Mininet ứng dụng vào CPU 2, giữ OVS/16 stream/shaping/KS; pause watcher local, không đổi host governor |
| `exp1_tls/comparison_20261026/` | Tổng hợp TLS native | 2026-10-26 | Bảng matched/repeat control qua 7 phương án; Th gần bài, KS strict vẫn mở, không promote |
| `exp3/fields_full_20261026/` | Exp3 đầy đủ 2 × 1000/model | 2026-10-26 | Mở rộng pipeline pilot fixed-rule, 2 shard/model; giữ raw/fallback/provenance và thêm control Faker cùng định dạng |
| `exp1_tls/fq_pacing_20261026/` | TLS packet pacing | 2026-10-26 | Giữ OVS proxy/16 stream/duplex TBF, thêm fq maxrate public frontend, matched + repeat control; không đổi KS |
| `exp2/repack_control_20261026/` | Exp2 disk control | 2026-10-26 | Guest data giống golden gốc, chỉ convert/repack qcow2 để tách layout/compression khỏi mask chờ ISO; boot-only |
| `exp3/fields_sentence_style_20261026/` | Exp3 formatting | 2026-10-26 | Cùng raw fields; bỏ kết câu do giá trị giả thêm khi trường gốc không có, giữ metric CC/index; đếm thay đổi/fallback |
| `exp1_tls/tcp_proxy_mqtt_compat_20261025/` | MQTT runtime native | 2026-10-25 → 26 | Broker copy riêng cho lab dưới profile container để CRIU hoạt động; giữ bytecode phiên bản/QoS/rate, ghi rõ ngoài bài |
| `exp1_tls/dataplane_proxy_20261025/` | TLS forwarding | 2026-10-25 | Sau bắt tay: 2 public OVS flow + IDS mirror, private backend vẫn CRIU; 4 H2 stream/shaping như trial trước |
| `exp1_tls/dataplane_proxy16_20261025/` | TLS concurrency | 2026-10-25 | Cùng public OVS forwarding, tăng 4→16 H2 stream trên 1 kết nối, giữ shaper/metric |
| `exp3/fields_repaired_20261025/` | Exp3 pilot 2 × 100/model | 2026-10-25 | JSON object extraction + canonical key + template renderer + typed Faker fallback; paired cùng 100 ID, báo tỉ lệ trường thực sự từ model |
| `exp1_tls/vm_native_20261025/` | TLS baseline native | 2026-10-25 | VM migration basic trên cùng host với proxy; không gộp 6 lượt WSL cũ; repeat control |
| `exp1_tls/duplex_multiplex_20261025/` | HTTP/2 workload | 2026-10-25 | 4 stream cùng kết nối + shaping return path; chi tiết workload ngoài bài, tách khỏi hiệu ứng proxy/migration |
| `exp2/boot_profile_20261025/` | Exp2 boot-only | 2026-10-25 | Phân rã boot guest trên Linux native; ngoài bài: Debian/systemd/ISO; không phải full Exp2 |
| `exp2/no_honeydata_wait_20261025/` | Exp2 tối ưu image | 2026-10-25 | Mask dịch vụ chờ honeydata 2 s + repack image riêng Exp2 không LLM; giữ cold boot/CoW/readiness/blocking, công khai chi phí base image |
| `exp3/wrappers_20261025/` | Exp3 hậu xử lý | 2026-10-25 | Bỏ wrapper lồng nhau; kỹ thuật ngoài bài, chấm riêng baseline |
| `exp3/residue_20261025/` | Exp3 hậu xử lý | 2026-10-25 | Wrapper + fallback Faker theo kiểu cho placeholder sót; báo giới hạn nhất quán entity |
| `exp3/fields_json_20261025/` | Exp3 đổi prompt/output | 2026-10-25 | Model sinh JSON giá trị; renderer giữ template, pilot paired 100 tài liệu trước |
| `exp1_tls/tcp_proxy_20261025/` | TLS, phương án mới | 2026-10-25 | TCP relay cố định + CRIU backend private; README ghi kỹ thuật ngoài bài và tiêu chí; chưa chọn chính thức |
| `exp1/interrupted_for_git_20261024/` | Exp1 `two_nosat_r6` | 2026-10-24 ~01:34 | Service vừa sang lượt 6 khi dừng để commit/push theo user; workload trong container kết thúc sau khi NTP đã bật lại, host monitor bị ngắt. Giữ toàn bộ lượt trong trial; campaign sẽ chạy lại. Lý do tại `interruption.json` |
| `exp4/host_load_20261024/`, `exp1/host_load_20261024/`, `exp1_tls/host_load_20261024/`, `exp1_tls_ctrl/host_load_20261024/` | 5 phép đo user chỉ định | chuyển 2026-10-24 | Bản gốc CPU host 21–35 %: Exp4 one_nosat/one_sat r2, Exp1 seq_sat r2, TLS mqtt r3, TLS control h2 r3. Đã chạy thay đúng tham số, có probe đồng hồ; 97 file gốc khớp SHA-256. Chi tiết [kết quả](../../docs/results.md), manifest `results/logs/measurement_20261024/rerun_manifest.json` |
| `exp4/background_probe_20261024/` | Exp4 không bão hòa, 1 lần | 2026-10-24 00:53–00:54 | Thử cấu hình campaign cũ khi task nền vẫn chạy; CPU host 2.49 %, ΔRTT 1.731 ms. **Không hợp lệ để thay lượt chính thức**: probe phát hiện bước nhảy giờ +1.001 / +1.189 s dù clocksource đúng. So 5 lượt cũ: `comparison.csv`; điều kiện: `conditions.json` |
| `exp1_tls/clock_diag_20261024/` | Chẩn đoán đồng hồ WSL, không chạy workload | 2026-10-24 | A–B–A: NTP bật có nhảy, tắt 90 s không nhảy, bật lại lại nhảy (`summary.json`). Probe tắt NTP 120 s đầu chưa chờ ổn định: không nhảy nhưng tốc độ lệch −0.424 %. Chi tiết/kiểm sau ổn định: [findings](../../docs/findings.md) |
| `exp1/pre_audit/` | Exp1 không mã hóa (Fig. 4) | 2026-10-20 → 21 | Cấu hình **trước khi rà soát** độ trung thành: 300 gói, bắt tay honey lúc cắt, 3 lần/cấu hình. `smoke/`: dò tham số bão hòa |
| `exp1/pre_clockfix/` | Exp1 không mã hóa | 2026-10-22 02:xx → 07:14 | Cấu hình chính thức, 13–14 lượt, nhưng **đồng hồ WSL nhảy +2–4 s mỗi ~35 s** (clocksource `tsc`): `rtt_max` ~1.8 s, outlier ΔRTT |
| `exp2/pre_audit/` | Exp2 (Fig. 5, KVM) | 2026-10-20 → 21 | Trước rà soát: VM 512 MiB, async + blocking, 400 gói |
| `exp2/pre_clockfix/` | Exp2 | 2026-10-22 | Cấu hình chính thức, 13 lượt, dính nhảy giờ |
| `exp4/pre_audit/` | Exp4 (Fig. 8, Pi 4) | 2026-10-20 → 21 | Trước rà soát |
| `exp4/pre_clockfix/` | Exp4 | 2026-10-22 | Cấu hình chính thức, 13 lượt, dính nhảy giờ |
| `exp3/pre_audit/` | Exp3 (Fig. 6) | 2026-10-20 → 21 | Corpus **v1** (PII 43 % số từ → SS tối đa ~0.64), model ngoài bài (Qwen3, Mistral) |
| `exp3/kaggle_nbcheck/` | Exp3 (tự host) | 2026-10-22 | Kiểm notebook Kaggle gpt-oss trước khi push, không có kết quả |
| `exp1_tls/pre_audit/smoke/` | Exp1 mã hóa (Table 2) | 2026-10-21 | Smoke trước khi có cơ chế chuyển phiên: phiên đứt trên honey |
| `exp1_tls/criu_smoke/` | Exp1 mã hóa | 2026-10-22 | Smoke **CRIU** 3 giao thức (phiên tiếp tục), đo trước/sau trong cùng lần chạy |
| `exp1_tls/criu_pre_clockfix/` | Exp1 mã hóa | 2026-10-22 03:xx → 07:14 | 13 lượt CRIU; cửa sổ trước/sau trong cùng lần chạy (sai: cửa sổ trước còn slow-start) + nhảy giờ |
| `exp1_tls/ctrl_pre_clockfix/` | Exp1 mã hóa | 2026-10-22 23:40 | 5 lần **đối chứng** (alert chỉ ghi) Mininet, để so với CRIU; dính nhảy giờ |
| `exp1_tls/vm_pre_clockfix/`, `vm_ctrl_pre_clockfix/` | Exp1 mã hóa | 2026-10-23 00:15 → 01:03 | 5 cặp **live migration VM** (profile basic) + đối chứng VM; dính nhảy giờ |
| `exp1_tls/vm_lowjitter_ctrl_pre_clockfix/` | Exp1 mã hóa | 2026-10-23 01:1x | 3 lần đối chứng VM profile lowjitter (idle=poll, 2 vCPU, vhost) để đo nhiễu; dính nhảy giờ |
| `exp1_tls/clock_diag/` | Exp1 mã hóa | 2026-10-23 01:30 → 10:20 | Chẩn đoán "đứng" 3 s mỗi 35 s → tìm ra nhảy giờ; `freeze_test/h2_r*` chạy sau khi đổi clocksource (đã sạch) |
| `exp1_tls/t2_clean/` | Exp1 mã hóa | 2026-10-23 10:30 → 12:50 | So sánh **sau khi sửa đồng hồ**, 5 lượt: `criu` vs `ctrl`, `vm` (lowjitter) vs `vm_ctrl`, `vm_basic` vs `vm_basic_ctrl` → chọn VM basic + đối chứng (`compare_*.txt`, `*/compare.csv`) |
| `exp1/host_load/`, `exp1_tls/host_load/`, `exp1_tls_ctrl/host_load/`, `exp2/host_load/`, `exp4/host_load/` | Exp1, Exp1 mã hóa, Exp2, Exp4 | 2026-10-23 13:1x (Exp2 r1–r2), 16:35 → 16:54 (lượt 6) | Lượt chính thức bị **tải nền trên host** (phân tích/vẽ chạy song song với campaign, CPU host 17–81 % so với 1–17 % bình thường): Exp2 KPI#2 11.8–17.2 s so với 7–10 s. Đã chạy lại (Exp2 r1–r2) hoặc campaign sẽ chạy lại (lượt 6) |

## Bổ sung ngày26/10

| Thư mục | Loại / quyết định |
|---|---|
| exp1_tls/ks_definition_audit_20261026 | Sampling/precisionaudit; sửa ticks, primaryTLS vẫnfail |
| exp1_tls/netem_serialization_20261026 | Qdiscserialization, KSfail/RTT365ms |
| exp1_tls/fq_source_only_20261026 | FQsourceonly, KSfail |
| exp1_tls/cake_source_only_20261026 | CAKE, Th/RTTđạt KSfail |
| exp1_tls/cubic_fq_20261026 | CUBICcontrolcùngphiên, KSfail |
| exp1_tls/bbr_fq_20261026 | BBRallendpoints, CRIUrestorefail |
| exp2/async_no_honeydata_20261026 | AsyncRTTgiảm nhưng cutmuộn122–128 |
| exp2/direct_kernel_20261026 | Boot-onlynhanh20.83%, full chưa đủ điều kiện vận hành |
| exp3/qwen3_full_20261026 | Faithful/hybridđủ2×1000/nhánh, đãchấm; chọnhybridQwen riêng |
| exp3/constrained_json_20261026 | Pilot2×100/model đãchấm; LlamaCCgiảm/Qwentăngnhỏ, khôngchọn |
| exp3/field_validity_audit_20261026 | Auditdiversity/type, khôngthaymetricpaper |
| exp4/native_calibration_20261026 | CFS/loadcalibration, functionalfailed |
| exp4/icmp_offload_20261026 |3cặp cải thiệnfunctional/RTT, costscopechưađủ |
| exp4/reactive_icmp_cache_20261026 | Ba nhánh×3run, reactivecacheđạtRTT/chức năng, labCPUtăng; giữtrial |
| exp2/direct_kernel_resumed_20261026 | Full paired directboot/control, cohort mới; chi tiết và trạng thái tại README/manifest |
| exp2/ack_during_clone_20261026 | ACKsplit khi chờcoldclone, ba cặp4→0retrans; chọnofficial, giữbufferpayload/blocking |
| exp2/smoke_unlocked_20261116 | Smoke chức năng baseline code tác giả, **không khóa CPU**, 1 run; không phải phép đo. Alert@100, clone ready 3,2 s, không handover, request 100 timeout |
| exp2/smoke_arp_20261116 | Smoke chức năng sau adapter ARP baseline, container trong `rcd.slice` nhưng partition member/chưa Kaggle budget → không phải phép đo. 4 arm×1: baseline redirect nhưng kẹt từ request 101; `blocking_full` 125/125; 2 control sạch. Xem [findings](../../docs/findings.md) |
| exp2/preflight_20261116 | Preflight **khóa đủ** (root partition 2–7, 3,6 GHz), 4 arm×1 (pcap cũng thiếu đuôi): guard sạch; baseline 125/125 pause 4439 ms, `blocking_full` 125/125 pause 4120 ms, 2 control sạch. N=1, chỉ kiểm harness |
| exp2/method_search_20261116 | Trial khóa đủ tìm bản full, 12 arm × 3, 36/36 sạch. `a1.pcap` thiếu 0,16–1,13 s cuối flow (lỗi harness) → RST/retrans/header chỉ tới ~request 119–124. Kết luận: [findings](../../docs/findings.md) mục "Exp2 trial tìm bản full" |
| exp2/captail_check_20261116 | Kiểm bản sửa đuôi pcap (`lab/exp2.py` chờ 2 s trước khi dừng tcpdump), 3 run khóa đủ: thấy đủ FIN, 25/5 gói server sau cut. Chỉ kiểm harness |
| exp2/ablation_search_20261116 | Trial khóa đủ, pcap đủ đuôi: baseline, `blocking_full` + 4 ablation, `prepare_70` + 4 ablation, 2 control, 3 lặp, 39/39 sạch. Kết luận: [findings](../../docs/findings.md) mục "Exp2 trial ablation hai chế độ" |
| exp2/official_preflight_20261116 | Một khối kiểm ma trận official (12 arm + 2 control × 1) bằng runner đã có stage official, 14/14 sạch về chức năng; 5 run cuối dính tải nền project khác (RTT median lệch ≈ −3 ms, 93–96 °C). Không nhập vào N |
| exp2/runtime_exclusions/ | Khối lặp bị loại khỏi campaign official Exp2 (sự cố vận hành hoặc tải housekeeping > 10 %), mỗi khối một `exclusion.json`; ngoài N. Chưa có khối nào |
| exp2/smoke_ackadapter_20261116 | Smoke chức năng baseline sau adapter ACK thuần (1 run, partition member → không phải phép đo): 125/125, cut@100 (replay), pause 4443 ms, request 100 xử lý 2 lần, 4+4 retrans, option TCP mất sau cut |
| exp2/smoke_unlocked_diag_20261116 | Như trên + pcap tap `vm1d`/`vm2d` để chẩn đoán: clone nhận SYN, ARP hỏi 10.0.0.3 ×3 không ai trả → không SYN/ACK. Xem [findings](../../docs/findings.md) |

| Experiment | Trial | Kết luận |
|---|---|---|
| Exp4 | [icmp_process_profile_20261026](exp4/icmp_process_profile_20261026/README.md) | 3nhánh×3, processping gâyCPUlab cao; hpinggiảmCPU nhưngrate/jitterkhác, giữtrial |
| TLS | [public_bbr_20261026](exp1_tls/public_bbr_20261026/README.md) | Đủ6lượt, KSfail kểcảrepeatcontrol; BBRđổiIPI nhưngThgiảm, giữtrial |

| Trial | Trạng thái |
|---|---|
| [pi4_role_limits_20261026](exp4/pi4_role_limits_20261026/README.md) | Chỉprobe4hostcore/4GiB; khôngPi/khôngfullExp4 |
| [pi4_indirect_calibration_20261026](exp4/pi4_indirect_calibration_20261026/README.md) | Mappingpublicreferencebịbácbỏ do4vs1workers;10CPUbench/4networkrun giữraw; guardchặnresume |
| [pi4_1500_indirect_20261026](exp4/pi4_1500_indirect_20261026/README.md) | Frozenlabel, thựcquotaIntel0.46;1normal+1sat, khôngđại diệnPiGHz |
| [pi4_1800_indirect_20261026](exp4/pi4_1800_indirect_20261026/README.md) | Frozenlabel, thựcquotaIntel0.50;1normal+1sat, khôngđại diệnPiGHz |

| Trial 2026-10-27 | Trạng thái cuối |
|---|---|
| [KS sampling](exp1_tls/ks_sampling_20261027/README.md) | Audit offline66lượt; mỗi sampling method có variants riêng; primary/official giữ nguyên |
| [H2 path decomposition](exp1_tls/path_decomposition_20261027/README.md) | Ghép100% payload packet; tách source/path biến thiên, không thay primary |
| [MQTTbaseline](exp1_tls/mqtt_nagle_control_20261027/README.md) | 3redirect+6controls, đối chứng cùng fastpath; giữ trial |
| [MQTTNODELAY](exp1_tls/mqtt_nodelay_20261027/README.md) | 3redirect+6controls; packetization/echo tốt, KS chưa giải quyết; giữ trial |
| [KS root cause](exp1_tls/ks_root_cause_20261030/README.md) | Offline12flow control: đường cong khoảng cách, jitter đường đi, cơ chế jitterµs; không thay primary |
| [P1 clone admission](pipeline/p1_clone_admission_20261030/README.md) | Đổi pipeline: harness endpoint thật3lặp, A/B/C; KVM pilot chưa chạy |
| [P2 artifact gate](pipeline/p2_artifact_gate_20261030/README.md) | Đổi pipeline: fixture qua sink thật + offline mọi output Exp3; pilot chưa chạy |
| [P3 mgmt isolation](pipeline/p3_mgmt_isolation_20261030/README.md) | Đổi pipeline: harness netns3lặp A/B; probe VM thật chưa chạy |
| [Exp3 detectability](exp3/detectability_20261030/README.md) | Metric ngoài bài: classifier thật-vs-giả offline, không gọi LLM |
| [KVM pilot P1–P3](pipeline/kvm_pilot_20261030/README.md) | Đổi pipeline: VM thật N=1/ca; run0 số đếm QEMU sai do zombie, giữ riêng |
| [P4 restore](pipeline/p4_restore_20261030/README.md) | Nhánh kiến trúc: pilot v1 0/3 (paused), v2 0.25 s nhưng đồng hồ guest lùi |
| [P5 format repair](exp3/format_repair_20261030/README.md) | Đổi pipeline: stage sau canonical, offline 2×3×1000; khuôn mẫu ~1%, FC/SS/CC subset tăng nhẹ |
| [Exp2 guarded](pipeline/exp2_guarded_20261030/README.md) | Hồi quy P1+P2+P3: 3 cặp full, chức năng 3/3 cả hai arm, overhead nhỏ |
| [Sink C/I + fail-fast](pipeline/sink_attest_20261030/README.md) | Đổi pipeline: wipe+attestation chặn file thật ở clone C/I; fail-fast 0.22 s; KVM N=1/ca |
| [P4 Exp2 full](pipeline/p4_restore_exp2_20261030/) | Nhánh kiến trúc: 3 arm×3; async+restore cut106–111, RTTmax~159ms; xem README P4 |
| [Stealth monitor P6b](exp1_tls/stealth_monitor_20261030/README.md) | Đổi pipeline (đề xuất module giám sát), đánh giá offline 18 flow H2: power/false alarm/redirect thật |
| [RSS direct boot](pipeline/rss_diag_20261030/README.md) | Chẩn đoán smaps 3 arm×3: +~27 MiB = bản sao kernel + initrd mmap ở QEMU; quiet không đổi RSS |
| [P1 op_id Exp2](pipeline/p1_opid_exp2_20261030/README.md) | Đổi pipeline: controller op_id + retry, 4 arm×3 full; manager gốc + retry → không redirect 3/3 |
| [P4c identity](pipeline/p4_identity_20261030/README.md) | Đổi pipeline: 3 clone restore đồng thời×3; CRNG tái phát trước reseed; audit TCP timestamp |
| [P4 + Gemini, P4d pool](pipeline/p4_honeydata_exp2_20261030/README.md) | Đổi pipeline: Exp2 honeydata live 2 arm×3 + pool×3; cold_hd không kịp chuyển; pool cut112–114 |
| [P6b online](exp1_tls/p6b_online_20261030/README.md) | Đổi pipeline: monitor live + rollback CRIU 4 arm×3; cơ chế đạt, false alarm 2/3 (không đạt) |

- `exp1/module_pilot_20261105/`: pilot các tổ hợp T/H/L và probe/control, chưa chọn full/ablation; không phải official.

- `exp1/module_pilot_20261105_v2/`: pilot sau sửa mountpoint; root đầu giữ lỗi trước workload, không có số đo module.

- `exp1/timestamp_clock_pilot_20261105/`: thử module căn đồng hồ TS còn lệch sau pilot23, N=1 kiểm hồi quy; chưa chọn full.

- `exp1/module_screening_20261105/`: sàng lọc6 ứng viên×3 workload và controls,20 block/520run, trước chọn full/ablation; toàn bộ trial.

- `exp1/module_screening_20261105_boot2/`: tiếp4block r5–r8 sau reboot để đạt8/cell theo user; boot riêng, paired trong block, không phải official.

- Exp1 SPE full2026-11-14: partial block4 tại `results/official/exp1_spe/full_ablation_kernel43_3600_20261114` (ENOSPC,55meta ngoàiN); partial block10 tại `results/official/exp1_spe/full_ablation_resume4_kernel43_3600_20261114` (user shutdown,8meta ngoàiN). Loại nguyênblock, rawgiữtạichỗ; không cộng vào640combined. Hai partialkhông phải methodfailures đượclọc.

| `exp3/format_p5_demoted_20261118` | Exp3 2026-11-18 | Ownerchọncanonicalkhôngformatlàmfull,P5trialdoEMAILcollision/inconsistency;khôngphảilỗievaluator. Giữview3model/Gemini,gen/metricsGeminiP5/SHArelocation;3modelP5sourcevẫntạiformat_repair_20261030. |

| `exp3/ablation_replay_debug_20261118` | Exp3 2026-11-18 | PartialderivefailedFakerdateexpiryreplay,trướcchấmGPU,ngoàiN. Correctedhistoricalreferencefullreplay8000PASSởofficialablationroot. |
