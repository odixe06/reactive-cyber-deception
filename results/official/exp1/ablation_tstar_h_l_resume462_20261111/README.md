**Cập nhật 2026-11-11T23:00:00+07:00: raw audit84 block10–11 PASS; tổng462/N11.**
[Audit](partial_audit.json), [metrics recomputed](partial_recomputed_metrics.json).
User đã yêu cầu tiếp sau reboot/setup; [root thứ tư](../ablation_tstar_h_l_resume378_20261111/README.md)
chạy378/block12–20. Nội dung dừng/launch dưới đây giữ làm lịch sử.

**Dừng16:32:35; user yêu cầu tạm dừng/tắt máy, chưa resume.**
Guard admission chờ900s hết hạn ở90°C; lượt103 chưa chạy. Current CPU2–7 max4,5GHz,
khác frozen3,6GHz; chưa xác định writer. Job nặng cây tiến trình bắt đầu16:16,
chồng cuối block12. Block12 dở18 lượt đã quarantine nguyên block, raw/metadata SHA giữ.
Block10–11 đủ84 lượt, artifact/policy đã kiểm nhưng **chờ raw re-audit**, chưa cộng
vào378 đã raw audit PASS. Candidate tổng462/N11; nếu audit84 PASS, còn378 từ block12.
[Diagnosis](failure_diagnosis.json), [pending prefix](prefix_pending_audit.json),
[shutdown checkpoint](shutdown_checkpoint_20261111/receipt.json).
Kế hoạch dưới là lịch sử launch; không tự chạy lại khi notification đến.

# Ablation continuation462 — 2026-11-11

User cho tiếp tục sau khi xác nhận đã dừng tracer và tác vụ GPU nặng.
[Preflight](resume_preflight.json) PASS: CPU2–7 max3,6GHz,16policy/resources/IRQ/
partition/budget/kernel/Python/packages/images khớp,60 source SHA không đổi so với
parent thứ hai. Không đổi daemon/governor/C-state/NTP/guard/method/load/metric.

Giữ378 lượt đã raw audit PASS: block1–4=168 ở [root đầu](../ablation_tstar_h_l_kernel43_3600_20261110/README.md),
block5–9=210 ở [root thứ hai](../ablation_tstar_h_l_resume_20261111/README.md).
[Inventory lineage](prefix_inventory.json); kế tiếp462 lượt/block10–20 tại root này.
18 partial block5 và24 partial block10 đã quarantine nguyên block, ngoài N;
không xóa raw hay chọn mẫu theo method/timing outcome.

User nhớ có thể đã chạy GPU/tải nặng/đổi chế độ lúc lỗi nhưng chưa có mốc chính xác.
Đây là thông tin vận hành, chưa xác nhận writer hoặc mọi run đã bị nhiễu.
Giữ các block đã qua guard/audit; nếu có bằng chứng mới xác định window ảnh hưởng,
loại trọn block tương ứng và ghi receipt trước khi tính N cuối.

[Launcher](run.sh), [preflight helper](preflight.py), [completion verifier](verify_artifacts.py).
Stage ablation_campaign --continue-from root thứ hai, taskset8–15/inhibit/longjobs;
stop-on-operational-anomaly, không auto retry. Trap dừng3 containers khi kết thúc.
Completion marker chỉ sau kiểm840 artifacts/3root/source/lineage; raw scientific
re-audit và phân tích paired/CI/Wilson/tradeoff sẽ làm sau notification.
Báo boot N4/N16, segment N4/N5/N11; fresh full references không nhập full280 cũ.
