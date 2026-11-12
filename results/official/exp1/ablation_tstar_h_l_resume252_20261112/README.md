**Dừng theo user để tắt máy — 2026-11-12T06:09:56+07:00**
Job252cancelled06:06:34;3containersstopped/OOMfalse,currentpolicy3,6GHz/resourceskhớp.
84lượt block15–16 [raw auditPASS](partial_audit.json);combined672/N16,
[lineage5root](prefix672_inventory.json). Block17 dở3raw(2finalized+1interrupted)
[quarantine nguyênblock](quarantine_receipt.json),37keySHAkhớp;105trialrawngoàiN.
Còn168/reps17–20. Chỉuser yêu cầu mới tiếp saureboot/setup/actualcompatibility/root6.
[Shutdowncheckpoint](shutdown_checkpoint_20261112/README.md),[pause](pause_checkpoint.json),
[stopinventory](stop_inventory.json). Không tựresume notificationcancelled.
Nội dung launch/chuẩn bị dưới giữ làm lịch sử.

**Cập nhật 2026-11-12T04:08:10+07:00: user restore→apply3600; actualpreflight PASS, job running.**
CPU2–7 cap3,6GHz/16policy/resources/IRQidentity/kernel/Python/packages/images/
clocksource/source60 khớp. [Preflight](resume_preflight.json),[prefix588](prefix_inventory.json).
Job `rcd-exp1-ablations-resume252-20261112`, supervisor260126,queue/taskset8–15/inhibit sleep.
[Log](pipeline.log), [launcher](run.sh), target252/block15–20; guard giữ,
stop anomaly đầu/khôngretry,trap dừng3containers. Marker chỉartifactcomplete;
scientificrawaudit840/pairedCI/Wilson/tradeoff/bootstrata sau completion.
Phần chuẩn bị dưới giữ làm lịch sử; sudo blocker đã giải quyết.

# Chuẩn bị ablation continuation252 — 2026-11-12T03:44:00+07:00

User yêu cầu tiếp tục saupause. **Chưa launch/chưa traffic**: actualCPU2–7 vẫn
max4,5GHz thay3,6GHz; `sudo -n true` báo interactive authentication required.
Cùngboot với parent, stack3containers stopped;GPUcompute/tracer không thấy.

[Preparation receipt](preparation_receipt.json): CPU-RAM/IRQ/partition/budget/
kernel/Python/packages/images/clocksource khớp,60SHA hiện tại bằng parent.
[Prefix588](prefix_inventory.json) kiểm4root/source/lineage vàSHA auditreceipts;
42test ablation/continuation/frequency PASS. Fullpreflight còn chờ actualpolicy đúng,
không coi preparation làPASS cho traffic.

User từ repo root chạy restore rồi apply, chỉ khi restore thành công:

```bash
sudo python3 scripts/exp1_cpu_frequency.py restore &&
sudo python3 scripts/exp1_cpu_frequency.py apply --max-mhz 3600
```

Không dùng Docker privilege workaround/applychồng/retarget; không đổi daemon,
governor/C-state/NTP. Sauuserbáoxong: actualpreflight→launch new job
`rcd-exp1-ablations-resume252-20261112`,taskset8–15/inhibit/queue/longjobs.
[Launcher](run.sh), [preflight](preflight.py), [verifier5root](verify_artifacts.py).
Chạyreps15–20=252, giữ588;102rawtrial cũ vẫnngoàiN.
Stop anomaly đầu, không auto retry; trap dừng3containers khi kết thúc.
Marker `EXP1_ABLATION_RESUME252_ARTIFACTS_COMPLETE` chỉ840artifacts/5root;
raw scientific re-audit/pairedCI/Wilson/tradeoff/bootstrata sau completion.
