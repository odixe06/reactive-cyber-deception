# SSH content preflight — trial

One authenticated SSH-in-TLS channel, depth4, reopen262144-byte file per request; server-to-client bulk.

| Branch | Rep | Functional ready | ΔRTT ms | ΔTh % | D candidate |
|---|---:|---|---:|---:|---|
| f_d | 1 | True | 64.07999992370605 | -2.644938274589337 | N/A |

Functional preflight is not module selection or performance acceptance. No automatic next phase.
All app/method failures retained; requests before cut that finish afterwards remain inflight.
Counter/nonce scope does not cover retained file descriptors/cache or broader business state.
Fresh trial only; no imports into baseline120. KS descriptive; empirical p N/A at N1/N2.
