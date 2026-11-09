# Exp1 kiểm môi trường3,6GHz — 2026-11-10

**PASS sau audit raw24/62SHA/6CI.** Kết thúc01:10:56 UTC+7;jobexit0.
User khóa CI95%mean/request/s±1%,p99±3% trướcđo;mọi6CI cũng đạt±1%.
FreshN6paired/caseone/twosat;khôngimport/reclassifyrawcũ.

| Case | Metric | CI95% chênh challenge/background | Gate |
|---|---|---|---|
| one | rtt_mean_clients | -0.075% → +0.094% | PASS |
| one | rtt_p99_worst_client | -0.178% → +0.651% | PASS |
| one | completed_requests_per_s | -0.094% → +0.075% | PASS |
| two | rtt_mean_clients | -0.410% → +0.176% | PASS |
| two | rtt_p99_worst_client | -0.416% → +0.272% | PASS |
| two | completed_requests_per_s | -0.156% → +0.387% | PASS |

Mọi blockingruntimecheck PASS;lab0swap/OOM,đủreply/capture/DAQ/actualPPS.
4lượt có whole-hostswap-out(recordonly);không phải labswap hoặc blockingfail.
`operational_pass=false` do recordonly này;`qualified=false` vì diagnostictrial,
không tự coi là official. Kết quả chỉ trong proxy/N6,còn sharedcache/RAM/power.

Raw/control: `background/controls/baseline/`, `challenge/controls/baseline/`.
Receipt: `protocol.json`, `readiness.json`, `sensitivity.json`, `audit.json`;
readbackbanđầu: `preflight.json`, `cpu_lock.json`, `allocation.json`.
Source/protocol `3c78c3d` đãpush trướclaunch.
Job `rcd-exp1-env3600-p99-3pct-20261110`,supervisorPID13022,log `pipeline.log`.
Containers/challengeđãdừng,currentpolicy/boot/infra vẫnkhớp.
Tiếpvalidation14→audit→freshofficial280;officialN0.
Trạng thái tại [handover](../../../../docs/operation/handover.md).
