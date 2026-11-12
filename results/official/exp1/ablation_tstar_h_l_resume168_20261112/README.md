# Hoàn tất ablation840 — 2026-11-12T11:30:22+07:00

Job `rcd-exp1-ablations-resume168-20261112` succeeded/exit0/marker lúc11:15:59 UTC+7 ngày2026-11-12.
Raw **840 lượt/20 block/N20 mỗi cell** re-audit PASS qua6root; source/config/CLI/images/
resources/policy/budget/DAQ/PPS/invocation/integrity và metric lưu khớp.
Outcomes840exit0;3containers stopped/OOMfalse.105rawpartial cũ giữtrial ngoàiN.

[Báo cáo/CI/tradeoff](REPORT.md),[PNG](ablation.png),[PDF](ablation.pdf),
[raw audit](completion_audit.json),[receipt](campaign_receipt.json),
[hashes](completion_artifact_hashes.json),[log audit](raw_audit.log).
Freshfull140 thuộc riêngcohortablation; khônggộpfull280cũ.
T*/H có đóng góp transport/replay;L giảmCPU nhưngp99 cao hơn noL.
Kết luận chi tiết và giới hạn ở REPORT; không launch thêmworkload.

Phần chuẩn bị/launch dưới giữ làm lịch sử.

# Ablation continuation168 — 2026-11-12T07:23:51+07:00

User yêu cầu tiếp sau reboot/setup, đã xác nhận cắm sạc. Full actualpreflight
[PASS](resume_preflight.json):16policy/CPU2–7max3,6GHz/CPU-RAM/partition/budget/
kernel/Python/packages/images/clocksource/source60 khớp. IRQ device identity và
normalized actions/affinity multiset khớp. Crossboot dùng opt-in đã chốt;
withinboot guard exact giữ. First preflight AC0 bị chặn, chưa traffic;
[readback giữ](host_policy_prelaunch_ac_disconnected.json), sau cắm AC1 PASS.
42test ablation/continuation/frequency PASS; không đổi source method/metric/config.

Job `rcd-exp1-ablations-resume168-20261112`, supervisor4107, queue/taskset8–15/inhibit sleep;
đã kiểm running một lần. [Log](pipeline.log), [launcher](run.sh),
[verifier6root](verify_artifacts.py). First17/last20/168plan đã xác minh.
Giữ672/N16 raw audited qua [prefix](prefix_inventory.json), thêm168 để đủ840.
105rawtrial partial cũ ngoàiN. Stop anomaly đầu/không auto retry;
trap cleanup3containers. GPUcompute/tracer không thấy lúc preflight;
không coi đây là đảm bảo mọi tải tương lai ổn định.

Marker `EXP1_ABLATION_RESUME168_ARTIFACTS_COMPLETE` chỉ xác nhận840artifacts/6root,
không thay scientific raw audit. Sau completion: re-audit raw toàn6root;
paired ablation–freshfull/owncontrol CI95%,Wilson/tradeoff/mean±SD/N/bootstrata.
Target bootN4/N7/N5/N4,segmentN4/N5/N2/N3/N2/N4. Không nhập freshfull vào full280 cũ.
Nếu anomaly: giữ raw, quarantine wholeblock, audit completeprefix; không tự
restore/retarget/retry/đổi daemon hoặc dừng job dự án khác.
