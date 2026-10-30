# Bàn giao — phiên pipeline mới 2026-10-30 (checkpoint giữa phiên)

Yêu cầu user 30/10: phân tích sâu vì sao KS Table 2 chưa đạt; hoàn thiện tiêu chí, code và test
P1/P2/P3; đề xuất và thử pipeline mới cho Exp1/2/3 (Exp4 giữ nguyên). Phạm vi đã chốt ở
[decisions](../decisions.md) dòng 2026-10-30. Không có job mạng/VM/Kaggle nào đang chạy.
Docker daemon **tắt**.

## Đã xong (offline/harness, không mạng)

- [Nguyên nhân KS](../analysis/ks-root-cause-20261030.md): ba lớp gồm đa kiểm định, nền không dừng
  trên đường frontend→Attacker, và KS nhạy jitter µs của IPI đã pace. Redirect không lớn hơn
  control-vs-control ở Attacker.
- P1 harness 3 lặp: A khuếch đại/orphan, C đạt invariant. [README](../../results/trial/pipeline/p1_clone_admission_20261030/README.md).
- P2 fixture + offline Exp3: A lọt 13/13, B 0; faithful Llama 0% asset deploy được. [README](../../results/trial/pipeline/p2_artifact_gate_20261030/README.md).
- P3 harness netns 3 lặp: A 8/8 unauthorized (gồm SSH victim qua mgmt0), B 0/8. [README](../../results/trial/pipeline/p3_mgmt_isolation_20261030/README.md).
- [Tiêu chí mới + P4/E2-combo/P5/P6](../analysis/pipeline-proposals-20261030.md).
- Code: `lab/clone_manager.py` (flag `RCD_CLONE_ADMISSION`, `RCD_ARTIFACT_GATE`, `RCD_MGMT_POLICY`),
  `rcd/honeydata/gate.py`, `tests/test_pipeline_guards.py`. 113 tests PASS.
- Đang chạy/xong tùy thời điểm: detectability AUC Exp3 (`scripts/eval_detectability_20261030.py`,
  log scratchpad; kết quả ở `results/trial/exp3/detectability_20261030/auc.json`).

## Việc tay của user

1. Docker đã bật 30/10 (user). Lệnh nếu cần lại:
   `sudo systemctl start docker && docker compose up -d --no-build lab`.
2. Đã chốt 30/10: **bỏ** phương án đổi nguồn điện host (C-state/governor); không chạy P6a.

## Thứ tự tiếp (mỗi bước có tiêu chí hoàn tất)

1. ✅ KVM pilot P1/P2/P3 xong ([README](../../results/trial/pipeline/kvm_pilot_20261030/README.md)).
   Tiếp P1: fail-fast khi QEMU chết (hiện chờ 180 s).
2. ✅ Exp2 guarded 3 cặp: chức năng 3/3, readiness +0.02 s ([README](../../results/trial/pipeline/exp2_guarded_20261030/README.md)).
   Tiếp: chính sách "pillar C/I không có honeydata approve → từ chối/xóa /srv/corp" (hd_leak=1.0).: giữ 125 reply/alert100/
   cut101/noRST/0 retrans, báo overhead readiness/RSS.
3. E2-combo đã có ở quiet_console_resumed (không chạy lại). P4 pilot xong (restore 0.25 s, đồng hồ guest
   lùi); tiếp: chỉnh đồng hồ sau restore, rồi Exp2 full async+restore N=3.
4. (Đã bỏ theo user: cohort C-state P6a.)
5. ✅ P5 offline xong ([README](../../results/trial/exp3/format_repair_20261030/README.md)). Tiếp: CC đầy đủ
   2×3×1000 bằng scorer GPU Kaggle trước khi cân nhắc chọn.
6. Cập nhật Notion: thêm page con cho từng trial mới dưới nhóm "Thay đổi pipeline", sửa 3 page
   đề xuất P1–P3 từ NOT RUN sang kết quả harness (theo manifest, không tạo trùng).

## Git

Đầu phiên `06f1c4f`. Thay đổi phiên này chưa commit khi viết checkpoint; xem `git status`.
