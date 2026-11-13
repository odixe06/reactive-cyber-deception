# SSH content pilot — trial

One authenticated SSH-in-TLS channel, depth4, reopen262144-byte file per request; server-to-client bulk.

| Branch | Rep | Functional ready | ΔRTT ms | ΔTh % | D candidate |
|---|---:|---|---:|---:|---|
| f_d | 1 | True | -9.399890899658203 | -0.004180101257500457 | False |
| f | 1 | True | 52.77848243713379 | -2.730402097128759 | N/A |
| b1 | 1 | True | -181.4974546432495 | -0.5678492662874013 | N/A |
| b1 | 2 | True | -212.81850337982178 | -0.543112520514355 | N/A |
| f | 2 | True | -111.88900470733643 | -0.0026690920151617448 | N/A |
| f_d | 2 | True | -76.30586624145508 | -0.009568373202806235 | False |

Functional preflight is not module selection or performance acceptance. No automatic next phase.
All app/method failures retained; requests before cut that finish afterwards remain inflight.
Counter/nonce scope does not cover retained file descriptors/cache or broader business state.
Fresh trial only; no imports into baseline120. KS descriptive; empirical p N/A at N1/N2.
