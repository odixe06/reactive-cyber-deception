# B1 baseline — fresh20/cell

60 baseline + 60 matched controls; B1 CRIU reconstruction. KS descriptive only.

| Proto | N | Migration/session/RST failures | Mean ± sample SD ΔRTT ms | Mean ± sample SD ΔTh % |
|---|---:|---|---:|---:|
| ssh | 20 | 0/0/0 | 0.7201 ± 0.4305 (n=20) | 0.0148 ± 0.0833 (n=20) |
| h2 | 20 | 0/0/0 | -36.6001 ± 15.9947 (n=20) | -47.3296 ± 15.5386 (n=20) |
| mqtt | 20 | 0/0/0 | -0.0993 ± 0.4041 (n=20) | 0.0013 ± 0.0203 (n=20) |

Raw: metrics.json, wire.json (corrected byte overlap), ks.json, redirect/rounds.csv and aggregate.csv.
Retransmission at attacker tap does not include packets lost before capture. N/A is never zero/pass.
No trial imports, no performance/KS based rejection, no MSS/MTU/shaper changes. Completion requires independent raw audit.
