# Trial cap3,4GHz/kernel43 — audit 2026-11-08

**24/24 hoàn tất; gate timing không đạt. Giữ trial, dừng trước validation14/official.**
Job `rcd-exp1-kernel43-cap3400-20261107` kết thúc 2026-11-08 00:39:34 UTC+7,
exit1 tại assertion CI; mọi attempt exit0. Không lỗi harness giữa lượt đo.

Fresh24/N6 paired/case one/two sat; chỉ CPU2–7 maximum3,6→3,4GHz.
Cùng seed/proxy2GiB+2,5CPUlogic/rule/load/workload/metric/guard98/6CI±1%.
Source đã push `4bf7c56` trước đo;272tests PASS. Không import raw cũ.

| Endpoint p99 | Ratio challenge/background | CI95% thay đổi | Gate±1% |
|---|---:|---:|---|
| one/sat | 1,01670717 | [−0,508%;+5,402%] | FAIL |
| two/sat | 1,00919004 | [−3,344%;+5,255%] | FAIL |

RTTmean và request/s đạt cả hai case:4/6 endpoint PASS. Recompute24 raw
integrity/metrics/checks và6CI khớp;62 snapshot/current SHA, allocations,
16policy, CPU/RAM/IRQ/rootpartition/images/budget trước/sau đúng.
Mọi blocking runtime check PASS. Record-only thermal14false; không đổi gate.
`qualified=false` do diagnostic design; `operational_pass=false` phải đọc cùng
record-only checks, không suy lỗi harness. Không loại pair/outlier.

Cleanup:3container dừng, OOMKilledfalse, không còn measurement/challenge process.
Actual host còn cap3400; canonical baseline policy vẫn3600, chưa chọn profile.
Không retry/auto-nextcap/nới biên. Validation14 chưa chạy; officialN0.
Hai cohort cap đo tuần tự, không đủ kết luận causal cap/kernel/power/IRQ.

[Audit raw/cleanup](audit.json), [log](pilot.log), [prelaunch](prelaunch.json),
[freeze62SHA](protocol.json), [readiness24](readiness.json), [6CI](sensitivity.json).
[Chẩn đoán/giới hạn](../../../../docs/analysis/exp1-kernel43-cap3400-20261107.md),
[bàn giao](../../../../docs/operation/handover.md).
