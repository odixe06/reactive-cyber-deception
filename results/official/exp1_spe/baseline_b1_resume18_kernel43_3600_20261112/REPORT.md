> Campaign failed: final host policy mismatch. Raw/numeric audit pending; see post_failure_raw_audit.json and AUDITED_REPORT.md when present. Original report preserved as REPORT.before_failure_audit.md.

# B1 baseline — fresh20/cell

60 baseline + 60 matched controls; B1 CRIU reconstruction. KS descriptive only.

| Proto | N | Migration/session/RST failures | Mean ± sample SD ΔRTT ms | Mean ± sample SD ΔTh % |
|---|---:|---|---:|---:|
| ssh | 20 | 0/0/0 | 0.6959 ± 0.4206 (n=20) | 0.0139 ± 0.0847 (n=20) |
| h2 | 20 | 0/0/0 | -38.2719 ± 15.6961 (n=20) | -47.6946 ± 15.7437 (n=20) |
| mqtt | 20 | 0/0/0 | -0.0850 ± 0.4175 (n=20) | 0.0007 ± 0.0163 (n=20) |

Raw: metrics.json, wire.json (corrected byte overlap), ks.json, redirect/rounds.csv and aggregate.csv.
Retransmission at attacker tap does not include packets lost before capture. N/A is never zero/pass.
No trial imports, no performance/KS based rejection, no MSS/MTU/shaper changes. Completion requires independent raw audit.
