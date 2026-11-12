**Dừng02:49 ngày2026-11-12; user yêu cầu pause, chờ user cập nhật mới tiếp.**
Lượt168 `ablation_no_transport/two_nosat_r15` workloadexit0 nhưng afterpolicy
CPU2–7max3,6→4,5GHz; guard dừng đúng.3containers stopped/OOMfalse.
[Diagnosis](failure_diagnosis.json), [quarantine42/keySHA585](quarantine_receipt.json),
[pause checkpoint](pause_checkpoint.json), [daemon journal](policy_daemons_journal_failure.log).
126raw block12–14 audit PASS; tổng588/N14. [Audit](partial_audit.json),
[lineage588](prefix588_inventory.json), còn252/block15–20. Không auto restore/retry;
exact writer/window job nặng chưa xác nhận. Nội dung launch dưới giữ làm lịch sử.

# Ablation continuation378 — 2026-11-11T23:00:00+07:00

User yêu cầu tiếp tục sau reboot, đã chạy setup và mở Docker.
Giữ462 lượt raw audit PASS: block1–4=168, block5–9=210, block10–11=84.
[Lineage/artifacts/source](prefix_inventory.json),
[audit84](../ablation_tstar_h_l_resume462_20261111/partial_audit.json).
60 partial đã quarantine nguyên block ở trial, ngoài N; không xóa raw/lọc outcome.

Chạy378/block12–20 từ parent resume462, target840/20block.
[Preflight](resume_preflight.json):60SHA/policy16CPU/CPU-RAM/IRQ/partition/budget/
kernel/Python/packages/images/clocksource khớp. [IRQ comparison](irq_comparison.json):
number→affinity exact, sysfs identity+affinity multiset khớp, actions chuẩn hóa
thứ tự khớp; raw actions-list order trong preflight false doIRQ122/27 đổi thứ tự.
Không nới guard. Không thấy tracer/GPU compute tại preflight; snapshot không
chứng minh tương lai không có tải. Không đổi daemon/governor/C-state/NTP.

Job `rcd-exp1-ablations-resume378-20261111`, supervisor20133, queue delivery; taskset8–15,
systemd-inhibit sleep; [launcher](run.sh), [log](pipeline.log),
[completion verifier4root](verify_artifacts.py). Stop anomaly đầu, không auto retry;
trap dừng3 containers. Marker chỉ xác nhận840 artifacts/lineage/source,
**chưa thay raw audit840/phân tích khoa học**.

Completion: raw re-audit840, paired ablation–freshfull/owncontrol CI95%, Wilson,
tradeoff, mean±SD/N và strata. Boot N4/N7/N9, segment N4/N5/N2/N9 nếu hoàn tất.
Fresh full references không nhập full280 cũ; chỉ giữ module có lợi ích rõ.
