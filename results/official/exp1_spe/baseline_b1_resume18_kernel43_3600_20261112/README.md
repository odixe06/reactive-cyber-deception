# B1 continuation18 — 2026-11-12

Đã đo đủ rep18–20:9 B1 +9 matched controls; giữ102 lượt/block1–17 từ
[parent](../baseline_b1_kernel43_3600_20261112/README.md). Mục tiêu120/N20 mỗi ô.
Hai raw H2 block18 cũ giữ trial ngoài N; không nhập smoke/probe.

**Campaign acceptance BLOCKED_FINAL_POLICY.** Job failed21:45:02/exit1:
campaign_end21:44:52 CPU2–7 max3,6→4,5GHz. Lượt cuối đo xong21:07:15;
after policy21:07:28 vẫn đúng. Không trace writer/policy liên tục; gap37m23,7s
không chứng minh không có transient trong các khoảng readback khác.

[Raw audit](post_failure_raw_audit.json):120/20 mỗi ô,2239 checks PASS,
240 endpoint policies đúng,3100 [raw hashes](post_failure_raw_hashes.json),
source/profile/CLI/images/resources/thermal/PCAP readable;3 containers stopped/no OOM.
Không block đo dở mới; không tự loại block20 hoặc chạy lại. [Failure](failure.json),
[evidence hashes](post_failure_evidence_hashes.json), [audit corrections](audit_corrections.json).
Report tự sinh cũ giữ `REPORT.before_failure_audit.md`; `REPORT.md` có banner lỗi.

User yêu cầu pause để tắt máy; numeric audit job
`rcd-exp1-spe-baseline120-offline-audit-20261112` cancelled22:11:50/SIGTERM effective.
[Checkpoint](shutdown_checkpoint.json), [hashes](shutdown_checkpoint_hashes.json),
[log partial](numeric_audit.log). Numeric audit/report chưa hoàn tất; không tự resume.
Lượt vượt trần CPU phải chạy lại sau xác định phạm vi ảnh hưởng; giữ raw và matched
block để audit, không lọc theo outcome. Inventory readback ở `shutdown_frequency_inventory.json`;
không tự chọn dung sai hoặc đồng nhất configured ceiling với current-frequency readback.
Khi user yêu cầu tiếp mới replay numeric và/hoặc chạy replacement trong root mới.
Marker `EXP1_SPE_AUDIT120_COMPLETE_CAMPAIGN_POLICY_BLOCKED` chỉ xác nhận audit xong,
không đổi final campaign rejection. Không cần restore CPU cho audit offline.

User xác nhận task nặng xong, yêu cầu tiếp; đã restore→apply CPU cap3,6GHz.
Actual host policy/CPU lock/resource budget PASS, cùng boot/kernel/profile.
[Compatibility](resume_compatibility.json), [prefix hash](prefix_reverification.json).
324 tests PASS. Chỉ hai file scheduler khác snapshot: `baseline_campaign.py`,
`run.py`; exact worker slice/guard AST checked, diff lưu tại root này.
Method/workload/metric/config/KS sampling giữ; KS descriptive, không gate.
Guard dừng anomaly đầu tiên, quarantine cả block, không tự retry.

Job `rcd-exp1-spe-baseline-resume18-20261112`, supervisor140388, queue delivery;
[log](pipeline.log), [manifest](manifest.json), [bàn giao](../../../../docs/operation/handover.md).
Marker `EXP1_SPE_BASELINE_RESUME18_COMBINED120_COMPLETE` chưa thay raw audit độc lập.

Sau chạy: `combined_run_map.json` và symlink `combined/` ghép102 cũ +18 mới.
Metric/KS/wire/report ở root này; CSV analyzer tại `combined/redirect/`.
Raw parent không sửa. Audit cuối phải kiểm cả hai root và map; `artifact_hashes.json`
root mới không duyệt raw bên trong symlink. Mean±SD/N/CI95%/failures/KS chờ audit.
