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

## Thứ tự tiếp (user 30/10: làm theo thứ tự, Notion viết khi thử nghiệm hoàn tất)

1. ✅ Chính sách sink C/I: wipe + attestation ([README](../../results/trial/pipeline/sink_attest_20261030/README.md)).
2. ✅ P1 fail-fast: 502 sau 0.22 s; cleanup chờ QEMU thoát.
3. ✅ P4: rtcsync + gating đồng hồ, Exp2 full 3 arm × 3 ([README](../../results/trial/pipeline/p4_restore_20261030/README.md)).
4. ✅ CC đầy đủ P5 trên Kaggle: CC primary +0.002, FC/SS tăng, ledger đã ghi.
5. ✅ Đề xuất khác (user: chạy luôn): tiêu chí KS mới trên H2, P6b monitor offline, P4 + honeydata hot-plug.
6. Notion: viết khi user xác nhận thử nghiệm đã đủ. Page con cho mọi trial mới, sửa P1–P3 từ NOT RUN;
   đọc manifest, không tạo trùng.
7. Còn mở (chưa chạy): P6b online trong controller + rollback; P4 mgmt IP riêng/nhiều clone; Exp2 với LLM
   honeydata thật qua restore; nguyên nhân RSS +10.55% của quiet console; controller gửi `op_id`
   (cần rebuild image controller).

## Git

Đầu phiên `06f1c4f`. Thay đổi phiên này chưa commit khi viết checkpoint; xem `git status`.
