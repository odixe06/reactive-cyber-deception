# Đính chính retransmission — 2026-11-12

**H2 không cóbyte lặp tại attacker trong cửa sổđo.** Số796packet/0,931%
vàcontrol30/0,035% của `wire.py` trước đây là packet dướihighwater nhưnglấp
lỗseq chưa nhận, khôngphải retrans đượcxácnhận. RawPCAP/wire/metrics frozen giữ.

Analyzer đãsửa uniondảibyte, testRED→GREEN/317testsPASS;
[wire tínhlại](../baseline_diagnosis_20261112/smoke_wire_corrected.json),
[replay/nguồn vàgiớihạn](../../../../docs/analysis/exp1-spe-baseline-diagnosis-20261112.md).
Kếtluận mới:CRIU/session3/3,RST0;H2chỉtrượtTh−2,104% trongN1.
Thiệt hại nằm ở5sđầu,5–20s B1/control cùng49,733Mbit/s.

Theo userchốt mới,KS chỉmô tảbaseline,khônglàngưỡngđạt. Sampling vàD/p
đãlưu khôngđổi. B1 làtáidựng+CRIU,khôngphảicodeTLSbenchmarkgốccủatácgiả.
