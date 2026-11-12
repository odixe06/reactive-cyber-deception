# Baseline B1 — fresh20/cell, 2026-11-12

**Đã dừng20:11:31:policyCPU2–7max3,6→4,5GHz saucontrolH2r18.**
User yêu cầu pause khiGPUtasknặng cònchạy;cancelđếnkhijobđãfailed,khôngcancel-effective.
Giữ102/17block/N17rawauditPASS;2H2r18quarantine cảblock.
[Checkpoint](pause_checkpoint.json),[rawaudit1537checks](pause_raw_audit.json),
[SHA2635files](pause_raw_hashes.json),[incident](pause_external_load_incident.json).
Còn18run/block18–20; user đã yêu cầu tiếp, cap3,6GHz thực tế PASS;
[continuation root mới](../baseline_b1_resume18_kernel43_3600_20261112/README.md) đã đủ18 mới,
raw combined120 audit PASS; guard cuối campaign FAIL, đang audit số liệu offline.
Source/profile/raw đãkiểm,
metric/CIrecomputechưa làm;khônggọilàđủN20.


User chọn cùngNExp1:20lượt/ô. 3giao thứcSSH-in-TLS/H2TLS/MQTTQoS0 ×
2armB1/control ×20=120fresh, khôngimporttrial. B1táidựng+CRIU,khônggọi
làcodeTLSbenchmarkgốccủatácgiả. KS mô tảbaseline,khôngngưỡngđạt.

[Protocol](../../../../experiments/exp1_spe/baseline_protocol.json),
[KS](../../../../experiments/exp1_spe/ks_protocol.json),
[launcher](../../../../experiments/exp1_spe/baseline_campaign.py),
[nguyênnhânH2/probe](../../../trial/exp1_spe/baseline_diagnosis_20261112/REPORT.md).

- B1 `lab/exp1_tls.py`, khôngobserver/moduleF/MSS/MTU/queueintervention.
- 60s,H2stream16/duplexshape/requestcap100000/MQTTcompat; sameprofileExp1
  CPU2–7root/cap3,6GHz/controller2GiB/lab6GiB/IDS1GiB/swap0/WARNING30.
- 20matchedblock,shuffleprotocol+armtheoseed20261112,pairadjacent;
  manifest/sourcefreeze trướctraffic,guardprofile/admission/thermal trước-sau.
- Lỗi vận hành/harnessdừnglầnđầu,khôngretry;quarantinecảmatchedblockra
  trialngoàiN,khônglọcTh/migration/app/RST/KSfailurescủalượtđủraw.
- Báomean±sampleSD/N/failures;KS D/SciPypreference/empiricalp/detection/Wilson
  môtảkhiđủcontrol. KhôngđổiwindowđểcứuThhoặcppaper.
- Source/chạyrootfreshduynhất,khôngresume root đãcómanifest. Nếuinterrupted,
  auditprefixđủblockvàrootmới/proofcompatibility trướccontinuation.

PreflightactualPASS/320testsPASS. Job/state/log ở
[handover](../../../../docs/operation/handover.md).
Successmarker `EXP1_SPE_BASELINE_120_COMPLETE` chỉsauaudit120/artifact/report/
cleanup3containers;completionturnvẫncầnauditrawđộclậpvàphântíchđủCI/giớihạn.
