# Exp2: cold clone async + image không chờ honeydata

Trial riêng; không thay baseline blocking đã chốt. PDF §4.3 nói without LLM và
redirect sau instantiation nhưng Fig5 vẽ latency attacker phẳng. Kiểm phương án
victim tiếp tục phục vụ trong lúc clone boot có giảm lệch đường latency hay không.

**Ngoài bài/khác baseline:** controller `clone.blocking:false` giữ flow ở victim,
tạo VM bất đồng bộ; clone sẵn sàng mới cắt phiên sang honey. Alert vẫn packet100,
nhưng **packet handover sẽ muộn hơn100**. Không gọi đây là tái lập đồng thời mọi
câu chữ/đường hình mâu thuẫn của bài. Không dùng prewarm/snapshot.

Kết hợp image Exp2 mask chờ ISO + repack (ngoài bài, base~1.1GiB), cold boot KVM
2048MiB/1vCPU/CoW/readiness hai port, không gọi LLM/sinh ISO honeydata. So3 cặp
blocking/async xen kẽ, cùng image và**175 packet** để còn đủ mẫu sau boot.
175 thay125 trục hình là chi tiết trial; hai nhánh cùng count để so công bằng.
Không chọn riêng lần boot nhanh; ghi boot/RSS/overlay, RTT, điểm handover và
loss/RST/IP/MAC/TTL/size mọi lượt. Chỉ chọn official khi tiêu chí/phạm vi phù hợp;
khác packet-cut hoặc chưa đủ bằng chứng thì giữ trial dù latency đẹp.

```bash
PYTHONPATH=. python scripts/isolated_trial.py --out results/trial/exp2/async_no_honeydata_20261026/session -- python scripts/run_async_clone_trial_20261026.py
```

## Kết quả / quyết định 2026-10-26

N=3/mode, `blocking/aggregate.csv`, `async/aggregate.csv`. Blocking readiness
4.245±0.022s, RTTmax4278.125±21.869ms, handover101. Async readiness
3.889667±0.567829s, RTTmax159.118±1.065ms, handover122–128 (mean126).
Cảhai khôngloss/RST và giữIP/MAC/TTL/size; async0/3pass packet-cut.

**Giữtrial, không thay official.** Victim phục vụ khiboot nên khôngpauseRTT,
nhưng cutmuộn. Chênhready không chứng minh async tăng tốcboot; chưa có kiểm
nguyênnhân riêng. Bài học: latency và cutpoint phải kiểm đồng thời, không chọn
riêng đườnghình đẹp. Không gộp cohort này với3cặp tốiưuimage official.
