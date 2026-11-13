# A source-IP preflight4 — audit 2026-11-13

**Audit evidence PASS; functional/candidate gate FAIL. Trial/N1, official N=0.**

Job succeeded19:43:32/exit0/marker. Audit1497checks/276artifactSHA/150sourceSHA/4runs/16roleledgers/2networkpairsPASS. Policy/cpuset/RAM/IRQ/partition/backgroundbudget/images/WARNING30/invocation/admission/cleanup đã kiểm; stack stopped/noOOM. Source đo/raw không sửa.

2048attempts=terminal; missing/unexpected/invalid0. Mỗi role một public4tuple/SYN, publicRST0, ID/nonce/counter/PID/body/endpoint và backendPCAP checks đúng.

## Ứng dụng

| Branch/arm | Role | Attempts=terminal | Postcut | Endpoint | Legit diverted |
|---|---|---:|---:|---|---:|
| f_a/redirect/ssh_r1 | attacker_old | 218 | 142 | h2 | 0 |
| f_a/redirect/ssh_r1 | legit_old | 223 | 142 | vlegit | 0 |
| f_a/redirect/ssh_r1 | attacker_new | 35 | 35 | h2 | 0 |
| f_a/redirect/ssh_r1 | legit_new | 34 | 34 | vlegit | 0 |
| f_a/control/ssh_r1 | attacker_old | 224 | 143 | h1 | 0 |
| f_a/control/ssh_r1 | legit_old | 220 | 142 | vlegit | 0 |
| f_a/control/ssh_r1 | attacker_new | 34 | 34 | h1 | 0 |
| f_a/control/ssh_r1 | legit_new | 35 | 35 | vlegit | 0 |
| f_noa/redirect/ssh_r1 | attacker_old | 214 | 158 | h2 | 0 |
| f_noa/redirect/ssh_r1 | legit_old | 215 | 159 | hlegit | 159 |
| f_noa/redirect/ssh_r1 | attacker_new | 40 | 40 | h2 | 0 |
| f_noa/redirect/ssh_r1 | legit_new | 41 | 41 | hlegit | 41 |
| f_noa/control/ssh_r1 | attacker_old | 211 | 154 | h1 | 0 |
| f_noa/control/ssh_r1 | legit_old | 216 | 159 | vlegit | 0 |
| f_noa/control/ssh_r1 | attacker_new | 45 | 45 | h1 | 0 |
| f_noa/control/ssh_r1 | legit_new | 43 | 43 | vlegit | 0 |

A: old/newattacker ởhoney, old/newlegit ởvictim. noA: legitold159/legitnew41 postcutreceipts ởhoney, positivecontrol nhạy. Tuy nhiên expected_branch_behavior/isolation/candidate trong frozen output đều false: globalrelaygate FAIL cả4lượt. Không nâng verdict từ endpointchecks riêng.

## Relay failure giữ nguyên

Mỗi relaylog có4connectionrows+4`ConnectionResetError(104, Connection reset by peer)`; `relay_no_errors` không đạt. Errorrows thiếu connectionidentity/direction/phase. Xuất hiện quanh cuối workload, nhưng cóerror trước completion cuối của role khác: không đủ chứng minh harmless hoặc attribution. Không bỏ gate, không sửa raw/source/verdict, chưa relaunch.

## Performance — fixed20s, downstream

| Branch | Role | ΔRTT ms | ΔwireTh % | Trượt budget |
|---|---|---:|---:|---|
| f_a | attacker_old | -0.736952 | 0.020841 | — |
| f_a | legit_old | 4.381895 | 1.299580 | signed_rtt_le3,abs_rtt_le3 |
| f_a | attacker_new | 2.374887 | -0.107929 | — |
| f_a | legit_new | -25.426030 | -16.817509 | abs_rtt_le3,abs_th_le2 |
| f_noa | attacker_old | 0.383377 | 0.126742 | — |
| f_noa | legit_old | -8.023262 | 0.013416 | abs_rtt_le3 |
| f_noa | attacker_new | 12.122393 | -3.576161 | signed_rtt_le3,abs_rtt_le3,abs_th_le2 |
| f_noa | legit_new | -6.701946 | -1.724429 | abs_rtt_le3 |

N1 mỗi cell, SD/CI không ước lượng. Wire throughput không applicationgoodput. Giữ signed/absoluteRTT3ms, absTh2%, legacyretrans/correctedoverlap0,2%, full20s; không đổi window/threshold/metric theo kết quả. KS500IPI mô tả, empiricalpN/A (<6controls). Không suy causal A từ failures cũng xuất hiện ởnoA.

## Audit correction và provenance

Auditor đầu so tuplewireidentity với JSONlist nên AssertionError. Chỉ sửa helper normalize qua JSON; replay applications4/4 khớp, raw/source checks/numericreplayPASS. Frozen REPORT.md/application.json/metrics.json vẫn ghi failures; báo cáo dẫn xuất này không thay artifactmanifest. AuditPASS là tính toàn vẹn/replay, không candidatePASS.

## Giới hạn và bước tiếp

SSH-in-TLS/OpenSSL sourceportfixture, identity IP lab cốđịnh; không accountidentity/spoofingresistance/TLSresumption/H2/MQTT/fullbusinessstate. Separatecommonworkload A/noA/owncontrols, không so trực tiếp hoặc nhập B1/120. Hai tree/privateIP có overhead ngoài bài, cùng ngân sách Exp1; redirect trước control có orderconfound.

User yêu cầu khóa phiên. Không mở pilot8/P/full. Phiên tiếp: xác định error104 bằng socket/direction/timing/PCAP; peerrepro nếu cần sửa prospective relay. Phân tích legitfairness/TS-echo/app tails giữ primary. Chỉ protocol/root mới khi có lý do và review, không retrytoPASS. Xem [bàn giao](../../../../docs/operation/handover.md).

[Audit JSON](review_audit.json), [frozen report](REPORT.md), [manifest](manifest.json), [metrics](metrics.json), [application](application.json).
