# Validation ứng viên chuẩn Exp1 — 2026-11-06

**Kết thúc có kiểm soát, ứng viên95 chưa đạt.** Job succeeded workflow lúc
14:48:07UTC+7 nhưng **0/14 complete,3excludedattempt** đầu one/sat/control.
Cả3 vượt95 tại96°C,exit137 do guard,không phải timeout. Policycap4GHz/profile/
governor/AC trước–sau đúng;56sourceSHA snapshot đúng. Startupallocation/CLI/
CPUlock đúng;không có postallocation receipt cho abortedattempt nên không
suy đầy đủ chất lượng DAQ/capture. PartialRTTrows125/125/0,không là hoàn tất.
Một full-monitor outsidep95=44,41%,hai lượt19,10/16,98%;không quy toàn bộ
nguyên nhân cho hostload. [Audit](audit.json),[receipt](workflow_receipt.json).
Thử98 cùngcap trong rootmới;không lặp95 hoặc chạybaselineofficial.

CapCPU2–7=4GHz,guard95°C,resume≤80×10s;Performance/powersave/EPPbalance_performance,
minimum400MHz/turbo/AC/CPUngoàilab/CPU-RAMlock/images/WARNING30 giữ nguyên.
[Calibration so cap](../frequency_cap_4000_20261106/README.md) đạt6/6,
RTTp99cost<1%/throughputcost<0,5%,thermal-state giảm mạnh. Guard95 chọn sau
captrialTmax93;không dùng nhiệt làm metric/module hoặc đưa vào officialresults.

Chạy shared runner stagebaseline_runtime_validation:14run gồm6casebaseline,
6matchedcontrols,seq/nosat echo-ID+control.250request/attacker,rule100/200,
30ICMPsources/2000PPS/56B;commonanalyzer/formulas. Trialkhông nhậpNofficial.
Host-policyJSON freeze toàn bộ configuredpolicies16CPU/profile/turbo/AC;
guard chỉđọc ở campaignstart/preworkload/postworkload. Drift thì preserve+stop,
không sửahost tựđộng hoặc retry lỗi policy.

Guard95 là ứng viên;đợt này xácnhận vận hành đủcase trước official. Runner
giữ bounded thermalretry chung,nhưng **bất kỳ excludedattempt nào cũng phải
báo và không được gọi candidate đãvalidate**,dù14runreplacementhoàn tất.
Method/detector/appfailures làoutcomes,không chọn runtime theo stealthpass.

Sau callback:auditmanifest/source/actualallocation/startup/policy/CPUlock,
rawcapture/IDS/DAQ/actualload/clock và14outcomes;inspect runtime_exclusions
cùngtên. Workflowmarker chỉ xác nhận workflow ghi xong vàstackdừng.
Cap4GHz giữ saujob;userrestorechỉkhiđãdừng vàcầnđổi cấu hình.
