# F+OVS pilot — trial, fresh N2/cell

Screening only. KS descriptive; empirical p N/A. Candidate failures retained.

| Branch | Protocol | N | ΔRTT ms mean ± SD | ΔTh % mean ± SD | Candidate checks passed |
|---|---|---:|---:|---:|---:|
| b1 | ssh | 2 | 1.1261 ± 0.1173 (n=2) | -0.0121 ± 0.0171 (n=2) | 2/2 |
| b1 | h2 | 2 | -32.8979 ± 16.1619 (n=2) | -50.9505 ± 0.1787 (n=2) | 0/2 |
| b1 | mqtt | 2 | -0.0058 ± 0.0298 (n=2) | -0.0235 ± 0.0249 (n=2) | 2/2 |
| f | ssh | 2 | -0.0204 ± 0.0302 (n=2) | 0.0004 ± 0.0005 (n=2) | 2/2 |
| f | h2 | 2 | 0.1181 ± 0.1671 (n=2) | -0.0011 ± 0.0019 (n=2) | 2/2 |
| f | mqtt | 2 | 0.0076 ± 0.0118 (n=2) | -0.0431 ± 0.0332 (n=2) | 2/2 |

metrics.json retains individual checks, wire.json corrected interval overlap, ks.json descriptive D.
B1 and F use their own matched controls. CRIU and packet continuity do not prove application integrity.
F bundles relay/private switch/CRIU/OVS. Completion marker verifies workflow, not benefit or official promotion.
