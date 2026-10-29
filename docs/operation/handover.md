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

1. Bật Docker để chạy KVM pilot/full Exp2:
   `sudo systemctl start docker && docker compose up -d --no-build lab`.
2. **Cần chốt:** có cho phép cohort Exp1 đổi cấu hình power host **chỉ trong phiên đo**
   (giữ `/dev/cpu_dma_latency=0` từ container privileged, governor `performance`, tự trả lại khi
   dừng) để kiểm giả thuyết jitter C-state không?

## Thứ tự tiếp (mỗi bước có tiêu chí hoàn tất)

1. KVM pilot P1/P2/P3 trong `rcd-lab` (cần bước tay 1): 2 op trùng → 1 VM; lỗi readiness → 0 orphan;
   ISO approved → hash `/srv/corp` khớp; clone không tới `10.99.0.254:8081`/`10.99.0.1:22` khi bật P3.
2. Full Exp2 `blocking_ack` + P1 full + P2 + P3, N=3 cặp so official: giữ 125 reply/alert100/
   cut101/noRST/0 retrans, báo overhead readiness/RSS.
3. E2-combo factorial direct×quiet, N=3/ô; rồi P4 snapshot restore (code mới).
4. P6a cohort C-state (cần bước tay 2): 3 rep×(redirect+2 control)×2 arm, chấm primary + KS-placebo.
5. P5 combo Exp3 offline: canonical + sinh giá trị theo chữ ký định dạng + gate; đạt khi khuôn mẫu
   và JSD phone/email tiến gần Faker mà FC/CC/SS không giảm quá 0.01. AUC classifier đã bão hòa,
   không dùng ([trial](../../results/trial/exp3/detectability_20261030/README.md)).
6. Cập nhật Notion: thêm page con cho từng trial mới dưới nhóm "Thay đổi pipeline", sửa 3 page
   đề xuất P1–P3 từ NOT RUN sang kết quả harness (theo manifest, không tạo trùng).

## Git

Đầu phiên `06f1c4f`. Thay đổi phiên này chưa commit khi viết checkpoint; xem `git status`.
