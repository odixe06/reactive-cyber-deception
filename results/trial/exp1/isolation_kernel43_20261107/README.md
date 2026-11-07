# Kiểm nghiệm Exp1 kernel43 — đủ24, chưa qua CIgate

Job `rcd-exp1-kernel43-isolation24-20261107` failed2026-11-07 23:39:51 sau24/24
hoàn tất;markerpasskhôngphát vìone-p99CIvượtbiên. Validation14/officialchưachạy.

N6pairedcaseone/twosat,background/challenge;cùngcap3600/rootexclusive/
RAM9noswap/WARNING30/guard98/workload/rule/metric. Khôngimportdata/trialkernel42.
62frozenSHA+active đúng,24rawintegrity/metrics/checks và6CIrecompute khớp;
mọi blockingruntimecheck PASS. Khôngharnesscrash/timeout/guardabort/labswap/OOM/
replyloss/DAQdrop/captureloss;3container/stressorđãdừng.

| Case/metric | Challenge/background Δ% | CI95% Δ% | Trong±1% |
|---|---:|---|---|
| one/RTTmean | +0,163 | [−0,027;+0,459] | Có |
| one/RTTp99 | +0,641 | [+0,230;+1,260] | **Không** |
| one/request/s | −0,162 | [−0,456;+0,028] | Có |
| two/RTTmean | +0,086 | [−0,118;+0,292] | Có |
| two/RTTp99 | +0,116 | [−0,181;+0,455] | Có |
| two/request/s | −0,089 | [−0,282;+0,105] | Có |

Onepair2p99+2,126%:154,785→158,075ms,giữmọimẫu. Chưađủkếtluậnkernel43
lànguyênnhân;khôngdrop/rerunđếnpass/nớingưỡng. Diagnostic`qualified=false`
bydesign; `operational_pass=false` gồmrecord-onlythermal,khôngthay6CIgate.

[Audit](audit.json),[sensitivity](sensitivity.json),[readiness](readiness.json),
[log](pilot.log),[freeze](protocol.json),[prelaunch](prelaunch.json).
Rawgiữtrial,khôngnhậpNofficial; khôngsuyLLC/DRAMpartitionhaymiễnnhiễumọitải.
[Bàn giao/việc tiếp](../../../../docs/operation/handover.md).
